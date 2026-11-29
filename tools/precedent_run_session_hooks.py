#!/usr/bin/env python3
"""Runs each repo's own SessionStart hooks for a session opened in the folder above them

precedent_run_session_hooks.py -- run each repo's own SessionStart hooks
for a session opened ABOVE the repos it works in.

WHY THIS EXISTS (very deep check, 2026-09-28). Claude Code runs the hooks in
the `.claude/settings.json` of the directory a session is opened in. A
multi-repo session in Claude Code on the web is opened in the parent
directory (`/home/user`) that holds every clone, and that directory has no
settings of its own -- so no repo's SessionStart hook runs, silently: no
commit identity, no `.precedent/SESSION_PRACTICES.md`, no individual source
in force, no engine refresh (gotcha-2026-09-25-a-session-rooted-above-every-
repo-it-touches-gets-hooks-and). Nothing inside a repo can fix that, because
nothing inside a repo runs. A USER-level hook does run, whatever directory
the session opens in, and this is what it calls: for each git repository
directly under the session's directory, run the SessionStart commands that
repository's own settings declare, as that repository's own hook would have.

When the session is opened IN a repository with its own settings, that
repository's hooks already ran natively, and this does nothing -- so a
user-level hook calling it is safe in every kind of session. A settings file
in a folder that is NOT a repository (`/home/user/.claude/settings.json`,
which is where the hook lands when the setup script writes `/home/user/`
for `~`) is not a repository's hooks, so the runner still runs there.

Never fails the session: every error is reported on stderr and the exit is
always 0. A hook's own output goes to a log (it would otherwise be injected
into the session's context once per repository); stderr gets one line per
repository. Each repository's hooks do their own work, exactly as they would
natively; this writes only that log and the allow rules below.

THE READ-ONLY ALLOW RULES (2026-10-14). Claude Code's settings docs: a
cloud session with several repositories "reads only the `enabledPlugins`
and `extraKnownMarketplaces` keys from each repository's
`.claude/settings.json`, not permission rules, hooks, `env`, or other
keys". So the allow rules a repository carries for Precedent's read-only
tools never reach exactly the session this runner serves, and a
`precedent_show.py` read went to auto mode's classifier: refused beside an
unrelated denied call, it put a "3 consecutive actions were blocked" dialog
on the person's phone. User-level settings are read in every session and
reloaded while it runs, so the runner adds those rules there, add-only:
the read-only ones the repositories' own settings allow and the settings
template has (precedent_vendor_engine.is_read_only_allow_rule), nothing
else. Morgan, 2026-10-14 (strength: decided): "let session start add the
read-only Precedent tools to the allow list".

THE END-OF-REPLY CHECK (2026-11-29). No repository's Stop hook fires in
such a session either, so a reply was never checked unless the session ran
the gate by hand, and a thread that only converses did not
(gotcha-2026-11-28, a message carries no time). Alex, 2026-11-29 (strength:
decided): "yes install the end-of-reply check for threads above their
repositories". So the runner also writes ONE Stop hook into the user-level
settings, marked STOP_MARK so it finds its own entry again and touches no
other. That hook is this file with `--stop`: for each repository under the
session's folder that wires stop-reply-check.sh, it runs that repository's
own hook through precedent_run_repo_hooks.run, the switchboard that already
runs a repository's hooks for a session above it, and a refusal from any of
them is the refusal Claude Code reads. Nothing about what a reply must say
is here (practice: engine-plus-host-shims).

A RESTARTED SESSION THAT BEGAN INSIDE A REPOSITORY (2026-11-29). A hosted
session opened in /home/user/<repo> is reopened in /home/user when it
restarts, and this runner then gave a worker session every repository's
session start a second time
(gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository).
precedent_run_repo_hooks.began_inside finds the repository such a session
began in, from the hook input's session id; this runner then runs that one
repository's SessionStart hooks, as its own settings would have on a resume,
and the Stop hook runs that one repository's reply check.

A HOOK NEVER LEAVES ANOTHER REPOSITORY ON ANOTHER BRANCH (2026-11-29). Run by
hand above five clones, one repository's session start (an engine vendored
before 2026-10-07) checked the engine's own clone out from `main` onto
`staging`, an older commit, and left it there: anything reading rules from
that clone read stale ones. Reproduced in a copy. So the branch each
repository under the session sits on is noted first, and after a
repository's hooks have run, any OTHER repository found on a different
branch is switched back when nothing tracked is uncommitted there, which
loses nothing; otherwise it is named and left exactly as it is
(practice: repair-cannot-discard-work).

CONTRACT: the Stop hook refuses only with a repository's own reply check's
refusal; anything else -- in a repository, no repository found, the
switchboard already wired, a crash here -- ends the turn (exit 0).

    python3 tools/precedent_run_session_hooks.py [ROOT]
    python3 tools/precedent_run_session_hooks.py --stop     # the Stop hook
    python3 tools/precedent_run_session_hooks.py --remove-stop-hook
    python3 tools/precedent_run_session_hooks.py --install-stop-hook

ROOT defaults to $CLAUDE_PROJECT_DIR, else the current directory. The wiring
(one environment setup-script step) is in documentation/CLOUD_SETUP.md.
`--remove-stop-hook` takes the Stop hook out and leaves a note beside the
settings so no later run puts it back; `--install-stop-hook` undoes that.
"""
import json
import os
import pathlib
import shlex
import subprocess
import sys

