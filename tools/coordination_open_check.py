#!/usr/bin/env python3
"""Contract: reads the handover file and git's list of remote branches, writes nothing; exits 1 naming each
branch with work not on the landing branch that the handover file's "Open for the Person" section does not
name, 2 when the file, the section or the branch list cannot be read, 0 only when every such branch is named.

A coordinator runs it before a handover and before archiving a worker (practice: coordinator-setup), so that
"no unlanded branch goes unrecorded" does not rest on memory. It cannot see a question a worker asked; those
reach the section through the worker's report.

    python3 tools/coordination_open_check.py                      # COORDINATION.md, the landing branch
    python3 tools/coordination_open_check.py --file PATH --landing BRANCH --days 14
    python3 tools/coordination_open_check.py --self-test

A branch counts when its tip is not an ancestor of the landing branch and its last commit is within --days
(default 14, a flag and not a rule: old branches predate the arrangement; --days 0 reads every branch).
A branch named in the "Workers Running Now" section is running, not stranded, and is not reported.

    python3 tools/coordination_open_check.py --landed BRANCH [BRANCH ...]

--landed reads no handover file. For each branch a thread names it prints one verdict, read from the
repository and never from what the thread last said: landed (its tip is on the landing branch), landed as
copies (every change on it is already there under another commit), unlanded with the count, or not on the
remote. It opens with how long ago this checkout last fetched, because every verdict is as old as that. A
branch landed as one squashed commit reads as unlanded here; a merged pull request from it settles that.
Exit 0 once every branch has a verdict, 2 when one could not be read.
"""
import argparse
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OPEN_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?open for the person\b", re.I)
RUNNING_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?workers running now\b", re.I)
HEADING = re.compile(r"^#+\s")


def section(text, heading):
    """The lines under the first heading matching `heading`, up to the next heading; None when absent."""
    lines, out, inside = text.splitlines(), [], False
    for line in lines:
        if heading.match(line):
            inside = True
            continue
        if inside and HEADING.match(line):
            break
        if inside:
            out.append(line)
    return "\n".join(out) if inside else None


def unrecorded(branches, text):
    """Branches named in neither the open section nor the running section. Raises when no open section."""
    open_part = section(text, OPEN_HEADING)
    if open_part is None:
        raise LookupError('no "Open for the Person" section')
    known = open_part + "\n" + (section(text, RUNNING_HEADING) or "")
    return [b for b in branches if not re.search(r"(?<![\w./-])" + re.escape(b) + r"(?![\w/-])", known)]


def git(*args):
    out = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "git failed")
    return out.stdout


def unlanded(landing, days):
    rows = git("for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
               "--no-merged", f"origin/{landing}", "refs/remotes/origin").splitlines()
    cutoff = time.time() - days * 86400 if days else 0
    out = []
    for row in rows:
        name, _, stamp = row.rpartition(" ")
        name = name.removeprefix("origin/")
        if name in ("HEAD", landing) or not stamp.isdigit() or int(stamp) < cutoff:
            continue
        out.append(name)
    return sorted(out)


def verdict(exists, is_ancestor, cherry, landing):
    """One branch's state in words. `cherry` is git cherry's output: a "+" line is a change not on landing."""
    if not exists:
        return "not on the remote (deleted or never pushed); nothing here says whether its work landed"
    if is_ancestor:
        return f"landed (its tip is on {landing})"
    ahead = [line for line in cherry.splitlines() if line.startswith("+")]
    if not ahead:
        return f"landed as copies (every change on it is already on {landing})"
    return f"unlanded: {len(ahead)} commit(s) not on {landing}"


def landed_report(names, landing):
    """Print a verdict for each named branch (practice: coordinator-setup, the adopt step)."""
    stamp = pathlib.Path(git("rev-parse", "--git-path", "FETCH_HEAD").strip())
    stamp = stamp if stamp.is_absolute() else ROOT / stamp
    if stamp.exists():
        print(f"last fetch: {int((time.time() - stamp.stat().st_mtime) // 60)} minute(s) ago; "
              "fetch first if a merge could have happened since")
    else:
        print("last fetch: none recorded in this checkout; fetch first")
    for name in names:
        name = name.removeprefix("origin/")
        ref = f"refs/remotes/origin/{name}"
        probe = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True,
                                          check=False)
        exists = probe("rev-parse", "--verify", "--quiet", ref).returncode == 0
        ancestor = exists and probe("merge-base", "--is-ancestor", ref, f"origin/{landing}").returncode == 0
        cherry = git("cherry", f"origin/{landing}", ref) if exists and not ancestor else ""
        print(f"{name}: {verdict(exists, ancestor, cherry, landing)}")
    return 0


def self_test():
    assert verdict(False, False, "", "main").startswith("not on the remote")
    assert verdict(True, True, "", "main") == "landed (its tip is on main)"
    assert verdict(True, False, "- a1\n- b2\n", "main").startswith("landed as copies")
    assert verdict(True, False, "- a1\n+ b2\n+ c3\n", "main") == "unlanded: 2 commit(s) not on main"
    text = ("## 2. Workers Running Now\n| s | `claude/running` |\n"
            "## 7. Open Work\n- claude/elsewhere\n"
            "## 8. Open for the Person\n- unlanded branch `claude/held`: waits on a yes\n")
    assert unrecorded(["claude/held", "claude/running"], text) == []
    assert unrecorded(["claude/stranded"], text) == ["claude/stranded"]
    assert unrecorded(["claude/elsewhere"], text) == ["claude/elsewhere"]   # named, but in another section
    assert unrecorded(["claude/hel"], text) == ["claude/hel"]               # a prefix is not a mention
    try:
        unrecorded(["x"], "## 7. Open Work\n")
    except LookupError:
        pass
    else:
        raise AssertionError("a file with no section was read as complete")
    print("coordination_open_check self-test: recorded branches pass; a stranded one, a wrong-section one, "
          "a prefix and a missing section are each caught; the four --landed verdicts read as written")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", default="COORDINATION.md")
    parser.add_argument("--landing", help="default: what tools/precedent_branches.py --landing prints")
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--landed", nargs="+", metavar="BRANCH",
                        help="say for each branch whether its work is on the landing branch; reads no file")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    path = ROOT / args.file
    try:
        text = "" if args.landed else path.read_text(encoding="utf-8")
        landing = args.landing
        if not landing:
            out = subprocess.run([sys.executable, str(ROOT / "tools" / "precedent_branches.py"), "--landing"],
                                 capture_output=True, text=True, check=False)
            landing = out.stdout.strip().splitlines()[0] if out.stdout.strip() else ""
            if not landing:
                raise RuntimeError("the landing branch could not be read; name it with --landing")
        if args.landed:
            return landed_report(args.landed, landing)
        branches = unlanded(landing, args.days)
        missing = unrecorded(branches, text)
    except (OSError, RuntimeError, LookupError) as err:
        print(f"coordination_open_check: could not check, so nothing is confirmed: {err}", file=sys.stderr)
        return 2
    for name in missing:
        print(f'{args.file}: branch {name} has work not on {landing} and no line under "Open for the Person"')
    if not missing:
        print(f"coordination_open_check: {len(branches)} branch(es) with work not on {landing}, each one named")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
