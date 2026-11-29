#!/usr/bin/env python3
"""Runs the hooks of the repo an action is about, for a session opened in the folder above the repos

precedent_run_repo_hooks.py EVENT -- for a session opened ABOVE the repos it
works in, run the EVENT hooks of the one repository the action is about,
exactly as that repository's own settings would have, and hand back their
answer: a refusal stays a refusal, added context stays context.

WHY (Morgan, 2026-10-19: "Okay, let's do it, Act and Booked", option B).
Claude Code runs the hooks of the folder a session is opened in, and a
session that works across several repositories is opened in /home/user,
which has none. precedent_run_session_hooks.py already covered SessionStart,
and tools/precedent_global_gate.sh added the merge and push gates one at a
time; everything else a repository wires -- the turn-start reply gate, the
end-of-reply check, the rules loaded before a file is edited, the commit
identity, the doc lint -- never ran in such a session. This is the one
switchboard instead: the cloud setup script writes one user-level line per
event pointing here (documentation/CLOUD_SETUP.md), and a hook a repository
adds later reaches these sessions with no change to that script.

WHICH REPOSITORY. For a tool call: the file it writes (`file_path`,
`notebook_path`); else, for Bash, a leading `cd DIR` or a `git -C DIR`; else
the GitHub repository an MCP call names (`owner`/`repo`) when a clone of it
is here; else the folder the call runs in (the hook input's `cwd`). For a
prompt or the end of a reply: the `cwd`. When none of that is in a
repository, the tool-call events run only the two gates that find their own
repository (push-check-gate.sh, merge-check-gate.sh, from the repository
this file sits in), as tools/precedent_global_gate.sh did; a prompt or the
end of a reply runs this repository's hooks, whose reply rules are the
universal ones.

Inside a repository with its own settings, its hooks already run natively,
so this does nothing.

A SESSION THAT BEGAN INSIDE A REPOSITORY STAYS THAT REPOSITORY'S (2026-11-29).
A hosted session opened in /home/user/<repo> that restarts is reopened in
/home/user, above it. From then on this switchboard read a worker session as
one opened above its repositories: session start ran for every repository a
second time, a prompt in no repository fell back to this repository's reply
rules, and an end-of-reply check written for a thread that talks with a
person refused a coordinating session's replies
(gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository).
Claude Code keeps one transcript folder per folder a session ran in, named
for that folder, and the session id survives the restart: began_inside()
reads that. For such a session every event runs the hooks of the repository
it began in, as that repository's own settings would have, and nothing else.
Seen on one hosted container, where one session id has a transcript under
both folders; not yet seen through a restart with this code in place.

Its own failures never block: an unreadable input or
settings file runs nothing and exits 0.

    python3 tools/precedent_run_repo_hooks.py UserPromptSubmit|PreToolUse|PostToolUse|Stop
"""
import concurrent.futures
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys

