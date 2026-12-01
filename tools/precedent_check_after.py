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

THREE THINGS A RUN IN A FRESH WORKTREE GOT WRONG (2026-11-29; a consumer's
check was stopped twice at its session's background time limit, at one hour
and at two, having printed nothing):

  * It printed nothing until it finished. The push check's output was
    captured whole and shown only on failure, so a run that was stopped
    left an empty log. Every line the check prints is now passed through as
    it arrives, stamped with the minutes since the start, and a check that
    has been silent for five minutes is named with how long it has run.
  * It ran on whatever `python3` was. A saved result is keyed on the
    interpreter's version, the session's `python3` had drifted from the one
    precedent.json declares, and every heavy solve whose result was saved
    and shared ran again from nothing, then stored results nobody else can
    use. It now moves itself onto the declared Python before anything runs
    (the lookup is tools/py's), puts that Python first on the check's PATH
    for the shell steps that call `python3`, and refuses to run when the
    declared one is not installed (practice: one-python).
  * Its worktree had none of the results the starting checkout had saved.
    Saved results live in untracked directories, which a new worktree does
    not have. precedent.json's `check_after_shared_dirs` names them
    (repo-relative); each is linked into the worktree from the checkout the
    check was started in, so a result saved there is read, and one this run
    makes is kept. Only an untracked path is linked: a path the commit
    tracks is the commit's own and is left alone.
"""
import contextlib
import json
import os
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
        for rel in shared_dirs(path):         # a link to the starting checkout: unlink, never follow
            link = path / rel
            if link.is_symlink():
                link.unlink()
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


SILENT_S = 300.0


def _stamp(started):
    m, sec = divmod(int(time.monotonic() - started), 60)
    return f"[check-after {m:d}:{sec:02d}]"


def stream(argv, cwd, env=None, out=None, silent_s=SILENT_S):
    """Run argv, passing every line it prints (stdout and stderr, in the
    order they arrive) to `out` stamped with the time since the start, and
    saying so whenever it has printed nothing for `silent_s`. -> (exit
    status, everything it printed)."""
    out = out or sys.stdout
    started = time.monotonic()
    proc = subprocess.Popen(argv, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
    lines, last = [], [started, "(nothing printed yet)"]

    def say(text):
        try:
            out.write(f"{_stamp(started)} {text}\n")
            out.flush()
        except (OSError, ValueError):
            pass                              # a closed log never costs the verdict

    def read():
        for line in proc.stdout:
            lines.append(line)
            last[0], last[1] = time.monotonic(), line.strip() or last[1]
            say(line.rstrip("\n"))

    t = threading.Thread(target=read, daemon=True)
    t.start()
    while True:
        t.join(timeout=min(silent_s, 30.0))
        if not t.is_alive():
            break
        quiet = time.monotonic() - last[0]
        if quiet >= silent_s:
            say(f"still running; nothing printed for {quiet / 60:.0f} min. Last line: {last[1][:160]}")
            last[0] = time.monotonic()
    return proc.wait(), "".join(lines)


def declared_python(root):
    """-> (interpreter to move onto or None, the declared version, why not).
    None with no reason: this interpreter is already the declared one."""
    import precedent_python as pp
    want = pp.declared(root)[0]
    if "%d.%d" % sys.version_info[:2] == want:
        return None, want, ""
    launcher = HERE / "py"
    exe = ""
    if launcher.is_file():
        r = subprocess.run(["sh", str(launcher), "--which"], cwd=str(root), capture_output=True, text=True)
        exe = r.stdout.strip() if r.returncode == 0 else ""
    exe = exe or pp.find_interpreter(want) or ""
    if not exe:
        return None, want, (f"precedent.json declares Python {want}, this is "
                            f"{sys.version_info[0]}.{sys.version_info[1]}, and no python{want} is "
                            f"installed here")
    return exe, want, ""


def check_env(version, env=None):
    """The check's environment: this interpreter's directory of links first
    on PATH, so a shell step's `python3` is the declared Python too, and
    unbuffered, so each line arrives when it is printed."""
    import precedent_python as pp
    env = dict(os.environ if env is None else env)
    env["PYTHONUNBUFFERED"] = "1"
    d = pp.shim_dir(version)
    if pp.running_version(str(d / "python3")) != version:
        try:
            d = pp.make_shims(os.path.realpath(sys.executable), version)
        except OSError:
            return env
    env["PATH"] = f"{d}{os.pathsep}{env.get('PATH', '')}"
    return env


def shared_dirs(root):
    try:
        got = json.loads((pathlib.Path(root) / "precedent.json").read_text(encoding="utf-8")).get(
            "check_after_shared_dirs")
    except (OSError, ValueError, AttributeError):
        return []
    return [d for d in got if isinstance(d, str)] if isinstance(got, list) else []


def link_shared(root, tree, dirs):
    """Link each untracked directory of saved results from the starting
    checkout into the worktree. -> [what was linked]. A path the commit
    tracks, one that leaves the repository, or one already in the worktree
    is left alone; the directory is made in the starting checkout if it is
    not there yet, so what this run saves is kept."""
    linked = []
    root, tree = pathlib.Path(root).resolve(), pathlib.Path(tree)
    for rel in dirs:
        src = (root / rel).resolve()
        dst = tree / rel
        if root not in src.parents or pathlib.PurePath(rel).is_absolute() or ".." in pathlib.PurePath(rel).parts:
            continue
        if git(tree, "ls-files", "--", rel, check=False).stdout.strip() or dst.exists() or dst.is_symlink():
            continue
        if src.exists() and not src.is_dir():
            continue
        try:
            src.mkdir(parents=True, exist_ok=True)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src, target_is_directory=True)
        except OSError:
            continue
        linked.append(rel)
    return linked


def run_check(tree, args=FULL, env=None):
    code, out = stream([sys.executable, str(tree / "tools" / "precedent_push_check.py"), *args],
                       tree, env=env)
    return code == 0, out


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
    version = "%d.%d" % sys.version_info[:2]
    with worktree(root, sha) as wt:
        linked = link_shared(root, wt, shared_dirs(wt))
        print(f"CHECK AFTER {sha[:12]}: the full check, in a worktree of its own, on Python {version}"
              + (f"; saved results shared with this checkout: {', '.join(linked)}" if linked else "")
              + ". Each line below is the check's own, stamped with the minutes since the start.",
              flush=True)
        ok, out = run_check(wt, args, check_env(version))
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


def _self_check_stream(td):
    """Lines arrive while the child still runs, stamped; a silent child is
    named; the status and the whole output come back."""
    import io
    script = pathlib.Path(td) / "talk.py"
    script.write_text("import sys, time\nprint('one', flush=True)\nprint('err', file=sys.stderr, flush=True)\n"
                      "time.sleep(1.2)\nprint('two', flush=True)\nsys.exit(3)\n")

    class Seen(io.StringIO):
        def __init__(self):
            super().__init__()
            self.at = []

        def write(self, text):
            self.at.append((time.monotonic(), text))
            return super().write(text)
    seen = Seen()
    t0 = time.monotonic()
    code, out = stream([sys.executable, str(script)], td, out=seen, silent_s=0.5)
    shown = seen.getvalue()
    first = next((t for t, text in seen.at if " one" in text), None)
    return (code == 3 and out.split() == ["one", "err", "two"]
            and first is not None and first - t0 < 1.0          # before the child finished
            and "[check-after 0:00] one" in shown and "still running; nothing printed" in shown)


def _self_check_shared(work):
    """An untracked directory named in precedent.json is linked into the
    worktree and survives it, with what the check saved there; a tracked
    one and one outside the repository are left alone."""
    global run_check
    real = run_check
    (work / "precedent.json").write_text(json.dumps(
        {"check_after_shared_dirs": [".cache/results", "tracked", "../outside"]}))
    (work / "tracked").mkdir()
    (work / "tracked" / "t.txt").write_text("t\n")
    (work / ".gitignore").write_text(".cache/\n")
    git(work, "add", "-A"); git(work, "commit", "-qm", "shared dirs")
    (work / ".cache" / "results").mkdir(parents=True)
    (work / ".cache" / "results" / "saved.txt").write_text("saved\n")
    seen = {}

    def fake(tree, args=FULL, env=None):
        seen["read"] = (tree / ".cache" / "results" / "saved.txt").read_text()
        seen["tracked_is_link"] = (tree / "tracked").is_symlink()
        # what a shell step's bare interpreter name resolves to on the check's PATH
        found = shutil.which("python3", path=(env or {}).get("PATH")) or ""
        seen["python3"] = subprocess.run([found, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
                                         capture_output=True, text=True).stdout.strip() if found else ""
        (tree / ".cache" / "results" / "made.txt").write_text("made\n")
        return True, "fine"
    try:
        run_check = fake
        ok = check_after(work, "HEAD", "main") == 0
    finally:
        run_check = real
    return (ok and seen.get("read") == "saved\n" and seen.get("tracked_is_link") is False
            and seen.get("python3") == "%d.%d" % sys.version_info[:2]
            and (work / ".cache" / "results" / "made.txt").read_text() == "made\n"
            and (work / ".cache" / "results" / "saved.txt").is_file()
            and not (work.parent / "outside").exists()
            and git(work, "worktree", "list").stdout.count("\n") == 1)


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
            run_check = lambda tree, args=FULL, env=None: (True, "fine")    # noqa: E731
            ok &= check_after(work, "HEAD", "main") == 0
            run_check = lambda tree, args=FULL, env=None: (False, "planted")  # noqa: E731
            ok &= check_after(work, "HEAD", "main") == 1
        finally:
            run_check = real
        listed = git(work, "ls-tree", "-r", "--name-only", "origin/main").stdout
        git(work, "fetch", "-q", "origin", "main")
        listed = git(work, "ls-tree", "-r", "--name-only", "origin/main").stdout
        ok &= sum(1 for l in listed.splitlines() if l.startswith("todo/todo-")) == 1
        ok &= git(work, "worktree", "list").stdout.count("\n") == 1
        ok &= _self_check_stream(td)
        ok &= _self_check_shared(work)
        here = "%d.%d" % sys.version_info[:2]
        (work / "precedent.json").write_text(json.dumps({"python": {"version": here}}))
        ok &= declared_python(work) == (None, here, "")       # already on it: nothing to move to
        (work / "precedent.json").write_text(json.dumps({"python": {"version": "0.0"}}))
        exe, want, why = declared_python(work)
        ok &= exe is None and want == "0.0" and "no python0.0 is installed" in why
    print(f"precedent_check_after self-check: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--self-check" in argv:
        return self_check()
    root = pathlib.Path(git(pathlib.Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    exe, want, why = declared_python(root)
    if why:
        print(f"CHECK AFTER NOT RUN: {why}. A saved result is keyed on the interpreter's version, so "
              f"the check would solve everything again and store results nobody else can use. Install "
              f"it, or run `python3 tools/precedent_python.py setup`, then start this again.")
        return 2
    if exe:
        print(f"precedent_check_after: this is Python {sys.version_info[0]}.{sys.version_info[1]} and "
              f"precedent.json declares {want}; running on {exe}.", flush=True)
        os.execv(exe, [exe, str(pathlib.Path(__file__).resolve()), *argv])
    commit = argv[argv.index("--commit") + 1] if "--commit" in argv else "HEAD"
    branch = argv[argv.index("--branch") + 1] if "--branch" in argv else default_branch(root)
    return check_after(root, commit, branch)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
