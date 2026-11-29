#!/usr/bin/env python3
"""The full check of a commit that already landed, run in the background; a failure is filed under todo/ and pushed

    python3 tools/precedent_check_after.py [--commit SHA] [--branch BRANCH]
    python3 tools/precedent_check_after.py --self-check

For a repository whose precedent.json says `update_full_check: after`,
Update Vendors runs the basic check only and names this command to start
once the update is pushed (Alex, 2026-10-08, decided: "Yes let's do that",
on running the update's full check after it lands). Any job that pushed
first and checks after may use it the same way.

It checks COMMIT (default HEAD) in a worktree of its own, so the checkout it
was started from is free while it runs, with the push check's full tier
(--gate: a tree that already passed is not checked again). Passed: exit 0.
Failed: the finding is written as an open blocker item under todo/
(tools/open_failures.py; practice: automation-issues), committed on a fresh
copy of origin/BRANCH (default: the landing branch, else the current one),
and pushed there, where the next session is told of it at start; exit 1.
The fix, or a revert of the commit, then lands like any other change.

It says what it costs before it starts and reports while it runs (practice:
slow-steps-report-and-cache): the first line gives how long the last full
check here took, and a line follows every few minutes with the time so far
and the step it is on. Until 2026-11-29 it printed nothing until it ended,
so a session that started one on a large repository could not tell a slow
run from a stuck one, and one was stopped at an hour with nothing to show.
When a newer commit lands on the branch while it runs, stop it and start it
on that commit: the full check of the newer tree covers the older one.
"""
import contextlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import open_failures  # noqa: E402

PUSH_TRIES = 3
FULL = ["--gate", "--tier", "full"]
REPORT_EVERY = 300          # seconds between "still running" lines
LAST_RUN = "precedent_check_after_last.json"   # in the repository's git data


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                          text=True, check=check)


def tail(text, n=40):
    return "\n".join(text.strip().splitlines()[-n:])


@contextlib.contextmanager
def worktree(root, ref):
    path = pathlib.Path(tempfile.mkdtemp(prefix="precedent-check-after-"))
    path.rmdir()
    git(root, "worktree", "add", "-q", "--detach", str(path), ref)
    try:
        yield path
    finally:
        git(root, "worktree", "remove", "--force", str(path), check=False)
        shutil.rmtree(path, ignore_errors=True)
        git(root, "worktree", "prune", check=False)


def default_branch(root):
    """The branch the work landed on: the landing branch when origin has
    it, else precedent.json's base_branch, else the current branch. Found
    2026-10-08: a consumer whose trunk is `master` resolves its landing
    branch to the word "main", which its origin does not have -- and a
    failure pushed there would have opened a stray branch."""
    import json
    def on_origin(name):
        return bool(name) and git(root, "ls-remote", "--exit-code", "--heads", "origin",
                                  name, check=False).returncode == 0
    try:
        import precedent_branches as pb
        landing = pb.landing_branch(root)[0]
    except Exception:                                          # noqa: BLE001
        landing = None
    if on_origin(landing):
        return landing
    try:
        base = json.loads((root / "precedent.json").read_text(encoding="utf-8")).get("base_branch")
    except (OSError, ValueError, AttributeError):
        base = None
    if on_origin(base):
        return base
    return git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def _minutes(seconds):
    m = round(seconds / 60)
    return "under a minute" if m < 1 else f"about {m} minute{'s' if m != 1 else ''}"