TIMEOUT = 600
LOG_NAME = 'precedent-session-hooks.log'
# What reaches the session's context, in characters. Each repo's catalogue
# hook injects its own practice list; five repos' worth unbounded would be a
# large first turn, so what does not fit is left in the log and said so.
CONTEXT_CAP = 24000
# How precedent_session_practices.py's spoken-commands block begins (its
# SPOKEN_HEAD); the block is that line and the `- ` lines right after it.
# Not "up to a blank line": added_context() drops a hook's blank lines, so
# a consumer's whole output once read as one block. Every repo's block is
# lifted to the FRONT of what reaches the session, merged, before any cut:
# with five sets attached the cut fell before the ladder's stage words, and a
# session did not know "Debut" (2026-10-04). verify_harness checks that the
# two files agree on this text.
SPOKEN_PREFIX = 'Spoken commands in force here'


def lift_spoken(ctx):
    """-> (spoken lines, the rest of `ctx`): each spoken-commands block in
    `ctx` taken out, its head line included, and what remains."""
    spoken, rest, inside = [], [], False
    for line in ctx.split('\n'):
        if line.startswith(SPOKEN_PREFIX):
            inside = True
            spoken.append(line)
            continue
        if inside and not line.startswith('- '):
            inside = False
        (spoken if inside else rest).append(line)
    return spoken, '\n'.join(rest).strip()


def added_context(output):
    """-> [str]: what Claude Code would have put in context had the hook
    run natively -- its plain stdout, and every
    `hookSpecificOutput.additionalContext` it printed as a JSON line."""
    found, plain = [], []
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith('{'):
            # A SessionStart hook's plain stdout reaches context natively
            # too, not only its JSON.
            if line:
                plain.append(line)
            continue
        try:
            ctx = (json.loads(line).get('hookSpecificOutput') or {}) \
                .get('additionalContext')
        except (ValueError, AttributeError):
            continue
        if isinstance(ctx, str) and ctx.strip():
            found.append(ctx.strip())
    if plain:
        found.insert(0, '\n'.join(plain))
    return found


