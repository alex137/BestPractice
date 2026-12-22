#!/usr/bin/env python3
"""The GATE-TRIGGERED loading channel — Rules for a named moment (merge, review, push, reply)

precedent_gate.py — the GATE-TRIGGERED loading channel.

PRACTICE_ENGINE_PLAN.md, "How an Agent Knows Which Practices to Load", names
four channels. This is the last one to be built:

    **Gate-triggered.** Runbook steps cite slugs; reaching the step loads
    them. A merge loads exactly the merge practices, at the moment of merging.

WHY IT HAD TO EXIST, measured rather than assumed. After phase 4's glob pass,
24 of the 46 on-demand practices still carry `applies_to: ["**"]`, and
tools/routing_scope.json records a reason for every one. A recurring reason:
**the practice fires at a moment, not in a place.** `merge-runbook` fires when
merging. `mistakes-become-rules` — the largest prose-only miss in the routing
eval, judged applicable in nine cases and found in five — fires when a review
turns up a defect. No glob reaches a moment, however well written, and the
plan forbids tuning the occasion index to compensate. A gate is the channel
those practices were always supposed to have.

WHAT THIS CHANNEL DOES AND DOES NOT PROMISE. Reach here is deterministic: if
the gate is invoked, the practice's Rule is in context, with no session
judgment involved. That is strictly stronger than the occasion index, which
requires a session to recognise the occasion, read a one-line clause, and
choose to open it. What it moves rather than solves is the question of
**whether the gate gets invoked** — a wiring problem, not a routing one.

A 2026-09-04 gate audit applied the same skepticism phase 4 applied to
`checked_by` (see spec/ENFORCEMENT.md's "What phase 4 found before it built
anything") to this channel, and found the identical failure class once:
`push` and `reply`
are the only two gates with an actual invocation point anywhere in this
repo's templates (a git pre-push hook, a Claude Code Stop hook — the only
two adapter mechanisms that exist to interrupt a session at all; see
templates/harness/README.md's table). `push` was wired, into
templates/hooks/pre-push. `reply` was not: routing_scope.json's own
vocabulary names its moment as "the stop hook", and
templates/harness/claude-code/hooks/stop-git-check.sh — the only stop-hook
script any adapter ships — never called this file. The claim and the wiring
had drifted apart, unnoticed, the same way seven of eight `checked_by`
claims had. It is fixed now (both that template and this repo's own
`.claude/hooks/stop-git-check.sh`), and `check_gate_channel` in
tools/verify_harness.py asserts it stays fixed, the same way it already
asserted `push`'s wiring.

`merge` and `review` remain cited only — by runbook steps and by the
standing instruction in the loader block — and that is not a TODO to close,
it is this channel's honest, permanent shape: no adapter here has a
merge-time or review-time hook to interrupt a session the way Stop and
pre-push do, so there is nothing to wire. Weaker than `push`/`reply`, and
worth staying plain about rather than counting as solved.

**The routing eval cannot measure any of this.** It simulates the resident
block, the occasion index and the path channel against twenty commits; a gate
fires at a moment a commit does not record. No recall figure anywhere should
be attributed to this channel.

Run:
  python3 tools/precedent_gate.py merge          # the Rules for that moment
  python3 tools/precedent_gate.py --list         # gates, and what each one holds
  python3 tools/precedent_gate.py --repo DIR merge
      # the Rules for that moment, from DIR's practices/ instead of this
      # repo's own
  python3 tools/precedent_gate.py reply --role full
      # every rule, whatever role this session declared

BY ROLE (spec/ROLE_PACKAGES_PROPOSAL.md). A session that declared a role
(tools/precedent_role.py) is printed only the practices whose `roles:` name
it, and the last line counts and names the rest. No role, an unknown one, a
conversation thread and a session a person typed into get every practice.
"""
import json, os, pathlib, re, subprocess, sys

# _ENGINE_DIR (where this file itself lives) is only for the sibling-module
# import and for routing_scope.json below -- both ship as one fixed unit
# with the engine code, not with whichever repo's content --repo points at
# (the closed gate vocabulary and which moments have a real invocation
# point are a property of the engine, not of one repo's practice catalogue).
# ROOT is which repo's practices/ to read, defaulting to the engine's own
# parent directory but overridable with --repo in main() -- see
# precedent_show.py for the fuller rationale.
_ENGINE_DIR = pathlib.Path(__file__).resolve().parent
# practice: upstream-fix -- ROOT is the repo whose CONTENT this reads, and
# `_ENGINE_DIR.parent` is the wrong answer for exactly one layout: an engine
# copy vendored inside a consuming repo at process/upstream/tools/. There ROOT
# lands on the VENDORED tree, whose practices/ is the universal catalogue
# alone, so every shared and individual practice reads as absent -- silently,
# which is the one failure mode this project exists to prevent. Reproduced
# 2026-09-14 in a real consumer: `precedent_show.py default-register` answered
# "unknown slug", for a shared practice that repo has in force.
# consuming_repo_root() returns _ENGINE_DIR.parent unchanged everywhere else.
try:                                            # noqa: E402
    import sys as _sys
    _sys.path.insert(0, str(_ENGINE_DIR))
    from precedent_source_credentials import consuming_repo_root as _consuming
except Exception:                  # a vendored tree older than that module --
    def _consuming(engine_root):   # keep the historical default rather than
        return engine_root         # fail (practice: fail-gracefully)
ROOT = _consuming(_ENGINE_DIR.parent)  # unchanged default when --repo is omitted
sys.path.insert(0, str(_ENGINE_DIR))
import split_practices as sp
# Closed and pruned from TODO.md (was the `gate-and-paths-unreachable-source` item): this channel read practices/*.md directly,
# bypassing precedent_show.py's materialized-source reachability note
# (PR #114) the same way precedent_paths.py did. Fixed by importing
# precedent_show.py's two helpers directly -- same discipline this file
# already uses for split_practices.py, not a subprocess call (which would
# mean re-parsing precedent_show.py's own "### slug\n<body>" stdout format
# back into structured data here, solely to get a note this file can
# already print itself once it has the same two functions) and not a
# copy-pasted second implementation (which is exactly the kind of drift
# this repo's own engine-plus-host-shims practice exists to prevent).
import precedent_show as ps
import build_views as bv

SCOPE = _ENGINE_DIR / 'routing_scope.json'


def gate_vocabulary():
    """The closed set of gate names, and what moment each one is."""
    # Graceful degradation, not a crash: this engine file is vendored into
    # consuming repos, where routing_scope.json is a separate copy that a
    # partial vendor can leave out. Absent, this used to raise a bare
    # FileNotFoundError from inside a gate the session runs at a named
    # moment (merge, push, reply), which reads as the gate itself being
    # broken rather than as one missing file with a one-line fix.
    if not SCOPE.is_file():
        sys.exit(f"precedent gate FAIL: {SCOPE} is missing. It ships beside "
                 f"this script as one unit; re-vendor the engine "
                 f"(python3 tools/precedent_vendor_engine.py refresh "
                 f"<bestpractice-clone>) or copy routing_scope.json from "
                 f"the source repo's tools/.")
    d = json.loads(SCOPE.read_text(encoding='utf-8'))
    return {k: v for k, v in d.get('gates', {}).items() if not k.startswith('_')}


def practices_by_gate(practices_dir=None):
    practices_dir = practices_dir if practices_dir is not None else ROOT / 'practices'
    out = {g: [] for g in gate_vocabulary()}
    for f in sorted(practices_dir.glob('*.md')):
        try:
            fm, _sections = sp._read_practice_file(f)
        except sp.PracticeFileError:
            continue
        # A practice not in force is not registered to any gate. This is
        # the channel where getting it wrong costs most -- the gates are
        # the blocking path, so an unfiltered `status:` here means a
        # dropped rule keeps being served as a requirement at merge time
        # (which is exactly what masked a bad drop for a day: the gate
        # kept serving the practice the index had already removed).
        if not bv.is_in_force(fm):
            continue
        # Code owners only: see resolved_gate_practices(). And the saved
        # copy of someone else's individual set is never theirs to follow
        # (precedent_audience.withheld_saved_slugs, 2026-10-19).
        try:
            import precedent_audience as pa
            if not pa.visible(fm, practices_dir.parent):
                continue
            if fm.get('slug') in pa.withheld_saved_slugs(practices_dir.parent):
                continue
        except ImportError:
            pass
        for g in json.loads(fm.get('gates', '[]') or '[]'):
            out.setdefault(g, []).append(fm['slug'])
    return out


# Levels whose practice TEXT is private -- their sources are private
# repositories, and this repo is public. Imported from build_views where it
# is declared, with a literal fallback for a partial vendor: the two
# answering differently is the failure this whole split exists to prevent.
PRIVATE_LEVELS = getattr(bv, 'PRIVATE_LEVELS', ('shared', 'individual'))