def _last_run_file(root):
    r = git(root, "rev-parse", "--git-path", LAST_RUN, check=False)
    return (pathlib.Path(root) / r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


def last_run(root):
    """-> seconds the last finished full check here took, or None."""
    f = _last_run_file(root)
    try:
        return float(json.loads(f.read_text(encoding="utf-8"))["seconds"])
    except (AttributeError, OSError, ValueError, KeyError, TypeError):
        return None


def note_run(root, sha, seconds, ok):
    f = _last_run_file(root)
    try:
        f.write_text(json.dumps({"commit": sha, "seconds": round(seconds, 1),
                                 "passed": bool(ok)}) + "\n", encoding="utf-8")
    except (AttributeError, OSError):
        pass                            # only a figure for the next first line


def run_check(tree, args=FULL, say=print, every=None):
    """Run the push check's full tier in `tree`. -> (passed, its output).
    While it runs, `say` gets one line every `every` seconds: the time so
    far and the last thing the check printed."""
    every = REPORT_EVERY if every is None else every
    p = subprocess.Popen([sys.executable, "-u", str(tree / "tools" / "precedent_push_check.py"),
                          *args], cwd=str(tree), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = []

    def read():
        for line in p.stdout:
            lines.append(line)

    t = threading.Thread(target=read, daemon=True)
    t.start()
    t0 = time.monotonic()
    while True:
        t.join(every)
        if not t.is_alive():
            break
        last = next((l.strip() for l in reversed(lines) if l.strip()), "")
        say(f"CHECK AFTER still running: {_minutes(time.monotonic() - t0)} so far"
            + (f"; last line: {last[:160]}" if last else "; the check has printed nothing yet"))
        sys.stdout.flush()
    return p.wait() == 0, "".join(lines)


def file_failure(root, branch, title, finding, closes):
    """Commit the failure item on a fresh origin/BRANCH and push it.
    -> the item's path, or "" when it could not be pushed."""
    for _ in range(PUSH_TRIES):
        git(root, "fetch", "-q", "origin", branch, check=False)
        with worktree(root, f"origin/{branch}") as wt:
            item = open_failures.write_item(wt, title, finding, closes)
            git(wt, "add", "todo")
            if git(wt, "commit", "-q", "-m", f"Open failure: {title}", check=False).returncode:
                return ""
            if git(wt, "push", "-q", "origin", f"HEAD:{branch}", check=False).returncode == 0:
                return str(item.relative_to(wt))
    return ""


def check_after(root, commit, branch, args=FULL):
    sha = git(root, "rev-parse", commit).stdout.strip()
    took = last_run(root)
    print(f"CHECK AFTER {sha[:12]}: starting the full check on a copy of that commit; "
          f"this checkout stays free. "
          + (f"The last one here took {_minutes(took)}." if took is not None else
             "No earlier run is recorded in this checkout, so how long it takes is not "
             "known.")
          + f" It reports every {max(1, REPORT_EVERY // 60)} minutes"
            f" while it runs. Stopping this command stops it and changes nothing; if a "
            f"newer commit lands on {branch} first, stop it and start it on that commit.")
    sys.stdout.flush()
    t0 = time.monotonic()
    with worktree(root, sha) as wt:
        ok, out = run_check(wt, args)
    note_run(root, sha, time.monotonic() - t0, ok)
    if ok:
        print(f"CHECKED AFTER {sha[:12]}: the full check passed.")
        return 0
    item = file_failure(
        root, branch, f"Commit {sha[:12]} failed its full check after it landed", tail(out),
        f"`{branch}` passes the full check again: the failure is fixed and landed, "
        f"or `{sha[:12]}` is reverted.")
    print(f"CHECK AFTER FAILED {sha[:12]}: it failed the full check after landing on "
          f"{branch}. Tell the person; fix it, or revert {sha[:12]}. "
          + (f"Filed as {item} on {branch}." if item else
             "It could NOT be filed under todo/ either: say so.")
          + f"\n{tail(out)}")
    return 1


def self_check():
    """A scratch origin and clone: a passing check files nothing; a failing
    one pushes exactly one open failure item to origin's branch."""
    import os
    os.environ.update({"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
                       "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"})
    global run_check
    real = run_check
    ok = True
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        origin, work = td / "origin.git", td / "work"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(work)], capture_output=True)
        git(work, "checkout", "-q", "-b", "main")
        (work / "a.txt").write_text("a\n")
        git(work, "add", "-A"); git(work, "commit", "-qm", "base")
        git(work, "push", "-q", "origin", "main")
        try:
            run_check = lambda tree, args=FULL: (True, "fine")    # noqa: E731
            ok &= check_after(work, "HEAD", "main") == 0
            run_check = lambda tree, args=FULL: (False, "planted")  # noqa: E731
            ok &= check_after(work, "HEAD", "main") == 1
        finally:
            run_check = real
        listed = git(work, "ls-tree", "-r", "--name-only", "origin/main").stdout
        git(work, "fetch", "-q", "origin", "main")
        listed = git(work, "ls-tree", "-r", "--name-only", "origin/main").stdout
        ok &= sum(1 for l in listed.splitlines() if l.startswith("todo/todo-")) == 1
        ok &= git(work, "worktree", "list").stdout.count("\n") == 1
        # the run just made is the next one's cost line
        ok &= last_run(work) is not None
        # a slow check is reported on while it runs, with the step it is on,
        # and its whole output still comes back for the failure item
        (work / "tools").mkdir()
        (work / "tools" / "precedent_push_check.py").write_text(
            "import sys, time\nprint('step one of two', flush=True)\n"
            "time.sleep(1.2)\nprint('step two of two')\nsys.exit(1)\n")
        said = []
        passed, out = run_check(work, say=said.append, every=0.3)
        ok &= not passed and "step one of two" in out and "step two of two" in out
        ok &= any("still running" in s and "step one of two" in s for s in said)
    print(f"precedent_check_after self-check: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--self-check" in argv:
        return self_check()
    root = pathlib.Path(git(pathlib.Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    commit = argv[argv.index("--commit") + 1] if "--commit" in argv else "HEAD"
    branch = argv[argv.index("--branch") + 1] if "--branch" in argv else default_branch(root)
    return check_after(root, commit, branch)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
