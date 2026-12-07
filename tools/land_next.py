#!/usr/bin/env python3
"""The lander as one command: land every queued branch on the trunk, oldest first, or say exactly why not

    python3 tools/land_next.py              # land the whole queue, then
                                            # Update Vendors on the trunk if behind
    python3 tools/land_next.py --once       # land at most one branch
    python3 tools/land_next.py --batch 4    # land up to 4 disjoint branches per check
    python3 tools/land_next.py --no-vendor  # land the queue and skip the update
    python3 tools/land_next.py --in-place   # land in this checkout, not a worktree
    python3 tools/land_next.py --self-check # a scratch repository, stubbed gates

A session that is ready to land a branch pushes it, queues it with
tools/land_queue.py, and runs this; any session lands the whole queue, its
own branches and anyone else's. What differs between repositories (the
trunk's name, the repository's own audits, its caches, its ledgers, the
generated lists it may rebuild) is precedent.json's "lander" block; see
lander_config. A repository may keep a two-line shim at a path its
permissions already allow; it changes nothing but the path.

For each branch `land_queue.py next` names, it:

1. waits its turn for the lock Promote and --land take (the branch
   precedent-promote-lock, data-promote-lock on the ladder; a busy lock is
   waited out, up to ten minutes),
   then marks it `landing`, fetches it, and merges the commit that was queued
   (never a later one) into the trunk with `--no-ff`; a conflict confined
   to the generated lists it may rebuild is rebuilt, any other fails;
2. runs the repository's own gates;
3. resyncs the practice views, as a commit of its own if they moved;
4. runs the push check until it leaves no check-ledger files changed;
5. pushes the trunk, and on a rejected push (someone pushed without the
   lock) waits a few jittered seconds and starts that branch over on the
   new trunk, at most three times;
6. confirms by a fresh fetch that the merge commit is on the trunk, and
   only then marks the branch `landed`.

EVERY LANDING TAKES UPDATE VENDORS. Once the queue is landed, the vendor
update is taken as a commit of its own, pushed after the basic check only,
and the last line names the full check to run next,
`tools/precedent_check_after.py --commit SHA`, which a session runs as a
background task. A red result is filed under todo/ and pushed (it is listed
at every session start). A branch's own changes keep their full check
before the push. `--no-vendor` skips the update.

It does all of this in a worktree of its own, detached at the trunk on
origin and removed when it finishes, never in the checkout it is run from:
run in place, it switched the session's own checkout and built the landing
merge there, and for the whole push check the session reported that
half-done merge as unpushed work.

A merge conflict, a red gate or a third rejected push resets the trunk to
origin's, marks the branch `failed` with the finding, files the failure as
an open item under todo/ (and opens a GitHub issue where it can); the run
goes on to the next branch. It never force-pushes and never rewrites
history. It refuses to start unless the checkout is clean and the local
trunk holds nothing origin lacks, so the reset can only ever discard the
script's own merge.

BATCHES. `--batch N` (or "batch" in the lander block) is refused where
precedent.json declares no "lander" block: a repository that lands through
a script of its own declares that script's full check as a gate, so the
batch passes it. Then it lands up to N queued
branches together when they share no file, generated lists left out of that
test: each queued commit is merged as queued, one merge each, onto one trunk
tip; the gates and the push check run once; one push. A batch that fails
lands nothing: its branches go back to the queue and the rest of the run is
one at a time, so the branch that fails is named by its own landing. An
overlapping branch ends the batch, so nothing lands ahead of an older branch
it touches. The intermediate merges inside a batch were never checked alone;
the batch's log line names every branch it held.

Exit status: 0 when every branch it took landed (or the queue was empty),
1 when any failed, 2 when it refused to start.
"""
import contextlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import land_queue  # noqa: E402
import open_failures  # noqa: E402

BESTPRACTICE = ROOT.parent / "BestPractice"
BESTPRACTICE_URL = "https://github.com/alex137/BestPractice"


def _landing_branch(root, pj):
    """-> the branch a Booked lands on here: precedent_branches.landing_branch,
    the one definition --land and --landing read.

    WHY (2026-10-10). This read only precedent.json's base_branch, else
    main. A consumer whose precedent.json says "landing_branch": "staging",
    with no lander block, had a docs branch queued and landed straight onto
    main, past staging -- promote-only broken by the tool meant to keep it.
    Every consumer but one carrying this lander was in that shape. An engine
    too old to carry the function falls back to the setting itself."""
    main = pj.get("base_branch") or "main"
    try:
        import precedent_branches as pb
        branch = pb.landing_branch(pathlib.Path(root))[0]
    except Exception:  # noqa: BLE001
        branch = pj.get("landing_branch") or "main"
    # The resolver's "main" is the role, the trunk; a repository whose trunk
    # is called something else names it in base_branch.
    return main if branch == "main" else branch