def resolved_gate_practices(root, gate):
    """-> (entries, notes, unresolved_level, replaced). Every IN-FORCE
    practice registered to `gate` in any source this repo resolves -- team,
    individual and repo-local as well as universal -- as (slug, level,
    source_name, path) tuples.

    `replaced` is {slug: the practice that replaced it} for every practice
    resolution took out of force through another practice's `overrides:`.
    The caller seeds its list from this repo's own practices/, which still
    holds the replaced file, so without this the replaced rule was listed
    as "level unknown -- this source did not resolve" beside the rule that
    replaced it (2026-09-30: session-title-names-the-difference, overridden
    by an individual set's session-title-abbreviates-repo, on every reply
    gate in this repository).

    `unresolved_level` is what the CALLER should assume for a practice that
    sits in this repo's own `practices/` and is registered to `gate`, but
    that `entries` above does not otherwise account for -- either because
    resolution failed outright or because the source that owns it did not
    resolve this session. It is `'universal'` when this repo's own
    precedent.json declares no external universal source, which is what
    makes that assumption safe: a repo that names nothing at `level:
    universal` is not consuming one, so by elimination its own tree IS the
    universal catalogue (BestPractice's own shape). It is `None` -- "level
    unknown, ask the caller not to assert one" -- the moment this repo DOES
    declare an external universal source, because then its own
    `practices/` is an individual, team or shared source's tree instead,
    and this function has no way to say which one from a file that never
    resolved. Reproduced 2026-09-22 in precedent-individual (see this
    module's `main()`): `so-what-test` and `handoff-only-when-blocked` are
    that set's own INDIVIDUAL practices, but with the individual source
    unresolved (no `~/.config/precedent/config.json`), the caller's old
    hardcoded `'universal'` fallback printed `(universal)` for both --
    wrong in a way nothing downstream could catch, on the one channel whose
    whole promise is that a session does not have to judge this for
    itself.

    WHY THIS EXISTS, and what it cost to leave out. Until 2026-09-13 this
    file read exactly one directory: `<root>/practices/`. In a consuming
    repo that is the materialized union of every source, so nothing was
    missing. In THIS repo -- and in any repo whose sources resolve as
    sibling clones rather than through precedent_materialize.py -- it is the
    universal catalogue alone, so a shared or individual practice declaring
    `gates: ["reply"]` had no invocation point anywhere: the stop hook ran
    the gate, the gate read a directory those practices are not in, and
    printed the universal three. Measured here that day: three individual
    practices about how a reply is written (`next-steps-after-commit`,
    `closing-items-are-this-thread`, `handoff-only-when-blocked`) were
    registered to the reply gate and reached a session only through the
    one-line occasion clause in `.precedent/SESSION_PRACTICES.md` -- which
    fires only if the session recognises the occasion, which is exactly the
    "sometimes it does, sometimes it does not" Morgan reported.

    A gate is the channel whose whole promise is that reach does not depend
    on session judgment (see this module's header). A gate that serves one
    source silently keeps that promise for one level and breaks it for the
    other three.

    Failure here is never fatal: a repo with no resolvable source still gets
    its own practices/ -- the caller unions the two -- and the reason is
    NAMED rather than swallowed (practice: fail-gracefully).
    """
    notes = []
    try:
        import precedent_resolve as pr
    except ImportError:
        return [], ['precedent_resolve.py is not vendored beside this script, '
                    'so only this repo\'s own practices/ is below.'], 'universal', {}
    try:
        sources = pr.load_config(root)
    except Exception as e:                                   # noqa: BLE001
        return [], [f'the declared sources could not be read ({e}), so '
                    f'only this repo\'s own practices/ is below.'], 'universal', {}
    # See this function's own docstring: the ONE signal available here for
    # what this repo's own unresolved practices/ files actually are.
    unresolved_level = (
        None if any(pr.declared_level(s) == 'universal' for s in sources)
        else 'universal')
    try:
        res = pr.resolve(sources)
    except Exception as e:                                   # noqa: BLE001
        return [], [f'the declared sources could not be resolved ({e}), so '
                    f'only this repo\'s own practices/ is below.'], unresolved_level, {}

    for m in res.get('missing', []):
        notes.append(
            f"{m['level']}/{m['name']} did NOT resolve this session "
            f"({m.get('reason', 'no reason given')}) -- any {gate}-gate "
            f"practice of its own is NOT below. Treat that as unknown, not "
            f"as 'that source has nothing for this gate'.")

    entries = []
    for slug, practice in sorted(res['practices'].items()):
        try:
            gates = json.loads(practice['fm'].get('gates', '[]') or '[]')
        except json.JSONDecodeError:
            continue
        if gate in gates:
            # A practice for code owners only is not printed to anyone else
            # (tools/precedent_audience.py; Morgan, 2026-10-05).
            try:
                import precedent_audience as pa
                if not pa.visible(practice['fm'], root):
                    continue
            except ImportError:
                pass
            entries.append((slug, practice['level'], practice.get('source', ''),
                            pathlib.Path(practice['file'])))
    replaced = {d['slug']: d['by'].get('slug', '')
                for d in res.get('shadowed', []) if d.get('slug')}
    return entries, notes, unresolved_level, replaced