EVENTS = ('UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'Stop')
TOOL_EVENTS = ('PreToolUse', 'PostToolUse')
DEFAULT_TIMEOUT = 60
# The gates that find the repository a call is for by themselves, so they
# may run from this file's own repository when the call names none.
SELF_LOCATING = ('push-check-gate.sh', 'merge-check-gate.sh')
HERE = pathlib.Path(__file__).resolve().parent
ENGINE_REPO = HERE.parent


def _toplevel(path):
    """-> the git repository holding `path` that declares hooks, or None."""
    try:
        p = pathlib.Path(path).expanduser()
        d = p if p.is_dir() else p.parent
        while not d.exists() and d != d.parent:
            d = d.parent
        out = subprocess.run(['git', '-C', str(d), 'rev-parse', '--show-toplevel'],
                             capture_output=True, text=True, timeout=20)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    top = out.stdout.strip()
    if out.returncode or not top:
        return None
    top = pathlib.Path(top)
    return top if (top / '.claude' / 'settings.json').is_file() else None


def _bash_dir(command, cwd):
    """-> the folder a Bash command works in, from a leading `cd DIR` or a
    `git -C DIR`, or None."""
    m = re.match(r'\s*cd\s+(\S+)\s*(?:&&|;|$)', command or '')
    if not m:
        m = re.search(r'\bgit\s+-C\s+(\S+)', command or '')
    if not m:
        return None
    try:
        word = shlex.split(m.group(1))[0]
    except (ValueError, IndexError):
        word = m.group(1)
    p = pathlib.Path(os.path.expanduser(word))
    return p if p.is_absolute() else pathlib.Path(cwd or '.') / p


def _clone_named(root, owner, repo):
    """-> the clone under `root` of github.com/<owner>/<repo>, or None."""
    sys.path.insert(0, str(HERE))
    from precedent_repo_id import same_repo
    want = f'{owner}/{repo}'
    try:
        children = sorted(root.iterdir())
    except OSError:
        return None
    for child in children:
        try:
            url = subprocess.run(['git', '-C', str(child), 'remote', 'get-url', 'origin'],
                                 capture_output=True, text=True, timeout=20).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        if same_repo(url, want, local_paths=True) and (child / '.claude' / 'settings.json').is_file():
            return child
    return None


def target_repo(event, payload, root):
    """-> the repository the action is about, or None."""
    cwd = payload.get('cwd') or ''
    if event in TOOL_EVENTS:
        ti = payload.get('tool_input') or {}
        for key in ('file_path', 'notebook_path'):
            if ti.get(key):
                return _toplevel(ti[key])
        if payload.get('tool_name') == 'Bash':
            d = _bash_dir(ti.get('command'), cwd)
            if d is not None:
                return _toplevel(d)
        if ti.get('owner') and ti.get('repo'):
            hit = _clone_named(root, ti['owner'], ti['repo'])
            if hit:
                return hit
    return _toplevel(cwd) if cwd else None


def _folder_name(path):
    """-> the name Claude Code gives the transcript folder of a session
    opened in `path`: every character that is not a letter or a digit
    becomes a hyphen (/home/user/two_am -> -home-user-two-am)."""
    return re.sub(r'[^A-Za-z0-9]', '-', str(path))


def began_inside(payload, root, projects=None):
    """-> the repository directly under `root` this session was first opened
    in, or None.

    CONTRACT: a repository is returned only when a transcript of THIS
    session id sits in the transcript folder named for that repository;
    anything unreadable, missing or malformed is None, which leaves the
    session treated as opened where it is now.

    The session id is the hook input's `session_id`, else
    $CLAUDE_CODE_SESSION_ID (a run by hand has no hook input). The
    transcript folders are beside the one the hook input's `transcript_path`
    is in, else under $CLAUDE_CONFIG_DIR or ~/.claude."""
    payload = payload if isinstance(payload, dict) else {}
    sid = payload.get('session_id') or os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
    if not isinstance(sid, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', sid):
        return None
    try:
        root = pathlib.Path(root)
        if projects is None:
            tp = payload.get('transcript_path')
            if isinstance(tp, str) and tp.endswith('.jsonl') \
                    and pathlib.Path(tp).expanduser().parent.parent.is_dir():
                projects = pathlib.Path(tp).expanduser().parent.parent
            else:
                projects = pathlib.Path(os.environ.get('CLAUDE_CONFIG_DIR')
                                        or pathlib.Path.home() / '.claude') / 'projects'
        projects = pathlib.Path(projects)
        found = []
        for child in sorted(root.iterdir()):
            if not ((child / '.git').exists()
                    and (child / '.claude' / 'settings.json').is_file()):
                continue
            for name in {_folder_name(child), _folder_name(child.resolve())}:
                t = projects / name / f'{sid}.jsonl'
                if t.is_file():
                    found.append((t.stat().st_mtime, child.resolve()))
    except OSError:
        return None
    return max(found)[1] if found else None


def _matches(matcher, tool_name):
    if not matcher or matcher == '*':
        return True
    try:
        return re.fullmatch(matcher, tool_name or '') is not None
    except re.error:
        return matcher == tool_name


def hooks_for(repo, event, tool_name):
    """-> [(command, timeout)] of `repo`'s own `event` hooks, in order,
    those whose matcher takes `tool_name` for a tool-call event."""
    try:
        data = json.loads((repo / '.claude' / 'settings.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for group in (data.get('hooks') or {}).get(event) or []:
        if event in TOOL_EVENTS and not _matches((group or {}).get('matcher'), tool_name):
            continue
        for hook in (group or {}).get('hooks') or []:
            if hook.get('type') == 'command' and hook.get('command'):
                out.append((hook['command'], hook.get('timeout') or DEFAULT_TIMEOUT))
    return out


def run(event, raw, project, repo=None, only=None):
    """-> (exit code, stdout, stderr) for the switchboard's answer: the
    target repository's hooks run at once and their answers merged by
    precedent_hooks.combine, the one place the engine turns several hooks'
    answers into the one Claude Code reads (a refusal or denial from any of
    them wins; context is joined).

    `repo` names the repository instead of working it out from the action,
    and `only` keeps the hooks whose command names one of those scripts:
    precedent_run_session_hooks.py's user-level Stop hook passes both, to
    run each repository's end-of-reply check and nothing else it wires."""
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return 0, '', ''
    if not isinstance(payload, dict):
        return 0, '', ''
    project = pathlib.Path(project)
    if (project / '.git').exists() and (project / '.claude' / 'settings.json').is_file():
        return 0, '', ''        # the repository's own hooks run natively
    tool_name = payload.get('tool_name') or ''
    # A session that began inside a repository and was reopened above it
    # gets that repository's hooks, for every event, and no other's.
    home = began_inside(payload, project)
    if home is not None:
        if repo is not None and pathlib.Path(repo).resolve() != home:
            return 0, '', ''
        repo = home
    if repo is None:
        repo = target_repo(event, payload, project)
    if repo is None:
        repo = ENGINE_REPO
        if event in TOOL_EVENTS:
            only = SELF_LOCATING
    todo = [(c, t) for c, t in hooks_for(repo, event, tool_name)
            if not only or any(name in c for name in only)]
    if not todo:
        return 0, '', ''
    sys.path.insert(0, str(HERE))
    try:
        import precedent_hooks as ph
    finally:
        sys.path.pop(0)
    _set_merge_drivers(repo)
    # PRECEDENT_SESSION_ROOT: the folder the session was opened in, so a hook
    # run for `repo` knows the session is not rooted there -- the freshness
    # guard then names its checkout, prints `git -C` remedies, and leaves a
    # practice source on its tier where consumers read it (2026-11-01).
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo),
               PRECEDENT_SESSION_ROOT=str(project))
    if home is not None:
        # Rooted there as far as its hooks are concerned, as before the restart.
        env.pop('PRECEDENT_SESSION_ROOT', None)
    cwd = os.getcwd()
    os.chdir(repo)          # each hook runs from its repository, as natively
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(todo)) as pool:
            results = list(pool.map(
                lambda ct: ph._run(ct[0], ['bash', '-c', ct[0]], float(ct[1]), raw, env),
                todo))
    finally:
        os.chdir(cwd)
    code, out, err = ph.combine(event, results)
    return code, (out + '\n') if out and not out.endswith('\n') else out, err


def _set_merge_drivers(repo):
    """Configure the merge drivers `repo`'s .gitattributes names, as its
    session start would have. A clone made after session start -- the
    attach tool's, made mid-session, often the BestPractice clone Update
    Vendors runs from -- never had that hook, and with the session opened
    above every repository it is the one a prompt falls back to: its
    session check warned on every turn that a driver was named but not
    configured (2026-10-29). Additive and idempotent; never blocks."""
    sys.path.insert(0, str(HERE))
    try:
        import precedent_session_check as psc
        psc.configure_merge_drivers(repo)
    except Exception:                                        # noqa: BLE001
        pass
    finally:
        sys.path.pop(0)


def main(argv):
    if not argv or argv[0] in ('-h', '--help') or argv[0] not in EVENTS:
        print(__doc__.split('\n\n')[0])
        print('usage: precedent_run_repo_hooks.py ' + '|'.join(EVENTS))
        return 0
    raw = sys.stdin.read()
    project = os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()
    try:
        code, out, err = run(argv[0], raw, project)
    except Exception as e:                                   # noqa: BLE001
        print(f'NOTE: precedent_run_repo_hooks: {e}; nothing was run.', file=sys.stderr)
        return 0
    if out:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err if err.endswith('\n') else err + '\n')
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