def lander_config(root):
    """The repository's own part of the lander: precedent.json's "lander"
    block. Everything else here is the same in every repository.

      trunk          the branch it lands on (default: the landing branch
                     tools/precedent_branches.py --landing names -- the
                     person's, then precedent.json's -- read by its own
                     function, landing_branch, so the two can never differ)
      gates          [[name, command...], ...] run on each merge before the
                     push check -- the repository's own audits
      shared_caches  gitignored cache directories a landing worktree links
                     to the checkout's copy, so a gate reuses its solves
      ledgers        files the push check may leave changed (its fact
                     ledgers), committed as a commit of their own
      rebuilt        {path: command} generated lists a merge may conflict
                     on; a conflict confined to them is rebuilt, not failed
      batch          how many queued branches that share no file may land
                     together, checked once (default 1: one at a time);
                     --batch N on the command line overrides it. Refused
                     where no lander block is declared: a repository that
                     lands through a script of its own declares that
                     script's full check as a gate first, so the batch
                     passes it once on the combined result
    """
    import json
    try:
        pj = json.loads((root / "precedent.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pj = {}
    cfg = pj.get("lander") or {}
    return {
        "trunk": cfg.get("trunk") or _landing_branch(root, pj),
        "gates": tuple((g[0], list(g[1:])) for g in cfg.get("gates", [])),
        "shared_caches": tuple(cfg.get("shared_caches", [".cache"])),
        "ledgers": tuple(cfg.get("ledgers", [])),
        "rebuilt": {k: list(v) for k, v in cfg.get("rebuilt", {}).items()},
        "batch": int(cfg.get("batch", 1) or 1),
        "declared": bool(cfg),
    }


CFG = lander_config(ROOT)
TRUNK = CFG["trunk"]
# Gitignored on-disk caches the gates read (content-keyed model solves and
# the like). A worktree starts without them, so landing_worktree links each
# to the checkout's own copy: a gate then reuses the solves this machine
# already has instead of re-solving them cold. .gitignore must name each
# without a trailing slash, so the link is ignored as the directory is.
SHARED_CACHES = CFG["shared_caches"]
LEDGERS = CFG["ledgers"]
GATES = CFG["gates"]
# --gate: a tree that already passed the full check (the branch's own run,
# or the Update Vendors run just before; recorded in .git and shared through
# the receipt branch) is not checked again -- a --no-ff merge onto an
# unmoved master has exactly the branch's tree. Anything else runs in full.
# Found 2026-10-08: a landing right after Update Vendors re-ran the whole
# check on files the update had just passed.
PUSH_CHECK = ["python3", "tools/precedent_push_check.py", "--gate"]
# The vendor update lands after this one only; its full check runs after
# (tools/precedent_check_after.py), so a landing never waits on it.
BASIC_CHECK = ["python3", "tools/precedent_push_check.py", "--tier", "basic"]
# The practice views (AGENTS.md, practices/, tools/checks/, MANIFEST.json)
# are generated from the practice sets precedent.json declares, and a shared
# set changes on its own schedule: on 2026-10-05 a set was edited three times
# in an afternoon, and each time the push check refused every landing until
# someone resynced by hand. The lander resyncs them itself, as a commit of
# its own, before the push check judges the merge.
#
# WHICH TOOL RESYNCS DEPENDS ON THE REPOSITORY'S KIND (2026-11-19). A
# practice set (ENGINE_MANIFEST.json kind "source") is not vendored
# precedent_sync_views.py; its views are build_views.py's. Naming the
# consumer's tool for every repository failed every queued branch in
# precedent-individual at this step ("can't open file
# .../tools/precedent_sync_views.py") -- the queue lander could land nothing
# there, and sessions fell back to precedent_branches.py --land.
def sync_views_cmd(root):
    """-> the command that regenerates `root`'s practice views."""
    import json
    try:
        kind = json.loads((root / "tools" / "ENGINE_MANIFEST.json")
                          .read_text(encoding="utf-8")).get("kind")
    except (OSError, ValueError):
        kind = None
    if kind == "source":
        return ["python3", "tools/build_views.py", "--repo", "."]
    return ["python3", "tools/precedent_sync_views.py", "--repo", "."]


SYNC_VIEWS = sync_views_cmd(ROOT)
# Generated lists the merge may conflict on, each with the command that
# rebuilds it from the files it lists. A conflict confined to these is no
# judgment call: the lander rebuilds them and finishes the merge. Found
# 2026-10-08: two branches that each added an open item failed to land on
# todo/TODO.md, and the fix by hand was exactly this rebuild.
REBUILT = CFG["rebuilt"]
PUSH_TRIES = 3
TRAILER = ("\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
           "Landed-By: tools/land_next.py")


class Refused(Exception):
    """The run cannot start, or cannot go on, without a person."""


def log(msg, t0=[time.time()]):
    print(f"[land {int(time.time() - t0[0]):>4}s] {msg}", flush=True)


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise Refused(f"git {' '.join(args)} failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


def python_cmd(cmd):
    """A command that names `python3` (or `python`) runs on THIS interpreter
    -- the one the repository declares (practice one-python) -- not on
    whatever `python3` means on PATH. The lander ran its checks as
    `python3` by name, and in a container where that was 3.11 a landing
    passed one check and failed the next on files only 3.12 parses
    (2026-10-14). Commands a repository lists in its `lander` block say
    `python3` too, so this covers them as well."""
    cmd = list(cmd)
    if cmd and cmd[0] in ("python3", "python"):
        cmd[0] = sys.executable
    return cmd


def run(repo, cmd):
    """-> (ok, full output)."""
    r = subprocess.run(python_cmd(cmd), cwd=str(repo), capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def dirty(repo):
    """`git status --porcelain` lines, less the cache links landing_worktree
    made: a master whose .gitignore still names a cache with a trailing
    slash (as before 2026-10-05) lists the link as untracked."""
    links = {f"?? {rel}" for rel in SHARED_CACHES}
    return [ln for ln in git(repo, "status", "--porcelain").stdout.splitlines()
            if ln.strip() and ln not in links]


def tail(text, n=6):
    return "\n".join(text.splitlines()[-n:])


@contextlib.contextmanager
def landing_worktree(root):
    """A worktree of `root`, detached at a fresh origin/master, removed on
    the way out whatever happened inside. Detached because master may be
    checked out in `root` itself, and git checks a branch out in one
    worktree only; the push names its target (HEAD:master) instead."""
    git(root, "fetch", "-q", "origin", TRUNK)
    path = pathlib.Path(tempfile.mkdtemp(prefix=f"{ROOT.name}-land-"))
    path.rmdir()
    git(root, "worktree", "add", "-q", "--detach", str(path), f"origin/{TRUNK}")
    for rel in SHARED_CACHES:
        if (root / rel).is_dir() and not (path / rel).exists():
            (path / rel).parent.mkdir(parents=True, exist_ok=True)
            os.symlink(root / rel, path / rel)
    try:
        yield path
    finally:
        git(root, "worktree", "remove", "--force", str(path), check=False)
        shutil.rmtree(path, ignore_errors=True)
        git(root, "worktree", "prune", check=False)


def followed_branch(repo):
    """The BestPractice branch this repo takes its updates from: the
    `upstream_branch` its precedent.json names (main or staging), else main.
    Read by this checkout's vendored engine (tools/precedent_vendor_engine.py
    followed_branch), so the lander and Update Vendors can never disagree
    about it; main where that engine predates upstream_branch."""
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        try:
            import precedent_vendor_engine as pve
        finally:
            sys.path.pop(0)
        return pve.followed_branch(pathlib.Path(repo))
    except Exception:  # noqa: BLE001
        return "main"


def shared_clones(root):
    """The practice sets precedent.json reaches through a clone beside the
    repository (a source path outside it): -> [(name, path)]."""
    import json
    try:
        pj = json.loads((root / "precedent.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for s in pj.get("sources", []):
        rel = s.get("path") if isinstance(s, dict) else None
        if not isinstance(rel, str):
            continue
        path = (root / rel).resolve()
        try:
            path.relative_to(root.resolve())
            continue  # vendored inside the repository: Update Vendors' business
        except ValueError:
            pass
        if (path / ".git").exists():
            out.append((s.get("name") or rel, path))
    return out


def refresh_shared_clones(root):
    """Fast-forward each shared-set clone beside the repository to its
    remote before anything is checked. A long-running session's clone falls
    behind a set that another session already synced onto the trunk; the
    views check then regenerates from the stale clone, calls the trunk's
    views hand-edited, and refuses every landing (found 2026-10-13: a day of
    a standing session's landings refused this way). Fast-forward only, and
    only a clean clone on the branch it follows: a clone with local changes
    or on another branch is someone's work and is left alone, with a note.
    -> [(name, outcome)]."""
    done = []
    for name, path in shared_clones(root):
        if git(path, "status", "--porcelain", check=False).stdout.strip():
            log(f"shared set {name}: clone has local changes; left as it is")
            done.append((name, "dirty"))
            continue
        on = git(path, "branch", "--show-current", check=False).stdout.strip()
        if not on:
            log(f"shared set {name}: clone is on a detached HEAD; left as it is")
            done.append((name, "detached"))
            continue
        before = git(path, "rev-parse", "HEAD", check=False).stdout.strip()
        r = git(path, "pull", "-q", "--ff-only", "origin", on, check=False)
        if r.returncode != 0:
            log(f"shared set {name}: could not fast-forward {on}; left as it is: "
                f"{(r.stderr or '').strip()[-200:]}")
            done.append((name, "not fast-forwarded"))
            continue
        after = git(path, "rev-parse", "HEAD", check=False).stdout.strip()
        if after != before:
            log(f"shared set {name}: fast-forwarded {on} {before[:10]} -> {after[:10]}")
        done.append((name, "current" if after == before else "fast-forwarded"))
    return done


def prepare(repo, bestpractice, detached=False):
    """Master up to date and clean, or Refused. -> True when the BestPractice
    clone is on an up-to-date copy of the branch this repo follows
    (followed_branch: main, or staging since 2026-10-05), so the vendor step
    may run from it.
    `detached`: `repo` is the lander's own worktree, already at origin/master."""
    if dirty(repo):
        raise Refused("the checkout has uncommitted changes; the lander will not reset over them")
    git(repo, "fetch", "-q", "origin", TRUNK)
    if detached:
        git(repo, "checkout", "-q", "--detach", f"origin/{TRUNK}")
    else:
        git(repo, "checkout", "-q", TRUNK)
        ahead = git(repo, "rev-list", "--count", f"origin/{TRUNK}..{TRUNK}").stdout.strip()
        if ahead != "0":
            raise Refused(f"local {TRUNK} has {ahead} commit(s) origin lacks; push or move them first")
        git(repo, "merge", "-q", "--ff-only", f"origin/{TRUNK}")
    # The lander wants trunk's whole history, not one commit, so it does not
    # use precedent_local_edits.fetch_commit, which fetches one bounded.
    if git(repo, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        git(repo, "fetch", "-q", "--unshallow", "origin")
    refresh_shared_clones(ROOT)
    if bestpractice is None:
        return False
    if not (bestpractice / ".git").exists():
        r = subprocess.run(["git", "clone", "-q", BESTPRACTICE_URL, str(bestpractice)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            log(f"could not clone BestPractice; vendor step skipped: {r.stderr.strip()[-200:]}")
            return False
    if git(bestpractice, "status", "--porcelain").stdout.strip():
        log("BestPractice clone has local changes; left as it is, vendor step skipped")
        return False
    on = git(bestpractice, "branch", "--show-current", check=False).stdout.strip()
    follow = followed_branch(repo)
    if on != follow:
        # Someone is working on a branch there; moving it would pull their
        # checkout out from under them mid-task (found 2026-10-04). And
        # Update Vendors runs the clone's own tools, so on their branch it
        # would run unreviewed code: the vendor step is skipped instead.
        log(f"BestPractice clone is on {on or 'a detached HEAD'}; left there, vendor step skipped")
        return False
    return git(bestpractice, "pull", "-q", "--ff-only", "origin", follow,
               check=False).returncode == 0


@contextlib.contextmanager
def landing_lock(repo, what):
    """Hold the lock Promote and --land take (precedent_branches.py,
    wait_for_landing_lock) for one landing, waiting while another window
    holds it. Yields None once held, or when the lock cannot be used at all
    (the landing goes ahead as before); yields the holder when it stayed
    held past the wait, and the caller lands nothing. Master is reset to
    origin's after the claim, so the landing starts from the trunk as it is
    once the turn is ours."""
    try:
        import precedent_branches as pb
    except Exception as e:  # noqa: BLE001
        log(f"landing lock not used: precedent_branches did not import ({e})")
        yield None
        return
    state, info = pb.wait_for_landing_lock(repo, what, log)
    if state == "busy":
        yield info
        return
    if state == "none":
        log(f"landing lock not used: {info}")
    reset_to_origin(repo)
    try:
        yield None
    finally:
        if state == "held":
            pb.release_hold(repo, info)


def retry_pause(attempt, sleep=time.sleep):
    """A short, jittered wait before starting over on a moved trunk, so a
    push that keeps losing to one that does not take the lock is not retried
    in step with it."""
    import random
    sleep(min(5 * 2 ** (attempt - 1), 30) * (0.5 + random.random()))


def reset_to_origin(repo):
    git(repo, "merge", "--abort", check=False)
    git(repo, "fetch", "-q", "origin", TRUNK)
    git(repo, "reset", "-q", "--hard", f"origin/{TRUNK}")


def file_failure(repo, title, finding, closes):
    """Write a failure as an open item under todo/ and push it to master,
    where a later session finds it (open_failures.py). An issue needs gh
    signed in; this needs only the push the lander already makes.
    -> the item's path, or "" when it could not be pushed."""
    for _ in range(PUSH_TRIES):
        try:
            reset_to_origin(repo)
            path = open_failures.write_item(repo, title, finding, closes)
            run(repo, ["python3", "tools/build_todo_index.py"])
            # -A, not todo/: the index builder may also list its files in
            # tools/generated_files.json, and the tree was reset just above.
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", f"Open failure: {title}{TRAILER}")
        except Exception as e:  # noqa: BLE001
            log(f"could not file the failure under todo/: {e}")
            reset_to_origin(repo)
            return ""
        ok, detail = check_and_push(repo, BASIC_CHECK)
        if ok:
            return str(path.relative_to(repo))
        if detail != "rejected":
            log(f"could not push the failure item: {detail}")
            return ""
    return ""


def origin_slug(repo):
    """owner/name of origin on GitHub, or "" for any other host."""
    url = git(repo, "remote", "get-url", "origin", check=False).stdout.strip()
    if "github.com" not in url:
        return ""
    return url.split("github.com", 1)[1].lstrip(":/").removesuffix(".git").strip("/")


def report_failure(repo, branch, finding):
    """File the failure under todo/ on the trunk; also open a GitHub issue
    where gh is signed in and origin is on GitHub."""
    issue = ""
    slug = origin_slug(repo)
    if slug and shutil.which("gh"):
        body = (f"The lander (tools/land_next.py) could not land `{branch}`.\n\n"
                f"```\n{finding}\n```\n\nThe branch is marked `failed` in the landing queue "
                "(`land_queue.py list`). Fix it on the branch, push, and queue it again.")
        r = subprocess.run(["gh", "issue", "create", "--repo", slug,
                            "--title", f"Landing failed: {branch}", "--body", body],
                           cwd=str(repo), capture_output=True, text=True)
        issue = r.stdout.strip() if r.returncode == 0 else ""
    item = file_failure(repo, f"Landing failed: {branch}", finding,
                        f"`{branch}` lands, fixed on the branch and queued again "
                        "(`land_queue.py request --branch ...`), "
                        "or the person drops it.")
    return ", ".join(x for x in (issue, item) if x)


def vendor_line(out):
    """The vendor step's outcome: its last VENDORS line (the first is only
    the "behind upstream" heading)."""
    return next((ln for ln in reversed(out.splitlines()) if ln.startswith("VENDORS:")),
                "VENDORS: no VENDORS line printed")


def update_vendors(repo, push_check, vendor_cmd):
    """Take the vendor step on master itself, and land what it committed.
    -> (ok, line, landed commit or "")."""
    with landing_lock(repo, f"Update Vendors on {TRUNK}") as held_by:
        if held_by:
            return False, f"vendor update: the landing lock stayed held ({held_by})", ""
        return _update_vendors(repo, push_check, vendor_cmd)


def _update_vendors(repo, push_check, vendor_cmd):
    for attempt in range(1, PUSH_TRIES + 1):
        before = git(repo, "rev-parse", "HEAD").stdout.strip()
        line = vendor_line(run(repo, vendor_cmd)[1])
        log(line)
        if git(repo, "rev-parse", "HEAD").stdout.strip() == before:
            reset_to_origin(repo)
            return True, line, ""
        ok, detail = check_and_push(repo, push_check)
        if ok:
            return True, f"{line} landed in {detail}", detail
        if detail != "rejected":
            return False, f"{line} -- not landed: {detail}", ""
        log(f"push rejected, {TRUNK} moved; taking the vendor step again")
        if attempt < PUSH_TRIES:
            retry_pause(attempt)
    return False, f"vendor update: push rejected {PUSH_TRIES} times", ""


def check_and_push(repo, push_check):
    """Run the push check until it leaves nothing but committed ledgers, push
    master, and prove the result by a fresh fetch. -> (True, merge commit),
    (False, "rejected") when master moved, or (False, finding). On anything
    but success master is reset to origin/master."""
    for _ in range(3):
        ok, out = run(repo, push_check)
        if not ok:
            reset_to_origin(repo)
            return False, f"push check failed:\n{tail(out)}"
        changed = dirty(repo)
        if not changed:
            break
        paths = {ln[3:] for ln in changed}
        if not paths <= set(LEDGERS):
            reset_to_origin(repo)
            return False, "push check left files other than the check ledgers changed: " + \
                ", ".join(sorted(paths))
        git(repo, "add", *sorted(paths))
        git(repo, "commit", "-q", "-m", "Check ledgers: facts recorded by the push check" + TRAILER)
    else:
        reset_to_origin(repo)
        return False, "push check kept changing the ledgers after three runs"
    log("push check passed")
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    pushed = git(repo, "push", "-q", "origin", f"HEAD:refs/heads/{TRUNK}", check=False)
    if pushed.returncode != 0:
        # Only a trunk that MOVED is a race worth starting over for
        # (2026-10-10: three attempts each said "master moved" while the
        # trunk sat still and a pre-push hook refused every push, its reason
        # thrown away). The trunk moved when origin's tip is no longer in
        # what this attempt built on.
        # precedent_branches.refused_push is the one place that tells the
        # two apart, for --land and this lander alike.
        try:
            import precedent_branches as pb
            moved, said = pb.refused_push(pathlib.Path(repo), TRUNK, head, pushed)
        except Exception:  # noqa: BLE001 -- an engine without it: say what the push said
            moved, said = False, (pushed.stderr or pushed.stdout or "").strip()
        reset_to_origin(repo)
        if moved:
            return False, "rejected"
        return False, (f"push refused, and {TRUNK} did not move, so trying again would "
                       f"be refused the same way. What the push said:\n{said[-1500:]}")
    git(repo, "fetch", "-q", "origin", TRUNK)
    if git(repo, "merge-base", "--is-ancestor", head, f"origin/{TRUNK}", check=False).returncode != 0:
        reset_to_origin(repo)
        return False, f"push reported success but {head[:12]} is not on origin/{TRUNK}"
    return True, head[:12]


def resync_views(repo, sync_cmd):
    """Regenerate the practice views and commit what changed, as its own
    commit. -> (ok, detail). Nothing changed is ok; a failed sync is not."""
    if not sync_cmd:
        return True, "not run"
    ok, out = run(repo, sync_cmd)
    if not ok:
        return False, f"practice views did not resync:\n{tail(out)}"
    if not dirty(repo):
        return True, "current"
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m",
        "Practice views: resync to the sets precedent.json declares" + TRAILER)
    return True, "resynced"


def rebuild_generated(repo, branch):
    """A merge that conflicts only on REBUILT lists: rebuild them, commit the
    merge, -> True. Anything else, or a rebuild that fails: -> False, with
    the merge left as it was for the caller to reset."""
    files = git(repo, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
    if not files or any(f not in REBUILT for f in files):
        return False
    for cmd in dict.fromkeys(tuple(REBUILT[f]) for f in files):
        ok, out = run(repo, list(cmd))
        if not ok:
            log(f"{branch}: rebuilding {' '.join(cmd)} failed:\n{tail(out)}")
            return False
    git(repo, "add", *files)
    if git(repo, "diff", "--name-only", "--diff-filter=U", check=False).stdout.strip():
        return False
    log(f"{branch}: conflict only in generated {', '.join(files)}; rebuilt them")
    return git(repo, "commit", "-q", "--no-edit", check=False).returncode == 0


def land_one(repo, store, rec, gates, push_check, vendor_cmd, sync_cmd=SYNC_VIEWS):
    """-> (landed, detail). Leaves master equal to origin/master either way."""
    branch, commit = rec["branch"], rec["commit"]
    land_queue.mark(store, branch, "landing")
    git(repo, "fetch", "-q", "origin", branch, check=False)
    if git(repo, "cat-file", "-e", f"{commit}^{{commit}}", check=False).returncode != 0:
        return False, f"commit {commit[:12]} is not on origin any more (the branch was rewritten?)"
    with landing_lock(repo, f"landing {branch} on {TRUNK}") as held_by:
        if held_by:
            return False, f"the landing lock stayed held ({held_by}); {TRUNK} did not move"
        return _land_attempts(repo, branch, commit, gates, push_check, vendor_cmd, sync_cmd)


def close_own_failures(repo, branch):
    """Close the open `Landing failed: <branch>` items on the trunk, in a
    commit the landing pushes: landing the branch is what each one says
    closes it, and nothing else ever did, so a fixed branch left its old
    reports open to send the next session after a solved problem.
    -> how many it closed."""
    closed = open_failures.close_landing_failures(repo, branch, f"`{branch}` landed")
    if not closed:
        return 0
    if (pathlib.Path(repo) / "tools" / "build_todo_index.py").exists():
        run(repo, ["python3", "tools/build_todo_index.py"])
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m",
        f"Close {len(closed)} landing-failure item(s): {branch} landed{TRAILER}")
    return len(closed)


def _land_attempts(repo, branch, commit, gates, push_check, vendor_cmd, sync_cmd):
    for attempt in range(1, PUSH_TRIES + 1):
        log(f"{branch}: merging {commit[:12]} (attempt {attempt})")
        m = git(repo, "merge", "--no-ff", "--no-edit", "-m",
                f"Land {branch}{TRAILER}", commit, check=False)
        if m.returncode != 0 and rebuild_generated(repo, branch):
            m = git(repo, "rev-parse", "HEAD", check=False)
        if m.returncode != 0:
            files = git(repo, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
            reset_to_origin(repo)
            return False, ("merge conflict needing judgment in: " + ", ".join(files)) if files \
                else f"merge failed: {(m.stderr or m.stdout).strip()[-300:]}"
        n = close_own_failures(repo, branch)
        if n:
            log(f"{branch}: closed {n} landing-failure item(s) this landing settles")
        for name, cmd in gates:
            ok, out = run(repo, cmd)
            if not ok:
                reset_to_origin(repo)
                return False, f"{name} failed:\n{tail(out)}"
            log(f"{branch}: {name} passed")
        ok, views = resync_views(repo, sync_cmd)
        if not ok:
            reset_to_origin(repo)
            return False, views
        if views == "resynced":
            log(f"{branch}: practice views resynced to the declared sets")
        vendors = "VENDORS: not run"
        if vendor_cmd:
            vendors = vendor_line(run(repo, vendor_cmd)[1])
            log(f"{branch}: {vendors}")
        ok, detail = check_and_push(repo, push_check)
        if ok:
            return True, f"{detail} {vendors}"
        if detail != "rejected":
            return False, detail
        log(f"{branch}: push rejected, {TRUNK} moved; starting over on the new {TRUNK}")
        if attempt < PUSH_TRIES:
            retry_pause(attempt)
    return False, f"push rejected {PUSH_TRIES} times; {TRUNK} kept moving"


# ---- batched landing (Alex, 2026-12-07, relayed quoted by the thread that heard it: "build all three";
# todo/todo-2026-12-07-parallel-readers-and-a-batched-landing-queue.md). A project whose full check takes
# minutes had finished branches wait overnight in a queue landed one at a time. Branches that touch no file
# in common are merged onto the trunk tip together and checked once; generated files are left out of the
# overlap test because nearly every branch rebuilds them, and they are rebuilt once on the combined tip.
def branch_files(repo, commit):
    """The files `commit` changes against where it meets the trunk, generated ones left out; None when git
    cannot say (the branch then lands alone)."""
    r = git(repo, "diff", "--name-only", f"origin/{TRUNK}...{commit}", check=False)
    if r.returncode != 0:
        return None
    skip = set(REBUILT) | set(LEDGERS)
    return {f for f in r.stdout.split() if f not in skip}


def pick_batch(repo, queued, most):
    """The oldest queued records, in order, while each shares no file with those already taken, up to
    `most`. The oldest is always taken, so the queue never starves; a record whose files cannot be read, or
    that overlaps, ends the batch there, so no branch lands ahead of an older one it touches."""
    taken, seen = [], set()
    for rec in queued[:max(1, most)]:
        git(repo, "fetch", "-q", "origin", rec["branch"], check=False)
        files = branch_files(repo, rec["commit"])
        if taken and (files is None or files & seen):
            break
        taken.append(rec)
        seen |= files or set()
        if files is None:
            break
    return taken


def land_batch(repo, store, recs, gates, push_check, sync_cmd=SYNC_VIEWS):
    """-> (landed, detail) for the batch as a whole. Every queued commit is merged, exactly as queued, one
    --no-ff merge each, onto one trunk tip; gates, view resync and the push check run once; one push. On
    anything but success the trunk is reset to origin's and nothing is marked: the caller lands the same
    branches one at a time, which names the one that fails (practice: gates-fail-fast)."""
    for rec in recs:
        land_queue.mark(store, rec["branch"], "landing", f"in a batch of {len(recs)}")
        git(repo, "fetch", "-q", "origin", rec["branch"], check=False)
        if git(repo, "cat-file", "-e", f"{rec['commit']}^{{commit}}", check=False).returncode != 0:
            return False, f"{rec['branch']}: commit {rec['commit'][:12]} is not on origin any more"
    names = ", ".join(r["branch"] for r in recs)
    with landing_lock(repo, f"landing a batch ({names}) on {TRUNK}") as held_by:
        if held_by:
            return False, f"the landing lock stayed held ({held_by}); {TRUNK} did not move"
        for attempt in range(1, PUSH_TRIES + 1):
            for rec in recs:
                branch, commit = rec["branch"], rec["commit"]
                log(f"batch: merging {branch} at {commit[:12]} (attempt {attempt})")
                m = git(repo, "merge", "--no-ff", "--no-edit", "-m", f"Land {branch} (batch of {len(recs)})"
                        f"{TRAILER}", commit, check=False)
                if m.returncode != 0 and not rebuild_generated(repo, branch):
                    reset_to_origin(repo)
                    return False, f"{branch}: did not merge cleanly onto the batch"
                close_own_failures(repo, branch)
            for name, cmd in gates:
                ok, out = run(repo, cmd)
                if not ok:
                    reset_to_origin(repo)
                    return False, f"{name} failed on the batch:\n{tail(out)}"
                log(f"batch: {name} passed")
            ok, views = resync_views(repo, sync_cmd)
            if not ok:
                reset_to_origin(repo)
                return False, views
            ok, detail = check_and_push(repo, push_check)
            if ok:
                return True, f"{detail} (batch of {len(recs)}: {names})"
            if detail != "rejected":
                return False, detail
            log(f"batch: push rejected, {TRUNK} moved; starting the batch over on the new {TRUNK}")
            if attempt < PUSH_TRIES:
                retry_pause(attempt)
    return False, f"push rejected {PUSH_TRIES} times; {TRUNK} kept moving"


def land_queue_run(repo=ROOT, once=False, vendor=False, gates=GATES, push_check=PUSH_CHECK,
                   bestpractice=BESTPRACTICE, store=None, vendor_cmd=None, in_place=True,
                   sync_cmd=SYNC_VIEWS, batch=1, declared=None):
    """`in_place=False` lands from a worktree of `repo` (see landing_worktree). `batch` above 1 lands up to
    that many disjoint branches together (see land_batch), and only where precedent.json declares a lander
    block (`declared`; read from the repository when not given)."""
    if declared is None:
        declared = lander_config(pathlib.Path(repo))["declared"]
    if batch > 1 and not declared:
        print('REFUSED: --batch needs a "lander" block in precedent.json. A repository that lands through a '
              "script of its own declares that script's full check as a gate there, so a batch passes it once "
              'on the combined result, each word of the command its own string: {"lander": {"gates": [["full '
              'check", "bash", "<your landing script>", "<its flag to run the full check without pushing>"]], '
              '"batch": 4}}. Nothing was landed.')
        return 2
    if not in_place:
        try:
            with landing_worktree(repo) as wt:
                log(f"landing from a worktree of its own: {wt}")
                return _land_queue_run(wt, once, vendor, gates, push_check, bestpractice,
                                       store or land_queue._store(repo), vendor_cmd,
                                       detached=True, sync_cmd=sync_cmd, batch=batch)
        except Refused as e:
            print(f"REFUSED: {e}")
            return 2
    return _land_queue_run(repo, once, vendor, gates, push_check, bestpractice, store,
                           vendor_cmd, detached=False, sync_cmd=sync_cmd, batch=batch)


def _land_queue_run(repo, once, vendor, gates, push_check, bestpractice, store, vendor_cmd,
                    detached, sync_cmd=SYNC_VIEWS, batch=1):
    store = store or land_queue._store(repo)
    try:
        bp_ready = prepare(repo, bestpractice, detached=detached)
    except Refused as e:
        print(f"REFUSED: {e}")
        return 2
    land_queue.beat(store, "lander")
    if vendor_cmd is None and bp_ready:
        vendor_cmd = ["python3", "tools/precedent_merge_vendors.py", "--source", str(bestpractice),
                      "--skip-check"]
    results = []
    while True:
        if batch > 1 and not once:
            queued = [e for e in land_queue.entries(store) if e.get("status") == "queued"]
            group = pick_batch(repo, queued, batch)
            if len(group) > 1:
                try:
                    landed, detail = land_batch(repo, store, group, gates, push_check, sync_cmd)
                except Refused as e:
                    reset_to_origin(repo)
                    landed, detail = False, str(e)
                if landed:
                    for rec in group:
                        land_queue.mark(store, rec["branch"], "landed", detail)
                        results.append((rec["branch"], True, detail))
                        log(f"LANDED {rec['branch']} (batch)")
                    continue
                # A failed batch: back to the queue, and one at a time for the rest of this run, so the
                # branch that fails is named by its own landing and a bad day costs no more than before.
                log(f"batch FAILED ({detail.splitlines()[0]}); landing these one at a time")
                for rec in group:
                    land_queue.mark(store, rec["branch"], "queued", f"back from a failed batch: "
                                    f"{detail.splitlines()[0]}")
                batch = 1
        rec = land_queue.next_queued(store)
        if rec is None:
            break
        branch = rec["branch"]
        try:
            landed, detail = land_one(repo, store, rec, gates, push_check, None, sync_cmd)
        except Refused as e:
            reset_to_origin(repo)
            landed, detail = False, str(e)
        if landed:
            land_queue.mark(store, branch, "landed", detail)
        else:
            issue = report_failure(repo, branch, detail)
            land_queue.mark(store, branch, "failed", detail + (f" (issue: {issue})" if issue else ""))
        results.append((branch, landed, detail))
        log(f"{'LANDED' if landed else 'FAILED'} {branch}")
        if once:
            break
    vendor_ok = True
    # --no-vendor means no vendor step at all (2026-10-10: it was taken
    # anyway once a branch landed, and printed "VENDORS: updated").
    take = vendor
    if take and not vendor_cmd:
        print(f"VENDORS: NOT TAKEN -- the BestPractice clone is not on a clean, current "
              f"{followed_branch(repo)} (see the log above)")
    after = ""
    if take and vendor_cmd:
        land_queue.beat(store, "vendor_update")
        # a caller that stubs the push check (the self-check) stubs this one too
        basic = BASIC_CHECK if push_check == PUSH_CHECK else push_check
        vendor_ok, line, after = update_vendors(repo, basic, vendor_cmd)
        print(line)
        if not vendor_ok:
            report_failure(repo, "vendor update", line)
    if not results:
        print("queue empty")
        return 0 if vendor_ok else 1
    for branch, landed, detail in results:
        print(f"LANDED {branch} {detail}" if landed else f"FAILED {branch}: {detail}")
    if after:
        print(f"CHECK AFTER: the vendor update landed after the basic check only; run its "
              f"full check now, in the background: python3 tools/precedent_check_after.py "
              f"--commit {after}")
    return 0 if vendor_ok and all(landed for _, landed, _ in results) else 1


def self_check():
    """A scratch origin with master and three queued branches: one clean, one
    that a stub gate rejects, one that conflicts. Checks that the clean one
    lands with a fresh fetch to prove it, the other two are marked failed,
    origin's master holds only the clean merge, and a dirty checkout is
    refused before anything moves."""
    import tempfile
    env = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}
    os.environ.update(env)
    global report_failure, TRUNK, SHARED_CACHES, LEDGERS
    report_failure = lambda *a: ""  # noqa: E731 -- no issues from a scratch repo
    TRUNK, SHARED_CACHES, LEDGERS = "master", (".cache",), ()
    ok = True
    import json
    for kind, tool in (("source", "tools/build_views.py"),
                       ("consumer", "tools/precedent_sync_views.py"),
                       ("unreadable", "tools/precedent_sync_views.py"),
                       ("absent", "tools/precedent_sync_views.py")):
        # A practice set resyncs with build_views.py, anything else -- a
        # consumer, a broken manifest, no manifest -- with
        # precedent_sync_views.py (sync_views_cmd's WHY).
        with tempfile.TemporaryDirectory() as td:
            (pathlib.Path(td) / "tools").mkdir()
            m = pathlib.Path(td) / "tools" / "ENGINE_MANIFEST.json"
            if kind == "unreadable":
                m.write_text("")
            elif kind != "absent":
                m.write_text(json.dumps({"kind": kind}))
            got = sync_views_cmd(pathlib.Path(td))[1]
            if got != tool:
                print(f"FAIL: manifest {kind!r} resyncs with {got}, not {tool}")
                ok = False
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        origin, work = td / "origin.git", td / "work"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(origin)])
        subprocess.run(["git", "clone", "-q", str(origin), str(work)], capture_output=True)
        g = lambda *a: git(work, *a)  # noqa: E731
        g("checkout", "-q", "-b", "master")
        (work / "shared.txt").write_text("base\n")
        (work / "gate.py").write_text("import sys,pathlib\n"
                                      "sys.exit(1 if pathlib.Path('bad.txt').exists() else 0)\n")
        g("add", "-A"); g("commit", "-qm", "base"); g("push", "-q", "origin", "master")
        for b, fname, text in (("feat/good", "good.txt", "ok\n"),
                               ("feat/red", "bad.txt", "x\n"),
                               ("feat/conflict", "shared.txt", "theirs\n")):
            g("checkout", "-q", "-B", b, "master")
            (work / fname).write_text(text)
            g("add", "-A"); g("commit", "-qm", b); g("push", "-q", "origin", b)
        g("checkout", "-q", "master")
        (work / "shared.txt").write_text("ours\n")
        g("commit", "-qam", "master moves"); g("push", "-q", "origin", "master")
        store = land_queue._store(work)
        for b in ("feat/good", "feat/red", "feat/conflict"):
            land_queue.request(store, b, repo=work)
        stub = [("stub gate", ["python3", "gate.py"])]
        (work / "stray.txt").write_text("uncommitted\n")
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None, store=store, sync_cmd=None)
        ok &= rc == 2 and [e["status"] for e in land_queue.entries(store)] == ["queued"] * 3
        (work / "stray.txt").unlink()
        stale = open_failures.write_item(work, "Landing failed: feat/good", "boom",
                                         "It lands.", "2026-10-12")
        g("add", "-A"); g("commit", "-qm", "old report"); g("push", "-q", "origin", "master")
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None, store=store, sync_cmd=None)
        status = {e["branch"]: e["status"] for e in land_queue.entries(store)}
        ok &= rc == 1 and status == {"feat/good": "landed", "feat/red": "failed",
                                     "feat/conflict": "failed"}
        g("fetch", "-q", "origin", "master")
        files = set(g("ls-tree", "--name-only", "origin/master").stdout.split())
        ok &= files == {"shared.txt", "gate.py", "good.txt", "todo"}
        landed_item = g("show", f"origin/master:todo/{stale.name}").stdout
        ok &= "status:            done" in landed_item and "`feat/good` landed" in landed_item
        ok &= not g("status", "--porcelain").stdout.strip()
        ok &= "lander" in land_queue.beats(store)
        ok &= land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                             store=store, sync_cmd=None) == 0
        (td / "vendor.py").write_text(
            "import pathlib,subprocess\n"
            "pathlib.Path('vendored.txt').write_text('v\\n')\n"
            "subprocess.run(['git','add','vendored.txt']);"
            "subprocess.run(['git','commit','-qm','vendor'])\n"
            "print('VENDORS: updated')\n")
        rc = land_queue_run(work, vendor=True, gates=stub, push_check=["true"],
                            bestpractice=None, store=store, sync_cmd=None,
                            vendor_cmd=["python3", str(td / "vendor.py")])
        g("fetch", "-q", "origin", "master")
        ok &= rc == 0 and "vendored.txt" in g("ls-tree", "--name-only", "origin/master").stdout
        ok &= "vendor_update" in land_queue.beats(store)
        # Landing from a worktree: the checkout it is run from sits on a
        # working branch with an uncommitted file, and neither moves; the
        # branch lands, and the worktree is gone afterwards.
        g("checkout", "-q", "-B", "feat/wt", "origin/master")
        (work / "wt.txt").write_text("from a worktree\n")
        g("add", "-A"); g("commit", "-qm", "feat/wt"); g("push", "-q", "origin", "feat/wt")
        land_queue.request(store, "feat/wt", repo=work)
        g("checkout", "-q", "-B", "someone-working", "origin/master")
        (work / "half-done.txt").write_text("not committed\n")
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                            store=store, in_place=False, sync_cmd=None)
        g("fetch", "-q", "origin", "master")
        ok &= rc == 0 and "wt.txt" in g("ls-tree", "--name-only", "origin/master").stdout
        ok &= g("branch", "--show-current").stdout.strip() == "someone-working"
        ok &= (work / "half-done.txt").exists()
        ok &= len(g("worktree", "list").stdout.splitlines()) == 1
        # A practice set moved since the branch last synced: the lander
        # resyncs the views as a commit of its own, and the branch lands.
        g("checkout", "-q", "-B", "feat/stale-views", "origin/master")
        (work / "views.txt").write_text("old view\n")
        g("add", "-A"); g("commit", "-qm", "feat/stale-views")
        g("push", "-q", "origin", "feat/stale-views")
        land_queue.request(store, "feat/stale-views", repo=work)
        (td / "sync.py").write_text("import pathlib\n"
                                    "pathlib.Path('views.txt').write_text('fresh view\\n')\n")
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                            store=store, in_place=False,
                            sync_cmd=["python3", str(td / "sync.py")])
        g("fetch", "-q", "origin", "master")
        ok &= rc == 0
        ok &= g("show", "origin/master:views.txt").stdout == "fresh view\n"
        ok &= "Practice views: resync" in g("log", "-3", "--format=%s", "origin/master").stdout
        # A conflict only in a generated list is rebuilt, and the branch lands.
        global REBUILT
        saved = REBUILT
        (td / "regen.py").write_text("import pathlib\n"
                                     "pathlib.Path('list.txt').write_text('rebuilt\\n')\n")
        REBUILT = {"list.txt": ["python3", str(td / "regen.py")]}
        try:
            g("checkout", "-q", "-B", "master", "origin/master")
            (work / "list.txt").write_text("base\n")
            g("add", "-A"); g("commit", "-qm", "list"); g("push", "-q", "origin", "master")
            g("checkout", "-q", "-B", "feat/list", "origin/master")
            (work / "list.txt").write_text("branch\n")
            g("commit", "-qam", "feat/list"); g("push", "-q", "origin", "feat/list")
            land_queue.request(store, "feat/list", repo=work)
            g("checkout", "-q", "master")
            (work / "list.txt").write_text("master\n")
            g("commit", "-qam", "master list"); g("push", "-q", "origin", "master")
            rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                                store=store, in_place=False, sync_cmd=None)
            g("fetch", "-q", "origin", "master")
            ok &= rc == 0 and g("show", "origin/master:list.txt").stdout == "rebuilt\n"
        finally:
            REBUILT = saved
        # Batches: two branches that share no file land together in one push, checked once; a third
        # that touches one of their files ends the batch and lands after, alone.
        def queue(b, fname, text):
            g("checkout", "-q", "-B", b, "origin/master")
            (work / fname).write_text(text)
            g("add", "-A"); g("commit", "-qm", b); g("push", "-q", "origin", b)
            land_queue.request(store, b, repo=work)
        g("fetch", "-q", "origin", "master")
        # No lander block: a batch is refused before anything moves, because the repository's own landing
        # checks would not be among its gates.
        queue("feat/b0", "b0.txt", "zero\n")
        g("checkout", "-q", "-B", "someone-working", "origin/master")
        ok &= land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None, store=store,
                             in_place=False, sync_cmd=None, batch=4, declared=False) == 2
        ok &= {e["branch"]: e["status"] for e in land_queue.entries(store)}["feat/b0"] == "queued"
        ok &= land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None, store=store,
                             in_place=False, sync_cmd=None) == 0      # one at a time, as before
        g("fetch", "-q", "origin", "master")
        queue("feat/b1", "b1.txt", "one\n"); queue("feat/b2", "b2.txt", "two\n")
        queue("feat/b3", "b1.txt", "three\n")
        g("checkout", "-q", "-B", "someone-working", "origin/master")
        queued = [e for e in land_queue.entries(store) if e.get("status") == "queued"]
        ok &= [r["branch"] for r in pick_batch(work, queued, 4)] == ["feat/b1", "feat/b2"]
        ok &= [r["branch"] for r in pick_batch(work, queued, 1)] == ["feat/b1"]
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                            store=store, in_place=False, sync_cmd=None, batch=4, declared=True)
        g("fetch", "-q", "origin", "master")
        subjects = g("log", "-6", "--format=%s", "origin/master").stdout
        status = {e["branch"]: e["status"] for e in land_queue.entries(store)}
        ok &= rc == 1 and status["feat/b1"] == status["feat/b2"] == "landed"
        ok &= subjects.count("(batch of 2)") == 2           # both merges carry the batch they landed in
        ok &= status["feat/b3"] == "failed"                 # overlapped: landed alone, after, and conflicted
        # A batch with a branch the gate refuses lands nothing as a batch; then one at a time the good one
        # lands and the red one is named failed by its own landing.
        g("fetch", "-q", "origin", "master")
        queue("feat/b4", "b4.txt", "four\n"); queue("feat/b5", "bad.txt", "red\n")
        g("checkout", "-q", "-B", "someone-working", "origin/master")
        rc = land_queue_run(work, gates=stub, push_check=["true"], bestpractice=None,
                            store=store, in_place=False, sync_cmd=None, batch=4, declared=True)
        g("fetch", "-q", "origin", "master")
        status = {e["branch"]: e["status"] for e in land_queue.entries(store)}
        ok &= rc == 1 and status["feat/b4"] == "landed" and status["feat/b5"] == "failed"
        ok &= "bad.txt" not in g("ls-tree", "--name-only", "origin/master").stdout
        ok &= "Land feat/b4\n" in g("log", "-8", "--format=%B", "origin/master").stdout   # landed alone
        # The branch the vendor step needs the BestPractice clone on is the
        # one precedent.json follows: main by default, staging when declared.
        ok &= followed_branch(work) == "main"
        (work / "precedent.json").write_text('{"upstream_branch": "staging"}\n')
        ok &= followed_branch(work) == "staging"
        (work / "precedent.json").write_text('{"upstream_branch": "some-feature-branch"}\n')
        ok &= followed_branch(work) == "main"
        # The repository's own part comes from precedent.json's "lander" block.
        (td / "precedent.json").write_text(
            '{"base_branch": "master", "lander": {"gates": [["audit", "python3", "a.py"]],'
            ' "ledgers": ["l.jsonl"], "rebuilt": {"todo/TODO.md": ["python3", "b.py"]}}}\n')
        cfg = lander_config(td)
        ok &= cfg["trunk"] == "master" and cfg["gates"] == (("audit", ["python3", "a.py"]),)
        ok &= cfg["ledgers"] == ("l.jsonl",) and cfg["shared_caches"] == (".cache",)
        ok &= cfg["rebuilt"] == {"todo/TODO.md": ["python3", "b.py"]} and cfg["declared"]
        (td / "precedent.json").write_text('{"lander": {"trunk": "trunk"}}\n')
        ok &= lander_config(td)["trunk"] == "trunk"
        # The landing branch decides, as --land reads it (2026-10-10: a
        # repo landing on staging, with no lander block, landed on main).
        # Whether "staging" is honoured depends on the ladder being in force
        # for whoever runs this (precedent_branches.landing_branch), so the
        # check is that the lander agrees with that one definition, not a
        # fixed branch name that holds on one machine and fails on another.
        (td / "precedent.json").write_text('{"landing_branch": "staging"}\n')
        try:
            import precedent_branches as pb
            want = pb.landing_branch(td)[0]
        except Exception:  # noqa: BLE001
            want = "staging"
        ok &= lander_config(td)["trunk"] == want
        (td / "precedent.json").write_text('{"landing_branch": "staging", "base_branch": "main",'
                                           ' "lander": {"trunk": "elsewhere"}}\n')
        ok &= lander_config(td)["trunk"] == "elsewhere"
        (td / "precedent.json").unlink()
        ok &= lander_config(td) == {"trunk": "main", "gates": (), "shared_caches": (".cache",),
                                    "ledgers": (), "rebuilt": {}, "batch": 1, "declared": False}
    # A shared-set clone beside the repository is fast-forwarded before a
    # landing; one with local changes is left alone (2026-10-13).
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        def sh(*a, cwd=d):
            subprocess.run(list(a), cwd=str(cwd), capture_output=True, check=True)
        sh("git", "init", "-q", "--bare", "-b", "main", "set.git")
        sh("git", "clone", "-q", "set.git", "seed")
        for c in ("git config user.email t@t", "git config user.name t"):
            sh(*c.split(), cwd=d / "seed")
        (d / "seed" / "a.md").write_text("one\n")
        sh("git", "add", "-A", cwd=d / "seed")
        sh("git", "commit", "-qm", "one", cwd=d / "seed")
        sh("git", "push", "-q", "origin", "HEAD:main", cwd=d / "seed")
        sh("git", "clone", "-q", "set.git", "precedent-set")
        (d / "seed" / "a.md").write_text("two\n")
        sh("git", "commit", "-qam", "two", cwd=d / "seed")
        sh("git", "push", "-q", "origin", "HEAD:main", cwd=d / "seed")
        (d / "repo").mkdir()
        (d / "repo" / "precedent.json").write_text(
            '{"sources": [{"name": "set", "path": "../precedent-set"},'
            ' {"name": "inside", "path": "process/upstream"}]}\n')
        ok &= [n for n, _ in shared_clones(d / "repo")] == ["set"]
        ok &= refresh_shared_clones(d / "repo") == [("set", "fast-forwarded")]
        ok &= (d / "precedent-set" / "a.md").read_text() == "two\n"
        ok &= refresh_shared_clones(d / "repo") == [("set", "current")]
        (d / "precedent-set" / "a.md").write_text("mine\n")
        ok &= refresh_shared_clones(d / "repo") == [("set", "dirty")]
        ok &= (d / "precedent-set" / "a.md").read_text() == "mine\n"
    print("land_next self-check:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--self-check" in argv:
        return self_check()
    batch = CFG.get("batch", 1)
    if "--batch" in argv:
        i = argv.index("--batch")
        try:
            batch = int(argv[i + 1])
        except (IndexError, ValueError):
            print("--batch takes a number: how many disjoint branches to land together")
            return 2
        argv = argv[:i] + argv[i + 2:]
    if set(argv) - {"--once", "--vendor", "--no-vendor", "--in-place"}:
        print(__doc__.split("\n\n")[1])
        return 2
    # Every landing takes Update Vendors (S. Alexander Jacobson, 2026-10-02:
    # "Can we set up a system so merge also does vendor updates?"). Until
    # 2026-10-08 it needed --vendor, which the runbook's plain command never
    # passed, so a day of landings left the vendored copies behind. --vendor
    # is still accepted and changes nothing.
    return land_queue_run(once="--once" in argv, vendor="--no-vendor" not in argv,
                          in_place="--in-place" in argv, batch=max(1, batch))


if __name__ == "__main__":
    sys.exit(main())