def _branches_module():
    """tools/precedent_branches.py beside this file, or None."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_branches
        return precedent_branches
    except Exception:                                         # noqa: BLE001
        return None
    finally:
        sys.path.pop(0)


# How _unlanded_work marks a repo whose landed batch another window is
# already promoting; the reply gate turns it into a "say nothing" line.
PROMOTE_RUNNING_MARK = 'another window is already promoting'


def _unpromoted(repo, staging, _git, lower='staging'):
    """-> how many commits origin/<lower> carries that origin/<staging>
    (the tier above it) does not, when their content differs; 0 otherwise.
    Content, not just lineage, for the reason _unlanded_work gives below.
    `lower` is the landing branch (staging)."""
    if not _git(repo, 'rev-parse', '--verify', '-q', f'refs/remotes/origin/{lower}'):
        return 0
    # Only commits that change a file: an empty commit or a merge is never
    # a batch waiting (Morgan, 2026-09-27, strength: decided).
    ahead = _git(repo, 'rev-list', '--count', '--no-merges',
                 f'origin/{staging}..origin/{lower}', '--', '.')
    if not ahead or ahead == '0':
        return 0
    if not _git(repo, 'diff', '--name-only', f'origin/{staging}', f'origin/{lower}'):
        return 0
    return int(ahead)


def _this_session_id():
    """-> 'session_<id>' for this Claude Code Remote session, '' when the
    harness does not say. The harness hands the id over as cse_<id>; its
    public form, the one a commit's session trailer carries, is session_<id>
    (practice: session-trailer)."""
    import precedent_detect
    return precedent_detect.this_session_id()


def _once_per_session(root, key, line, remedy=''):
    """-> `line` the first time this session is shown it, and a one-line
    pointer every time after. The full text is kept in .precedent/said-once.json
    by session, so a resumed session sees it in full once more.

    `remedy` rides on the pointer every time (2026-11-18). The pointer used
    to name the problem and send the reader to "earlier this session" for
    what to do about it. A session whose context had since been summarized
    had no earlier to read, kept seeing a line with no action in it, and
    left a person's individual set unread for two days. A short line that
    recurs must carry its own fix.

    WHY (S. Alexander Jacobson, 2026-11-04, in a consumer's reduction pass):
    the private-source paragraph is about 250 words and the reply gate printed
    it on every UserPromptSubmit, a third of what the per-turn channel cost,
    saying the same thing each time. The first telling is the one that matters
    (practice: fail-gracefully); the rest is the pointer. With no session id
    and no transcript path there is nothing to key on, and the line is printed
    in full as before (practice: session-load-budget)."""
    sid = _this_session_id() or os.environ.get('PRECEDENT_TRANSCRIPT_PATH', '').strip()
    if not sid:
        return line
    path = pathlib.Path(root) / '.precedent' / 'said-once.json'
    try:
        said = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    except (OSError, ValueError):
        said = {}
    seen = said.get(key, {})
    if sid in seen:
        short = line.split(' -- ')[0].split(', and ')[0][:160]
        return (f"{short}; said in full earlier this session -- "
                f"`python3 tools/precedent_source_credentials.py` prints it again."
                + (f" {remedy}" if remedy else ''))
    seen[sid] = __import__('datetime').datetime.now(
        __import__('datetime').timezone.utc).isoformat(timespec='seconds')
    said[key] = seen
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(said, indent=1), encoding='utf-8')
    except OSError:
        pass
    return line

def _range_is_this_sessions(repo, rng, own, _git):
    """-> True when a commit in `rng` carries this session's trailer: the
    branch or flow those commits sit on is one this session worked on.

    With no session id to look for (a harness that does not say), the answer
    falls back to `own` -- this checkout still gets its line, since it is the
    one this session works in, and another repository gets none, since
    nothing ties its commits to this session (practice: the-boildown)."""
    sid = _this_session_id()
    if not sid:
        return own
    return sid in _git(repo, 'log', '--format=%B', rng)


# The reply gate runs at every turn start; a fetch that cannot finish in this
# long is treated as offline rather than held up for.
REFRESH_TIMEOUT_SECONDS = 8


def _refresh_remote_branch(repo, branch):
    """Fetch origin's `branch` into refs/remotes/origin/<branch>, quietly,
    within REFRESH_TIMEOUT_SECONDS. -> True when the ref was refreshed,
    False offline, on a timeout or any other failure (the ref is then left
    exactly as it was). Never prompts and never raises."""
    import subprocess as _sp
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    try:
        r = _sp.run(['git', '-C', str(repo), 'fetch', '--quiet', '--no-tags',
                     'origin', f'+refs/heads/{branch}:refs/remotes/origin/{branch}'],
                    capture_output=True, text=True, env=env,
                    timeout=REFRESH_TIMEOUT_SECONDS)
    except Exception:                                         # noqa: BLE001
        return False
    return r.returncode == 0


def _over_target(root, siblings=True):
    """-> ["<repo>: <file> is N tokens, over its T-token target"] for this
    checkout and every sibling practice-set clone whose registry declares a
    `target` the file is over.

    code-cites-practice: session-load-budget

    Printed with the reply gate's requirements so The Boildown says it in
    every reply until the file is back under (Morgan, 2026-09-29: "at the
    4000 level, you get warnings, with every session to bring it down",
    strength: decided). Siblings too, because the file that is over is
    usually a practice set's, and the session doing the work is rarely
    rooted there.
    """
    try:
        import session_load_trend as _slt
    except Exception:                                         # noqa: BLE001
        return []
    roots = [pathlib.Path(root)]
    for parent in ({pathlib.Path(root).parent, pathlib.Path.home()}
                   if siblings else ()):
        try:
            entries = sorted(parent.iterdir())
        except OSError:
            continue
        for d in entries:
            # One clone per set: a second clone of the same set (under the
            # home directory as well as beside this checkout) measured the
            # same file twice, and which one was meant was anyone's guess.
            if d.name.startswith('precedent-') and (d / '.git').exists() \
                    and d.resolve() not in {r.resolve() for r in roots} \
                    and d.name not in {r.name for r in roots[1:]}:
                roots.append(d)
    out = []
    for repo in roots:
        name = 'this checkout' if repo == roots[0] else repo.name
        try:
            rows = _slt.over_target(repo)
        except Exception:                                     # noqa: BLE001
            rows = []
        for rel, n, target, ceiling in rows:
            hard = (f', hard ceiling {ceiling:,}' if isinstance(ceiling, int)
                    else '')
            # Whose load it is, and where to start. Read in a consumer as the
            # session's own load, it sent a session to trim a practice whose
            # line was not in the file at all (2026-10-06).
            who = ('loaded by this session' if repo == roots[0] else
                   f'loaded by sessions rooted in {repo.name}, not this one')
            line = (f'{name}: {repo / rel} is {n:,} tokens, over its {target:,}-'
                    f'token target{hard} -- {who}; entry by entry: python3 '
                    f'tools/session_load_trend.py --root {repo} --breakdown {rel}')
            # The session-start file is built from every source on disk, so
            # a reduction in any of them counts; a tracked file, only its own.
            looked = roots if rel == '.precedent/SESSION_PRACTICES.md' else [repo]
            plain = _ladder(root) is False
            landed = [r for r in (_landed_reduction(x, plain=plain)
                                  for x in looked) if r]
            if landed:
                line += ('; ' + _landed_reduction_mark(root) + ' '
                         + '; '.join(landed))
            out.append(line)
    return out


# The over-target line's mark when a reduction already waits on a Promote.
# A person off the ladder reads the same fact without the ladder's word
# (spec/LADDER_OPT_IN_PLAN.md D4); the reply gate matches either.
LANDED_REDUCTION_MARK = 'a reduction has landed and takes effect after a Promote:'
LANDED_REDUCTION_MARK_PLAIN = 'a reduction has landed and takes effect once it reaches main:'


def _ladder(root):
    """precedent_ladder.ladder_in_force, or None without the helper."""
    try:
        import precedent_ladder
        return precedent_ladder.ladder_in_force(root)
    except Exception:                                       # noqa: BLE001
        return None


def _landed_reduction_mark(root):
    return (LANDED_REDUCTION_MARK_PLAIN if _ladder(root) is False
            else LANDED_REDUCTION_MARK)


def _landed_reduction(repo, plain=False):
    """-> "<repo>: AGENTS.md ~A on main, ~B on <landing>" when the repo's
    AGENTS.md is smaller on its landing branch than on main, else None.
    `plain` (a person off the ladder) says the same fact without naming the
    tier branch (spec/LADDER_OPT_IN_PLAN.md D4).

    code-cites-practice: session-load-budget

    A practice set's clone is checked out at main, and the session-start
    file is built from those clones, so a reduction pass that has landed on
    staging changes nothing measured until a Promote carries it to main.
    Until then the reply gate asked for another Reduction pass on every
    reply (2026-10-01, from a reduction-pass session). Each set's AGENTS.md
    carries its generated resident block and occasion index, the parts a
    reduction pass cuts, so a smaller one on the landing branch is the
    sign. Two `git show`s per repo; nothing is fetched."""
    try:
        import session_load_trend as _slt
    except Exception:                                         # noqa: BLE001
        return None
    repo = pathlib.Path(repo)

    def show(ref):
        p = subprocess.run(['git', '-C', str(repo), 'show', f'{ref}:AGENTS.md'],
                           capture_output=True, text=True)
        return p.stdout if p.returncode == 0 else None
    main = show('origin/main')
    if main is None:
        return None
    for landing in ('staging',):
        text = show(f'origin/{landing}')
        if text is None:
            continue
        a, b = _slt.approx_tokens(main), _slt.approx_tokens(text)
        if b < a:
            where = 'on a branch not yet in main' if plain else f'on {landing}'
            return f'{repo.name}: AGENTS.md ~{a:,} tokens on main, ~{b:,} {where}'
        return None
    return None


# A per-checkout file in .git, beside which the reply check keeps the
# branches a session has given up by name. It once held the branches not
# landed at a turn's start, for the delete-link check retired 2026-10-30.
TURN_START_UNLANDED = 'precedent-turn-start-unlanded.json'


def _turn_start_file(root):
    """-> the per-checkout file in .git where this turn's start is kept, or
    None outside a git checkout."""
    import subprocess as _sp
    try:
        r = _sp.run(['git', '-C', str(root), 'rev-parse', '--absolute-git-dir'],
                    capture_output=True, text=True, timeout=10)
    except Exception:                                         # noqa: BLE001
        return None
    return (pathlib.Path(r.stdout.strip()) / TURN_START_UNLANDED
            if r.returncode == 0 and r.stdout.strip() else None)


def _session_roots(root, siblings=True):
    """-> [Path] this checkout, then each sibling Precedent repo this session
    may also have committed in: a `precedent-*` clone beside it or in the
    home directory.

    `siblings=False` is for a test fixture, which must see only itself.
    The scan includes the home directory, so a harness run on a machine
    whose real practice sets carried unmerged work failed on THEIR state
    -- found 2026-09-25, the first time the harness gated a push, with the
    push check's own rollout commits sitting on the sets' working branches.
    Shared since 2026-10-19 with the reply check's delete links, which ask
    the same question of the same repositories.

    A session rooted ABOVE its repositories (a cloud session holding
    several, whose root is their parent folder) is no checkout itself: its
    repositories are the folders inside it. Without them the not-landed
    lines and the reply check's branch facts saw nothing at all, and a
    Boildown naming `staging` while four pull requests were open passed
    unchecked (2026-10-19)."""
    roots = [pathlib.Path(root)]
    if siblings and not (pathlib.Path(root) / '.git').exists():
        try:
            roots += [d for d in sorted(pathlib.Path(root).iterdir())
                      if d.is_dir() and (d / '.git').exists()]
        except OSError:
            pass
    for parent in ({pathlib.Path(root).parent, pathlib.Path.home()}
                   if siblings else ()):
        try:
            entries = sorted(parent.iterdir())
        except OSError:
            continue
        for d in entries:
            if d.name.startswith('precedent-') and (d / '.git').exists():
                if d.resolve() not in {r.resolve() for r in roots}:
                    roots.append(d)
    return roots


def _unlanded_work(root, siblings=True):
    """-> [str] one line per repo in this session whose committed work is not
    on the branch that repo actually merges into -- and only where those
    commits are this session's own. Never raises.

    WHY THE REPLY GATE AND NOT THE STOP HOOK (Morgan, 2026-09-21, strength:
    decided): "if there are changes that are committed but NOT YET ON
    main/precedent-beta-v01/primary-branch-in-that-repo, then the Boildown
    section MUST MUST tell me that and recommend I do that, so I don't miss
    doing it."

    The stop hook already refuses a turn that ends with uncommitted or
    unpushed work, and that is a different question with a different timing.
    It fires AFTER the reply is written, so it cannot put a line in the
    Boildown -- it can only reject the turn and cost the reply twice. And it
    asks whether a branch is PUSHED, which a feature branch can be while the
    work still sits nowhere anybody merges from.

    This fires BEFORE the reply, at the one moment a session can still write
    the sentence, and asks the question a person actually cares about: is
    this on the branch the repo lands work on, or is it parked on a branch
    somebody has to remember to merge?
    """
    import subprocess as _sp

    def _git(cwd, *args):
        try:
            r = _sp.run(['git', '-C', str(cwd), *args], capture_output=True,
                        text=True, timeout=20)
        except Exception:                                     # noqa: BLE001
            return ''
        return r.stdout.strip() if r.returncode == 0 else ''

    out = []
    for repo in _session_roots(root, siblings):
        head = _git(repo, 'rev-parse', '--abbrev-ref', 'HEAD')
        if not head or head == 'HEAD':
            continue
        # A branch that holds records and never lands -- an engine data
        # branch, or a shipped tool's declared RECORD_BRANCH such as the
        # message board's -- is never work waiting to land (Alex,
        # 2026-12-10). practice: the-boildown
        try:
            import precedent_data_branches as _pdb
            if _pdb.is_record_branch(head):
                continue
        except Exception:                                     # noqa: BLE001
            pass
        # ONLY THE FLOW THIS SESSION WORKED ON. A line below is printed only
        # when the commits it would name carry this session's trailer --
        # in this checkout as much as in a sibling clone. Another session's
        # batch waiting on its own Promote is not this session's to report,
        # and printing it at the end of every session confused more than it
        # helped (Morgan, 2026-09-29, strength: decided): "only tell me about
        # that promotions that I need to do *ONLY* regarding the branch/flow
        # that I edited/worked on in that session window ... *UNLESS* our
        # session is blocked on it." Whether a session is blocked on work it
        # did not make is its own judgment, never this scan's, so the scan
        # reports nothing for that case (practice: the-boildown).
        own = repo.resolve() == pathlib.Path(root).resolve()
        # The branch this repo actually lands work on. precedent.json's
        # base_branch is the declaration; origin/HEAD is the fallback.
        base = ''
        try:
            import json as _j
            base = (_j.loads((repo / 'precedent.json').read_text(
                encoding='utf-8')).get('base_branch') or '').strip()
        except Exception:                                     # noqa: BLE001
            base = ''
        if not base:
            ref = _git(repo, 'symbolic-ref', '--quiet', 'refs/remotes/origin/HEAD')
            base = ref.rsplit('/', 1)[-1] if ref else 'main'
        # The branch tiers (spec/BRANCH_TIERS_PLAN.md): for a person whose
        # `Go update` lands on staging, work there HAS landed -- what it
        # still owes is a Promote, reported separately below.
        staging = base
        pb = _branches_module()
        if pb is not None:
            try:
                landing, _why = pb.landing_branch(repo)
                staging = pb.staging_branch(repo)
            except Exception:                                 # noqa: BLE001
                landing = base
            # A landing branch below main is where work lands: a branch
            # merged into staging that read NOT YET LANDED against main had
            # the reply check refuse "you can archive this session" for it
            # (a consumer, 2026-10-10).
            if landing and landing != pb.MAIN and _git(
                    repo, 'rev-parse', '--verify', '-q',
                    f'refs/remotes/origin/{landing}'):
                base = landing
            elif landing == pb.MAIN and _ladder(repo) is False and _git(
                    repo, 'rev-parse', '--verify', '-q',
                    f'refs/remotes/origin/{pb.MAIN}'):
                # Off the ladder there are no tiers: work has landed when it
                # is on main, whatever branch the repository's own
                # contributors work on (spec/LADDER_OPT_IN_PLAN.md D3).
                # Only where the repository HAS a branch of that name: a
                # trunk called master compared against an origin/main that
                # does not exist counted nothing ahead, so no unlanded work
                # was ever reported there and the archive line passed over
                # an unmerged branch (a consumer, 2026-10-25). Without it the
                # declared base stands.
                base = pb.MAIN
            # The tier a landed batch moves up to next: staging into main.
            above = pb.MAIN if landing and landing == staging \
                and landing != pb.MAIN else None
            pending = _unpromoted(repo, above, _git, lower=landing) \
                if above else None
            if pending and not _range_is_this_sessions(
                    repo, f'origin/{above}..origin/{landing}', own, _git):
                pending = None
            if pending:
                name = repo.name if repo.resolve() != pathlib.Path(root).resolve() \
                    else 'this checkout'
                # A Promote already running carries this batch, so the line
                # would recommend the one thing the person must not do now
                # (Morgan, 2026-09-27, strength: decided -- see
                # precedent_branches.promote_in_progress).
                running = None
                try:
                    running = pb.promote_in_progress(repo)
                except Exception:                             # noqa: BLE001
                    running = None
                if running:
                    out.append(f"{name}: {PROMOTE_RUNNING_MARK} ({running})")
                    pending = None
            if pending:
                # Said gently, on purpose. A landed batch waiting on a
                # Promote is the normal state of the tiers, not a problem, and
                # an urgent, bolded nudge every turn had several windows
                # promoting at once and racing each other (Morgan,
                # 2026-09-25, strength: decided).
                out.append(f"{name}: {landing} is {pending} commit(s) ahead of "
                           f"'{above}' -- a Promote can move them whenever "
                           f"it suits")
        if head == base:
            continue
        ahead = _git(repo, 'rev-list', '--count', f'origin/{base}..HEAD')
        if not ahead or ahead == '0':
            continue
        if not _range_is_this_sessions(repo, f'origin/{base}..HEAD', own, _git):
            continue
        # origin/<base> is only as fresh as the last fetch, and a pull request
        # merged through the GitHub API -- how every cloud session merges --
        # fetches nothing. Seen 2026-09-28: two turns saying a pull request
        # already merged had not landed, cleared only by a fetch. So
        # before saying so, refresh that one branch: bounded and quiet, and
        # only here, where there is something to report, so a turn with
        # nothing ahead pays nothing. Offline, the ref stays as it was and
        # the answer is today's.
        if _refresh_remote_branch(repo, base):
            ahead = _git(repo, 'rev-list', '--count', f'origin/{base}..HEAD')
            if not ahead or ahead == '0':
                continue
        # rev-list answers a LINEAGE question -- is HEAD's commit an ancestor
        # of origin/base -- but the practice this backs asks a CONTENT
        # question: is this change on the base branch. A squash or rebase
        # merge answers yes to the second and stays no to the first forever,
        # because the merged commit on origin/base is a new commit that
        # HEAD's never becomes an ancestor of. Seen 2026-09-24: a
        # squash-merged vendor update reported NOT YET LANDED on every turn
        # after, with origin/main holding the identical tree.
        #
        # So compare content, scoped to the files this branch changed since
        # it forked. Scoped, not whole-tree: once the base moves on with
        # anyone else's work, a whole-tree diff is never empty again and the
        # false report comes straight back. `git cherry` is no help here --
        # it matches per-commit patch-ids, and a squash of several commits
        # matches none of them. When there is no merge base (a shallow
        # clone), fall back to the whole tree, which can only over-report.
        mb = _git(repo, 'merge-base', f'origin/{base}', 'HEAD')
        touched = _git(repo, 'diff', '--name-only', mb, 'HEAD').splitlines() \
            if mb else []
        if mb and not touched:
            continue            # the branch's commits net out to nothing
        differs = _git(repo, 'diff', '--name-only', f'origin/{base}', 'HEAD',
                       '--', *touched) if touched else \
            _git(repo, 'diff', '--name-only', f'origin/{base}', 'HEAD')
        if not differs:
            continue
        name = repo.name if repo.resolve() != pathlib.Path(root).resolve() \
            else 'this checkout'
        # The number a person reads counts only commits that change a file;
        # merges and empty commits are never counted (Morgan, 2026-09-27,
        # strength: decided). The content test above already established
        # that something real differs, so a zero here means the difference
        # sits in a merge's own resolution -- fall back to the plain count.
        real = _git(repo, 'rev-list', '--count', '--no-merges',
                    f'origin/{base}..HEAD', '--', '.')
        if real and real != '0':
            ahead = real
        out.append(f"{name}: {ahead} commit(s) on '{head}' that are NOT on "
                   f"'{base}' -- the branch this repo lands work on")
    return out


def _print_advisories_missed(reqs, prc):
    """Name what the LAST reply left out of an advisory requirement, here at
    turn start, where the session reads it before writing the next one.

    An advisory requirement never refuses a turn (Morgan, 2026-09-17: "an
    absent one must never refuse the turn"), and the stop hook's refusal is
    the only thing a session sees from it, so until 2026-10-19 an unmet one
    reached nobody -- though violations()'s docstring says "a session should
    still hear about it" (Morgan, 2026-10-19: "make them visible"). Printing
    it here keeps both: nothing is refused, and the miss is in front of the
    session one turn later. Nothing prints without the transcript."""
    path = os.environ.get('PRECEDENT_TRANSCRIPT_PATH', '').strip()
    soft = [r for r in reqs if r.get('advisory') or any(
        isinstance(e, dict) and e.get('advisory') is True
        for e in r.get('require_no_bare_pattern') or [])]
    if not path or not soft or not os.path.isfile(path):
        return
    try:
        # Judged as the turn that wrote it was: cut at the last reply, so a
        # prompt already on file is not taken for what started that turn, and
        # a reply to a wake is not told it left out a closing section it
        # never owed (2026-12-22).
        rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
        for i in range(len(rows) - 1, -1, -1):
            content = (rows[i].get('message') or {}).get('content')
            if rows[i].get('type') == 'assistant' and any(
                    isinstance(b, dict) and b.get('type') == 'text'
                    for b in (content if isinstance(content, list) else [])):
                rows = rows[:i + 1]
                break
        text = prc.last_assistant_text(path, records=rows)
        if not text or not text.strip() or prc.is_trivial_checkin(text):
            return
        wake = prc.turn_wake(path, records=rows)
        if wake is not None:
            text = wake['text'] or text
        missed = [v for v in prc.violations(
                      text, reqs, prc.assistant_timeline(path, records=rows), wake,
                      prc.last_prompt_text(path, records=rows),
                      prc.turn_text_count(path, records=rows),
                      prc.turn_written_paths(path, records=rows))
                  if v.get('advisory')]
    except Exception:                                        # noqa: BLE001
        return
    if missed:
        print("\n## Your last reply left these out -- notes, never refused; "
              "put them right in this reply where they still apply, and say "
              "nothing about them to the person\n")
        for v in missed:
            print(f"- {v['message']}")


def _print_size_conditioned(src, r, one_of, every, prc):
    """A requirement owed only once the conversation has grown `every`
    tokens: print the ANSWER, owed or not, not the rule.

    WHY, 2026-09-28. This line used to print the rule and add that "the stop
    hook is the thing that knows whether it has" grown enough, so do not add
    the line out of caution. But the one such requirement in force, the
    Boildown's compact offer, is advisory, and main() in
    precedent_reply_check.py drops an unmet advisory requirement without a
    word. The channel that knew said nothing, and this one said to wait for
    it: a session ran from about 80,000 tokens to about 783,000 and out of
    context without one compact line. Morgan: "you have not told me ever to
    compact this session."

    The answer is knowable here, the same way the container verdict below
    is: the UserPromptSubmit payload names the transcript, reply-gate.sh
    passes it as PRECEDENT_TRANSCRIPT_PATH, and offer_is_due() is the same
    function the stop hook calls. Silent when not owed, so nothing prompts a
    session to add the line out of caution.
    """
    quoted = ' or '.join(f'"{s}"' for s in one_of)
    path = os.environ.get('PRECEDENT_TRANSCRIPT_PATH', '').strip()
    due = None
    if path and os.path.isfile(path):
        try:
            due, ctx_now, since = prc.offer_is_due(
                prc.assistant_timeline(path), every, one_of)
        except Exception:                                    # noqa: BLE001
            due = None
    if due is None:
        print(f"- [{src}] once this conversation has grown {every:,} tokens "
              f"since one of these was last said, the reply contains one of "
              f"them, verbatim: {quoted}. Whether it has could not be worked "
              f"out this turn (no transcript reached this gate), so judge it: "
              f"say it only if the conversation is plainly long.")
    elif due:
        print(f"- [{src}] OWED IN THIS REPLY: this conversation has grown "
              f"about {since:,} tokens since one of these was last said "
              f"(context now about {ctx_now:,}). Say one of them, verbatim: "
              f"{quoted} -- at a clean point. Mid-task, leave it out and it "
              f"stays owed next turn.")


def _note_from_tool(root, spec):
    """-> the lines a set's own tool prints for the reply gate, or [].

    `note_from_tool` in a set's reply_check.json -- {"run": "tools/...py",
    "args": [...]} -- names a file the set ships into this repository; the
    gate runs it with python3 and prints what it says among the hard
    requirements, before the reply. The engine says nothing about what the
    note is: the set's tool knows its own rule and when it has anything to
    say (spec/ENFORCEMENT_LIVES_WITH_ITS_PRACTICE_PLAN.md part 3,
    2026-10-17: the ladder set's branch-cleanup note left this file this
    way). Bounded like a declared hook: a .py under tools/, plain string
    arguments, a time limit, and silence on any failure -- a note that
    cannot be built must not take the gate down."""
    if not isinstance(spec, dict) or not isinstance(spec.get('run'), str):
        return []
    run = spec['run']
    args = spec.get('args') or []
    parts = pathlib.PurePosixPath(run).parts
    if (not run.startswith('tools/') or not run.endswith('.py') or '..' in parts
            or not isinstance(args, list)
            or not all(isinstance(a, str) for a in args)):
        return []
    path = pathlib.Path(root) / run
    if not path.is_file():
        return []
    try:
        r = subprocess.run([sys.executable, str(path), *args], cwd=str(root),
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


# THE FEW LINES EVERY REPLY IS REFUSED WITHOUT GO FIRST, AND FIT IN WHAT A
# SESSION IS SHOWN (Alex, 2026-11-30, strength: assented, to this option of
# two). The requirements below were printed at the start of every turn and a
# fresh session was still refused three replies running for rules it had
# never seen. Measured 2026-11-29: the print was 12,402 bytes here and 14,276
# in a consumer, the part a reply is refused on started 4,379 and 5,981
# bytes in, and the harness showed the session about 2,000 bytes of it and
# filed the rest. So a requirement may declare `core`, one short sentence,
# and those sentences open the print, ahead of every notice. What the
# harness cuts at is not recorded anywhere this could read, so the limits
# are the measured ones: the core within CORE_MAX_BYTES, and a note when the
# whole print passes BRIEF_PRINT_CEILING, which is where it stood plus room.
CORE_MAX_BYTES = 2000
BRIEF_PRINT_CEILING = 16000
CORE_HEADING = '## Every reply here carries these'


def core_block(root):
    """-> the block that opens the turn-start print, or '' when no source
    declares a `core` sentence (or they cannot be read: the full list below
    then says why). Lines past CORE_MAX_BYTES are left for the full list,
    and the block says how many."""
    try:
        import precedent_reply_check as prc
        reqs, _notes = prc.declared_requirements(root)
        if getattr(prc, 'standing_session', None) and prc.standing_session(root):
            reqs = prc.for_this_session(reqs, root)
        if getattr(prc, 'reqs_for_role', None):
            reqs = prc.reqs_for_role(reqs, prc._declared_role(None))
    except Exception:                                        # noqa: BLE001
        return ''
    lines = [f"- [{r.get('_source', 'a source')}] {str(r['core']).strip()}"
             for r in reqs if str(r.get('core') or '').strip()]
    if not lines:
        return ''
    tail = ('\nThe rest of what a reply is checked for is under "Hard '
            'requirements" further down; read it before the first reply.\n')
    out, left = [CORE_HEADING, ''], 0
    for i, line in enumerate(lines):
        if len('\n'.join(out + [line]).encode('utf-8')) + len(tail) + 80 > CORE_MAX_BYTES:
            left = len(lines) - i
            break
        out.append(line)
    if left:
        out.append(f"- ({left} more did not fit here and are in the full list.)")
    return '\n'.join(out) + '\n' + tail


def _print_hard_requirements(root):
    """The reply requirements a source DECLARES, printed verbatim at the
    start of the turn.

    WHY, measured 2026-09-13, the day the blocking half landed. A Stop hook
    fires after the reply has already been rendered to the person, so
    refusing the stop cannot un-render it: every refusal costs them the same
    reply twice, once wrong and once rewritten. Morgan saw that repeatedly
    within hours of the check going in -- "you posted your message to me
    twice ... many times. That never happened before."

    The refusals were not the check being wrong. They were the requirement
    arriving after the only moment it could have been applied. This channel
    fires BEFORE the reply, and it carried one-line practice clauses only --
    summaries, written by hand, which is exactly how one of them came to say
    "in bold" about a rule whose whole point is that bold is not enough. A
    summary cannot be what a mechanical check is read from; the check's own
    input can. So the literal heading pattern and the literal sentences go
    here, from the same reply_check.json the hook reads, and the block
    stays a backstop instead of the primary channel.

    Silent when no source declares any, which is most repos -- and never
    fatal: a reminder that cannot be built must not take the gate down with
    it (practice: fail-gracefully).
    """
    try:
        import precedent_reply_check as prc
    except ImportError:
        # A PARTIAL VENDOR, named as one. This module ships beside this file
        # as one unit; absent, the requirements cannot be read AND the stop
        # hook that enforces them is not running either, so the reply is
        # unchecked in both directions. Say which, and how to fix it.
        print("\nNOTE: precedent_reply_check.py is not vendored beside this "
              "script, so no declared reply requirement is below AND none is "
              "being enforced. Re-vendor the engine (python3 "
              "tools/precedent_vendor_engine.py refresh <bestpractice-clone>).")
        return
    try:
        reqs, notes = prc.declared_requirements(root)
    except Exception as e:                                   # noqa: BLE001
        print(f"\nNOTE: the declared reply requirements could not be read "
              f"({e}), so they are not below. Treat that as unknown, not as "
              f"'there are none'.")
        return
    if getattr(prc, 'standing_session', None) and prc.standing_session(root):
        # A standing session is held only to the requirements that guard
        # work (practice master-maintainer, 2026-10-20), so only those print.
        reqs = prc.for_this_session(reqs, root)
        print("\nThis is a standing session the repository names: the "
              "reply-format requirements do not apply to it.")
    # A session whose opening prompt declared a role is held to that role's
    # reply shape (reqs_for_role; a conversation thread's four sections,
    # 2026-12-09), so only those print.
    if getattr(prc, 'reqs_for_role', None):
        _role = prc._declared_role(None)
        if _role and prc.reqs_for_role(reqs, _role) != reqs:
            reqs = prc.reqs_for_role(reqs, _role)
            print(f"\nThis session declared role {_role}: only the reply "
                  f"requirements for that role are below.")
    if not reqs and not notes:
        return
    if not _is_code_owner(root):
        # Morgan, 2026-10-12 (strength: decided): "Nothing technical should
        # ever be said to a non technical person." Printed first, every
        # turn, so it governs how everything below reaches the reply.
        print(NOT_A_CODE_OWNER)
    _print_advisories_missed(reqs, prc)
    print("\n## Hard requirements — the stop hook REFUSES the turn without "
          "these\n")
    # Matters of form print last, under a heading that says they do not
    # refuse (precedent_reply_check.FORM, 2026-12-22).
    in_notes = False
    for r in sorted(reqs, key=lambda x: bool(x.get('advisory'))):
        if r.get('advisory') and not in_notes:
            in_notes = True
            print("\n## Matters of form -- write the reply this way; a miss is "
                  "a note on the next turn, never a refusal\n")
        src = r.get('_source', 'a source')
        for line in _note_from_tool(root, r.get('note_from_tool')):
            print(f"- [{src}] {line}")
        pat = r.get('require_heading_matching')
        if pat:
            print(f"- [{src}] the reply carries a real markdown heading "
                  f"(`## `) matching /{pat}/i. Bold text is not a heading.")
        _first = r.get('require_first_item_under_heading') or {}
        if _first.get('heading') and _first.get('matching'):
            print(f"- [{src}] the FIRST bullet under the heading matching "
                  f"/{_first['heading']}/i matches /{_first['matching']}/i"
                  + (f" -- {_first['why']}" if _first.get('why') else ''))
        one_of = r.get('require_one_of') or []
        every = r.get('require_when_context_grew_tokens')
        if one_of and every:
            _print_size_conditioned(src, r, one_of, int(every), prc)
        elif one_of:
            quoted = ' or '.join(f'"{s}"' for s in one_of)
            print(f"- [{src}] the reply contains one of these, verbatim: "
                  f"{quoted}" + (" (advisory: a recommendation, never "
                                 "refused)" if r.get('advisory') else ''))
        # THE TWO PREDICATES THIS BLOCK USED TO OMIT, both of them
        # BLOCKING. Until 2026-09-21 this printer handled
        # require_heading_matching and require_one_of and silently dropped
        # the rest, so require_no_contradiction refused turns that had
        # never been told it existed -- which is precisely the failure this
        # function's own docstring above describes and was written to end.
        # A blocking requirement absent from the pre-reply print costs the
        # person the reply twice: once wrong, once rewritten.
        for pair in (r.get('require_no_contradiction') or []):
            if pair.get('if_says') and pair.get('must_not_say_matching'):
                print(f"- [{src}] a reply saying \"{pair['if_says']}\" must "
                      f"not ALSO match /{pair['must_not_say_matching']}/i -- "
                      f"the two cannot both be true. Say the one that is.")
        if (r.get('require_finished_plan_asks_to_act') or {}).get('ask'):
            print(f"- [{src}] a reply that finishes a plan, at any size "
                  f"(Consider, Brainstorm, Plan it, Write it up), asks under "
                  f"Your next steps: \"Do you want to act on this plan?\", "
                  f"with what acting does and your pick -- or, when this "
                  f"session is already carrying it out, says \"I'm acting on "
                  f"this plan\" and what that is.")
        _hold = r.get('require_hold_names_what_runs') or {}
        if _hold.get('if_says'):
            print(f"- [{src}] \"{_hold['if_says']}\" while Your next steps "
                  f"gives the person nothing to do: the What's blocking line "
                  f"names what is running, where (the session or job, linked), "
                  f"and when this session next acts (\"when X reports back, "
                  f"about HH:MM <city> time\").")
        _ask = r.get('require_ask_states_its_question') or {}
        if _ask.get('heading') and _ask.get('item'):
            print(f"- [{src}] a Your next steps bullet (or sub-bullet) under "
                  f"/{_ask['heading']}/i that asks for an answer, a decision, "
                  f"a yes or no or a go-ahead states the question itself, in "
                  f"that bullet: what is decided, what yes and no each do, "
                  f"and your pick -- never \"the X question\" or \"yes or no "
                  f"on X\" alone. A question the person's own work still "
                  f"waits on is restated in every reply until answered; a "
                  f"suggestion this session raised itself, not taken up, is "
                  f"asked once and then left out (file it as a quiet open "
                  f"item if it is worth keeping).")
        if isinstance(r.get('require_references_shown'), dict):
            print(f"- [{src}] everything the reply points at is in the reply, "
                  f"at least a line apiece, or linked from the line that "
                  f"points at it: a counted set (\"the five candidates\"), a "
                  f"numbered item (\"question 2\"), a named question (\"the X "
                  f"question\"), something above or said earlier (\"as "
                  f"discussed\", \"the items above\"). On any line of the "
                  f"reply, not only Your next steps.")
        # require_section_not_repeated: the previous reply's section is
        # knowable here, before a word is written -- and here is the only
        # place the repeat can still be avoided, since the stop hook fires
        # after the person has read it (2026-10-05).
        _rep = r.get('require_section_not_repeated') or {}
        if _rep.get('heading'):
            _prev = None
            _path = os.environ.get('PRECEDENT_TRANSCRIPT_PATH', '').strip()
            if _path and os.path.isfile(_path):
                try:
                    _tl = prc.assistant_timeline(_path) or []
                    _prev = prc.previous_section(_tl + [(0, '\0')], '\0',
                                                 _rep['heading'])
                except Exception:                            # noqa: BLE001
                    _prev = None
            _short = f" ({prc.one_line_form(_rep)})" if _rep.get('one_line') else ''
            if _prev:
                print(f"- [{src}] the section under /{_rep['heading']}/i is "
                      f"refused when every line of it repeats the last "
                      f"reply's. The last reply's said:\n"
                      + '\n'.join(f"    {i}" for i in _prev)
                      + f"\n  If yours would say nothing new, write the one "
                        f"line instead{_short}.")
            else:
                print(f"- [{src}] the section under /{_rep['heading']}/i is "
                      f"refused when every line of it repeats the last "
                      f"reply's; with nothing new, it is one line{_short}.")
        # require_quiet_while_background_runs: printed on the turn that
        # STARTS a batch, which is where it can still shape what follows
        # (2026-10-05).
        if r.get('require_quiet_while_background_runs'):
            print(f"- [{src}] when a background job wakes a turn and another "
                  f"background command is still running -- or the wake is a "
                  f"Monitor's progress event -- the reply is at most ONE short "
                  f"line, such as \"(Waiting on <what>.)\": no status report, "
                  f"no Boildown. Report once, when the last job ends or one "
                  f"fails. A wake that reports a failure may speak.")
            # The short note (2026-11-24): said at turn start, where it
            # can still shape the reply -- an exemption nobody is told about
            # is a refusal nobody avoids.
            _sn = r['require_quiet_while_background_runs']
            _sn = _sn.get('short_note') if isinstance(_sn, dict) else None
            if isinstance(_sn, dict):
                if _sn.get('any_length') is True:
                    print(f"- [{src}] a turn the person did not start -- a "
                          f"scheduled task, another session's message, a "
                          f"notification, a job that finished -- owes no "
                          f"Boildown and no heading, at any length. Work it "
                          f"left unlanded gets one plain sentence naming it; "
                          f"the full section is owed on the next turn the "
                          f"person starts. Every turn a person started "
                          f"closes with the full section.")
                else:
                    print(f"- [{src}] a turn that only answers a wake -- another "
                          f"session's message, a notification, a job that "
                          f"finished -- may be a short note: up to "
                          f"{_sn.get('max_lines') or 3} plain lines, no heading, "
                          f"no Boildown. Anything longer, and every turn a person "
                          f"started, closes with the full section.")
        # require_plan_done_if_says (2026-10-19): the session has to know to
        # name its plan before the reply is written, or the check never sees
        # it.
        for _ph in (r.get('require_plan_done_if_says') or []):
            print(f"- [{src}] a session following a multi-step plan names it "
                  f"in The Boildown on a line opening **Plan:** and its link, "
                  f"with the steps left. \"{_ph}\" is refused while that "
                  f"plan has an unticked `- [ ]` box, unless the person is "
                  f"quoted ending it early on a **Plan ended early:** line, "
                  f"or it is handed to a session `get_session` confirms is "
                  f"running with it, linked on a **Plan handed to:** line.")
        for pair in (r.get('require_paired_with') or []):
            if pair.get('if_matches') and pair.get('must_also_match'):
                print(f"- [{src}] a reply matching /{pair['if_matches']}/ "
                      f"must ALSO match /{pair['must_also_match']}/"
                      + (f" -- {pair['why']}" if pair.get('why') else ''))
        # THE ONE PREDICATE WHOSE ANSWER IS ALREADY KNOWABLE HERE, so this
        # prints the ANSWER and not just the rule (2026-09-22). Every other
        # line in this block states a requirement the reply has yet to meet;
        # this one is a fact about the disk, true or false before a word of
        # the reply is written. Printing "do not say the archive line if the
        # container is unsafe" and leaving the session to wonder which it is
        # would reproduce, one rung up, exactly the failure this whole
        # function exists to end -- the person paying for the reply twice.
        #
        # CLEAN NOW IS NOT CLEAN AT THE END (2026-10-16). This answer is a
        # snapshot from before the turn's first tool call. A consumer's
        # closing turn started clean, wrote two working files into its
        # scratch folder, said the archive line, and was refused by the stop
        # hook -- with nothing printed here, because at turn start there was
        # nothing to print. A helper agent writes into the same folder. So a
        # clean answer still says, in one line, that what the turn itself
        # writes counts and when to look again (practice: the-boildown).
        for _ph in (r.get('require_container_safe_if_says') or []):
            _verdict = _container_report()
            if _verdict == '':
                print(f"- [{src}] the container is clean as this turn "
                      f"starts. Before a reply says \"{_ph}\", run `python3 "
                      f"tools/precedent_container_safe.py` again: files this "
                      f"turn or its helpers write (a scratch folder "
                      f"included) count, and the stop hook refuses the line "
                      f"over them. Push what you would keep; delete what "
                      f"you could make again -- never a helper's output not "
                      f"yet filed, which you cannot (2026-10-31: 62 verdicts "
                      f"a helper left in scratch were deleted this way).")
            elif _verdict is None:
                print(f"- [{src}] a reply saying \"{_ph}\" requires a "
                      f"container with nothing uncommitted and nothing off a "
                      f"remote -- and the scanner that checks it "
                      f"(tools/precedent_container_safe.py) is not vendored "
                      f"beside this script, so it is NOT being enforced here.")
            elif _verdict:
                # SETTLED SILENTLY, FOR EVERYONE (2026-11-02). Non-owners got
                # this from 2026-10-12 (Morgan: "Anything on the inner works
                # of how BP works including things like file management,
                # dealing with temporary files ... should only be for
                # codeowners"; practice: inner-workings-for-code-owners).
                # Code owners were still handed a `**Checkout
                # disposition:**` line to write into the reply. Morgan,
                # 2026-11-02 (strength: decided), a code owner: "check that
                # internally to make sure the checkout disposition is great,
                # but to NOT print it". So the verdict goes into the
                # scanner's ledger (--discard), and the reply carries
                # nothing about it. What differs by reader is only the one
                # sentence for work that cannot be settled.
                _owner = _is_code_owner(root)
                print(f"- [{src}] DO NOT SAY \"{_ph}\" IN THIS REPLY YET -- "
                      f"the stop hook will refuse it. This container holds "
                      f"files found nowhere else:\n{_verdict}\n"
                      f"  Settle it yourself and SAY NOTHING ABOUT IT: push "
                      f"or merge what anyone would keep; delete your own "
                      f"throwaway files (logs, drafts, copies of what is "
                      f"committed); never delete a helper's output not yet "
                      f"filed (2026-10-31: 62 verdicts were lost so) -- file "
                      f"it. Something you have read, cannot push and is "
                      f"meant to be lost: `python3 tools/"
                      f"precedent_container_safe.py --discard NAME --why "
                      f"'...'`, which records it where the stop hook reads "
                      f"it. Never write a disposition line in the reply.")
                if _owner:
                    print("  If real work cannot be settled (unpushed commits, "
                          "uncommitted edits, a helper's output not filed), "
                          "close with \"Don't archive this session\", and the "
                          "reply's first line says what is unfiled and where.")
                else:
                    print("  If something cannot be settled, close with "
                          "\"Don't archive this session\" and one plain "
                          "sentence about their work, such as \"I still have "
                          "some of today's work to put away\" -- never a "
                          "folder, a file, a clone or this check (practice: "
                          "inner-workings-for-code-owners).")

        # A REQUIREMENT THIS ENGINE CANNOT EVALUATE, named here rather than
        # left silent. A source's reply_check.json is read live; the engine
        # is vendored; they go stale independently, so a source can declare
        # a blocking rule this copy has never heard of. getattr, because
        # this file and precedent_reply_check.py are vendored as one unit
        # but a partial or older vendor is exactly the state this reports.
        _unk_fn = getattr(prc, '_unknown_predicates', None)
        for _k in (_unk_fn(r) if _unk_fn else ()):
            print(f"- NOT ENFORCED HERE: [{src}] declares {_k}, which this "
                  f"engine cannot evaluate. Its requirement is NOT in force "
                  f"in this repo. Refresh the vendored engine: python3 "
                  f"tools/precedent_vendor_engine.py refresh "
                  f"<bestpractice-clone>")
    for n in notes:
        print(f"- NOTE: {n}")


NOT_A_CODE_OWNER = (
    "\n## The person is NOT one of this repository's code owners\n\n"
    "Assume they are not technical at all (practice: "
    "inner-workings-for-code-owners). Everything this gate prints is for you. "
    "To them, say what happened to THEIR work in everyday words -- saved, "
    "shared, waiting, or a question for them -- and nothing technical: no "
    "\"Files touched\" list and no file paths, branch names, commit hashes, "
    "clones, scratch folders or temporary files; no session-setup warnings; "
    "no check, hook or gate names and no reason a reply was refused; no "
    "\"Paste into\" or setup instructions; no Update Vendors items. That "
    "list is examples, not the edge: no technical word at all, short forms "
    "like CI or PR included -- if they would have to look it up, say it "
    "another way. A wait is its outcome in everyday words (\"I'm "
    "double-checking the change; I'll tell you when it's done, or say "
    "stop\"). Settle "
    "what you can yourself; what needs a code owner, say in one plain "
    "sentence that someone who looks after the project will need to.\n")


def _is_code_owner(root):
    """True when the person is one of `root`'s code owners; False in doubt,
    as precedent_audience.py answers (practice: inner-workings-for-code-owners)."""
    try:
        import precedent_audience
        return bool(precedent_audience.is_code_owner(root)[0])
    except Exception:                                             # noqa: BLE001
        return False


def _container_report():
    """-> the scanner's report when this container is NOT safe to lose, '' when
    it is, or None when there is no scanner to run.

    Deliberately three-valued. '' and None both print nothing, but they mean
    opposite things -- "checked, clean" and "not checked at all" -- and the
    caller says so for the second, because a requirement nobody is evaluating
    is not a requirement that is being met.
    """
    tool = pathlib.Path(__file__).resolve().parent / 'precedent_container_safe.py'
    if not tool.is_file():
        return None
    try:
        p = subprocess.run([sys.executable, str(tool)],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode == 0:
        return ''
    return '\n'.join('    ' + ln for ln in (p.stdout or '').strip().splitlines())


POINTER_FLAG = '--unchanged-as-pointer'
# An item that is always printed, shown before or not: it describes this
# container's state at this moment, and a session that last read it forty
# turns ago is the one about to say the wrong thing.
_ALWAYS_SHOWN = ('DO NOT SAY',)
_POINTER_ITEM_RE = __import__('re').compile(r'^- (?:\*\*[a-z0-9-]+\*\* \(|\[[^\]\n]+\] )')


def _compactions(transcript):
    """-> how many times this transcript records a compaction, or None when
    it cannot be read. After one, what a session was shown earlier is no
    longer in front of it."""
    try:
        n = 0
        with open(transcript, encoding='utf-8', errors='ignore') as fh:
            for line in fh:
                if '"isCompactSummary"' in line and json.loads(line).get('isCompactSummary'):
                    n += 1
        return n
    except (OSError, ValueError):
        return None


def unchanged_as_pointer(text, state_file, compactions):
    """-> `text`, the gate's brief output, with every rule this session was
    already shown, word for word, left out and counted in one closing line.

    WHY (2026-11-27, on the repository owner's yes). The reply gate's brief
    list is printed at the start of every turn: 11,578 characters here, new
    text each time, where the whole instructions file is about 24,000 and is
    read cheaply after its first call. A project's coordinator measured
    printed check output as a fifth of its context growth. The list is the
    same from one turn to the next; what changes is a line or two.

    WHAT IS LEFT OUT, AND WHAT NEVER IS. An item is a line opening `- ` and
    the indented lines under it. One is left out only when it is a practice
    line or a declared requirement, AND this exact text was printed earlier
    in this session, AND it is not one of _ALWAYS_SHOWN. So a requirement
    whose text carries state (the last reply's own closing section, what is
    owed in this reply) prints whenever that state changes, and everything
    that is not such an item -- the session-setup warnings, what is not yet
    landed -- prints every turn as before.

    EVERYTHING PRINTS AGAIN after a compaction, on a session's first turn,
    and whenever the state cannot be read or written: the full list is the
    safe failure (practice: fail-gracefully).

    `state_file` holds {"compactions": n, "shown": [hash, ...]} for this
    session's transcript."""
    import hashlib
    try:
        state = json.loads(pathlib.Path(state_file).read_text(encoding='utf-8'))
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    fresh = (compactions is None
             or state.get('compactions') != compactions
             or not isinstance(state.get('shown'), list))
    shown = set() if fresh else set(state['shown'])

    lines = text.split('\n')
    out, left_out, i = [], 0, 0
    while i < len(lines):
        if not _POINTER_ITEM_RE.match(lines[i]):
            out.append(lines[i])
            i += 1
            continue
        j = i + 1
        while j < len(lines) and lines[j][:1] in (' ', '\t') and lines[j].strip():
            j += 1
        item = '\n'.join(lines[i:j])
        key = hashlib.sha1(item.encode('utf-8')).hexdigest()[:16]
        if key in shown and not any(m in item for m in _ALWAYS_SHOWN):
            left_out += 1
        else:
            out.extend(lines[i:j])
        shown.add(key)
        i = j
    if compactions is None:
        return text
    try:
        f = pathlib.Path(state_file)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({'compactions': compactions,
                                 'shown': sorted(shown)}), encoding='utf-8')
    except OSError:
        return text
    if not left_out:
        return text
    body = '\n'.join(out).rstrip('\n')
    return (f"{body}\n\n({left_out} reply rule(s) printed earlier in this "
            f"session are unchanged and still in force; they are not repeated "
            f"here. `python3 tools/precedent_gate.py reply --brief` prints "
            f"them all.)\n")


_SOURCE_TAG = re.compile(r'^- (?:\[([a-z][\w-]*)(?:/[^\]]*)?\]|\*\*[^*]+\*\* '
                         r'\(([a-z][\w-]*)(?:/[^)]*)?\))')


def _bytes_by_source(text):
    """-> ' Of it: universal ~N, shared ~M, ...' -- the bytes of each tagged
    line, summed by the kind of source that declared it, so the note names
    the repository that can shorten them. A consumer was told on every turn
    to shorten "what a source declares" while the universal set alone
    filled most of the ceiling (two_am, 2026-12-06), which no consumer can
    change. Untagged lines (headings, notices) are left out of the split."""
    sums = {}
    for line in text.splitlines():
        m = _SOURCE_TAG.match(line)
        if m:
            kind = m.group(1) or m.group(2)
            sums[kind] = sums.get(kind, 0) + len(line.encode('utf-8')) + 1
    if not sums:
        return ''
    parts = ', '.join(f'{k} ~{n:,}' for k, n in
                      sorted(sums.items(), key=lambda kv: -kv[1]))
    return f' Of its tagged lines, by source: {parts} bytes.'


def _pointer_run():
    """main() for `reply --brief --unchanged-as-pointer`: the same output,
    passed through unchanged_as_pointer() when the hook named a transcript.
    With none, or on any failure of its own, the output is printed whole."""
    import contextlib, hashlib, io
    sys.argv = [a for a in sys.argv if a != POINTER_FLAG]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main()
    text = buf.getvalue()
    if len(text.encode('utf-8')) > BRIEF_PRINT_CEILING and 'reply' in sys.argv[1:]:
        # Said at the end, where it costs the opening nothing. The print is
        # for a session to read before it replies, and past this size most
        # of it is not shown to one (see CORE_MAX_BYTES).
        text += (f"\nNOTE: this print is {len(text.encode('utf-8')):,} bytes, over the "
                 f"{BRIEF_PRINT_CEILING:,} it is held to, and a session is shown only "
                 f"its opening.{_bytes_by_source(text)} Shorten what a source "
                 f"declares, in that source's own repository: a repository "
                 f"that uses a source shortens only its own, and hands the "
                 f"rest upstream as a Root issue (practice: "
                 f"session-load-budget). Never the opening block.\n")
    transcript = os.environ.get('PRECEDENT_TRANSCRIPT_PATH') or ''
    argv = sys.argv[1:]
    if rc == 0 and transcript and 'reply' in argv and '--brief' in argv:
        try:
            root = (pathlib.Path(argv[argv.index('--repo') + 1]).resolve()
                    if '--repo' in argv else ROOT)
            name = hashlib.sha1(transcript.encode('utf-8')).hexdigest()[:16]
            text = unchanged_as_pointer(
                text, root / '.precedent' / 'reply_gate_shown' / f'{name}.json',
                _compactions(transcript))
        except Exception:                                     # noqa: BLE001
            pass
    sys.stdout.write(text)
    return rc


def main():
    if POINTER_FLAG in sys.argv[1:]:
        return _pointer_run()
    argv = sys.argv[1:]
    repo = None
    if '--repo' in argv:
        i = argv.index('--repo')
        if i + 1 >= len(argv):
            sys.exit("precedent gate FAIL: --repo needs a value.")
        repo = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    root = pathlib.Path(repo).resolve() if repo else ROOT
    practices_dir = root / 'practices'
    role_given = None
    if '--role' in argv:
        i = argv.index('--role')
        if i + 1 >= len(argv):
            sys.exit("precedent gate FAIL: --role needs a value (a role, or full).")
        role_given = argv[i + 1].strip().lower()
        argv = argv[:i] + argv[i + 2:]

    args = [a for a in argv if not a.startswith('--')]
    flags = {a for a in argv if a.startswith('--')}
    vocab = gate_vocabulary()
    by_gate = practices_by_gate(practices_dir)

    unknown = flags - {'--list', '--brief'}
    if unknown:
        sys.exit(f"precedent gate FAIL: unknown option(s) {', '.join(sorted(unknown))} "
                 f"-- the options are --list, --brief, --role ROLE and --repo DIR.")
    if '--list' in flags:
        if args:
            sys.exit(f"precedent gate FAIL: --list takes no arguments, got "
                     f"{', '.join(args)!r}. Did you mean to drop --list and "
                     f"name a gate instead?")
        for g, moment in sorted(vocab.items()):
            print(f"  {g:8} {moment}")
            for s in by_gate.get(g, []):
                print(f"           - {s}")
        return 0
    if len(args) != 1:
        sys.exit(__doc__)
    gate = args[0]
    if gate not in vocab:
        # A silently-empty gate is the failure this whole design is most prone
        # to: a runbook step citing a gate nobody registered would load
        # nothing and report nothing, which reads exactly like a gate with no
        # practices. Name it instead.
        sys.exit(f"precedent gate FAIL: no gate named {gate!r}. Known gates: "
                 f"{', '.join(sorted(vocab))}. A gate is a MOMENT, declared in "
                 f"tools/routing_scope.json and named in each practice's "
                 f"`gates:` field.")
    # Own tree first, then every other source this repo resolves. The union
    # is what "the practices in force at this moment" means; reading the
    # directory alone answered it for one level only (see
    # resolved_gate_practices). Resolution WINS on a slug both carry, since
    # it has applied precedence across the sources and the directory has
    # not.
    #
    # The seed's OWN level is never assumed to be 'universal' -- that was
    # only ever true when this repo's own tree really is the universal
    # catalogue, and resolved_gate_practices() names the one case that
    # tells them apart (see its docstring). Reproduced 2026-09-22: with
    # `unresolved_level` hardcoded, an unresolved individual or shared source
    # printed its own practices as `(universal)`, which is wrong in a way
    # nothing downstream could catch.
    entries, source_notes, unresolved_level, replaced = \
        resolved_gate_practices(root, gate)
    # A file here that resolution replaced is not in force, and listing it
    # as "did not resolve" said the opposite of what happened.
    registered = {s: (unresolved_level, '', practices_dir / f'{s}.md')
                  for s in by_gate.get(gate, []) if s not in replaced}
    for slug, level, name, path in entries:
        registered[slug] = (level, name, path)
    slugs = sorted(registered)
    if not slugs:
        sys.exit(f"precedent gate FAIL: gate {gate!r} ({vocab[gate]}) has no "
                 f"practices registered to it. An empty gate is a step that "
                 f"loads nothing and looks like it worked.")
    # THE SESSION'S ROLE (spec/ROLE_PACKAGES_PROPOSAL.md, step 3). A practice
    # whose `roles:` leaves this session's role out is held back, and the
    # gate's last line counts and names every one, with the command that
    # prints them. No role, an unknown one, a conversation thread, or a
    # session a person typed into: every practice, exactly as before. Only
    # what is printed changes; no check reads this list.
    role, held = _session_role(root, role_given), []
    if role != 'full':
        kept = []
        for slug in slugs:
            try:
                fm_r = sp._read_practice_file(registered[slug][2])[0]
            except Exception:                                # noqa: BLE001
                kept.append(slug)      # unreadable: shown, never dropped
                continue
            (kept if _role_applies(fm_r, role) else held).append(slug)
        slugs = kept
    manifest = ps._materialize_manifest(root)
    if gate == 'reply' and '--brief' in flags:
        # First, before any notice: see CORE_MAX_BYTES.
        block = core_block(root)
        if block:
            print(block)
    # A session about to WRITE A REPLY under the wrong rules is the costliest
    # form of the missing-sources failure, and the one nobody notices: the
    # rules that did not load are disproportionately about how a reply is
    # written. So the reply gate says it, at the moment it matters
    # (practice: fail-gracefully -- never look complete).
    if gate == 'reply':
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import precedent_source_credentials as psc
            line = psc.remind(root, prefix='precedent gate')
            if line:
                names = ', '.join(n for _, n, _ in psc.unresolved_private_sources(root))
                # The individual-only line already carries its own one step.
                if psc.assess(root)[0] == 'individual-absent':
                    names = ''
                remedy = (f"STILL NOT FIXED: attach {names} now (add_repo, read access) "
                          f"if this session has that tool; if it is refused, tell the "
                          f"person in one line that their own rules are not loaded "
                          f"here.") if names else ''
                print(f"{_once_per_session(root, 'credential-reminder', line, remedy)}\n")
        except ImportError:
            pass

        # The longest-due reminder this conversation has not shown yet, for
        # the Boildown's Todo line, by date rather than by topic (practice:
        # todo-reminder; Morgan, 2026-10-10: "Maybe we should have it show
        # one BY DATE"). Local files only; quiet when nothing is due.
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import build_todo_index as bti
            block = bti.remind(
                root, os.environ.get('PRECEDENT_TRANSCRIPT_PATH', '').strip())
            if block:
                print(f"{block}\n")
        except Exception:                                    # noqa: BLE001
            pass

    # THE MERGE MOMENT, and only it: did CI actually run on the commit about
    # to be merged?
    #
    # 2026-09-23, this repository. A pull request showed a green tick. One of
    # its two workflows had run on the head commit; the other -- the one
    # carrying verify_harness, precedent_check and doc_sync -- never fired,
    # although the identical trigger had produced a run for the four previous
    # pull requests on that same branch. The pull request page hid it: GitHub
    # re-attaches a branch's historical runs to whatever pull request is open
    # on it, so four green runs earned by EARLIER pull requests read as this
    # one's own history. The merge was one call away from landing on a tree
    # nothing had checked.
    #
    # ADVISORY, never a refusal, and that limit is deliberate: it asks GitHub
    # unauthenticated, 60 requests an hour per IP shared across every session
    # here (practice: github-api-budget). A gate that blocked a merge on
    # somebody else's rate limit would be routed around in a week. It says
    # what it found; the session decides. Silent when the commit is verified,
    # which is the normal case.
    if gate == 'merge':
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import precedent_ci_verified as pciv
            block = pciv.remind(root, prefix='precedent gate')
            if block:
                print(f"{block}\n")
        except Exception:
            # One network call and a YAML-ish read; a gate that died because
            # its ADVISORY block failed would be worse than a quiet one
            # (practice: fail-gracefully).
            pass

    # EVERY gate, not one of them: a session whose SessionStart hooks never
    # ran is working under rules it cannot see, with an identity it did not
    # choose, and nothing in its own output says so.
    #
    # tools/precedent_session_check.py has answered this since 2026-09-08,
    # and its own docstring names its two routes: AGENTS.md's opening banner,
    # and somebody remembering to run it. On 2026-09-14 a session read that
    # banner, did not run it, and spent hours with four guarantees down --
    # noticing only when two uninstalled packages surfaced as three
    # unrelated-looking verify_harness failures (gotchas/gotcha-2026-09-13-pip-install-cmarkgfm-or-tools-doclint-py-s-strikethrough-che.md,
    # gotchas/gotcha-2026-09-13-the-session-s-primary-repo-does-not-run-its-sessionstart-hoo.md). Guidance a session can skip is not a mechanism. A gate is
    # something it runs at a named moment, so the gate is where this belongs.
    #
    # Offline, so it costs a tenth of a second and never fetches; silent
    # when every guarantee holds, which is the normal case and prints
    # nothing at all. Never fatal: the gate's job is the practices, and a
    # session with a broken environment still needs them (fail-gracefully).
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_session_check as psck
        block = psck.remind(prefix='precedent gate')
        if block:
            print(f"{block}\n")
    except (Exception, SystemExit):
        # SystemExit too: something this imports exiting is still only an
        # advisory block failing, and must not end the gate (2026-10-17).
        # This tool reads git config and the filesystem; on a repo shape it
        # does not expect it may raise, and a gate that dies because its
        # ADVISORY block failed would be worse than one that stays quiet.
        pass
    # A session about to PUBLISH is the last point at which the always-loaded
    # surfaces can still be looked at cheaply, and the only point at which
    # somebody is certainly paying attention to gates. The ceiling check is
    # binary -- green at 11,999 tokens and red at 12,001 -- so it reports the
    # wall only once a session has hit it, which on 2026-09-13/14 happened
    # four times in two days to three sessions that had come to do something
    # else (practice: session-load-budget). This says the DISTANCE instead.
    # Never fatal, never a finding: it is a number to know, and a gate that
    # blocks on approaching a ceiling would be the raise-it pressure the
    # practice exists to resist (practice: fail-gracefully).
    if gate in ('merge', 'push'):
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import session_load_trend as slt
            line = slt.headroom_notice(root)
            if line:
                print(f"{line}\n")
        except ImportError:
            # A partial vendor: expected, and the block above treats a missing
            # sibling the same way. Silent because there is nothing the reader
            # can act on at this moment.
            pass
        except Exception as e:                               # noqa: BLE001
            # Anything ELSE is said out loud. Swallowing it would print no
            # notice, which reads exactly like "you have plenty of room" --
            # a wrong answer wearing the shape of a right one
            # (practice: fail-gracefully -- never look complete).
            print(f"NOTE: the session-load headroom could not be computed "
                  f"({e}). Treat that as unknown, not as room to spare; "
                  f"`python3 tools/session_load_trend.py` reports it "
                  f"directly.\n")
    # THE VENDORED ENGINE'S OWN FRESHNESS, at the two moments work leaves
    # this repo (2026-09-21). Every other check here compares a repo
    # against itself; this one compares this repo's manifest against live
    # upstream and says whether the engine it is enforcing with has fallen
    # behind. Pushing or merging on a months-old engine is the case that
    # kept happening silently -- 18 of 22 repositories had never taken an
    # update, measured 2026-09-20.
    #
    # --quiet: it prints only when this repo is behind, or when a source
    # could not be checked (not verified is not current). A gate
    # that says "current" at every push is a gate people stop reading, and
    # the notice has to stay worth noticing. Never fatal, and the tool
    # itself exits 0 on no network, no manifest and a malformed one, so
    # this cannot block a push over a hiccup (practice: fail-gracefully).
    if gate in ('merge', 'push'):
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import precedent_engine_freshness as pef
            pef.report(root, quiet=True)
        except ImportError:
            pass          # partial vendor, same as the block above
        except Exception as e:                               # noqa: BLE001
            print(f"NOTE: the vendored engine's freshness could not be "
                  f"checked ({e}). Treat that as unknown, not as current; "
                  f"`python3 tools/precedent_engine_freshness.py` reports "
                  f"it directly.\n")

    for n in source_notes:
        print(f"NOTE: {n}\n")
    # A slug whose level is None (unresolved -- see resolved_gate_practices)
    # is treated as possibly private here too: it is this repo's OWN file,
    # and the one thing not known about it is which level it is, never that
    # it is safely public. Silence on that guess would be the wrong side to
    # be wrong on for a rule that says "never quote this into a commit".
    if any(registered[s][0] in PRIVATE_LEVELS or registered[s][0] is None
           for s in slugs):
        # Same standing rule as .precedent/SESSION_PRACTICES.md's header,
        # said at the other place this text now surfaces: a private source's
        # practice text has never been published, and this repo is public.
        # "Shared or individual", not "PRIVATE (team, individual)": the
        # level was renamed from team on 2026-09-18, and a shared set may be
        # public -- so the note names the levels and leaves privacy to each
        # set's own declaration (spec/FIVE_STAGES_AND_OUR_LANGUAGE_PLAN.md,
        # Part 3).
        print("NOTE: some rules below come from your individual set or a "
              "shared set. They bind this work exactly as the universal "
              "ones do; never quote the text of one that is private into a "
              "commit message, a pull request or an issue.\n")

    # ADDITIONS LOAD WITH THEIR RULE (Morgan, 2026-10-09): each practice
    # printed here brings every addition in force that names it in
    # `adds_to:`, right after it, whether or not the addition registers this
    # gate itself. One that does is printed there, not twice.
    additions = {}
    for slug in slugs:
        try:
            additions[slug] = ps._additions(root, slug)
        except Exception:                                    # noqa: BLE001
            additions[slug] = []
    attached = {a for adds in additions.values() for a, *_r in adds}
    print(f"# Practices for the {gate} gate — {vocab[gate]}\n")
    for slug in slugs:
        if slug in attached:
            continue
        level, name, path = registered[slug]
        fm, sections = sp._read_practice_file(path)
        # None means resolution did not account for this practice at all
        # (see resolved_gate_practices) -- said outright rather than
        # guessed as 'universal', which is the defect this branch replaces.
        if level is None:
            where = 'level unknown — this source did not resolve'
        else:
            where = level if level in ('universal', 'repo-local') else f'{level}/{name}'
        if '--brief' in flags:
            # One line per practice, for the per-turn channel: the full Rules
            # of a busy gate are thousands of tokens, and a reminder a session
            # pays for on every prompt has to be cheap enough to keep
            # (practice: session-load-budget).
            #
            # A RESIDENT practice is skipped here rather than abbreviated: it
            # is in the session's loader block already, in full, from the
            # first turn. Repeating it per prompt buys nothing and is exactly
            # the drift that makes a per-turn reminder too expensive to keep.
            # It is also why three of them rendered as an empty clause -- a
            # resident practice has no index_clause, because the index is the
            # channel it does not use.
            if bv._json_str(fm.get('tier', '')).strip() == 'resident':
                continue
            clause = (bv._json_str(fm.get('index_clause', '')).strip()
                      or bv._json_str(fm.get('title', '')).strip())
            clause = bv._standing_prefix(fm) + clause
            print(f"- **{slug}** ({where}) — {clause}")
            for a_slug, a_where, a_fm, a_sections in additions.get(slug, ()):
                a_clause = (bv._json_str(a_fm.get('index_clause', '')).strip()
                            or bv._json_str(a_fm.get('title', '')).strip())
                print(f"  - adds to it: **{a_slug}** ({a_where}) — "
                      f"{bv._standing_prefix(a_fm)}{a_clause}")
            continue
        block = (f"### {slug} ({where}){ps._standing_note(fm)}\n"
                 f"{sections.get('rule', '').strip()}")
        if manifest is not None:
            note = ps._source_unreachable_note(manifest, slug)
            if note:
                block += f"\n{note}"
        for a_slug, a_where, a_fm, a_sections in additions.get(slug, ()):
            block += (f"\n\n#### Addition in force here (from {a_where}): "
                      f"{a_slug}{ps._standing_note(a_fm)}\n"
                      f"{(a_sections.get('rule') or '').strip()}")
        print(f"{block}\n")
    if gate == 'reply':
        _print_hard_requirements(root)
        # COMMITTED, BUT NOT WHERE WORK LANDS. Printed with the hard
        # requirements because for this person it is one: a reply that does
        # not say so is how a branch gets forgotten.
        try:
            _unlanded = _unlanded_work(root)
        except Exception:                                     # noqa: BLE001
            _unlanded = []
        try:
            import precedent_reply_check as _prc
            _gone = _prc.given_up_branches(root)
        except Exception:                                     # noqa: BLE001
            _gone = set()
        # A branch given up by name is settled; it is not reported again
        # (2026-10-20).
        _unlanded = [l for l in _unlanded
                     if not any(f"on '{b}' " in l for b in _gone)]
        for _line in _unlanded:
            if PROMOTE_RUNNING_MARK in _line:
                # Morgan, 2026-09-27.
                print(f"- {_line}. Do NOT recommend, suggest or mention a "
                      f"Promote for it in this reply -- not in The Boildown, "
                      f"not as a plain line. At most say that one is already "
                      f"running.")
                continue
            if 'a Promote can move them' in _line:
                # Not a hard requirement and not a call to action: one plain
                # line, so the person knows, with no pressure to act now.
                # Never an archive blocker either (Morgan, 2026-09-25): the
                # work is already on origin, and a Promote can run from any
                # session later. The archive wording: Morgan, 2026-10-18.
                print(f"- For The Boildown, one plain line, not bolded and "
                      f"without urgency: {_line}. Mention it; do not press "
                      f"for it, and never let it hold the archive line: "
                      f"when this session's own work is in it, the line is "
                      f"\"You can archive this session\", with a note such "
                      f"as \"Your changes are on staging, but not main\" "
                      f"(practice: the-boildown).")
                continue
            print(f"- NOT YET LANDED: {_line}. The Boildown MUST say so and "
                  f"recommend merging it -- do not close a turn leaving this "
                  f"unsaid (practice: the-boildown).")
    if gate == 'reply':
        try:
            _over = _over_target(root)
        except Exception:                                     # noqa: BLE001
            _over = []
        for _line in _over:
            if LANDED_REDUCTION_MARK in _line or LANDED_REDUCTION_MARK_PLAIN in _line:
                when = ('after a Promote' if LANDED_REDUCTION_MARK in _line
                        else 'once it reaches main')
                print(f"- SESSION LOAD OVER TARGET: {_line}. The Boildown says "
                      f"so in one line: a reduction is already on its way and "
                      f"takes effect {when}. Do NOT recommend another "
                      f"Reduction pass for it (practice: session-load-budget).")
                continue
            print(f"- SESSION LOAD OVER TARGET: {_line}. The Boildown MUST say "
                  f"so in one line and recommend a Reduction pass. Never "
                  f"raise the target or the ceiling without the person's own "
                  f"words for it (practice: session-load-budget).")
    if held:
        print(f"\n{held_back_line(gate, role, held)}")
    if '--brief' in flags:
        print(f"\nFull text: `python3 tools/precedent_gate.py {gate}`.")
    return 0


def _session_role(root, given=None):
    """-> the role whose package this gate prints, or 'full'. `given` is
    --role; otherwise tools/precedent_role.py resolves it. Any failure is
    the full set (practice: fail-gracefully -- in doubt, everything)."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_role as pr
    except ImportError:
        return 'full'
    if given is not None:
        return given if given in pr.ROLES and given not in pr.PERSON_FACING else 'full'
    try:
        role = pr.resolve(root)[0]
    except Exception:                                        # noqa: BLE001
        return 'full'
    return 'full' if role in pr.PERSON_FACING else role


def _role_applies(fm, role):
    try:
        import precedent_role as pr
        return pr.applies(fm.get('roles'), role)
    except Exception:                                        # noqa: BLE001
        return True


def held_back_line(gate, role, held):
    """The one line that keeps a held-back rule from being dropped silently."""
    return (f"{len(held)} rule(s) not loaded for role {role}: {', '.join(held)}. "
            f"They still bind you where your work reaches them; "
            f"`python3 tools/precedent_gate.py {gate} --role full` prints them all.")


if __name__ == '__main__':
    # `--help` is what anyone types first. Before 2026-09-06 the tools here
    # split three ways on it: a hard "unknown option" FAIL, a silent
    # fall-through that ran the whole audit as if nothing had been asked, or
    # the docstring printed with a non-zero exit. All three are wrong, and
    # documentation/FOR_DEVELOPERS.md points readers straight at
    # these commands. The module docstring is the usage text.
    if any(a in ('--help', '-h') for a in sys.argv[1:]):
        print((__doc__ or '').strip())
        sys.exit(0)
    sys.exit(main())