def session_start_commands(repo):
    """-> [command] from `repo`'s own .claude/settings.json SessionStart
    hooks, in order; [] when it declares none or cannot be read."""
    try:
        data = json.loads((repo / '.claude' / 'settings.json')
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for group in (data.get('hooks') or {}).get('SessionStart') or []:
        for hook in (group or {}).get('hooks') or []:
            if hook.get('type') == 'command' and hook.get('command'):
                out.append(hook['command'])
    return out


def repos_under(root):
    """-> the git repositories directly under `root` that declare hooks,
    each tree once. Two names under `root` for one tree (a link beside its
    target, or the attach tool's lowercase spelling beside the original)
    ran that repository's hooks twice until 2026-10-19; the test is
    precedent_source_home.one_per_tree, the one every lister shares."""
    found = []
    for child in sorted(root.iterdir()):
        try:
            if (child / '.git').exists() and \
                    (child / '.claude' / 'settings.json').is_file():
                found.append(child)
        except OSError:
            continue
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    try:
        import precedent_source_home as psh
        return psh.one_per_tree(found)
    except ImportError:
        seen, out = set(), []
        for p in found:
            if p.resolve() not in seen:
                seen.add(p.resolve())
                out.append(p)
        return out
    finally:
        sys.path.pop(0)


def read_only_rules(root, repos):
    """-> the read-only Precedent tool and source-attach allow rules the
    repositories under `root` declare or the settings template beside this
    file has, then the clone rules for their declared sources' owners
    (precedent_vendor_engine.attach_clone_rules), each once, in the order
    found. [] when the engine module is not here."""
    here = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    try:
        import precedent_vendor_engine as pve
    except Exception:                                          # noqa: BLE001
        return []
    finally:
        sys.path.pop(0)
    found = []
    texts = []
    for base in [here.parent] + list(repos):
        for rel in (pve.SETTINGS_TEMPLATE, '.claude/settings.json'):
            try:
                texts.append((base / rel).read_text(encoding='utf-8'))
            except OSError:
                continue
    for text in texts:
        for rule in pve.read_only_allow_rules(text):
            if rule not in found:
                found.append(rule)
    # And cloning each declared practice source, so attaching one at the
    # start of a session never waits on a prompt (2026-10-27).
    for base in [root] + list(repos):
        for rule in pve.attach_clone_rules(base):
            if rule not in found:
                found.append(rule)
    return found


def ask_rules(root, repos):
    """-> the rules that always ask the person first, from the same files as
    read_only_rules (precedent_vendor_engine.engine_ask_rules), each once.
    They go beside the broad engine allow rule, never without it."""
    here = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    try:
        import precedent_vendor_engine as pve
    except Exception:                                          # noqa: BLE001
        return []
    finally:
        sys.path.pop(0)
    found = []
    for base in [here.parent] + list(repos):
        for rel in (pve.SETTINGS_TEMPLATE, '.claude/settings.json'):
            try:
                text = (base / rel).read_text(encoding='utf-8')
            except OSError:
                continue
            for rule in pve.engine_ask_rules(text):
                if rule not in found:
                    found.append(rule)
    return found


# THE ASK RULES THIS RUNNER WROTE FROM 2026-10-17 TO 2026-10-19, while the
# engine shipped them (8d072c512 until 86e49a335). The engine dropped them
# (Morgan: "I urgently need a fix so you stop asking me so much"), but this
# runner only ever adds, so a container that ran it in those days kept
# asking. These, and only these, are taken back out of the user-level file
# when the engine no longer ships them; any other ask rule there is the
# person's and is never touched.
RETIRED_ASK_RULES = (
    'Bash(python3 tools/precedent_branches.py --land)',
    'Bash(python3 tools/precedent_branches.py --land *)',
    'Bash(python3 tools/precedent_branches.py --promote)',
    'Bash(python3 tools/precedent_branches.py --promote *)',
    'Bash(python3 *tools/precedent_update.py)',
    'Bash(python3 *tools/precedent_update.py *)',
    'Bash(python3 *tools/precedent_update_all.py)',
    'Bash(python3 *tools/precedent_update_all.py *)',
    'Bash(python3 *tools/precedent_vendor_engine.py *)',
    'Bash(python3 tools/precedent_local_edits.py send)',
    'Bash(python3 tools/precedent_local_edits.py send *)',
    'Bash(python3 tools/precedent_merge_check.py)',
    'Bash(python3 tools/precedent_merge_check.py *)',
    'mcp__github__merge_pull_request',
)


def _drop_retired_asks(data, ask):
    """Take RETIRED_ASK_RULES the engine no longer ships out of `data`'s
    permissions.ask, in place. -> [removed]."""
    perms = data.get('permissions')
    cur = perms.get('ask') if isinstance(perms, dict) else None
    if not isinstance(cur, list):
        return []
    gone = [r for r in cur if r in RETIRED_ASK_RULES and r not in set(ask)]
    if gone:
        perms['ask'] = [r for r in cur if r not in gone]
        if not perms['ask']:
            del perms['ask']
    return gone


def allow_at_user_level(rules, settings, ask=()):
    """ADD `rules` to the user-level settings' permissions.allow and `ask` to
    its permissions.ask, never editing, moving or removing what is there,
    and never one the file denies; the broad engine allow rule only with
    every ask rule beside it (precedent_vendor_engine.
    permission_rules_to_add, 2026-10-17). The one removal: an ask rule this
    runner itself wrote that the engine no longer ships (RETIRED_ASK_RULES).
    -> [added]; [] when there is nothing to change or the file does not
    parse (left exactly as it was)."""
    path = pathlib.Path(settings)
    try:
        data = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    except (OSError, ValueError):
        return []
    perms = data.get('permissions') if isinstance(data, dict) else None
    if not isinstance(data, dict) or (perms is not None and not isinstance(perms, dict)):
        return []
    here = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    try:
        import precedent_vendor_engine as pve
        add, add_ask = pve.permission_rules_to_add(perms, list(rules), list(ask))
    except Exception:                                          # noqa: BLE001
        # No engine to say when the broad rule is safe: never write it.
        have = set((perms or {}).get('allow') or []) | set((perms or {}).get('deny') or [])
        add = [r for r in rules if r not in have
               and r != 'Bash(python3 tools/precedent_*)']
        add_ask = []
    finally:
        sys.path.pop(0)
    dropped = _drop_retired_asks(data, ask)
    if not add and not add_ask and not dropped:
        return []
    if add_ask:
        data.setdefault('permissions', {}).setdefault('ask', []).extend(add_ask)
    if add:
        data.setdefault('permissions', {}).setdefault('allow', []).extend(add)
    add = add + add_ask
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    except OSError:
        return []
    return add


def _branch(repo):
    """-> the branch `repo` is on, '' when detached or unreadable."""
    try:
        r = subprocess.run(['git', '-C', str(repo), 'symbolic-ref', '--short',
                            '-q', 'HEAD'], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ''
    return r.stdout.strip() if r.returncode == 0 else ''


def branches_under(root):
    """-> {repository directly under `root`: the branch it is on}, each tree
    once, those on a branch only."""
    out = {}
    for child in sorted(root.iterdir()):
        try:
            if not (child / '.git').exists() or child.resolve() in out:
                continue
        except OSError:
            continue
        b = _branch(child)
        if b:
            out[child.resolve()] = b
    return out


def put_back_moved(before, running, say):
    """After `running`'s hooks: switch every OTHER repository in `before`
    back to the branch it was on. -> [(repo, was, now, put back?)].

    CONTRACT: a repository is switched only when nothing tracked is
    uncommitted there, so the switch loses nothing; one with such changes
    is named and left exactly as it is."""
    moved = []
    running = pathlib.Path(running).resolve()
    if running in before:
        # Where its own hooks left it is where it now is: never read later
        # as another repository's doing.
        before[running] = _branch(running) or before[running]
    for repo, was in before.items():
        if repo == running:
            continue
        now = _branch(repo)
        if now == was:
            continue
        back = False
        try:
            dirt = subprocess.run(
                ['git', '-C', str(repo), 'status', '--porcelain',
                 '--untracked-files=no'], capture_output=True, text=True, timeout=60)
            if dirt.returncode == 0 and not dirt.stdout.strip():
                subprocess.run(['git', '-C', str(repo), 'checkout', '-q', was],
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            pass
        back = _branch(repo) == was          # the state wanted, not the exit code
        moved.append((repo, was, now, back))
        where = now or 'a detached commit'
        if back:
            say(f'precedent session hooks: {running.name}\'s session start left '
                f'{repo.name} on {where!r} where it had been on {was!r}; switched '
                f'back to {was!r} (nothing was uncommitted there, so nothing is '
                f'lost). A hook that moves another repository\'s checkout is an '
                f'engine older than 2026-10-07: run Update Vendors in {running.name}')
        else:
            say(f'precedent session hooks: {running.name}\'s session start left '
                f'{repo.name} on {where!r} where it had been on {was!r}, and it '
                f'was NOT switched back (uncommitted changes there, or the '
                f'switch failed): rules read from {repo} are {where!r}\'s until '
                f'`git -C {repo} checkout {was}`')
    return moved


def run(root, log=None, say=None, user_settings=None, payload=None):
    """-> [(repo, command, returncode)] for every hook run. Runs nothing
    when `root` is itself a repository with settings of its own (its hooks
    ran natively). `payload` is the hook input, when there is one: a
    session it shows began inside a repository under `root` gets that one
    repository's hooks, as natively."""
    root = pathlib.Path(root).resolve()
    say = say or (lambda m: print(m, file=sys.stderr))
    if (root / '.git').exists() and \
            (root / '.claude' / 'settings.json').is_file():
        return []
    home = _repo_hooks().began_inside(payload, root)
    repos = [r for r in repos_under(root) if home is None or r.resolve() == home]
    before = branches_under(root)
    log = log or (pathlib.Path.home() / '.cache' / LOG_NAME)
    ran, contexts = [], []
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        fh = open(log, 'a', encoding='utf-8')
    except OSError:
        fh = None
    for repo in repos:
        # PRECEDENT_SESSION_ROOT: where the session was really opened, so a
        # hook can tell a repository it was run for from the session's own
        # folder (tools/freshness-guard.sh, 2026-11-01).
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo),
                   PRECEDENT_PROJECT_DIR=str(repo),
                   PRECEDENT_SESSION_ROOT=str(root))
        if home is not None:
            env.pop('PRECEDENT_SESSION_ROOT', None)   # rooted there, as it began
        for cmd in session_start_commands(repo):
            try:
                r = subprocess.run(['bash', '-c', cmd], cwd=str(repo), env=env,
                                   capture_output=True, text=True,
                                   timeout=TIMEOUT)
                rc, stdout, out = r.returncode, r.stdout, r.stdout + r.stderr
            except (OSError, subprocess.TimeoutExpired) as e:
                rc, stdout, out = 1, '', f'{type(e).__name__}: {e}'
            ran.append((repo, cmd, rc))
            for ctx in added_context(stdout):
                if ctx not in [c for _, c in contexts]:
                    contexts.append((repo.name, ctx))
            if fh:
                fh.write(f'=== {repo.name}: {cmd} (exit {rc})\n{out}\n')
        n = sum(1 for r in ran if r[0] == repo)
        bad = [c for r, c, rc in ran if r == repo and rc != 0]
        say(f'precedent session hooks: {repo.name}: ran {n} SessionStart '
            f'hook(s)' + (f', {len(bad)} failed -- see {log}' if bad else ''))
        put_back_moved(before, repo, say)
    if fh:
        fh.close()
    # `user_settings` is passed by main() alone, so a test or another
    # caller of run() never writes the real user-level file.
    added = (allow_at_user_level(read_only_rules(root, repos_under(root)),
                                 settings=user_settings,
                                 ask=ask_rules(root, repos_under(root)))
             if user_settings is not None else [])
    if added:
        say(f'precedent session hooks: added {len(added)} Precedent tool '
            f'rule(s) to user-level settings, since a session above several repositories '
            f'reads none of theirs')
    # No repository's Stop hook fires here either: a thread that only
    # converses then never meets the reply gate, which is where upstream-fix
    # and mistakes-become-rules are routed (gotcha-2026-11-28, a message
    # carries no time). So the end-of-reply check goes in at user level
    # (2026-11-29), and the session is told which half is still its own.
    stop_state = None
    if user_settings is not None:
        try:
            if reply_check_repos(root):
                stop_state = install_stop_hook(user_settings)
        except Exception as e:                                   # noqa: BLE001
            say(f'precedent session hooks: the user-level Stop hook was not '
                f'installed ({type(e).__name__}: {e})')
    if stop_state in ('installed', 'updated'):
        say(f'precedent session hooks: {stop_state} the end-of-reply check as '
            f'a Stop hook in {user_settings}; to remove it: python3 '
            f'tools/precedent_run_session_hooks.py --remove-stop-hook')
    reply_line = (REPLY_CHECK_INSTALLED
                  if stop_state in ('installed', 'updated', 'present')
                  else REPLY_GATE_BY_HAND)
    if home is not None:
        reply_line = BEGAN_INSIDE.format(repo=home.name, root=root)
    if ran or stop_state is not None:
        say(reply_line)
    if contexts:
        # The spoken commands first, whole and once, ahead of every repo's
        # output: what a person says must be understood before anything is
        # cut (SPOKEN_PREFIX).
        heads, items, lifted = [], [], []
        for name, ctx in contexts:
            spoken, rest = lift_spoken(ctx)
            for line in spoken:
                if line.startswith(SPOKEN_PREFIX):
                    if not heads:
                        heads.append(line)
                elif line not in items:
                    items.append(line)
            if rest:
                lifted.append((name, rest))
        contexts = lifted
        body, used = [], 0
        if items:
            first = '\n'.join(heads + items)
            body.append(first)
            used += len(first)
        for name, ctx in contexts:
            piece = f'[{name}]\n{ctx}'
            # The first always goes in whole: a session opened in that one
            # repository would have received it in full.
            if (body and (used + len(piece) > CONTEXT_CAP)
                    and (len(body) > 1 or not items)):
                body.append(f'(more hook context did not fit; it is in {log})')
                break
            body.append(piece)
            used += len(piece)
        # Last, short and never cut: it is one line, and the spoken commands
        # keep the lead.
        body.append(reply_line)
        print(json.dumps({'hookSpecificOutput': {
            'hookEventName': 'SessionStart',
            'additionalContext': '\n\n'.join(body)}}))
    return ran


REPLY_GATE_BY_HAND = (
    'precedent session hooks: a session opened above its repositories runs '
    'none of their stop hooks, so the reply gate is yours to run by hand, '
    'before every reply, in each repository the reply concerns: '
    'python3 tools/precedent_gate.py reply')
# What is said instead to a session that began inside a repository and was
# reopened above it: it is that repository's session still, not a thread
# above several, so neither line above is true of it.
BEGAN_INSIDE = (
    'precedent session hooks: this session began inside {repo} and was '
    'reopened in {root}, above it, so only {repo}\'s hooks run for it, as '
    'they did before the restart')
# What is said instead once the user-level Stop hook is in the settings. The
# check at the end of a reply is then mechanical; the list of rules a reply
# follows is still printed by no hook in such a session.
REPLY_CHECK_INSTALLED = (
    'precedent session hooks: a session opened above its repositories runs '
    'none of their stop hooks, so a user-level Stop hook now runs the '
    'end-of-reply check of each repository under it (Claude Code reads its '
    'hooks when a session opens, so from the next one where it was only '
    'just installed). The rules a reply follows are still '
    'yours to read, in each repository the reply concerns: '
    'python3 tools/precedent_gate.py reply')

# ---------------------------------------------------------------------------
# The user-level Stop hook: the end-of-reply check for a session above its
# repositories (2026-11-29; the module docstring says why).
# ---------------------------------------------------------------------------
# Ends this runner's own Stop command, as a shell comment: how it finds its
# entry again. A key beside `command` would be cleaner, and is not used
# because a settings file with a key Claude Code does not know may be
# rejected whole.
STOP_MARK = 'precedent-reply-gate-above-repos'
# The one hook of a repository's Stop entries this runs.
REPLY_CHECK = 'stop-reply-check.sh'
# The switchboard line documentation/CLOUD_SETUP.md's setup script writes.
# Where it is wired for Stop it already runs an end-of-reply check, so this
# hook is neither installed beside it nor run with it.
SWITCHBOARD = 'precedent_run_repo_hooks.py'
# Left beside the settings by --remove-stop-hook: the person took the hook
# out, so no later run puts it back.
OPT_OUT_NAME = 'precedent-no-reply-stop-hook'
STOP_TIMEOUT = 900


def stop_command(tool=None):
    """-> the Stop hook's command. A tool that has gone (its clone moved or
    was deleted) ends the turn quietly: `python3 MISSING` exits 2, which
    Claude Code reads as a refusal."""
    tool = pathlib.Path(tool or __file__).resolve()
    return (f'f={shlex.quote(str(tool))}; [ -f "$f" ] || exit 0; '
            f'python3 "$f" --stop  # {STOP_MARK}')


def _stop_commands(data):
    """-> every Stop hook command in a parsed settings file."""
    out = []
    hooks = data.get('hooks') if isinstance(data, dict) else None
    groups = hooks.get('Stop') if isinstance(hooks, dict) else None
    for group in groups if isinstance(groups, list) else []:
        entries = group.get('hooks') if isinstance(group, dict) else None
        for hook in entries if isinstance(entries, list) else []:
            if isinstance(hook, dict) and isinstance(hook.get('command'), str):
                out.append(hook['command'])
    return out


def _is_ours(command):
    return isinstance(command, str) and command.rstrip().endswith('# ' + STOP_MARK)


def switchboard_wired(*settings):
    """True when any of these settings files wires the switchboard for
    Stop."""
    for path in settings:
        try:
            data = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if any(SWITCHBOARD in c and not _is_ours(c) for c in _stop_commands(data)):
            return True
    return False


def install_stop_hook(settings, tool=None):
    """Put this runner's Stop hook in the user-level `settings`, once.
    -> 'installed', 'updated' (its own entry named a tool somewhere else),
    'present', 'switchboard' (the setup script's Stop line is there),
    'declined' (--remove-stop-hook was run) or 'unreadable' (the file does
    not parse or is not shaped as expected: left exactly as it was). Never
    edits, moves or removes an entry it did not write."""
    path = pathlib.Path(settings)
    if (path.parent / OPT_OUT_NAME).exists():
        return 'declined'
    try:
        data = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    except (OSError, ValueError):
        return 'unreadable'
    if not isinstance(data, dict):
        return 'unreadable'
    hooks = data.get('hooks', {})
    groups = hooks.get('Stop', []) if isinstance(hooks, dict) else None
    if not isinstance(groups, list):
        return 'unreadable'
    want = stop_command(tool)
    mine = [h for g in groups if isinstance(g, dict)
            for h in (g.get('hooks') if isinstance(g.get('hooks'), list) else [])
            if isinstance(h, dict) and _is_ours(h.get('command'))]
    if switchboard_wired(path) and not mine:
        return 'switchboard'
    if mine and all(h.get('command') == want for h in mine):
        return 'present'
    if mine:
        for h in mine:
            h['command'] = want
        state = 'updated'
    else:
        data.setdefault('hooks', {}).setdefault('Stop', []).append({'hooks': [
            {'type': 'command', 'command': want, 'timeout': STOP_TIMEOUT}]})
        state = 'installed'
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    except OSError:
        return 'unreadable'
    return state


def remove_stop_hook(settings, keep_out=True):
    """Take this runner's Stop hook out of `settings`, and nothing else: a
    group it empties goes with it, a group holding another hook stays with
    that hook. With `keep_out`, leave the note that stops a later run
    putting it back. -> how many entries were removed."""
    path = pathlib.Path(settings)
    if keep_out:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            (path.parent / OPT_OUT_NAME).write_text(
                'precedent_run_session_hooks.py --remove-stop-hook was run; '
                '--install-stop-hook puts the hook back.\n', encoding='utf-8')
        except OSError:
            pass
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 0
    hooks = data.get('hooks') if isinstance(data, dict) else None
    groups = hooks.get('Stop') if isinstance(hooks, dict) else None
    if not isinstance(groups, list):
        return 0
    gone, kept = 0, []
    for group in groups:
        entries = group.get('hooks') if isinstance(group, dict) else None
        if not isinstance(entries, list):
            kept.append(group)
            continue
        left = [h for h in entries
                if not (isinstance(h, dict) and _is_ours(h.get('command')))]
        gone += len(entries) - len(left)
        if left:
            kept.append(dict(group, hooks=left) if len(left) != len(entries) else group)
        elif len(entries) == 0:
            kept.append(group)
    if not gone:
        return 0
    if kept:
        hooks['Stop'] = kept
    else:
        del hooks['Stop']
        if not hooks:
            del data['hooks']
    try:
        path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    except OSError:
        return 0
    return gone


def _repo_hooks():
    """-> precedent_run_repo_hooks, the switchboard beside this file."""
    here = str(pathlib.Path(__file__).resolve().parent)
    sys.path.insert(0, here)
    try:
        import precedent_run_repo_hooks as rrh
        return rrh
    finally:
        sys.path.remove(here)


def reply_check_repos(root):
    """-> the repositories under `root` whose own Stop hooks name the reply
    check. One that declined that entry is not checked here either."""
    rrh = _repo_hooks()
    return [repo for repo in repos_under(pathlib.Path(root))
            if any(REPLY_CHECK in c for c, _t in rrh.hooks_for(repo, 'Stop', ''))]


def in_a_hooked_repo(root):
    """True when `root` is in a repository with settings of its own: that
    repository's Stop hook runs natively, so this one must not."""
    root = pathlib.Path(root)
    return any((d / '.git').exists() and (d / '.claude' / 'settings.json').is_file()
               for d in [root, *root.parents])


def stop(raw, root, user_settings=None, say=None):
    """The user-level Stop hook. -> (exit code, stderr text): 2 and the
    refusals when a repository's own reply check refused this reply, each
    distinct refusal once and headed by the repositories it came from; else
    0. A repository whose check cannot be run is named through `say` and
    skipped, never counted as a refusal. For a session that began inside a
    repository under `root` (precedent_run_repo_hooks.began_inside), the
    switchboard runs that repository's check alone and answers nothing for
    the others."""
    say = say or (lambda m: print(m, file=sys.stderr))
    root = pathlib.Path(root).resolve()
    if in_a_hooked_repo(root):
        return 0, ''
    wired = [root / '.claude' / 'settings.json']
    if user_settings is not None:
        wired.append(user_settings)
    if switchboard_wired(*wired):
        return 0, ''
    rrh = _repo_hooks()
    # Only a refusal is read here, so each repository's hook skips the list
    # of rules it prints on a clean stop (tools/stop-reply-check.sh): about
    # eight seconds a repository, for text nothing would read.
    os.environ['PRECEDENT_STOP_NO_ADVISORY'] = '1'
    refusals = {}                       # text -> [repo name]
    for repo in reply_check_repos(root):
        try:
            code, out, err = rrh.run('Stop', raw, root, repo=repo,
                                     only=(REPLY_CHECK,))
        except Exception as e:                                   # noqa: BLE001
            say(f'precedent session hooks: {repo.name}: the end-of-reply '
                f'check did not run ({type(e).__name__}: {e}); not held '
                f'against this reply')
            continue
        text = ''
        if code == 2:
            text = err.strip() or 'the end-of-reply check refused this reply'
        elif out.strip().startswith('{'):
            try:
                data = json.loads(out)
                if data.get('decision') == 'block':
                    text = str(data.get('reason') or 'blocked')
            except (ValueError, AttributeError):
                pass
        if text:
            refusals.setdefault(text, []).append(repo.name)
    if not refusals:
        return 0, ''
    return 2, '\n\n'.join(f'[{", ".join(names)}]\n{text}'
                           for text, names in refusals.items()) + '\n'


def main(argv):
    if argv and argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    user = pathlib.Path.home() / '.claude' / 'settings.json'
    if argv and argv[0] == '--stop':
        return main_stop(user)
    if argv and argv[0] == '--remove-stop-hook':
        n = remove_stop_hook(user)
        print(f'precedent session hooks: removed {n} Stop hook(s) of this '
              f'runner from {user}; it stays out until --install-stop-hook')
        return 0
    if argv and argv[0] == '--install-stop-hook':
        try:
            (user.parent / OPT_OUT_NAME).unlink()
        except OSError:
            pass
        print(f'precedent session hooks: Stop hook in {user}: '
              f'{install_stop_hook(user)}')
        return 0
    root = argv[0] if argv else (os.environ.get('CLAUDE_PROJECT_DIR')
                                 or os.getcwd())
    try:
        run(root, user_settings=user, payload=_hook_input())
    except Exception as e:                                       # noqa: BLE001
        print(f'precedent session hooks: skipped ({type(e).__name__}: {e})',
              file=sys.stderr)
    return 0


def _hook_input():
    """-> the hook input on stdin as a dict; {} for a run by hand."""
    try:
        raw = '' if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def main_stop(user_settings):
    """`--stop`: the Stop hook's own entry. Exit 2 only with a repository's
    refusal; a failure of this file's own is said on stderr and the turn
    ends (practice: fail-gracefully)."""
    try:
        raw = '' if sys.stdin.isatty() else sys.stdin.read()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except ValueError:
            payload = {}
        cwd = payload.get('cwd') if isinstance(payload, dict) else None
        root = os.environ.get('CLAUDE_PROJECT_DIR') or cwd or os.getcwd()
        code, err = stop(raw, root, user_settings=user_settings)
    except Exception as e:                                       # noqa: BLE001
        print(f'precedent session hooks: the end-of-reply check was skipped '
              f'({type(e).__name__}: {e}); this reply was not checked',
              file=sys.stderr)
        return 0
    if err:
        sys.stderr.write(err)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
