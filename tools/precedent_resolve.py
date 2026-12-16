#!/usr/bin/env python3
"""Resolves the universal, shared and individual sources into one set, by precedence

precedent_resolve.py — resolve the four sources into one set of practices
(PRACTICE_ENGINE_PLAN.md, "Source — Who a Practice Belongs To" and
"Precedence, and the One Case Where the Individual Does Not Win").

A practice's LEVEL is not a field. It is implied by which repository the file
lives in, "so it cannot drift from reality" — universal in Precedent, team in
one private repo per team, individual in one private repo per person,
repo-local in the consuming repo's own tree. This tool is what turns "up to
four repositories" into "the practices in force here".

WHO DECLARES WHICH SOURCE, AND WHY THAT SPLIT IS A PRIVACY BOUNDARY RATHER
THAN A CONVENIENCE.

  The CONSUMER REPO declares universal, its shared set, and its own repo-local
  set, in a tracked config file (precedent.json). Everyone working there
  gets those, and everyone working there can already read them.

  THE PERSON declares their own individual set in their USER-LEVEL config,
  outside any shared repo (~/.config/precedent/config.json, or wherever
  PRECEDENT_USER_CONFIG points). If a project repo named someone's individual
  set it would leak that set's existence and location to everyone on the
  team, and their sessions would try to fetch a repository they cannot read.

  So two people working in the same repo resolve DIFFERENT sets, each seeing
  their own personal practices and neither seeing the other's. That falls out
  of where the declaration lives; it is not a rule anyone has to remember.

PRECEDENCE is shared > repo-local > individual > universal, by slug (changed
2026-09-03 from the phase-3 individual > shared > universal order — see
spec/SOURCES.md for the reasoning). A team's rules bind everyone in it, so
they are the strongest -- closest to actual law for that group. Universal
covers every Precedent user in the world, so by design it is the lowest
common denominator and the weakest. An individual's own practices sit in
between: more binding than a rule meant for the whole world, less binding
than what a person's own team requires of them. Repo-local sits alongside
that same ladder, between individual and shared, since it speaks to the actual
working reality of one specific repo rather than a person's general style --
but nothing here is fixed forever: any practice at any level can still be
reordered relative to one slug via `overrides:`, or protected from every
level above it via `severity: blocking` (see below). This is a property of
the resolver, not a rule written down and hoped to be read.

THE ONE CASE PRECEDENCE ALONE DOES NOT DECIDE. A practice at any level below
the top of PRECEDENCE (currently: repo-local, individual, or universal) may
be marked `severity: blocking`, which means no source ranked above it can
override it by ordinary precedence -- only a same-level `overrides:` still
can. This is for the rare case where a lower-ranked practice must hold
regardless of what a higher-ranked source happens to say: a universal
information-leak guard a team must not be able to quietly turn off for
itself, say. This is the difference between a practice about HOW SOMETHING
IS DONE and one about WHAT MUST NEVER HAPPEN.

DEGRADING GRACEFULLY IS PART OF THE CONTRACT, not an error path. A fresh
cloud session with no persistent home directory has no local individual set.
When a declared source is missing, the resolver runs on what it has and SAYS
SO — it never silently pretends personal practices were applied. A missing
source is reported on stderr and in `--json` under "missing"; only a
malformed source, or two practices at the same level claiming one slug, is
fatal.

Run:
  python3 tools/precedent_resolve.py                 # resolve, human-readable
  python3 tools/precedent_resolve.py --json          # the resolved set as data
  python3 tools/precedent_resolve.py --repo DIR      # resolve for another repo
  python3 tools/precedent_resolve.py --explain SLUG  # how one slug resolved
  python3 tools/precedent_resolve.py --strict        # a missing source, or a
                                                      # deduplication pointing
                                                      # IN FORCE NOWHERE, is fatal
Exit: 0 on a resolved set, 1 on a conflict, a malformed source, --strict with
a source missing or a dangling deduplication, or the resident budget over cap.
"""
import json, os, pathlib, posixpath, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import split_practices as sp
import build_views as bv

REPO_CONFIG = 'precedent.json'
USER_CONFIG_ENV = 'PRECEDENT_USER_CONFIG'
DEFAULT_USER_CONFIG = pathlib.Path.home() / '.config' / 'precedent' / 'config.json'

# The project-committed path a session-start hook that bootstraps a
# privately-scoped individual source lives at, by convention (INSTALL.md
# step 9, spec/BOOTSTRAP_NEW_SOURCES.md, the
# individual-source-bootstrap.sh.template this repo ships). Fixed rather
# than configurable: the self-heal below has to find it without first
# resolving a config that might be exactly what's missing.
INDIVIDUAL_BOOTSTRAP_HOOK = '.claude/hooks/precedent-individual-bootstrap.sh'
# Set, to any value, to keep both self-heals below from running: neither
# the individual set's hook (which may ask GitHub whose a token is, clone a
# private set into $HOME and write a user config) nor the universal clone.
# precedent_bootstrap_source.py sets it for itself and every tool it runs,
# so bootstrapping a set reaches no network unless --network true asks it to
# (2026-10-17, very deep check: bootstrapping a SHARED set in a scratch home
# cloned the operator's private individual set into it).
NO_SELF_HEAL_ENV = 'PRECEDENT_NO_SELF_HEAL'

def _scratch_copy_of(repo_root):
    """-> the checkout `repo_root` was copied from, when its `origin` is
    another directory on this disk (a path or a file:// URL), else None.

    NO SELF-REPAIR BESIDE A SCRATCH COPY (2026-09-30). A test or tool that
    copies a checkout with `git clone <path>` and resolves from the copy --
    precedent-shared-repo-maintenance's trailer test does, to judge a clone
    that resolves no working-style set -- had the repairs below clone every
    declared source beside the copy, in /tmp, in a hosted session. The
    copy then resolved exactly what the test set out to exclude, and failed
    on an untouched branch. A checkout a person works in, attached or the
    project itself, has a remote for its origin; a copy of a checkout on
    this disk does not, and the sources it declares belong to the checkout
    it was copied from. The directory it sits in is not the test: the
    repairs' own tests run from temporary fixtures, and a copy made beside
    the real checkout is still a copy."""
    try:
        r = subprocess.run(['git', '-C', str(repo_root), 'remote', 'get-url',
                            'origin'], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    url = r.stdout.strip() if r.returncode == 0 else ''
    if url.startswith('file://'):
        url = url[len('file://'):]
    if not url or '://' in url or re.match(r'^[\w.-]+@[\w.-]+:', url):
        return None
    return url if pathlib.Path(url).expanduser().exists() else None


def _self_heal_individual_source(repo_root):
    """practice: session-bootstrap -- "config absent" and "no individual
    set" are not the same fact, and treating them as the same fact is
    exactly the bug two independent adopters hit (see
    tools/precedent_source_bootstrap.py's module docstring for the
    incident, and its 2026-09-06 correction for why THIS function -- not
    a retry loop inside the hook itself -- is the thing that actually
    closes it). A `SessionStart` hook runs entirely to completion before
    the agent's own turn starts, so on a genuinely fresh session it is
    GUARANTEED to run before `add_repo` can have been called even once --
    not a race it might win, one it structurally cannot. By the time
    anything calls this function, though, the agent's own turn (and its
    `add_repo` call, per the standing session-start instruction) has
    already happened -- so a single re-invocation of the project's hook,
    here, now has the access it needed the first time and should succeed
    on this one attempt.

    Deliberately narrow: only fires when (a) CLAUDE_CODE_REMOTE=true --
    this is specific to a hosted session's per-session git access, never a
    local machine's persistent $HOME -- and (b) the project actually ships
    the conventional hook. Never raises: a self-heal attempt that itself
    fails is exactly the "missing source" case this function was trying to
    avoid misreporting, not a new failure mode.

    Returns WHICH of those happened -- 'attempted', 'not-remote' or
    'no-hook' -- because the caller cannot otherwise tell a self-heal that
    ran and found nothing from one that never ran at all, and those are
    different answers to "do you have an individual set?" (2026-09-06: this
    returned None either way, and the difference was the whole reason a real
    rule went looked-for and not found.)"""
    if os.environ.get(NO_SELF_HEAL_ENV):
        return 'not-asked'
    if os.environ.get('CLAUDE_CODE_REMOTE') != 'true':
        return 'not-remote'
    if _scratch_copy_of(repo_root):
        return 'scratch-copy'
    # A config named on purpose OUTSIDE $HOME belongs to somebody other than
    # the person whose home the hook works in: the hook clones and syncs
    # under $HOME. Running it anyway reached past the named person to the
    # real one -- every test fixture that named a config of its own put this
    # machine's individual clone back on its pinned branch (2026-10-02,
    # found as a branch that kept moving mid-session). An absent config
    # named there is a definite "none", as on a local machine. A fixture
    # that moves $HOME with its config is still healed, in its own home.
    named = os.environ.get(USER_CONFIG_ENV)
    if named:
        home = pathlib.Path.home().resolve()
        where = pathlib.Path(named).expanduser().resolve()
        if where != home and home not in where.parents:
            return 'not-remote'
    hook = repo_root / INDIVIDUAL_BOOTSTRAP_HOOK
    if not hook.is_file():
        return 'no-hook'
    # The project dir is passed on because this runs from a shell tool call,
    # which carries no project-dir variable, and the bootstrap needs one to
    # find a clone the attach tool already put beside the project -- without
    # it, this self-heal is what cloned the individual set a second time
    # (precedent_source_bootstrap.attach_workspace, 2026-09-28).
    env = dict(os.environ)
    env.setdefault('PRECEDENT_PROJECT_DIR', str(repo_root))
    try:
        subprocess.run(['bash', str(hook)], cwd=str(repo_root),
                       capture_output=True, timeout=60, env=env)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return 'attempted'

def _self_heal_universal_source(repo_root):
    """practice: session-bootstrap -- the mirror-image gap to
    _self_heal_individual_source above, for a SOURCE-kind repo (an
    individual or shared practice set) that declares the universal source
    (BestPractice) in its own precedent.json.

    NO TIMING RACE HERE, unlike the individual case: BestPractice is
    PUBLIC, so cloning it needs no token and no wait for this session's own
    `add_repo` call to have happened. What is actually missing is any
    non-SessionStart path that ever attempts the clone at all.
    bootstrap/precedent-universal-catalogue.sh does it, but only at
    SessionStart -- and a practice set opened as one of several repos in a
    session, attached alongside others rather than as the session's own
    primary project, never runs a SessionStart hook that is not its own
    (this repo's own record/GOTCHA.md g15/g17). A session reaching this
    set's declared universal source through the engine's ordinary tools
    (precedent_check.py, precedent_paths.py,
    precedent_session_practices.py -- all of which run through load_config
    below) would otherwise see it declared and simply absent, forever, with
    nothing left to try -- the same silence the individual-source heal
    above exists to break for the private case.

    Deliberately narrow, same as the function above: only fires when the
    repo actually ships tools/precedent_source_bootstrap.py (a source set
    whose engine predates ENGINE_FILES picking it up has neither the tool
    nor the gap this closes). Never raises: a failed clone here is reported
    by the ordinary 'missing source' path load_config's caller already has,
    not a new failure mode."""
    if os.environ.get(NO_SELF_HEAL_ENV):
        return 'not-asked'
    tool = repo_root / 'tools' / 'precedent_source_bootstrap.py'
    if not tool.is_file():
        return 'no-tool'
    if _scratch_copy_of(repo_root):
        return 'scratch-copy'
    try:
        # -B: this tool runs INSIDE repo_root, and its own _credential_args()
        # imports precedent_source_credentials from ITS directory (repo_root/
        # tools) -- on a repo_root that is a just-bootstrapped set, that
        # write lands inside the set and reads as bootstrap drift in every
        # audit afterwards, same as the build_views.py subprocess
        # precedent_bootstrap_source.py already runs with -B for the same
        # reason.
        subprocess.run([sys.executable, '-B', str(tool), '--sources-from',
                        str(repo_root)], cwd=str(repo_root),
                       capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return 'attempted'


def _stale_render_hours(repo_root):
    """-> the age, in hours, past which .precedent/SESSION_PRACTICES.md
    counts as stale rather than merely old -- read from THIS repo's own
    `stale_render_hours` (precedent.json), or the engine default (1) when
    the key is absent or malformed.

    ITS OWN KEY, DELIBERATELY SEPARATE FROM `stale_checkout_hours`
    (.claude/hooks/freshness-guard.sh's threshold for how old a git
    CHECKOUT may be). Until 2026-09-18 this function borrowed that key
    outright -- same name, same 24h fallback -- reasoning that a threshold
    nobody decided is doctrine (practice: constants-are-risk-inputs) and a
    declared number beats a second hardcoded one. That reasoning held for
    reuse, not for the number itself: checkout staleness and render
    staleness are different questions with different failure shapes.
    Stale checkout is LOUD -- freshness-guard prints a banner a person acts
    on -- so tolerating it for up to a day, as Morgan's own 24h reasoning
    argues ("an hour behind, not much changed; a few days behind, a lot
    probably did"), is a reasonable place to draw that line. Stale render
    is SILENT by design -- the self-heal has no banner, because a session
    should never notice it ran -- which is exactly what let the
    2026-09-18 incident stay undetected for a full day: nothing was
    watching for it at all. A silent failure mode wants a much shorter
    leash than a loud one, so this now has its own key and its own
    default -- 1 hour, not 24 -- rather than continuing to inherit an
    answer measured for a different question.
    spec/SESSION_PRACTICES_RENDER_SELF_HEAL.md has the fuller comparison
    of the two cases and the reasoning behind the number.
    Never raises: an unreadable or absent precedent.json is the ordinary
    case for a repo with no declared threshold, not a failure."""
    try:
        cfg = json.loads((repo_root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return 1
    hours = cfg.get('stale_render_hours')
    return hours if isinstance(hours, int) and hours > 0 else 1


def _ref_mtime(clone):
    """-> the mtime of the ref a clone has checked out, or None. Read off the
    filesystem, never from git: this runs on every load_config(), so it must
    cost a stat or two. A pull or a checkout rewrites that ref (or HEAD
    itself); a packed ref falls back to packed-refs. Follows a `.git` FILE
    (a worktree or submodule) to its gitdir."""
    try:
        git = pathlib.Path(clone) / '.git'
        if git.is_file():
            line = git.read_text(encoding='utf-8').strip()
            if not line.startswith('gitdir:'):
                return None
            git = (pathlib.Path(clone) / line[len('gitdir:'):].strip()).resolve()
        head = git / 'HEAD'
        stamps = [head.stat().st_mtime]
        text = head.read_text(encoding='utf-8').strip()
        if text.startswith('ref:'):
            ref = text[4:].strip()
            common = git
            cfile = git / 'commondir'
            if cfile.is_file():
                common = (git / cfile.read_text(encoding='utf-8').strip()).resolve()
            loose = common / ref
            packed = common / 'packed-refs'
            if loose.is_file():
                stamps.append(loose.stat().st_mtime)
            elif packed.is_file():
                stamps.append(packed.stat().st_mtime)
        return max(stamps)
    except (OSError, ValueError):
        return None


def _render_older_than_sources(repo_root, rendered_at):
    """-> the declared source whose checkout moved after the render was
    written, or None. The render is built FROM those checkouts, so one that
    moved since makes it stale however young it is (2026-10-02: a resume
    fast-forwarded the shared sets an individual set reads, its render stayed
    as it was, and the reply gate reported a session load about 300 tokens
    over what a rebuild measured). Read off declared_source_paths(), which
    never clones or fetches."""
    try:
        declared = declared_source_paths(repo_root)
    except Exception:                                       # noqa: BLE001
        return None
    # A stamp from the future is ignored, not trusted: a clone unpacked with
    # future mtimes, or a clock that stepped back, would otherwise read as
    # "moved after the render" on every call and re-render forever.
    now = time.time() + 60
    for path, _level, name, note in declared:
        if note or not path:
            continue
        moved = _ref_mtime(path)
        if moved is not None and rendered_at < moved <= now:
            return name
    return None


# Set in the environment of the renderer _self_heal_stale_render spawns, so
# the renderer's own load_config() never spawns a second one.
SELF_HEAL_RENDER_ENV = 'PRECEDENT_SELF_HEAL_RENDER'


def _self_heal_stale_render(repo_root):
    """practice: session-bootstrap -- the other half of the render gap
    _self_heal_universal_source above does not close. That function fires
    only when a declared universal source's CLONE is entirely missing, and
    even then it only clones -- it never re-renders
    .precedent/SESSION_PRACTICES.md, the file precedent_session_practices.py
    writes and that AGENTS.md tells every session to read. The 2026-09-18
    incident this closes had every clone present the whole session; the
    render was simply a day stale, so `entry_path / 'practices'` was always
    True and the clone-heal never fired -- see
    spec/SESSION_PRACTICES_RENDER_SELF_HEAL.md (Shape C, the shape this
    implements) for the fuller account.

    Fires when the rendered file is ABSENT, older than
    _stale_render_hours() above, or older than a checkout it was rendered
    from (_render_older_than_sources, 2026-10-02). Judged from mtimes ON DISK,
    never from session state: there is no reliable in-session signal for
    whether SessionStart actually ran (CLAUDE_PROJECT_DIR being unset
    proves nothing either way, per tools/precedent_session_check.py's own
    docstring).

    Deliberately narrow, same shape as _self_heal_universal_source above:
    only fires when the repo actually ships
    tools/precedent_session_practices.py (a source set whose engine
    predates this addition simply doesn't get it, rather than failing).
    Never raises: a failed render here is reported by whatever ordinary
    path the caller already has for a missing or stale
    SESSION_PRACTICES.md, not a new failure mode."""
    # NEVER FROM INSIDE ITS OWN RENDER. precedent_session_practices.py calls
    # load_config(), which lands here, which ran precedent_session_practices.py
    # again -- and that child's load_config() ran here again, before any
    # render had been written to read as fresh. Every level of the recursion
    # spawned the next, and nothing bounded it but the 60-second timeout:
    # a single bootstrap of a new set stood up over two thousand renderers
    # in a few seconds (2026-09-19, found the first time the harness's
    # bootstrap-drift check actually ran after this heal landed; the
    # session-wide OOM kills recorded the day before were the same fork
    # bomb, seen from the memory cgroup). The child is told it IS the heal,
    # and a process told that does not start another.
    if os.environ.get(SELF_HEAL_RENDER_ENV):
        return 'nested'
    tool = repo_root / 'tools' / 'precedent_session_practices.py'
    if not tool.is_file():
        return 'no-tool'
    target = repo_root / '.precedent' / 'SESSION_PRACTICES.md'
    if target.is_file():
        try:
            rendered_at = target.stat().st_mtime
            age_hours = (time.time() - rendered_at) / 3600
        except OSError:
            rendered_at = age_hours = None
        if age_hours is not None and age_hours < _stale_render_hours(repo_root) \
                and _render_older_than_sources(repo_root, rendered_at) is None:
            return 'fresh'
    try:
        # --keep-if-incomplete: this runs from read-only checks too, and a
        # source that does not resolve here must not cost the session a
        # complete render (2026-10-17: an isolated clone's 3-day-old full
        # file became one listing every source as "did NOT resolve"). The
        # renderer keeps the old file and marks it STALE instead.
        subprocess.run([sys.executable, str(tool), '--repo', str(repo_root),
                        '--keep-if-incomplete'],
                       cwd=str(repo_root), capture_output=True, timeout=60,
                       env=dict(os.environ, **{SELF_HEAL_RENDER_ENV: '1'}))
    except (OSError, subprocess.TimeoutExpired):
        pass
    return 'attempted'

# HIGHEST PRECEDENCE FIRST -- read this tuple left to right as strongest to
# weakest. (Changed 2026-09-03: this used to be listed lowest-first, weakest
# to strongest, which reads backwards to an English speaker scanning a
# left-to-right list -- shared > repo-local > individual > universal is the
# actual precedence order, matching how it is written and spoken everywhere
# else in this codebase and its docs.)
#
# The resolver still needs to WALK sources lowest-precedence-first internally
# (a later source simply replaces what an earlier one put in place -- see
# resolve() below), so every place that turns a level into a walk position
# reads this tuple in reverse: `_precedence_rank()` gives the weakest level
# rank 0, not `PRECEDENCE` itself.
PRECEDENCE = ('shared', 'repo-local', 'individual', 'universal')

# `shared` is the level of any practice set a repository declares beside
# the universal one and its own local/ -- a team's house rules, a subject
# system (a filing pipeline, a presentation kit), a code style. It was
# called `team` until 2026-09-18, when the first subject set to be built
# showed that "team" named one kind of shared set and excluded the rest
# (Morgan approved the change; relayed by Alex). The old word still reads:
# a declaration saying `team` resolves as `shared`, so no existing
# precedent.json breaks. New declarations say `shared`.
LEVEL_ALIASES = {'team': 'shared'}
# The levels whose sources are private by default -- never vendored into a
# public tree, never named in one except by the name their consumer
# declares. Read by the leak gate, the views and the gate.
PRIVATE_LEVELS = ('shared', 'individual')


def normalize_level(level):
    """The canonical level for a declared one: `team` -> `shared`; anything
    else unchanged (an unknown level is refused where it is read)."""
    return LEVEL_ALIASES.get(level, level)


# practice: upstream-fix -- the one reader of a declared source's level.
# Every tool that compares a source's level against a level name goes
# through declared_level() or declared_sources(), never the raw `level`
# field: a consumer declared two deleted sets at the older `team` level and
# Update Vendors removed neither, because the drop compared the raw field
# against "shared" while the resolver read it as shared (2026-10-09). The
# same raw comparison sat in a dozen other tools, some patched by hand with
# a ('shared', 'team') pair. verify_harness.py's
# check_source_level_reads_go_through_the_normalizer refuses a new one.
def declared_level(source):
    """`source`'s level as the resolver reads it -- `team` -> `shared` --
    or None when `source` is not a dict. Safe on a source load_config()
    already normalized: the alias table maps no canonical level."""
    return normalize_level(source.get('level')) if isinstance(source, dict) else None


def declared_sources(cfg):
    """-> precedent.json's `sources` as copies, each with its `level` read
    through declared_level(); entries that are not objects are left out.
    `cfg` is the loaded config, or a repository root or precedent.json path,
    read without load_config()'s validation or self-heal (an unreadable or
    absent file gives [])."""
    if not isinstance(cfg, dict):
        p = pathlib.Path(cfg)
        p = p / REPO_CONFIG if p.is_dir() else p
        try:
            cfg = json.loads(p.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []
    raw = cfg.get('sources') if isinstance(cfg, dict) else None
    return [dict(s, level=declared_level(s)) for s in (raw if isinstance(raw, list) else ())
            if isinstance(s, dict)]


_ALIASED_LEVEL_RE = re.compile(r'("level"\s*:\s*)"(' + '|'.join(
    re.escape(a) for a in LEVEL_ALIASES) + r')"')


def retire_level_aliases(text):
    """-> (new_text, [source names]) for precedent.json's `text` with every
    source declared at an old level word (`team`) declared at its canonical
    one instead. Each word is swapped where it stands, so the file keeps its
    layout and every other byte; only when that does not give back exactly
    the intended object is the file rewritten whole. Unparseable text, or a
    file with nothing to retire, comes back unchanged with no names."""
    try:
        cfg = json.loads(text)
    except ValueError:
        return text, []
    raw = cfg.get('sources') if isinstance(cfg, dict) else None
    if not isinstance(raw, list):
        return text, []
    names = [str(s.get('name') or s.get('path') or '?') for s in raw
             if isinstance(s, dict) and s.get('level') in LEVEL_ALIASES]
    if not names:
        return text, []
    want = dict(cfg, sources=[dict(s, level=declared_level(s))
                              if isinstance(s, dict) and s.get('level') in LEVEL_ALIASES
                              else s for s in raw])
    new_text = _ALIASED_LEVEL_RE.sub(
        lambda m: m.group(1) + json.dumps(LEVEL_ALIASES[m.group(2)]), text)
    try:
        ok = json.loads(new_text) == want
    except ValueError:
        ok = False
    if not ok:
        new_text = json.dumps(want, indent=2, ensure_ascii=False) + '\n'
    return new_text, names


def _precedence_rank(level):
    """0 = weakest (walked first), higher = stronger (walked later, wins on a
    shared slug). The one place PRECEDENCE's highest-first order gets
    inverted back into a walk order -- everything else should call this
    rather than re-deriving the inversion locally."""
    return len(PRECEDENCE) - 1 - PRECEDENCE.index(level)

# practice: source-naming -- a source's NAME is chosen once by its author,
# recorded in the source's own manifest (SOURCE_MANIFEST below) and declared
# verbatim by every consumer; the REPOSITORY may be called anything. Only
# two names are fixed: the universal set is `precedent` (it is the product)
# and a repo-local source is `local` (it is a directory, like its path).
# Until 2026-09-18 a shared set's name was fixed to `precedent-team-<slug>`
# and an individual's to `precedent-individual`, and the machinery keyed on
# those shapes -- the clone URL, the leak gate's path rules, the level. A
# name was doing work that belongs in a file: the first subject set to be
# built could not be called what its author called it. Identity now lives
# in the manifest, and the shape a name must have is only what a slug
# needs to be a path segment and a manifest key. See spec/SOURCE_NAMING.md.
SOURCE_NAME_SHAPE = {
    'universal':  (re.compile(r'^precedent$'), 'precedent'),
    'repo-local': (re.compile(r'^local$'), 'local'),
}
# A shared or individual source: lowercase, digits and single hyphens, so it
# is a clone directory, a manifest key and a path segment the leak gate can
# match whole. Nothing else about it is prescribed.
SLUG_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
# Every person's own set defaults to this name when their config names none;
# it is a default, not a requirement.
DEFAULT_INDIVIDUAL_NAME = 'precedent-individual'
# The file a source carries at its root to say what it is: {"name", "level",
# "visibility", "subject", "code"}. A consumer declares the name; the
# resolver checks the clone at that path calls itself the same thing.
# The registry of per-set files names it (precedent_set_files.SET_FILES).
from precedent_set_files import set_file as _set_file  # noqa: E402
SOURCE_MANIFEST = _set_file('source_manifest')


def check_source_name(level, name, where):
    """Raise ResolveError unless `name` is a name a source may carry at its
    level: the two fixed names for universal and repo-local, a slug for the
    rest. Shared with tools/precedent_check.py so the engine and the gate
    cannot disagree about what the convention is."""
    level = normalize_level(level)
    shape = SOURCE_NAME_SHAPE.get(level)
    if shape is not None:
        pattern, expected = shape
        if isinstance(name, str) and pattern.match(name):
            return
        raise ResolveError(
            f"{where}: the {level} source named {name!r} is not the name its "
            f"level fixes -- expected {expected}. The universal set is the "
            f"product and a repo-local source is a directory, so neither is "
            f"named per repository. See spec/SOURCE_NAMING.md.")
    if isinstance(name, str) and SLUG_RE.match(name):
        return
    raise ResolveError(
        f"{where}: the {level} source named {name!r} is not a slug (lowercase "
        f"letters, digits and single hyphens). A source's name is chosen once "
        f"by its author and written into its {SOURCE_MANIFEST}; the "
        f"repository may be called anything, but the name is a clone "
        f"directory, a manifest key and a path segment, so it has to be "
        f"spellable as one. See spec/SOURCE_NAMING.md.")


def read_source_manifest(path):
    """-> the source's own manifest (dict) or None when it carries none.
    Malformed JSON is a ResolveError: a manifest the resolver cannot read is
    not an absent one."""
    f = pathlib.Path(path) / SOURCE_MANIFEST
    if not f.is_file():
        return None
    try:
        data = json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise ResolveError(f"{f} is not valid JSON ({e}).")
    if not isinstance(data, dict):
        raise ResolveError(f"{f} must hold a JSON object.")
    return data


def check_source_manifest(source):
    """The identity check that replaced the name-shape check: when the clone
    at a declared path carries a manifest, its name and level must be the
    ones the consumer declared. A mismatch is the wrong repository at that
    path -- a typo in `path`, a stale clone, a rename nobody finished -- and
    it is refused, because materializing from it would attribute every
    check to a name the source itself does not answer to. A clone with no
    manifest is accepted as declared (sets predating 2026-09-18 carry none).
    Returns the manifest, or None."""
    m = read_source_manifest(source['path'])
    if m is None:
        return None
    declared_name, declared_level = source['name'], normalize_level(source['level'])
    own_name = m.get('name')
    own_level = normalize_level(m.get('level'))
    if own_name and own_name != declared_name:
        raise ResolveError(
            f"the source at {source['path']} calls itself {own_name!r} in its "
            f"{SOURCE_MANIFEST}, but this repository declares it as "
            f"{declared_name!r}. A consumer declares a source by the name the "
            f"source gives itself; fix the declaration, or the path if the "
            f"clone is the wrong repository.")
    if own_level and own_level != declared_level:
        raise ResolveError(
            f"the source at {source['path']} says it is a {own_level} source in "
            f"its {SOURCE_MANIFEST}, but this repository declares it as "
            f"{declared_level}.")
    return m


def warn_name_matches_path(level, name, path, where):
    """Warn -- never refuse -- when a source's clone directory looks like it
    was MEANT to carry the source's name and does not.

    Refusing is wrong here and was considered: a continuous integration
    checkout, a git worktree, and a vendored universal copy at
    `process/upstream` all legitimately put a conforming source in a
    differently-named directory.

    Warning on every mismatch is wrong too, and that is the narrower point.
    The first version did, and it fired on perfectly correct fixtures and
    checkouts whose directory is simply named something else ('shared-set',
    'ind', a temporary directory) -- noise on legitimate work, which is the
    fastest way to teach a reader to ignore a warning. So it fires only when
    the directory basename already carries the `precedent-` prefix: that is a
    directory someone meant to name after a source, and a mismatch there is a
    typo or a half-finished rename, not a deliberate choice."""
    base = posixpath.basename(posixpath.normpath(str(path).replace('\\', '/')))
    if level in ('universal', 'repo-local') or not base or base in ('.', '..'):
        return
    if not base.startswith('precedent-'):
        return
    if base != name:
        print(f"precedent resolve: {where} declares the {level} source "
              f"{name!r} at a path whose directory is {base!r}. That resolves "
              f"fine here, but the two disagreeing is usually a typo -- the "
              f"clone directory should carry the source's own name.",
              file=sys.stderr)


# A practice that is not active is resolvable by slug -- so `supersedes:`
# still points somewhere real -- but is not in force. Re-exported from
# build_views rather than defined twice: this module and the generated views
# disagreed about it for months (build_views never read `status:` at all, so
# it emitted retired practices into the loader block while this file
# correctly reported them not in force), and one definition is what stops
# that recurring.
IN_FORCE_STATUS = bv.IN_FORCE_STATUS


class ResolveError(Exception):
    """A source that cannot be resolved at all, as opposed to one that is
    merely absent. Raised rather than sys.exit()ed so the verification
    harness can call this module in-process without an uncaught SystemExit
    taking the whole run down (the same fix phase 2 made for build_views)."""


def _read_json(path, what):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise ResolveError(f"{what} at {path} is not valid JSON ({e}). A config the "
                           f"resolver cannot read is not an empty config.")


# Set by every load_config() call: None when an individual source WAS
# declared (its own fate is then reported through `missing` like any other
# source), otherwise the finding from _diagnose_no_individual below. Module
# state because load_config returns a plain list of sources that a dozen
# callers unpack positionally, and widening that return type to carry one
# diagnosis would be a worse trade than this.
INDIVIDUAL_STATUS = None


def _diagnose_no_individual(why, heal, user_cfg_path, repo_root):
    """-> {'certain', 'code', 'message'} for a session that resolved NO
    individual source.

    `certain` is the whole point. "You have no individual practices" and
    "this session could not find out whether you have any" are different
    answers, and until 2026-09-06 both came out as the same silence: nothing
    was appended to `sources`, so nothing reached the `missing` report, so
    the run printed a confident resolved-set summary that simply had no
    individual level in it. That is the exact failure the report loop's own
    comment says must not happen ("'personal practices are missing' and 'you
    have no personal practices' must not look the same") -- it was enforced
    for declared sources and unenforced for this one.

    The incident: a rule Morgan believed was in his individual set went
    unapplied, and every diagnostic in the repository agreed there was
    nothing to apply. Nothing was wrong with the individual set; this
    session simply had no way to reach it and never said so."""
    if why == 'config-declares-none':
        return {'certain': True, 'code': why,
                'message': (f"{user_cfg_path} exists and declares no "
                            f"individual source. No individual practices are "
                            f"in force, and that is a definite answer.")}
    # No evidence anywhere that this person has an individual set (no token,
    # base URL, repo name or clone): nothing could have fetched one, so a
    # missing set is a definite "none" where it would otherwise be unknown.
    # The reasoning, and the one case it gives up, are in
    # precedent_source_credentials.individual_signals. A tree vendored before
    # that module existed keeps the old, uncertain answer.
    try:
        from precedent_source_credentials import individual_signals
    except ImportError:
        individual_signals = None
    if (heal in ('no-hook', 'attempted') and individual_signals is not None
            and not individual_signals()):
        return {'certain': True, 'code': 'no-individual-signal',
                'message': ("nothing in this environment points to an "
                            "individual set (no token, base URL, repo name "
                            "or clone), so no individual practices are in "
                            "force; set PRECEDENT_INDIVIDUAL_REPO if you have "
                            "one")}
    if heal == 'not-asked':
        return {'certain': False, 'code': 'self-heal-off',
                'message': (f"no individual source resolved in {repo_root}, "
                            f"and {NO_SELF_HEAL_ENV} kept this run from looking "
                            f"for one (a tool that reaches no network unless "
                            f"asked set it). Unknown here, not 'none'.")}
    if heal == 'scratch-copy':
        return {'certain': False, 'code': 'scratch-copy',
                'message': (
                    f"no individual source resolved in {repo_root}, a copy of "
                    f"{_scratch_copy_of(repo_root)} on this disk, and none was "
                    f"fetched beside it: a copy's sources belong to the "
                    f"checkout it was copied from. Treat this as unknown here, "
                    f"not as 'none'.")}
    if heal == 'no-hook':
        return {'certain': False, 'code': 'no-bootstrap-hook',
                'message': (
                    f"no individual source resolved, and this session could "
                    f"not find out whether you have one. {user_cfg_path} does "
                    f"not exist, and the self-heal that would create it did "
                    f"not run: this project ships no "
                    f"{INDIVIDUAL_BOOTSTRAP_HOOK}. On a hosted session that "
                    f"hook is the ONLY route to a private individual set, so "
                    f"treat this as unknown, not as 'none'. Instantiate it "
                    f"with `python3 tools/precedent_bootstrap_source.py "
                    f"--write-session-hook` (see spec/BOOTSTRAP_NEW_SOURCES.md), "
                    f"or point {USER_CONFIG_ENV} at a config yourself.")}
    if heal == 'attempted':
        return {'certain': False, 'code': 'bootstrap-hook-failed',
                'message': (
                    f"no individual source resolved. {INDIVIDUAL_BOOTSTRAP_HOOK} "
                    f"ran and did not produce {user_cfg_path}, which usually "
                    f"means its clone could not be fetched (a private "
                    f"repository this session was never granted). Treat this "
                    f"as unknown rather than 'none': run the hook by hand to "
                    f"see its error.")}
    # Not a hosted session: $HOME is this person's own persistent machine, so
    # an absent user config really is an absent individual set.
    return {'certain': True, 'code': 'no-config-file',
            'message': (f"{user_cfg_path} does not exist, so no individual "
                        f"practices are in force. On a local machine that is "
                        f"a definite answer; declare one there to change it.")}


_COMMON_DIRS = {}


def _git_common_dir(path):
    """-> the resolved git common directory of the checkout whose top level
    is `path` (the same for a clone and every linked worktree of it), or
    None -- also for a directory INSIDE a checkout, which is not a
    repository of its own. A found one is asked once per path per process:
    the freshness hook calls declared_source_paths(), which asks it for
    every source. A None is asked again, since a clone can arrive later."""
    key = str(path)
    if key not in _COMMON_DIRS:
        found = _git_common_dir_uncached(path)
        if found is None:
            return None
        _COMMON_DIRS[key] = found
    return _COMMON_DIRS[key]


def _git_common_dir_uncached(path):
    r = subprocess.run(['git', '-C', str(path), 'rev-parse', '--show-toplevel',
                        '--git-common-dir'], capture_output=True, text=True)
    lines = r.stdout.strip().splitlines() if r.returncode == 0 else []
    if len(lines) != 2:
        return None
    top, common = pathlib.Path(lines[0]), pathlib.Path(lines[1])
    try:
        if top.resolve() != pathlib.Path(path).resolve():
            return None
    except OSError:
        return None
    return (common if common.is_absolute() else pathlib.Path(path) / common).resolve()


def _same_repository(a, b):
    """True when `a` and `b` are the same repository: the same path, or two
    checkouts (a clone and a linked worktree of it) sharing one git common
    directory. A set brought by the individual set is skipped when it IS the
    repository being resolved; comparing paths alone missed a linked
    worktree of the set, which then loaded itself twice -- measured
    2026-10-17 at 3,801 words of session load in a worktree against 3,399 in
    the clone, and --land and the merge gate check in throwaway worktrees."""
    try:
        pa, pb = pathlib.Path(a).resolve(), pathlib.Path(b).resolve()
    except OSError:
        return False
    if pa == pb:
        return True
    if not (pa.is_dir() and pb.is_dir()):
        return False
    ca, cb = _git_common_dir(pa), _git_common_dir(pb)
    return ca is not None and ca == cb


def _own_set_name(repo_root):
    """-> the set name `repo_root`'s own precedent-source.json declares, or
    '' when it is not a practice set."""
    try:
        man = json.loads((pathlib.Path(repo_root) / SOURCE_MANIFEST).read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        return ''
    name = man.get('name') if isinstance(man, dict) else None
    return name if isinstance(name, str) else ''


def is_repository_itself(path, name, repo_root):
    """True when the source at `path`, named `name`, IS the repository being
    resolved: the same repository (_same_repository), or a set of the name
    the repository's own precedent-source.json declares. By name too, because
    a checkout of a set elsewhere -- the worktree --run-tests makes, a CI
    clone -- shares neither a path nor a git directory with the clone a
    person brings, and the set then judged its own words (2026-10-18,
    BestPractice #1198, fixed then in set_words.py alone). The one test for
    every place that asks."""
    if _same_repository(path, repo_root):
        return True
    own = _own_set_name(repo_root)
    return bool(own and name and name == own)


def _main_checkout(repo_root):
    """-> the main checkout of `repo_root` when it is a LINKED git worktree,
    else None.

    A relative source path (`../precedent-shared-writing`) names a sibling
    of the repository as it really lives. The engine checks a commit in a
    throwaway worktree under the system temp directory -- the merge check,
    Promote's batch, the push check's base -- and from there no sibling
    exists: every declared set read as missing, and a practice in force in
    the repository (a set's revert exemption, 2026-09-29) read as not in
    force, so the merge check refused a pull request the checkout itself
    passed. Git records where a worktree's main checkout is; a relative path
    that does not resolve beside the worktree is resolved beside that."""
    def rev(arg):
        r = subprocess.run(['git', '-C', str(repo_root), 'rev-parse', arg],
                           capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ''
    common, own = rev('--git-common-dir'), rev('--git-dir')
    if not common or not own:
        return None
    common_p = pathlib.Path(common) if pathlib.Path(common).is_absolute() \
        else repo_root / common
    own_p = pathlib.Path(own) if pathlib.Path(own).is_absolute() \
        else repo_root / own
    if common_p.resolve() == own_p.resolve() or common_p.name != '.git':
        return None
    return common_p.resolve().parent


def _declared_path(repo_root, raw):
    """-> the directory a declared source `path` names, resolved the one way
    every reader resolves it: variables and ~ expanded, a relative path taken
    from the repo root, and -- in a linked worktree where it is not there --
    from the main checkout instead."""
    entry_path = pathlib.Path(os.path.expandvars(str(raw))).expanduser()
    relative = not entry_path.is_absolute()
    entry_path = (entry_path if not relative else repo_root / entry_path).resolve()
    if relative and not entry_path.exists():
        main = _main_checkout(repo_root)
        if main is not None and (main / raw).exists():
            entry_path = (main / raw).resolve()
        else:
            known = _known_clone(entry_path.name)
            if known is not None:
                entry_path = known
    return entry_path


def source_dir_var(name):
    """-> the environment variable that carries declared source `name`'s
    resolved directory to a test: PRECEDENT_SOURCE_DIR_<NAME>, upper-cased,
    anything but a letter or digit an underscore (`precedent` ->
    PRECEDENT_SOURCE_DIR_PRECEDENT)."""
    return 'PRECEDENT_SOURCE_DIR_' + re.sub(r'[^A-Z0-9]', '_', str(name).upper())


def source_dir_env(repo_root):
    """-> {variable: path} for every source precedent.json declares here
    that resolves to a directory, by _declared_path().

    WHY (2026-10-30). `precedent_branches.py --run-tests` runs a set's
    tests in a throwaway worktree under the system temp directory, where
    nothing sits beside the tree. A test that found universal by the
    sibling path `../../BestPractice` failed there, and a set's main went
    red on that alone. The engine already resolves a declared path from a
    worktree the right way; the push check exports its answer, so a test
    reads `$PRECEDENT_SOURCE_DIR_PRECEDENT` instead of guessing a sibling."""
    root = pathlib.Path(repo_root)
    out = {}
    for s in declared_sources(root):
        name, raw = s.get('name'), s.get('path')
        if not name or not raw:
            continue
        try:
            d = _declared_path(root, raw)
        except Exception:                                    # noqa: BLE001
            continue
        if d.is_dir():
            out[source_dir_var(name)] = str(d)
    return out


def _known_clone(name):
    """-> this machine's clone of practice source `name` beside the person's
    individual set -- where session start clones every set it brings -- or
    None.

    WHY (2026-10-28, a Produce run from a clone made outside the session's
    project folder). A repository declares a set as its sibling
    (`../precedent-shared-writing`); a clone made anywhere else has no such
    sibling, so its pre-push refused for a set that was on disk all along,
    and the session symlinked the set in by hand. The sibling still wins
    when it is there."""
    ind = person_individual_path()
    if ind is None or not name:
        return None
    cand = ind.parent / name
    try:
        if (cand / '.git').exists() and (cand / 'practices').is_dir():
            return cand.resolve()
    except OSError:
        pass
    return None


# SETS A PERSON BRINGS (spec/LADDER_OPT_IN_PLAN.md D2, 2026-10-02).
#
# A repository declares the shared sets everyone working in it reads. A
# PERSON may want more than that -- a working method of their own team, say
# -- without putting it on everyone else in every repository they touch. So
# the individual set's own precedent-source.json may list `brings`: shared
# sets that load wherever that person works, at the shared level, cloned
# beside the individual set. Nobody else's session ever sees them, and they
# are never rendered into a committed file (build_views defers them, D6).
#
# Each entry is {"name": <slug>, "repo_url": <full URL>}. A full URL, not a
# bare name: a teammate who brings somebody else's set would otherwise look
# for it under their own account.
#
# A set may say what it PROVIDES (`provides` in its own
# precedent-source.json). One capability is named today, "ladder": the
# five-stage working method. PRECEDENT_NO_LADDERS=1 drops every source that
# provides it, so a person on the ladder can start a session that sees what
# a person off it sees (D13) -- before the session reads anything, which is
# the only point at which leaving text out of a session is possible.
NO_LADDERS_ENV = 'PRECEDENT_NO_LADDERS'
LADDER_CAPABILITY = 'ladder'


# For a test fixture of the tier machinery itself -- Promote, promote_only
# -- whose person brings no set: treat the ladder as
# in force. Never set in a session; PRECEDENT_NO_LADDERS wins over it.
ASSUME_LADDER_ENV = 'PRECEDENT_ASSUME_LADDER'


def assume_ladder():
    return os.environ.get(ASSUME_LADDER_ENV, '').strip() == '1'


def no_ladders():
    """True when this session was started with the ladder switched off."""
    return os.environ.get(NO_LADDERS_ENV, '').strip().lower() not in (
        '', '0', 'false', 'no', 'off')


# WHAT THIS ENGINE CAN DO, for a practice's `requires:` (2026-10-07). A
# practice set moves on its own schedule and reaches a consumer whose
# vendored engine may be older: precedent-shared-writing's
# dated-download-names declares a hook in `hooks:`, and in a consumer whose
# engine predates wiring declared hooks its check could only fail, and
# refused an unrelated merge. A practice that needs an engine feature names
# it here -- `requires: ["engine:practice-hooks"]` -- and an engine without
# it holds the practice back, check and all, instead of installing what it
# cannot satisfy. Engines have honoured `requires:` since 2026-10-02, so an
# older engine, lacking this set, holds such a practice back too, which is
# the point. Add a name here in the commit that adds the feature.
ENGINE_CAPABILITIES = frozenset({
    'engine:practice-hooks',    # a practice's `hooks:` wired at sync (2026-10-06)
})


def source_provides(path):
    """-> the capabilities a source's own precedent-source.json declares, as
    a set of strings; empty when it declares none or cannot be read."""
    try:
        man = json.loads((pathlib.Path(path) / SOURCE_MANIFEST).read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        return set()
    got = man.get('provides') if isinstance(man, dict) else None
    return {str(x) for x in got} if isinstance(got, list) else set()


# SETS A PERSON HAS DELETED (Morgan, 2026-10-08, strength: decided). "remove
# repo maintenance and repo working style from being opened in any repo of
# mine ... I am about to delete them. They should no longer be cited or
# mentioned." A set that marks itself `retired` is dropped by Update Vendors
# only while its clone can still be read, and once its repository is
# deleted nothing can read that mark: every repository declaring it would
# try to clone it at every session start, forever. So the PERSON says it,
# once, in their individual set's precedent-source.json:
#
#   "deleted_sets": [{"name": <slug>, "date": <ISO>, "reason": <text>}]
#
# and every session of theirs, in every repository, stops loading, cloning
# and freshness-checking those sets at once; Update Vendors removes them from
# each precedent.json it runs in (precedent_vendor_engine.retired_sources).
# Only a shared set can be named: universal, the individual set itself and a
# repo-local source are never dropped this way. An entry may add
# "successors": [<slug>, ...], the shared sets its rules went to.
DELETED_SETS_KEY = 'deleted_sets'

# Where a retired or deleted set's rules went has two spellings: a deletion
# record's `successors` (tools/deleted_sets.json, a person's deleted_sets)
# and a set's own `retired` marker's `folded_into`. They mean the same thing
# and have one reader. Universal, `precedent` and a repo-local source are
# never a set a repository declares, so they are never a successor to ask
# about (2026-10-08: Update Vendors dropped a set whose rules partly went to
# precedent-shared-writing and never asked whether to declare it).
NOT_A_DECLARABLE_SET = frozenset({'universal', 'precedent', 'local'})


def successors_of(record):
    """-> [slug] of the shared sets a retirement or deletion record says its
    rules went to, from `successors` and `folded_into` alike, in order and
    without repeats; universal and anything that is not a slug left out.
    [] for a record that says nothing, or for anything not a dict."""
    out = []
    if not isinstance(record, dict):
        return out
    for key in ('successors', 'folded_into'):
        names = record.get(key)
        for n in names if isinstance(names, list) else []:
            n = n.strip() if isinstance(n, str) else ''
            if n and SLUG_RE.match(n) and n not in NOT_A_DECLARABLE_SET \
                    and n not in out:
                out.append(n)
    return out


def person_individual_path(user_config=None):
    """-> the person's individual set path from the user-level config, or
    None. Reads the file only: no self-heal, no clone."""
    cfg_path = pathlib.Path(user_config) if user_config else pathlib.Path(
        os.environ.get(USER_CONFIG_ENV, str(DEFAULT_USER_CONFIG))).expanduser()
    try:
        ind = json.loads(cfg_path.read_text(encoding='utf-8')).get('individual')
    except (OSError, ValueError, AttributeError):
        return None
    if isinstance(ind, dict) and ind.get('path'):
        return pathlib.Path(ind['path']).expanduser()
    return None


# The engine's own record, shipped beside this file to every repository: the
# public sets whose repositories are deleted, for EVERY person, not only the
# one who deleted them (Morgan, 2026-10-08: when another person runs Update
# Vendors it should notice too, as a standing rule).
ENGINE_DELETED_SETS = pathlib.Path(__file__).resolve().parent / 'deleted_sets.json'


def deleted_sets(individual_path=None, user_config=None):
    """-> {name: {"date", "reason", "successors", "from"}} for every shared set known to be
    deleted: the engine's own record (ENGINE_DELETED_SETS) and the person's
    (DELETED_SETS_KEY in their individual set's precedent-source.json); {}
    when neither says anything or can be read."""
    raw = []
    try:
        eng = json.loads(ENGINE_DELETED_SETS.read_text(encoding='utf-8'))
        raw += [dict(e, _from='engine') for e in (eng.get('sets') or [])
                if isinstance(e, dict)] if isinstance(eng, dict) else []
    except (OSError, ValueError):
        pass
    path = (pathlib.Path(individual_path) if individual_path
            else person_individual_path(user_config))
    if path is not None:
        try:
            man = json.loads((path / SOURCE_MANIFEST).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            man = None
        mine = man.get(DELETED_SETS_KEY) if isinstance(man, dict) else None
        raw += [dict(e, _from='person') for e in mine
                if isinstance(e, dict)] if isinstance(mine, list) else []
    out = {}
    for e in raw if isinstance(raw, list) else []:
        if isinstance(e, dict) and isinstance(e.get('name'), str) and e['name'].strip():
            out[e['name'].strip()] = {'date': str(e.get('date') or ''),
                                      'reason': str(e.get('reason') or ''),
                                      'successors': successors_of(e),
                                      'from': e.get('_from', 'person')}
    return out


def declared_deleted_sets(repo, user_config=None):
    """-> [(name, info)] for each shared set `repo`'s precedent.json still
    declares that deleted_sets() lists, in declaration order; [] when there
    is none or the file cannot be read.

    One reader for every tool that counts what is missing. A deleted set's
    clone is never made (precedent_source_bootstrap skips it), so until
    2026-10-09 the credentials check, the freshness notice and the session
    check all counted it as an unresolved source and sent a consumer's
    session after git and the proxy for a clone that was never meant to
    happen. It is not missing; it is waiting for Update Vendors to remove
    it."""
    try:
        cfg = json.loads((pathlib.Path(repo) / REPO_CONFIG).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    sources = cfg.get('sources') if isinstance(cfg, dict) else None
    named = [str(s.get('name') or '').strip() for s in sources or []
             if isinstance(s, dict) and normalize_level(s.get('level')) == 'shared']
    if not any(named):
        return []
    gone = deleted_sets(user_config=user_config)
    out = []
    for name in named:
        if name in gone and name not in [n for n, _ in out]:
            out.append((name, gone[name]))
    return out


def deleted_sets_note(found):
    """-> the one line every tool prints for declared_deleted_sets()'s
    answer, or '' when it is empty. Written once so the credentials check,
    the freshness notice and the session check say the same thing."""
    if not found:
        return ''
    parts = []
    for name, info in found:
        why = '; '.join(x for x in (info.get('date'), info.get('reason')) if x)
        parts.append(f'{name} is on the list of deleted sets'
                     + (f' ({why})' if why else ''))
    return ('; '.join(parts) + ' -- not missing: Update Vendors removes it from '
            'precedent.json. A deleted set is never cloned by hand.')


# What a `brings` URL may look like. Anything else -- above all a string that
# starts with "-", which git would read as an option to `git clone` rather
# than a repository -- is skipped, never handed to git.
_BRING_URL_RE = re.compile(r'^(?:(?:https?|ssh|git|file)://[^\s]+|git@[^\s:]+:[^\s]+)$')


def brought_sources(individual_path, warn=True):
    """-> [{'level': 'shared', 'name', 'path', 'repo', 'brought': True}] for
    every set the individual set at `individual_path` brings, at the path it
    is cloned to: beside the individual set, named for the set. Entries that
    are not a dict with a valid slug name and a repo_url are skipped, with a
    one-line note on stderr: a typo in one person's file must not take every
    session of theirs down."""
    if not individual_path:
        return []
    ind = pathlib.Path(individual_path).expanduser()
    try:
        man = json.loads((ind / SOURCE_MANIFEST).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    raw = man.get('brings') if isinstance(man, dict) else None
    if not isinstance(raw, list):
        return []
    # Beside the individual set as it really lives. In a linked worktree --
    # a Debut or Produce checks the individual set in one under the temp
    # directory -- nothing is beside it, so the ladder set it brings read
    # as providing nothing, the ladder-words check stopped standing aside,
    # and the set's own Debut was refused for its owner's own words
    # (2026-10-04). Resolved the way _declared_path resolves a relative
    # source: beside the worktree when there, else beside the main checkout.
    main = None
    out, seen = [], set()
    for item in raw:
        name = item.get('name') if isinstance(item, dict) else None
        url = item.get('repo_url') if isinstance(item, dict) else None
        home = ind.resolve().parent
        if isinstance(name, str) and SLUG_RE.match(name or '') \
                and not (home / name).exists():
            if main is None:
                main = _main_checkout(ind.resolve()) or False
            if main and (main.parent / name).exists():
                home = main.parent
        target = (home / name).resolve() \
            if isinstance(name, str) and SLUG_RE.match(name or '') else None
        if not isinstance(name, str) or not SLUG_RE.match(name or '') \
                or not isinstance(url, str) or not _BRING_URL_RE.match(url.strip()) \
                or name in seen or target == ind.resolve():
            if warn:
                print(f"precedent resolve: {ind / SOURCE_MANIFEST} has a "
                      f"`brings` entry that is not {{\"name\": <slug>, "
                      f"\"repo_url\": <url>}}, or that names this set "
                      f"itself ({item!r}); it is skipped.",
                      file=sys.stderr)
            continue
        seen.add(name)
        out.append({'level': 'shared', 'name': name,
                    'path': str(home / name),
                    'repo': url.strip(), 'brought': True})
    gone = deleted_sets(individual_path)
    return [b for b in out if b.get('name') not in gone]


def set_tool(repo, key, user_config=None):
    """-> the path of the tool a practice source in force here names under
    `key` in its precedent-source.json, or None. A set declares a tool the
    engine may call at a named point -- "step_review", say -- as a path
    relative to the set; the copy the sync ships into this repository is
    preferred, the set's own clone otherwise. The engine knows the point and
    the tool's interface, never which set fills it or what its rule is
    (spec/ENFORCEMENT_LIVES_WITH_ITS_PRACTICE_PLAN.md part 3, 2026-10-17).
    The repository itself counts when it is a set: a set's own steps use
    its own tool."""
    repo_root = pathlib.Path(repo).resolve()
    candidates = [str(repo_root)] + [p for p, _l, _n, note in
                                     vendored_source_paths(repo_root)
                                     + declared_source_paths(repo_root, user_config)
                                     if p and not note]
    for src in candidates:
        try:
            man = json.loads((pathlib.Path(src) / SOURCE_MANIFEST).read_text(
                encoding='utf-8'))
        except (OSError, ValueError):
            continue
        rel = man.get(key) if isinstance(man, dict) else None
        if not isinstance(rel, str) or not rel.startswith('tools/') \
                or not rel.endswith('.py') or '..' in pathlib.PurePosixPath(rel).parts:
            continue
        for base in (repo_root, pathlib.Path(src)):
            if (base / rel).is_file():
                return base / rel
    return None


# THE SET TOOLS THE ENGINE HANDS ITSELF TO (2026-10-20). A set tool named
# under one of these keys gets an engine module through its bind(), and
# calls it as <global>.<name>. Each key names the engine module and the
# tuple there that declares what such a tool may call: the contract. A
# rename in the engine then fails in the engine's own harness (every
# declared name exists) and in the set's own check (it calls only declared
# names), never in a Promote in somebody's repository. A new key here is
# the whole of adding a bound tool: the check reads this, not a list of
# sets.
BOUND_SET_TOOLS = {
    'branch_moves': ('precedent_branches', 'MOVES_CORE'),
}


def bound_engine_names(path):
    """-> {name: first line} for every `<g>.<name>` the module at `path`
    reads, where <g> is a global its bind() sets from its argument. Empty
    for a module with no bind(). Raises SyntaxError for one that does not
    parse."""
    import ast
    tree = ast.parse(pathlib.Path(path).read_text(encoding='utf-8'))
    bound = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'bind' and node.args.args:
            arg = node.args.args[0].arg
            for st in ast.walk(node):
                if (isinstance(st, ast.Assign) and isinstance(st.value, ast.Name)
                        and st.value.id == arg):
                    bound.update(t.id for t in st.targets if isinstance(t, ast.Name))
    found = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id in bound):
            found.setdefault(node.attr, node.lineno)
    return found


def undeclared_bound_calls(source_root):
    """-> [(key, tool path, name, line)] for every engine name a bound tool
    the source at `source_root` names in its precedent-source.json calls
    without the engine declaring it (BOUND_SET_TOOLS). A tool that is not
    there, or an engine module without the declaring tuple, gives nothing:
    the engine side is held by its own harness."""
    import importlib
    root = pathlib.Path(source_root)
    try:
        man = json.loads((root / SOURCE_MANIFEST).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for key, (module, tuple_name) in BOUND_SET_TOOLS.items():
        rel = man.get(key) if isinstance(man, dict) else None
        if not isinstance(rel, str) or not (root / rel).is_file():
            continue
        try:
            declared = set(getattr(importlib.import_module(module), tuple_name))
        except (ImportError, AttributeError, TypeError):
            continue
        for name, line in sorted(bound_engine_names(root / rel).items()):
            if name not in declared:
                out.append((key, rel, name, line))
    return out


def load_set_tool(repo, key, user_config=None):
    """-> the module set_tool() finds, imported, or None -- on any failure
    too: a set's tool that cannot load must never stop the engine's step."""
    path = set_tool(repo, key, user_config)
    if path is None:
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            f'_precedent_set_tool_{key}', str(path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:                                         # noqa: BLE001
        return None


def is_vendored(entry):
    """True when a precedent.json source entry says its set is copied into
    this repository (`"vendored": true`), the way the universal catalogue
    is at process/upstream/: Update Vendors refreshes the copy, nothing
    attaches or clones it at session start, and it is never edited in
    place (spec/VENDORED_SHARED_SETS.md, 2026-10-19)."""
    return isinstance(entry, dict) and entry.get('vendored') is True


# Where a copied-in source's freshness is checked (Morgan, 2026-11-12,
# strength: decided: "Option B definitely!!!!!"). A copy is already in the
# repository as files, so nothing loads from its clone; the only reason to
# reach its repository at session start is to ask whether it has moved, and
# for a private one that means an attach the person approves, every session,
# for a repository the session never reads. So a private copy is checked
# only when Update Vendors runs, which attaches it, refreshes the copy and
# records the date (FRESHNESS_CHECKED_KEY in process/manifest_<name>.json);
# a public one is still asked at session start, where that costs nothing.
# Privacy is the copy's own precedent-source.json, never a name: the engine
# asks whether a source is private and names none. A source entry may
# choose either way for itself with "freshness": one of FRESHNESS_WHEN.
FRESHNESS_KEY = 'freshness'
FRESHNESS_AT_START = 'session-start'
FRESHNESS_AT_UPDATE = 'update-vendors'
FRESHNESS_WHEN = (FRESHNESS_AT_START, FRESHNESS_AT_UPDATE)
FRESHNESS_CHECKED_KEY = 'checked_at_update_vendors'


def copy_is_private(repo, entry):
    """True unless the copy a copied-in source entry points at carries a
    precedent-source.json saying "visibility": "public". No manifest, one
    that cannot be read, or a level private by default (PRIVATE_LEVELS)
    with no visibility named, all count as private: the side that costs an
    attach prompt, never the side that leaks a name."""
    path = pathlib.Path(str((entry or {}).get('path') or ''))
    if not str(path) or path.is_absolute():
        return True
    try:
        data = json.loads((pathlib.Path(repo) / path / SOURCE_MANIFEST)
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return True
    if not isinstance(data, dict):
        return True
    vis = str(data.get('visibility') or '').strip().lower()
    if vis in ('public', 'private'):
        return vis == 'private'
    return normalize_level(data.get('level')) in PRIVATE_LEVELS


def freshness_at_update_vendors(repo, entry):
    """True when a copied-in source entry's freshness is checked only by
    Update Vendors, never at session start: its own "freshness" choice when
    it states one of FRESHNESS_WHEN, else whether its copy is private
    (copy_is_private). False for anything not copied in."""
    if not is_vendored(entry):
        return False
    said = str(entry.get(FRESHNESS_KEY) or '').strip().lower()
    if said in FRESHNESS_WHEN:
        return said == FRESHNESS_AT_UPDATE
    return copy_is_private(repo, entry)


def is_exports_only(entry):
    """True when a copied-in source entry takes only the files its source
    exports (`"exports_only": true`): a voice repository's compiled prompts,
    a rules file, never its practices. Such a copy is refreshed, recorded and
    checked for freshness like any copied-in set, but it is not a practice
    source: nothing loads rules from it (Morgan, 2026-10-30, strength:
    decided, spec/VENDORED_SHARED_SETS.md "Files a source exports")."""
    return is_vendored(entry) and entry.get('exports_only') is True


def vendored_copy_present(path, entry):
    """True when the copy `entry` declares is on disk at `path`. A full copy
    is there when its practices/ is; an exports-only copy never has one, so
    it is there when any file it exports is (the entry's own `exports`, else
    the copied precedent-source.json's), or, with no exports list to read,
    when its folder holds anything. Until 2026-10-30 every reader asked for
    practices/ alone, and a present, current exports-only copy was reported
    at every session start as missing, with "run Update Vendors"."""
    path = pathlib.Path(path)
    if not is_exports_only(entry):
        return (path / 'practices').is_dir()
    if not path.is_dir():
        return False
    exports = entry.get('exports')
    if not exports:
        try:
            exports = json.loads((path / SOURCE_MANIFEST).read_text(
                encoding='utf-8')).get('exports')
        except (OSError, ValueError, AttributeError):
            exports = None
    if isinstance(exports, list) and exports:
        return any((path / str(x).strip().strip('/')).exists()
                   for x in exports if str(x).strip().strip('/'))
    return any(path.iterdir())


def carried_sources(copy_path, outer_name):
    """-> [{'level': 'shared', 'name', 'path', 'vendored': True,
    'carried_by'}] for every set the copied set at `copy_path` says it
    carries inside itself: its precedent-source.json's `carries`, a list of
    {"name", "path"} with `path` relative to the set and inside it. A copied
    voice pack carries the writing rules it is built on this way, so a
    repository that copies the pack in gets both and declares one
    (spec/VENDORED_SHARED_SETS.md, 2026-10-19). An entry without a slug
    name, or whose path leaves the set, is skipped."""
    root = pathlib.Path(copy_path)
    try:
        man = json.loads((root / SOURCE_MANIFEST).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for item in (man.get('carries') if isinstance(man, dict) else None) or []:
        if not isinstance(item, dict):
            continue
        name, rel = item.get('name'), str(item.get('path') or '')
        if not isinstance(name, str) or not SLUG_RE.match(name) or not rel \
                or pathlib.PurePosixPath(rel).is_absolute() \
                or '..' in pathlib.PurePosixPath(rel).parts:
            continue
        out.append({'level': 'shared', 'name': name, 'path': str(root / rel),
                    'vendored': True, 'carried_by': outer_name})
    return out


def carried_in_force(sources):
    """-> the sets the copied sources in `sources` carry that are in force:
    every carried set whose name no source in `sources` already has. The
    repository's own declaration of a set wins over a copy carried inside
    another set; the first carrier wins over a later one."""
    taken = {s['name'] for s in sources}
    out = []
    for s in sources:
        if not s.get('vendored'):
            continue
        for c in carried_sources(s['path'], s['name']):
            if c['name'] in taken:
                continue
            taken.add(c['name'])
            out.append(c)
    return out


def vendored_source_paths(repo):
    """-> [(path, level, name, note)] for every source this repo declares
    as copied in, in declared_source_paths()'s shape. `note` is '' when the
    copy is there, or says to run Update Vendors when it is not. Kept apart
    from declared_source_paths() on purpose: a copy is part of this
    checkout, not a clone, so nothing may fetch it, ask git for its branch
    or test it for freshness as one."""
    repo_root = pathlib.Path(repo).resolve()
    try:
        cfg = json.loads((repo_root / REPO_CONFIG).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for entry in (cfg.get('sources') if isinstance(cfg, dict) else None) or []:
        if not is_vendored(entry) or not entry.get('path') \
                or is_exports_only(entry):
            continue
        path = _declared_path(repo_root, entry['path'])
        note = '' if (path / 'practices').is_dir() else \
            'not copied in yet: Update Vendors makes the copy'
        out.append((str(path), normalize_level(entry.get('level')),
                    entry.get('name') or 'shared', note))
    declared = [{'name': e.get('name'), 'path': str(_declared_path(
                    repo_root, e['path'])), 'vendored': is_vendored(e)}
                for e in (cfg.get('sources') or [])
                if isinstance(e, dict) and e.get('path')
                and not is_exports_only(e)]
    for c in carried_in_force(declared):
        note = '' if (pathlib.Path(c['path']) / 'practices').is_dir() else \
            f"carried in {c['carried_by']}'s copy, which has no practices there"
        out.append((c['path'], 'shared', c['name'], note))
    return out


def declared_source_paths(repo, user_config=None):
    """-> [(path, level, name, note)] for every practice source this repo and
    this person DECLARE, at the paths load_config() resolves -- without
    load_config()'s self-heal, validation or anything else that can clone,
    fetch or write. For a hook that must be fast and never change the disk:
    the freshness guard checks exactly the clones the loader reads, so a
    stale second copy elsewhere cannot pass for the live one (2026-09-30).

    `note` is '' for a clone that is there, or why it cannot be checked (not
    cloned yet, no user config): the caller says so in one line and never
    blocks on it. The repo itself and its repo-local source are left out:
    they are this checkout, which is checked as the project. So is a set
    copied in (is_vendored()): vendored_source_paths() lists those, and a
    set the person brings that this repo copies in is left out by name."""
    repo_root = pathlib.Path(repo).resolve()
    out = []
    declared_names = set()
    try:
        cfg = json.loads((repo_root / REPO_CONFIG).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        cfg = {}
    gone = deleted_sets(user_config=user_config)
    for entry in (cfg.get('sources') if isinstance(cfg, dict) else None) or []:
        if not isinstance(entry, dict) or not entry.get('path'):
            continue
        level = normalize_level(entry.get('level'))
        if level in ('repo-local', 'individual'):
            continue
        if level == 'shared' and entry.get('name') in gone:
            continue
        declared_names.add(entry.get('name'))
        if is_vendored(entry):
            continue
        path = _declared_path(repo_root, entry['path'])
        if is_repository_itself(path, entry.get('name'), repo_root):
            continue
        note = '' if (path / '.git').exists() else 'not cloned here yet'
        out.append((str(path), level, entry.get('name') or level, note))
    user_cfg_path = pathlib.Path(user_config) if user_config else pathlib.Path(
        os.environ.get(USER_CONFIG_ENV, str(DEFAULT_USER_CONFIG))).expanduser()
    try:
        ind = json.loads(user_cfg_path.read_text(encoding='utf-8')).get('individual')
    except (OSError, ValueError, AttributeError):
        ind = None
        out.append(('', 'individual', DEFAULT_INDIVIDUAL_NAME,
                    f'no readable {user_cfg_path}, so the individual set is not known here'))
    if isinstance(ind, dict) and ind.get('path'):
        path = pathlib.Path(ind['path']).expanduser().resolve()
        if not is_repository_itself(path, ind.get('name'), repo_root):
            note = '' if (path / '.git').exists() else 'not cloned here yet'
            out.append((str(path), 'individual',
                        ind.get('name') or DEFAULT_INDIVIDUAL_NAME, note))
        have = {pathlib.Path(p).resolve() for p, *_ in out if p}
        # A set carried inside a copy is the repository's too.
        declared_names |= {n for _p, _l, n, _note in
                           vendored_source_paths(repo_root)}
        for b in brought_sources(path, warn=False):
            bp = pathlib.Path(b['path']).resolve()
            # The repository's own declaration wins, by name, as in
            # load_config(): a set it copies in is not a clone to look for.
            if bp in have or b['name'] in declared_names \
                    or is_repository_itself(bp, b['name'], repo_root):
                continue
            if no_ladders() and LADDER_CAPABILITY in source_provides(bp):
                continue
            note = '' if (bp / '.git').exists() else 'not cloned here yet'
            out.append((str(bp), 'shared', b['name'], note))
    return out


def off_base_sources(repo, user_config=None):
    """-> [(name, path, where, base)] for every practice source declared or
    brought here whose clone is not on its base branch: `where` is "branch
    X" or "a detached HEAD at <sha>". The loader reads a set from whatever
    its clone has checked out, so these are the rules of that branch, not
    of the set as published.

    2026-10-18: a set's clone was a symlink to the session's own working
    checkout of that set. While the session worked on a feature branch, and
    once detached, every repository that brings the set read its rules from
    there, and nothing said so. Said at session start, rather than read
    from the base branch's tree: a person trying a change to their own set
    may want exactly that, and now they are told it is happening."""
    out = []
    for path, _level, name, note in declared_source_paths(repo, user_config):
        if note or not path:
            continue
        r = subprocess.run(['git', '-C', path, 'symbolic-ref', '--short', '-q',
                            'HEAD'], capture_output=True, text=True)
        head = r.stdout.strip() if r.returncode == 0 else ''
        base = _base_branch_of(path)
        try:
            trunk = json.loads((pathlib.Path(path) / REPO_CONFIG).read_text(
                encoding='utf-8')).get('trunk') or 'main'
        except (OSError, ValueError, AttributeError):
            trunk = 'main'
        if head in (base, trunk, 'main'):
            continue
        if not head:
            r = subprocess.run(['git', '-C', path, 'rev-parse', '--short=12',
                                'HEAD'], capture_output=True, text=True)
            if r.returncode != 0:
                continue
            where = f'a detached HEAD at {r.stdout.strip()}'
        else:
            where = f'branch {head}'
        out.append((name, path, where, base))
    return out


def off_base_notes(repo, user_config=None):
    """-> one line per off_base_sources() entry, for the session to read."""
    return [f"precedent resolve: {name} is read from {where} of its clone at "
            f"{path}, not from {base}, so the rules this session takes from "
            f"it are that branch's. Switch it back with `git -C {path} switch "
            f"{base}` once the work there is done, unless trying that "
            f"branch's rules is the point."
            for name, path, where, base in off_base_sources(repo, user_config)]


def _base_branch_of(path):
    """-> the branch a source clone is checked against: its own precedent.json
    base_branch, else main."""
    try:
        base = json.loads((pathlib.Path(path) / REPO_CONFIG).read_text(
            encoding='utf-8')).get('base_branch')
    except (OSError, ValueError, AttributeError):
        base = None
    return base if isinstance(base, str) and base.strip() else 'main'


def load_config(repo, user_config=None):
    """-> list of {level, name, path}, lowest precedence first.

    The repo config may name universal, team, and repo-local sources. An
    individual source declared in a SHARED repo is refused by name, because
    that is the privacy boundary above, and a mistake that is silent here is
    a mistake nobody finds. A repo-local source's `path` must be EXACTLY
    "local" -- not the bare repo root (`"."`), and not some other
    subdirectory name a repo happened to pick. This used to be only a
    recommended convention (any path inside the repo passed validation) and
    two real, reproduced bugs are what closed that gap, not a style
    preference: (1) `path: "."` puts repo-local's own hand-authored
    practices/ in the exact same place tools/precedent_materialize.py's
    resolved output goes when a repo materializes into its own root --
    materializing a `path: "."` repo-local source into that same repo's own
    root silently overwrote the hand-authored source file the moment
    another source won resolution on a shared slug, with no trace left that
    it had ever held different content; a 2026-09-03 deep-check audit found
    a second, worse case surviving the first fix too (materialize()'s own
    prior output gets read back on the NEXT run as if this source had
    authored it). (2) two dependent repos that both installed Precedent
    picked two different subdirectory names for the same thing (`local/`
    in one, a bare `practices/` with no repo-local source declared at all
    in the other) -- structurally fine on its own, since the second repo
    simply had no repo-local practices yet, but it meant "where do this
    repo's own rules live" had no single answer a session could carry from
    one Precedent repo to the next, and the next repo to actually need one
    was free to pick a THIRD name. Fixing the name to "local" removes that
    degree of freedom: every repo-local source, in every repo, lives at
    `local/practices/`, so the answer travels.

    tools/precedent_materialize.py's `_self_referential_sources` remains
    as a separate, level-agnostic backstop (a UNIVERSAL source can
    legitimately sit at `path: "."` too, e.g. this repo's own
    self-hosted precedent.json) -- this validation prevents repo-local
    specifically from ever being declared at a colliding or inconsistent
    path in the first place, rather than relying on materialize() to catch
    it after the fact."""
    repo_root = pathlib.Path(repo).resolve()
    sources = []
    repo_cfg_path = repo_root / REPO_CONFIG
    if repo_cfg_path.exists():
        cfg = _read_json(repo_cfg_path, 'the repository config')
        for entry in cfg.get('sources', []):
            # A copy of a source's exported files holds no rules to load.
            if is_exports_only(entry):
                continue
            level = normalize_level(entry.get('level'))
            if level == 'individual':
                raise ResolveError(
                    f"{repo_cfg_path} declares an individual source "
                    f"({entry.get('name')!r}). A shared repository may only name "
                    f"sources everyone in it can read -- naming an individual set "
                    f"here leaks its existence and location to the whole team, and "
                    f"every other person's session would try to fetch a repository "
                    f"they cannot read. Declare it in your user-level config "
                    f"instead ({DEFAULT_USER_CONFIG}).")
            if level not in PRECEDENCE:
                raise ResolveError(
                    f"{repo_cfg_path}: source {entry.get('name')!r} has level "
                    f"{level!r}; expected one of {', '.join(PRECEDENCE)}.")
            # Compare the NORMALIZED path, not the raw string: "local/",
            # "./local" and "local" all name the identical directory, and a
            # strict `!= 'local'` on the raw JSON value refused the first
            # two as if they were a different, non-compliant path -- a real
            # bug found testing this rule, not a hypothetical one.
            raw_path = entry.get('path')
            normalized_path = (posixpath.normpath(raw_path)
                                if isinstance(raw_path, str) else raw_path)
            if level == 'repo-local' and normalized_path != 'local':
                raise ResolveError(
                    f"{repo_cfg_path} declares a repo-local source "
                    f"({entry.get('name')!r}) at path {entry.get('path')!r}. "
                    f"A repo-local source's `path` must resolve to exactly "
                    f"\"local\" (holding local/practices/) -- not the bare "
                    f"repo root (\".\") and not any other subdirectory "
                    f"name. This is a fixed convention, not a per-repo "
                    f"choice: it is what "
                    f"keeps repo-local's own hand-authored practices/ "
                    f"physically separate from tools/precedent_materialize.py's "
                    f"output directory (a `path: \".\"` repo-local source has "
                    f"silently lost its own hand-authored content to that "
                    f"tool before), and it is what lets a session that has "
                    f"seen one Precedent repo's repo-local practices find "
                    f"another's without re-deriving the name each time.")
            # practice: source-naming
            check_source_name(level, entry.get('name'), str(repo_cfg_path))
            warn_name_matches_path(level, entry.get('name'), entry['path'],
                                   str(repo_cfg_path))
            # Expand `~` and `$HOME` before joining. A source set declaring
            # the universal source cannot write a relative path that is
            # correct everywhere: an individual set is cloned to
            # $HOME/precedent-individual, and $HOME is /root on some
            # containers and /home/user on others, while the shared sets and
            # the consuming repo sit side by side. So "../BestPractice"
            # resolves from a shared set and names nothing from an individual
            # one. Same reasoning, and the same remedy, as
            # PRECEDENT_FRESHNESS_ALSO's "write the path as ~/name, never
            # spelled out". An already-relative path is unaffected: expansion
            # is a no-op on it, and the join still happens against repo_root.
            # practice: upstream-fix
            entry_path = _declared_path(repo_root, entry['path'])
            # practice: session-bootstrap -- a universal source declared but
            # not yet on disk (never cloned, because the SessionStart hook
            # that clones it never ran for this session -- see
            # _self_heal_universal_source above) gets one clone attempt now,
            # before load_source() reports it missing. A path that already
            # has a practices/ dir is left alone: this never re-clones or
            # refreshes an existing checkout, only creates an absent one.
            if level == 'universal' and not (entry_path / 'practices').is_dir():
                _self_heal_universal_source(repo_root)
            src = {'level': level, 'name': entry.get('name', level),
                   'path': str(entry_path)}
            # Where the source is cloned from, when that is not `<base
            # url>/<name>`: a bare repository name (joined to the base URL,
            # so a public consumer still names no account) or a full URL
            # (a private consumer only -- the leak gate's repo-reference
            # rule reads a public tree for exactly this). Optional; absent
            # means the repository is called what the source is.
            if entry.get('repo'):
                src['repo'] = str(entry['repo']).strip()
            if is_vendored(entry):
                src['vendored'] = True
            sources.append(src)
    # A copied set may carry another inside it (carried_sources). Added
    # here, before the person's own sets, so the name it takes is taken
    # for a brought set of the same name too; the repository's own
    # declaration of that set wins over the carried copy.
    sources.extend(carried_in_force(sources))

    user_cfg_path = pathlib.Path(user_config) if user_config else pathlib.Path(
        os.environ.get(USER_CONFIG_ENV, str(DEFAULT_USER_CONFIG))).expanduser()
    def _individual_entry():
        """The declared individual source, or None -- and None means
        'not usable from here', not merely 'the file is absent'.

        The three ways a too-early hook leaves this broken are distinct
        states on disk and used to be treated as one: no config file at
        all, a config file the hook created before it could write an
        `individual` entry, and an entry whose declared clone directory
        the hook never managed to create. Only the first triggered the
        self-heal, so a hook that got half-way through -- which is what a
        hook killed part-way by a failing `git clone` actually leaves --
        was reported as 'this person has no individual set' forever."""
        if not user_cfg_path.exists():
            return None, False, 'no-config-file'
        cfg = _read_json(user_cfg_path, 'the user config')
        ind = cfg.get('individual')
        if not ind or not ind.get('path'):
            return None, False, 'config-declares-none'
        path = pathlib.Path(ind['path']).expanduser()
        entry = {'level': 'individual',
                 'name': ind.get('name', DEFAULT_INDIVIDUAL_NAME),
                 'path': str(path)}
        if ind.get('repo_url'):
            entry['repo'] = str(ind['repo_url']).strip()
        return entry, (path / 'practices').is_dir(), 'declared'

    entry, usable, why = _individual_entry()
    heal = None
    if not usable:
        # practice: session-bootstrap -- a hook that ran too early to have
        # this session's own `add_repo` access yet (guaranteed on a fresh
        # session, not just possible) looks identical, from here, to "this
        # person has no individual set". Try once, now that the agent's own
        # turn (and its add_repo call) has actually happened, before
        # reporting the latter.
        heal = _self_heal_individual_source(repo_root)
        entry, usable, why = _individual_entry()
    # A DECLARED-but-unusable source is still appended: load_source() then
    # reports the real reason ("<path> has no practices/ directory") instead
    # of the source vanishing, which would be the same silence the self-heal
    # exists to break. Only a person who declared nothing gets no entry --
    # and THAT case is now diagnosed rather than passed over: see
    # _diagnose_no_individual, and INDIVIDUAL_STATUS for how it is reported.
    global INDIVIDUAL_STATUS
    INDIVIDUAL_STATUS = (None if entry is not None
                         else _diagnose_no_individual(why, heal, user_cfg_path,
                                                      repo_root))
    if INDIVIDUAL_STATUS and INDIVIDUAL_STATUS['certain'] is False:
        print(f"precedent resolve: {INDIVIDUAL_STATUS['message']}",
              file=sys.stderr)
    if entry is not None:
        # practice: source-naming -- _individual_entry()'s own default is a
        # default; any slug is a name. It is checked here rather than
        # carried into a MANIFEST.json that could never match it.
        check_source_name('individual', entry['name'], str(user_cfg_path))
        warn_name_matches_path('individual', entry['name'], entry['path'],
                               str(user_cfg_path))
        sources.append(entry)
        if usable:
            have = {s['name'] for s in sources}
            for b in brought_sources(entry['path']):
                # A repository that already declares the set wins: it is the
                # same set, and the repository's declaration is the one
                # everybody there reads.
                if b['name'] in have:
                    continue
                if is_repository_itself(b['path'], b['name'], repo_root):
                    continue
                sources.append(b)
    gone = deleted_sets(entry['path'] if entry is not None else None,
                        user_config=user_config)
    if gone:
        sources = [s for s in sources
                   if not (normalize_level(s['level']) == 'shared'
                           and s['name'] in gone)]
    if no_ladders():
        # D13: everything that provides the ladder leaves the session,
        # wherever it was declared.
        sources = [s for s in sources
                   if LADDER_CAPABILITY not in source_provides(s['path'])]
    sources.sort(key=lambda s: _precedence_rank(s['level']))
    # practice: session-bootstrap -- every load_config() caller (_check,
    # _paths, _show, _gate) is a chance to notice the rendered catalogue is
    # stale, not just a missing clone (_self_heal_universal_source above
    # only ever catches the latter). Only when this repo actually declares
    # something to render for: a bare load_config() call against a repo
    # with no sources has nothing SESSION_PRACTICES.md would carry.
    if sources:
        _self_heal_stale_render(repo_root)
    return sources


# IDENTITY MOVED OUT, AND IS RE-EXPORTED HERE (2026-09-10, the same day it
# landed). declared_identity() answers a question about a PERSON; everything
# else in this file answers one about a CATALOGUE. This module is
# CONSUMER_ENGINE_FILES-only on purpose -- a practice set resolves no
# catalogue -- but a practice set is precisely the repo that HAS an
# identity.json, so leaving the resolution here made
# `precedent-individual`'s own commit-author and buenos-aires-dates checks
# report SKIPPED inside the set they belong to. See
# tools/precedent_identity.py's own docstring for the whole reasoning.
#
# Re-exported rather than merely moved: a consuming repo that already calls
# precedent_resolve.declared_identity() keeps working, and there is one
# implementation behind both names.
from precedent_identity import (                                # noqa: F401
    NoDeclaredIdentity,
    declared_identity,
)


def mirrored_prefixes(repo):
    """-> tuple of repo-relative POSIX prefixes ("precedent/universal/",
    "process/upstream/") whose contents this repo MIRRORS from somewhere
    else, and therefore may not edit.

    THE ONE PLACE THIS QUESTION GETS ANSWERED, and why it moved here
    (2026-09-10). Several checks need it -- anything that scans prose and
    would otherwise report findings inside a vendored copy of somebody
    else's catalogue -- and each of them derived it privately from
    `process/manifest.json`'s `upstream.vendored_at`. That file is §1's
    bookkeeping. INSTALL.md §0 step 5 says outright to SKIP it, so in a §0
    install every one of those checks silently lost its exclusion and put
    the vendored catalogue back in scope. A real §0 install's run reported
    dozens of findings inside Precedent's own historical prose -- "states
    34 practices, but practices currently holds 121" -- none of them
    actionable, because editing a mirror is forbidden and the next sync
    would overwrite it anyway. The downstream workaround was to write a
    `process/manifest.json` carrying nothing but an `upstream` block,
    purely to feed a signal.

    `precedent.json` is the authority that EXISTS in exactly the repos
    `process/manifest.json` is missing from, so its declared source paths
    are read here alongside the manifest, and neither file is required.

    WHAT IS AND IS NOT A MIRROR. A declared source whose path resolves
    inside this repo is a vendored copy of another repo's catalogue: a
    mirror. Deliberately excluded from that:

      * the repo root itself -- a SOURCE SET declares `path: "."`, and its
        own `practices/` tree is hand-authored, not mirrored. Treating it
        as a mirror would blind every check inside a practice set to that
        set's own content.
      * `local/` -- the repo-local source is this repo's own practices, by
        the same reasoning (load_config refuses any other path for it).
      * a source resolving OUTSIDE this repo -- a live sibling clone is not
        in this repo's tree at all, so nothing here can report on it.

    The materialized `practices/` tree is also NOT listed, on purpose. It
    is generated, but it is where a consuming repo's practices actually
    live and where several checks are supposed to look; excluding it would
    trade unactionable findings for missing ones.

    Never raises: a caller is a check that must degrade to "exclude
    nothing" rather than take a run down. An empty tuple is a valid,
    meaningful answer -- it is what a source set and a fresh repo return."""
    repo_root = pathlib.Path(repo).resolve()
    prefixes = set()

    def _add(candidate):
        try:
            resolved = pathlib.Path(candidate)
            if not resolved.is_absolute():
                resolved = (repo_root / resolved)
            resolved = resolved.resolve()
            rel = resolved.relative_to(repo_root).as_posix()
        except (ValueError, OSError):
            return                      # outside this repo, or unreadable
        if rel in ('', '.', 'local'):
            return                      # this repo's own, hand-authored
        prefixes.add(rel.rstrip('/') + '/')

    # SIGNAL 1: §1's own bookkeeping, which is what every private copy of
    # this logic read, and which a §0 install does not have.
    try:
        manifest = json.loads(
            (repo_root / 'process' / 'manifest.json').read_text(
                encoding='utf-8'))
        vendored_at = (manifest.get('upstream') or {}).get('vendored_at')
        if vendored_at:
            _add(vendored_at)
    except (ValueError, OSError, AttributeError, TypeError):
        pass

    # SIGNAL 2: the classic §1 layout, whether or not a manifest says so --
    # a repo with the tree and no manifest is a half-finished install, not
    # a repo that owns that tree.
    if (repo_root / 'process' / 'upstream').is_dir():
        _add('process/upstream')

    # SIGNAL 4: a domain pack vendored beside the catalogue, recorded in its
    # own process/manifest_<pack>.json (practice_audit.py audits every
    # process/manifest*.json the same way). Its `upstream.repo` names where
    # it comes from; a repository that IS the pack's source records null
    # there, and its tree is its own. 2026-10-10: the file-header stamper,
    # which skips mirrors, stamped a voice pack's README in three consuming
    # repositories, and each next pack sync refused it as local drift.
    for manifest in sorted((repo_root / 'process').glob('manifest_*.json')):
        try:
            upstream = json.loads(manifest.read_text(encoding='utf-8')).get('upstream') or {}
            if upstream.get('repo') and upstream.get('vendored_at'):
                _add(upstream['vendored_at'])
        except (ValueError, OSError, AttributeError, TypeError):
            pass

    # SIGNAL 3: every source this repo VENDORS, read off precedent.json.
    # load_config() is deliberately not used: it resolves the individual
    # source, which can self-heal by running a hook and cloning a repo --
    # far too much machinery for a caller that only wants to know which of
    # its own directories are copies.
    try:
        declared = json.loads(
            (repo_root / 'precedent.json').read_text(
                encoding='utf-8')).get('sources') or []
        for entry in declared:
            path = (entry or {}).get('path')
            if path:
                _add(path)
    except (ValueError, OSError, AttributeError, TypeError):
        pass

    return tuple(sorted(prefixes))


def synced_copies(repo):
    """-> frozenset of repo-relative paths that a process/manifest*.json
    records as a whole-file copy kept in step with upstream: an entry with
    granularity "file" (the default) and status "synced" (the default).

    mirrored_prefixes answers for whole vendored trees; this answers for the
    single files a consumer keeps beside its own -- a template it rendered
    once and tracks, like GETTING_STARTED.md. practice_audit.py holds each
    to its recorded sha256, and reports any change as DRIFT until it is
    exported upstream. So nothing that writes on its own may touch one: on
    2026-10-15 the commit-time file-header fixer stamped a synced
    GETTING_STARTED.md on an edit and again on a byte-for-byte restore, and
    the audit refused the landing each time. A person's own edit is still
    theirs to make and export; a tool's stamp is not.

    Never raises; a repository with no manifest has no synced copies."""
    repo_root = pathlib.Path(repo).resolve()
    out = set()
    for manifest in sorted((repo_root / 'process').glob('manifest*.json')):
        try:
            entries = json.loads(manifest.read_text(encoding='utf-8')).get('entries') or []
        except (ValueError, OSError, AttributeError):
            continue
        for e in entries:
            if not isinstance(e, dict) or not e.get('local_path'):
                continue
            if e.get('granularity', 'file') == 'file' \
                    and e.get('status', 'synced') == 'synced':
                out.add(pathlib.PurePosixPath(e['local_path']).as_posix())
    return frozenset(out)


def declared_record_paths(repo):
    """-> precedent.json's `record_paths` entries ({"path", "reason"}), as
    path strings; an entry ending in "/" covers a directory. A whole record
    file names paths and practices as they were -- a migration record, a
    dated audit -- and the repository declares it, with its reason. THE ONE
    READER of that list: precedent_check's link and lineage checks and
    precedent_practice_refs' citation scan all ask here. Never raises; a
    missing or unreadable precedent.json declares nothing."""
    return _declared_path_list(repo, 'record_paths')


def declared_content_paths(repo):
    """-> precedent.json's `content_paths` entries, as path strings; an
    entry ending in "/" covers a directory. Content is the person's own
    material -- a personal to-do list, notes, a manuscript -- kept in the
    repository but not written by a session's work, so the engine's checks
    about session work skip it: doc_lint's open-item check (practice:
    todo-is-a-handoff) and its unglossed-acronym scan, warning and gate
    alike (practice: acronyms-glossary). Checks about a document an outside
    reader sees (links, process residue) still read it. Entries take the
    record_paths shape: a string, or {"path", "reason"}. THE ONE READER of
    that list; never raises, and a missing or unreadable precedent.json
    declares nothing. Reported by a consuming repository, 2026-10-13: a
    personal to-do list's own `- [ ]` lines were refused as unexplained
    open items."""
    return _declared_path_list(repo, 'content_paths')


def in_declared_paths(path, declared):
    """True when the repository-relative `path` is one of `declared`, or
    sits under one ending in "/" -- the one matching rule record_paths and
    content_paths share."""
    rel = str(path).replace('\\', '/')
    if rel.startswith('./'):
        rel = rel[2:]
    return any(rel == d or (d.endswith('/') and rel.startswith(d))
               for d in declared)


def _declared_path_list(repo, key):
    try:
        cfg = json.loads((pathlib.Path(repo) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for e in (cfg.get(key) if isinstance(cfg, dict) else None) or []:
        path = e.get('path') if isinstance(e, dict) else e
        if isinstance(path, str) and path.strip():
            out.append(path.strip())
    return out


class NotBindingError(Exception):
    """A `not_binding` declaration that is itself malformed. Raised rather
    than tolerated: an exemption mechanism that silently ignores its own bad
    entries is a way to opt out of a rule by typo."""


def load_not_binding(repo, user_config=None):
    """-> {slug: reason} for practices this repo declares are IN FORCE at
    their source but do NOT bind this repository.

    WHY THIS VOCABULARY EXISTS (2026-09-06, closing TODO's
    `unreachable-practices`). Of 114 practices in force in Precedent's own
    repo, 43 were reachable by no loading channel at all -- and running the
    source-supplied checks against the tree showed the answer is not "turn
    them all on": some pass, some report real findings, and some report
    things this repo cannot act on because THE PRACTICE IS ABOUT A DIFFERENT
    KIND OF REPOSITORY (one a single person authors alone, or a practice
    set's own shipped content). The system had no way to say "in force at
    this level, does not bind this repo", so silence was doing that job --
    which is why a forgotten rule and a deliberately-inapplicable one looked
    identical.

    WHY IT IS DECLARED BY THE CONSUMING REPO, not by the practice. Whether a
    rule binds is a property of the PAIR, not of the rule: `commit-author`
    binds a repo one person authors alone and not one with many
    contributors, and the practice cannot know which repos it will reach.
    The repo knows why a rule does not bind it; the practice does not.

    WHY EVERY ENTRY NEEDS A WRITTEN REASON. An exemption list is a way to
    opt out of rules, so the guard has to be that opting out is *visible and
    argued*, never merely declared. A reasonless entry is refused, a stale
    entry (naming a slug nothing puts in force) is reported by the caller,
    and `severity: blocking` cannot be exempted at all -- the same rule the
    resolver already applies to precedence, for the same reason: a blocking
    practice is precisely the one no downstream declaration may switch off.

    This is NOT a way to silence a rule that is merely inconvenient. The
    reason is read by people, and the audit that reads it is
    practices/full-practice-audit.md."""
    repo_root = pathlib.Path(repo).resolve()
    out = {}
    cfg_path = repo_root / REPO_CONFIG
    if not cfg_path.exists():
        return out
    cfg = _read_json(cfg_path, 'the repository config')
    raw = cfg.get('not_binding', [])
    if not isinstance(raw, list):
        raise NotBindingError(
            f"{cfg_path}: `not_binding` must be a list of "
            f"{{slug, reason}} objects, got {type(raw).__name__}.")
    for entry in raw:
        if not isinstance(entry, dict):
            raise NotBindingError(
                f"{cfg_path}: every `not_binding` entry must be an object "
                f"with `slug` and `reason`, got {entry!r}.")
        slug = entry.get('slug')
        reason = (entry.get('reason') or '').strip()
        if not slug:
            raise NotBindingError(
                f"{cfg_path}: a `not_binding` entry has no `slug`: {entry!r}.")
        if not reason:
            raise NotBindingError(
                f"{cfg_path}: `not_binding` entry {slug!r} has no `reason`. "
                f"An exemption without a stated reason is the same silence "
                f"this mechanism exists to replace -- say why the rule does "
                f"not bind this repository.")
        out[slug] = reason
    return out


def missing_source_reason(path, name=None):
    """-> why the source declared at `path` gives no practices: "has no
    practices/ directory" only when something is there, else "not cloned
    at <path>", naming a clone of the same set found elsewhere on disk.

    2026-10-18: a push was refused because a shared set "did not load", and
    the session check said "/home/user/precedent-shared-writing has no
    practices/ directory" -- but nothing was at that path: the set was
    cloned at /root/precedent-shared-writing, while the repository declares
    ../precedent-shared-writing. The message sent the session looking inside
    a directory that did not exist."""
    p = pathlib.Path(path).expanduser()
    if p.exists():
        return f"{p} has no practices/ directory"
    why = f"not cloned at {p} (nothing is at that path)"
    other = clone_elsewhere(name or p.name, p)
    if other:
        why += (f"; a clone of it is at {other}, which is not where it is "
                f"declared -- clone it at {p}, or point the declaration there")
    return why


def _repo_tail(spec):
    """-> the lowercased repository name at the end of `spec`: a bare name,
    an owner/repo path or a full clone URL, with any .git suffix dropped."""
    tail = str(spec or '').strip().rstrip('/').rsplit('/', 1)[-1]
    tail = tail.rsplit(':', 1)[-1]
    return (tail[:-4] if tail.endswith('.git') else tail).lower()


def _origin_url(clone):
    """-> the origin URL in `clone`'s own .git/config, read off the file so
    a scan of a home directory starts no process per folder; '' when
    there is none."""
    try:
        text = (pathlib.Path(clone) / '.git' / 'config').read_text(
            encoding='utf-8', errors='replace')
    except OSError:
        return ''
    m = re.search(r'\[remote "origin"\][^\[]*?^\s*url\s*=\s*(\S+)', text,
                  re.M | re.S)
    return m.group(1) if m else ''


def clone_elsewhere(name, declared, any_clone=False, repo=None, near=()):
    """-> the first directory holding `name`'s clone with a practices/ tree
    in each of `near` and then the places sessions clone to (the home
    directory, /root, /home/user, beside the declared path), other than `declared`
    itself; or None. With `any_clone`, any git clone of it will do: a source
    copied in for its exports alone may have no practices at all.

    A clone is found by its folder name, matched without regard to case,
    or by its origin URL naming the source's repository (`repo`, a bare
    name or a URL; absent means the repository is called `name`).

    WHY (2026-10-30). This matched only `<base>/<name>` exactly, so a
    clone attached by add_repo under its repository's own spelling
    (../SomeSet for a source named "someset") read as "no clone on this
    machine" to Update Vendors; the BestPractice clone itself was already
    found by its origin (precedent_vendor_engine.find_source_clones), and
    a clone under another folder name now is too."""
    if not name:
        return None
    try:
        want = pathlib.Path(declared).expanduser().resolve()
    except OSError:
        want = None
    wanted = {str(name).lower(), _repo_tail(repo or name)}
    bases = [pathlib.Path(b) for b in near if b] + [
        pathlib.Path.home(), pathlib.Path('/root'), pathlib.Path('/home/user'),
        pathlib.Path(declared).expanduser().parent]

    def usable(cand):
        try:
            return cand.resolve() != want and (
                (cand / 'practices').is_dir()
                or (any_clone and (cand / '.git').exists()))
        except OSError:
            return False

    for base in bases:
        if usable(base / name):
            return base / name
    for base in bases:
        try:
            kids = sorted(k for k in base.iterdir() if k.is_dir()
                          and not k.name.startswith('.'))
        except OSError:
            continue
        for cand in kids:
            if cand.name.lower() in wanted and usable(cand):
                return cand
        for cand in kids:
            if _repo_tail(_origin_url(cand)) in wanted and usable(cand):
                return cand
    return None


# What precedent_materialize.py leaves at the root of every tree it writes.
INSTALL_MANIFEST = 'MANIFEST.json'


def installed_copies(path, own_name):
    """-> {slug: the source it was copied from} for each practice an install
    wrote into `path`'s practices/ from a source other than `own_name`. Read
    off the MANIFEST.json precedent_materialize.py leaves at the root of
    every tree it writes, which records each copy's source; {} when there is
    none.

    WHY (2026-10-19, spec/A_SET_EXPORTS_ONLY_ITS_OWN_RULES.md). An install
    writes every resolved practice into a repository's practices/, and a
    practice set keeps its own rules in that same folder, in the same
    format. A repository that had Precedent installed like a project and
    then became a set, or that someone declares as a source, would hand
    every copy on as its own rule, at its own level: in the reproduction,
    170 universal rules replaced by frozen copies and a person's own rules
    republished as a shared set's."""
    try:
        data = json.loads((pathlib.Path(path) / INSTALL_MANIFEST)
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or not str(
            data.get('generated_by') or '').endswith('precedent_materialize.py'):
        return {}
    out = {}
    for row in data.get('practices') or []:
        if isinstance(row, dict) and row.get('slug') and row.get('source') \
                and row['source'] != own_name:
            out[str(row['slug'])] = str(row['source'])
    return out


def load_source(source):
    """-> ({slug: practice}, missing_reason or None). A source directory holds
    its practices in practices/, the same layout Precedent itself uses.

    Only the source's OWN practices: one an install copied there from another
    source is left out and listed in source['installed_copies']
    (installed_copies() says why)."""
    d = pathlib.Path(source['path']) / 'practices'
    if not d.is_dir():
        return {}, missing_source_reason(source['path'], source.get('name'))
    # practice: source-naming -- identity is read off the source, never
    # inferred from its name.
    source['manifest'] = check_source_manifest(source)
    copies = installed_copies(source['path'], source['name'])
    source['installed_copies'] = []
    out = {}
    for f in sorted(d.glob('*.md')):
        if f.stem in copies:
            source['installed_copies'].append(
                {'slug': f.stem, 'source': source['name'], 'file': str(f),
                 'copied_from': copies[f.stem], 'why': 'an install copied it'})
            continue
        try:
            fm, sections = sp._read_practice_file(f)
        except sp.PracticeFileError as e:
            raise ResolveError(f"{source['name']}: {e}")
        slug = fm.get('slug', f.stem)
        if slug in out:
            raise ResolveError(
                f"{source['name']}: two practices claim the slug {slug!r} "
                f"({out[slug]['file']} and {f}). Slugs are identities; the "
                f"resolver cannot choose between two at the same level.")
        out[slug] = {'slug': slug, 'level': source['level'],
                     'source': source['name'], 'file': str(f), 'fm': fm,
                     'sections': sections}
    return out, None


def _requires(fm):
    """-> the capabilities a practice's `requires:` names, as a set."""
    raw = fm.get('requires')
    if raw in (None, '', 'null', '[]'):
        return set()
    try:
        got = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        got = [raw]
    if isinstance(got, str):
        got = [got]
    return {str(x).strip() for x in got or [] if str(x).strip()}


def resolve(sources, context=(), targets=()):
    """-> {'practices': {slug: practice}, 'shadowed': [...], 'blocked': [...],
           'missing': [...], 'retired': [...]}

    Sources are walked lowest precedence first, so a later source simply
    replaces what an earlier one put in place -- except where the practice it
    would replace is `severity: blocking`, which no source ranked above it
    can override by precedence alone (see _is_blocking).

    `context` is sources in force for this person that the caller will not
    write: the sets a person brings, left out of a committed view
    (spec/LADDER_OPT_IN_PLAN.md D6). They are never in the result, but what
    they provide counts for the person's own `requires`, and settles only
    the person's own deduplicated stubs: a stub in a source the repository
    declares is settled by declared sources and `targets` alone, so a
    committed view comes out the same whoever runs the sync (2026-12-06). Without that, a
    sync that left a brought set out also dropped every rule that needs the
    ladder it provides (found by a consumer rehearsal, 2026-10-03).

    `targets` is narrower: sources whose rules in force count only as where
    a deduplicated stub points, never for `requires`. A measurement that
    renders without the brought sets passes them here, so a rule moved into
    one is not kept in force from its old stub and charged to the set it
    left (precedent_session_practices.individual_share, 2026-10-28)."""
    by_source, missing = [], []
    for s in sources:
        loaded, why = load_source(s)
        if why:
            missing.append({'level': s['level'], 'name': s['name'], 'reason': why})
            continue
        by_source.append((s, loaded))

    resolved, shadowed, blocked, retired = {}, [], [], []
    copies = [c for s, _l in by_source for c in s.get('installed_copies') or []]
    # Tracks, per precedence level, which `overrides:` target has already
    # been claimed by a practice at that same level. Two practices at the
    # SAME level naming the same target are a collision the plan requires
    # to fail loudly (PRACTICE_ENGINE_PLAN.md, "Precedence, and the One Case
    # Where the Individual Does Not Win": "the resolver fails loudly if two
    # same-level practices claim one slug"). Without this, the second
    # same-level practice to process finds its target already deleted from
    # `resolved` by the first -- `resolved.get(ov)` comes back None, the
    # `if prior_ov is not None:` guard below is skipped entirely, and the
    # second practice's override intent vanishes with no error, no shadow
    # entry, and no trace in `--explain` for either practice. Keyed by level
    # rather than by source, since the collision is about two practices the
    # resolver cannot order relative to each other -- there is no precedence
    # between them to fall back on -- regardless of which source(s) at that
    # level they came from.
    override_claims_by_level = {}
    # `requires` (spec/LADDER_OPT_IN_PLAN.md D11, 2026-10-02): a practice
    # that names a capability is in force only while a source in force
    # provides it -- a person's own "for me, the ladder" rule goes quiet in
    # a session started with PRECEDENT_NO_LADDERS, which load_config has
    # already applied to `sources`. Left out, not retired: nothing about the
    # practice is stale, the session simply does not have what it needs.
    provided = set(ENGINE_CAPABILITIES)
    for _s, _loaded in by_source:
        provided |= source_provides(_s['path'])
    # slug -> the brought set it is in force in, for a caller saying where
    # a deduplicated rule went (precedent_sync_views, 2026-10-28).
    in_context = {}
    # What a brought set provides counts for the PERSON's own rules only (an
    # individual set's "for me, the ladder"). A rule a repository declares
    # stays keyed to what the repository declares, so a committed view comes
    # out the same whoever regenerates it (spec/LADDER_OPT_IN_PLAN.md, test E).
    provided_for_person = set(provided)
    for _s in context or ():
        provided_for_person |= source_provides(_s['path'])
        _loaded, _why = load_source(_s)
        for slug, p in (_loaded or {}).items():
            if bv._json_str(p['fm'].get('status', 'active')) == IN_FORCE_STATUS:
                in_context.setdefault(slug, _s.get('name'))
    # Only `targets` settle where a deduplicated stub in a DECLARED source
    # points. A brought set in `context` used to settle it too, so a stub
    # in a declared set whose target lives
    # in a set one person brings was retired in that person's sync and
    # written back in everyone else's: the committed practices/, AGENTS.md
    # and MANIFEST.json depended on whose container ran the sync, and each
    # kind failed the other's --check (two_am, 2026-12-05 and 2026-12-06).
    # What a brought set holds is still reported (`in_context`), and still
    # reaches its person through the untracked session file.
    stub_targets = {}
    for _s in targets or ():
        _loaded, _why = load_source(_s)
        for slug, p in (_loaded or {}).items():
            if bv._json_str(p['fm'].get('status', 'active')) == IN_FORCE_STATUS:
                in_context.setdefault(slug, _s.get('name'))
                stub_targets.setdefault(slug, _s.get('name'))
    for _s, loaded in by_source:                      # lowest precedence first
        claims = override_claims_by_level.setdefault(_s['level'], {})
        for slug, practice in sorted(loaded.items()):
            if bv._json_str(practice['fm'].get('status', 'active')) != IN_FORCE_STATUS:
                retired.append(practice)
                continue
            needs = _requires(practice['fm'])
            has = provided_for_person if _s['level'] == 'individual' else provided
            if needs and not needs <= has:
                continue
            # A practice replaces the same slug from a lower source, and may
            # additionally name a differently-named lower practice in
            # `overrides:`.
            ov = bv._json_str(practice['fm'].get('overrides', 'null'))
            has_override = bool(ov) and ov != 'null' and ov != slug

            # Check the practice's OWN slug first. If a blocking prior holds
            # it, this practice never enters `resolved` at all -- so it must
            # not be allowed to act on `overrides:` either. The two used to
            # be processed as independent targets in one loop: an own-slug
            # block set `own_slug_refused` but the loop had already moved on
            # to the `overrides:` target, deleting and "shadowing" it even
            # though the practice that supposedly did the shadowing was never
            # actually activated. Ordering this as own-slug-first, with an
            # early return on refusal, makes that combination impossible
            # rather than merely untested.
            prior_own = resolved.get(slug)
            if prior_own is not None and _is_blocking(prior_own):
                blocked.append({'slug': slug, 'kept': prior_own, 'refused': practice})
                continue
            # A byte-for-byte copy of a weaker source's rule is not an
            # override: it changes nothing today and freezes the rule at the
            # day it was copied. The original stays in force. (2026-10-19,
            # spec/A_SET_EXPORTS_ONLY_ITS_OWN_RULES.md: the copy an install
            # leaves without its MANIFEST.json, or one made by hand.)
            if prior_own is not None and prior_own['level'] != practice['level'] \
                    and _same_bytes(prior_own['file'], practice['file']):
                copies.append({'slug': slug, 'source': practice['source'],
                               'file': practice['file'],
                               'copied_from': prior_own['source'],
                               'why': 'identical to the rule it would replace'})
                continue

            if has_override:
                prior_claim = claims.get(ov)
                if prior_claim is not None:
                    raise ResolveError(
                        f"{practice['source']} ({practice['slug']!r}) and "
                        f"{prior_claim['source']} ({prior_claim['slug']!r}) are "
                        f"both {_s['level']}-level practices that name "
                        f"`overrides: {ov}`. Two same-level practices cannot "
                        f"both claim one slug -- pick one, or point one of "
                        f"them at a different target.")
                claims[ov] = practice

                prior_ov = resolved.get(ov)
                if prior_ov is not None:
                    if _is_blocking(prior_ov):
                        blocked.append({'slug': ov, 'kept': prior_ov, 'refused': practice})
                    else:
                        shadowed.append({'slug': ov, 'shadowed': prior_ov, 'by': practice})
                        del resolved[ov]

            if prior_own is not None and not _is_blocking(prior_own):
                # Two DIFFERENT sources at the SAME level claiming one slug
                # is not a precedence question -- there is no precedence
                # between them to fall back on, so the winner would be
                # whichever the config happens to list second. The plan
                # says this fails loudly ("the resolver fails loudly if two
                # same-level practices claim one slug"), and until
                # 2026-09-06 it did not: two shared sources with a shared
                # slug resolved silently to the later one, reported only as
                # an `overridden:` notice on stderr that reads exactly like
                # a legitimate higher-level override. load_source() already
                # refuses this WITHIN one source; this is the same rule
                # across sources at one level.
                if prior_own['level'] == practice['level']:
                    raise ResolveError(
                        f"{practice['source']} and {prior_own['source']} are "
                        f"both {practice['level']}-level sources and both "
                        f"define the practice {slug!r} "
                        f"({practice['file']} and {prior_own['file']}). Slugs "
                        f"are identities; nothing orders two sources at the "
                        f"same level, so there is no answer to which one "
                        f"wins -- rename one of them, retire one, or move "
                        f"one to a different level.")
                shadowed.append({'slug': slug, 'shadowed': prior_own, 'by': practice})
            resolved[slug] = practice
    # A non-active practice's forwarding address, checked against what this
    # resolution actually put in force -- the callable build_views'
    # status_contract_violation asks for and, until 2026-09-14, only the
    # harness ever passed. Every set and consumer ran the shape check alone,
    # so `in_force_at:` naming a slug that resolved nowhere was reported by
    # nothing they could run (practice: verify-postcondition). This is the
    # state a rule is in when it was withdrawn at one level and the landing
    # at the other never reached this repo: a copy-and-delete, a destination
    # set not declared here, or a universal landing this consumer has not
    # taken yet.
    # Deduplicated ones only: a retirement's own contract (a Story saying
    # why nobody wants the rule) is the publishing set's to keep, and its
    # own check reports it there; repeating it into every consumer's sync
    # would be noise nobody downstream can act on.
    # The forwarding address is followed, not just looked up: a
    # deduplication may name a slug that is itself a deduplicated stub one
    # level down. Renaming go-merge to go-update on 2026-09-26 left a
    # universal `go-merge` stub forwarding to `go-update`, and an individual
    # set's own `go-merge`, deduplicated against the universal one, read IN
    # FORCE NOWHERE in every consumer -- the rule was live the whole time,
    # one hop further on.
    dangling, keep = [], []
    for practice in retired:
        if bv.practice_status(practice['fm']) != bv.DEDUPLICATED_STATUS:
            continue
        # A person's own stub may be settled by a set that person brings:
        # both are only ever on that person's disk, so every sync that sees
        # the stub sees its target too (2026-10-28).
        own_stub = practice['level'] == 'individual'
        msg = bv.status_contract_violation(
            practice['fm'], practice.get('sections'),
            slug_in_force=lambda s: (s in stub_targets or (own_stub and s in in_context) or follow_in_force_at(
                s, resolved, retired) is not None))
        if msg:
            entry = {'slug': practice['slug'], 'source': practice['source'],
                     'level': practice['level'], 'file': practice['file'],
                     'why': msg}
            # A universal copy withdrawn ON PURPOSE to a set this repo does
            # not declare is not "the deduplication that silently loses a
            # rule": precedent_move.py wrote down where it went and that the
            # reach loss was accepted. Said as that, so a reader can act on
            # it (declare the set) instead of hunting a bug. Still reported
            # -- the rule does not bind here, and whether that is fine is
            # this repo's call.
            gone = withdrawn_from_universal(practice.get('sections'))
            if gone and withdrawn_to_level(practice.get('sections')) == 'individual':
                # An individual set is a person's, from their own user
                # config: no repository declares one, so "declare that set"
                # was advice nobody could take (2026-10-17).
                entry.update(withdrawn_on=gone[0], withdrawn_to=gone[1],
                             why=(f"withdrawn from universal on {gone[0]}; in "
                                  f"force only in {set_ref(gone[1])}, which a "
                                  f"person brings in their own user config -- "
                                  f"no repository declares it, so only that "
                                  f"person's sessions get it"))
            elif gone:
                entry.update(withdrawn_on=gone[0], withdrawn_to=gone[1],
                             why=(f"withdrawn from universal on {gone[0]}; in "
                                  f"force in `{gone[1]}` -- declare that set "
                                  f"to keep it"))
            elif practice['level'] != 'universal' and practice['slug'] not in resolved:
                # A SET'S copy only. A universal copy pointing at a set this
                # repo does not declare is the person's call, asked by Update
                # Vendors and answerable with not_in_force_here; keeping it
                # would override that answer. A set's copy points the other
                # way, at a source every repo takes, so its target is only late.
                keep.append((practice, msg))
                entry.update(kept_in_force=True,
                             why=f"{msg} -- kept in force here from this copy until "
                                 f"its target arrives (Update Vendors brings it)")
            dangling.append(entry)
    # KEPT IN FORCE UNTIL ITS TARGET ARRIVES (2026-10-16). A set handed the
    # rule on, and the copy it was handed to has not reached this repository
    # yet -- a vendored catalogue older than the set. Dropped, the rule bound
    # nowhere and the sync still said OK; in a consuming repository that was
    # curly-quotes, until Update Vendors brought the universal copy. The
    # handed-on copy still carries the whole rule, so it binds here, said so
    # on every sync, until its target resolves and it stands down by itself.
    # A set's copy only, never universal's (above). Applied only after every
    # copy was judged against what resolved on its own: kept one at a time, a kept copy made the next one in a chain or a
    # cycle look satisfied, and that one went unreported.
    for practice, msg in keep:
        retired.remove(practice)
        resolved.setdefault(practice['slug'], dict(practice, kept_in_force=msg))
    return {'practices': resolved, 'shadowed': shadowed, 'blocked': blocked,
            'missing': missing, 'retired': retired, 'dangling': dangling,
            'copies': copies, 'in_context': in_context}


def _same_bytes(a, b):
    try:
        return pathlib.Path(a).read_bytes() == pathlib.Path(b).read_bytes()
    except OSError:
        return False


def copies_note(copies):
    """-> one line naming the copies a resolution left out, or ''."""
    if not copies:
        return ''
    by = {}
    for c in copies:
        by.setdefault(c['source'], []).append(c)
    parts = [f"{len(v)} in {k} (copied from "
             f"{', '.join(sorted({c['copied_from'] for c in v}))})"
             for k, v in sorted(by.items())]
    return (f"left out {len(copies)} copied practice(s), not their sources' "
            f"own rules: {'; '.join(parts)}. A set exports only the rules it "
            f"writes (spec/A_SET_EXPORTS_ONLY_ITS_OWN_RULES.md); delete the "
            f"copies from that set's practices/ and its MANIFEST.json.")


# The Story line tools/precedent_move.py appends when it withdraws a
# universal practice with --accept-reach-loss: "Withdrawn from universal on
# <date>, deliberately, with --accept-reach-loss[ (approved by X)]:
# deduplicated here; the rule is in force only from the <level> set `<set>`
# now." Read back rather than stored as a new frontmatter field: a field
# would change the practice-file format every set and consumer vendors, and
# this sentence is already on every such stub.
# How a file outside an individual set names it: never by its name, which is
# its owner's (precedent_move.py, 2026-10-17). Read back as the set's "name"
# by the readers below, so a withdrawal to one still reads as a withdrawal.
AN_INDIVIDUAL_SET = 'an individual set'
_WITHDRAWN_RE = re.compile(
    r'Withdrawn from universal on (\d{4}-\d\d-\d\d)\b.*?'
    r'in force only from (?:the (\w+) set `([^`]+)`|(an individual set))', re.S)


def withdrawn_from_universal(sections):
    """-> (date, set name) when a deduplicated stub's ## Story records a
    deliberate withdrawal from universal, else None. The LAST such line
    wins, the way the latest Story line is the current record."""
    story = (sections or {}).get('story') or ''
    found = _WITHDRAWN_RE.findall(story)
    if not found:
        return None
    date, _level, name, unnamed = found[-1]
    return (date, name or unnamed)


def set_ref(name):
    """A set as a sentence names it: `name` in backticks, or 'an individual
    set' as it stands."""
    return name if name == AN_INDIVIDUAL_SET else f'`{name}`'


def withdrawn_to_level(sections):
    """-> the level of the set a universal stub's ## Story says the rule was
    withdrawn to ('individual' for one named only as an individual set), or
    None."""
    found = _WITHDRAWN_RE.findall((sections or {}).get('story') or '')
    if not found:
        return None
    _d, level, _n, unnamed = found[-1]
    return 'individual' if unnamed else normalize_level(level)


# The committed record precedent_move.py --withdraw-from-universal keeps of
# every rule it deleted from universal on purpose, one line each, in one of
# two shapes (withdrawn_record_line writes both, so writer and reader share
# them):
#   a rule:  "- <date>: `<slug>` withdrawn from universal, deliberately; in
#            force only from the <level> set `<name>`, ..."
#   a stub:  "- <date>: `<slug>` (a retired name that forwarded to <slug2>)
#            withdrawn from universal, deliberately; kept as history in the
#            <level> set `<name>`, ..."
# The file itself is gone, so no stub can say where it went; this line is
# the forwarding address. Shipped to consumers with the catalogue
# (checkin.py's VENDORING_RULES) so a sync there can tell a withdrawal from
# a loss. 2026-10-04: the four stubs the ladder took with it were written in
# the second shape by hand, this reader knew only the first, and the first
# consumer to update past them was refused on plan-it and push-directly.
WITHDRAWN_RECORD = 'record/WITHDRAWN_FROM_UNIVERSAL.md'
_WITHDRAWN_LINE_RE = re.compile(
    r'^- (\d{4}-\d\d-\d\d): `([^`]+)`(?: \([^)\n]*\))? withdrawn from '
    r'universal\b[^\n]*?(in force only from|kept as history in) '
    r'(?:the \w+ set `([^`]+)`|(an individual set))', re.M)
_WITHDRAWN_HISTORY = 'kept as history in'


def withdrawn_record_line(date, slug, level, name, approved_by, forwarded_to=None):
    """The record line for one withdrawal, newline included: a rule's shape,
    or, with `forwarded_to`, a retired name's. The one writer of the shapes
    _WITHDRAWN_LINE_RE reads. An individual set is named only as one: the
    record is in the public universal clone."""
    where = (AN_INDIVIDUAL_SET if normalize_level(level) == 'individual'
             else f'the {level} set `{name}`')
    if forwarded_to:
        return (f'- {date}: `{slug}` (a retired name that forwarded to '
                f'`{forwarded_to}`) withdrawn from universal, deliberately; '
                f'kept as history in {where}, beside the rule '
                f'it forwards to. Approved by {approved_by}.\n')
    return (f'- {date}: `{slug}` withdrawn from universal, deliberately; in '
            f'force only from {where}, for the people who '
            f'bring or declare it. Approved by {approved_by}. Its full text '
            f'and Story are there.\n')


def withdrawn_record_entries(text):
    """-> [(date, slug, set name, is_history)] for every line of a withdrawal
    record's text that this module can read, in file order."""
    return [(date, slug, name or unnamed, how == _WITHDRAWN_HISTORY)
            for date, slug, how, name, unnamed
            in _WITHDRAWN_LINE_RE.findall(text or '')]


def _withdrawn_entries(source_path):
    try:
        text = (pathlib.Path(source_path) / WITHDRAWN_RECORD).read_text(
            encoding='utf-8')
    except OSError:
        return []
    return withdrawn_record_entries(text)


def withdrawn_record(source_path):
    """-> {slug: (date, set name)} from a universal source's withdrawal
    record; {} when it has none or it cannot be read. The last line for a
    slug wins."""
    return {slug: (date, name)
            for date, slug, name, _hist in _withdrawn_entries(source_path)}


def withdrawn_history(source_path):
    """-> the slugs in a universal source's withdrawal record that left as
    retired names kept as history, not as rules in force somewhere."""
    last = {slug: hist for _d, slug, _n, hist in _withdrawn_entries(source_path)}
    return {slug for slug, hist in last.items() if hist}


def follow_in_force_at(slug, resolved, retired):
    """-> the slug IN FORCE that `slug` ends on once every deduplication's
    `in_force_at:` is followed, or None when the chain ends nowhere.

    `resolved` is resolve()'s {slug: practice} in force; `retired` its list
    of non-active practices. A slug in force is its own answer. Otherwise
    every DEDUPLICATED practice claiming that slug -- more than one source
    can carry the same stub, and a set's copy can name the very slug it
    carries -- is a hop to its own target. Stops on a slug already seen, so
    a cycle (a -> b -> a, or a set's `go-merge` naming `go-merge`) ends in
    None rather than a hang; `engine` and `none` are not slugs and end a
    branch of the walk."""
    hops = {}
    for practice in retired:
        if bv.practice_status(practice['fm']) != bv.DEDUPLICATED_STATUS:
            continue
        target = bv._json_str(practice['fm'].get('in_force_at', '')) or ''
        if target and target not in (bv.IN_FORCE_AT_ENGINE, bv.IN_FORCE_AT_NOWHERE):
            hops.setdefault(practice['slug'], []).append(target)
    seen, queue = set(), [slug]
    while queue:
        s = queue.pop(0)
        if s in seen:
            continue
        seen.add(s)
        if s in resolved:
            return s
        queue.extend(hops.get(s, ()))
    return None


def forwarding_map(res):
    """-> {slug: live slug} for every deduplicated slug not itself in force
    whose `in_force_at:` chain ends on a slug that is. What a link to a
    renamed or deduplicated practice's file should point at instead
    (precedent_materialize._rewrite_links), since a consumer materializes
    only practices in force and never the stub the link names."""
    resolved, retired = res['practices'], res.get('retired', [])
    out = {}
    for practice in retired:
        slug = practice['slug']
        if slug in resolved or slug in out:
            continue
        if bv.practice_status(practice['fm']) != bv.DEDUPLICATED_STATUS:
            continue
        live = follow_in_force_at(slug, resolved, retired)
        if live is not None:
            out[slug] = live
    return out


def additions_to(slug, resolved, retired=()):
    """-> [practice] in force in `resolved` whose `adds_to:` lands on the
    same live rule `slug` does, sorted by slug, never including `slug`'s own
    practice.

    Both ends are followed through deduplications (follow_in_force_at), so
    an addition attaches to the rule in force: one written against a slug
    since merged into another still shows with the live one, and asking for
    the old name shows the live rule's additions (Morgan, 2026-10-09: an
    addition loads with the rule it adds to). [] when `slug` ends nowhere."""
    live = follow_in_force_at(slug, resolved, list(retired or ()))
    if live is None:
        return []
    out = []
    for other, practice in sorted(resolved.items()):
        base = bv.adds_to(practice.get('fm') or {})
        if not base or other == live:
            continue
        if follow_in_force_at(base, resolved, list(retired or ())) == live:
            out.append(practice)
    return out


def _is_blocking(practice):
    """`severity: blocking` is meaningful for any level except the very top
    of PRECEDENCE -- there is nothing ranked above the top level, so nothing
    for it to need protection from. Deriving this from PRECEDENCE (rather
    than hardcoding the two non-top level names, which is what this used to
    do) means a future reordering of PRECEDENCE does not silently leave a
    level's `blocking` marking inert or wrongly honored."""
    return (bv._json_str(practice['fm'].get('severity', 'default')) == 'blocking'
            and practice['level'] != PRECEDENCE[0])


def resident_stats(res, root=None):
    """The combined resident block across EVERY resolved source, using the
    same word*1.3 approximation build_views.py uses for its own hard cap.

    WHY THIS HAS TO LIVE HERE AND NOT JUST IN build_views.py. The single-repo
    cap (RESIDENT_BUDGET_TOKENS in build_views.py) only ever sees this
    repo's own practices/ directory -- it was built before a second or third
    source existed to combine with. `spec/PRIVATE_SETS_BRIEF.md` flagged the
    gap explicitly and asked the session populating the private sets to
    report back a combined figure "so a Precedent session can build the
    cross-source cap" -- nothing ever did. A shared set marking six practices
    resident and an individual set marking three, on top of this repo's own
    six, pushes a real resolved session's context well past the 2,000-token
    budget with nothing objecting, because no single source's build ever
    sees the whole picture. This closes that: it sums `## Rule` text across
    every `tier: resident` practice in the RESOLVED set, whichever source
    contributed it, against the same budget."""
    resident = [p for p in res['practices'].values()
                if bv._json_str(p['fm'].get('tier', 'on-demand')) == 'resident']
    resident.sort(key=lambda p: p['slug'])
    text = '\n\n'.join(
        f"**{p['slug']}.** {p['sections'].get('rule', '').strip()}"
        for p in resident)
    tokens = bv._approx_tokens(text)
    return {
        'tokens': tokens,
        'budget': bv.RESIDENT_BUDGET_TOKENS,
        # Under a declared session-load total the resident block is a part
        # with no cap of its own (build_views.TOTAL_KEY).
        # `root` is the repository resolved, whose registry decides.
        'over_budget': (tokens > bv.RESIDENT_BUDGET_TOKENS
                        and bv.session_load_total(root) is None),
        'practices': [{'slug': p['slug'], 'level': p['level'],
                       'source': p['source']} for p in resident],
    }


def _report(res, sources, out=sys.stdout, root=None):
    counts = {}
    for p in res['practices'].values():
        counts[p['level']] = counts.get(p['level'], 0) + 1
    print(f"resolved {len(res['practices'])} practice(s) from "
          f"{len(sources) - len(res['missing'])} source(s): "
          # PRECEDENCE is already highest-first, so this prints strongest to
          # weakest with no reversal needed -- iterating it directly used to
          # print weakest-to-strongest here, back when the tuple itself was
          # lowest-first and this call compensated with reversed().
          + ', '.join(f"{counts.get(l, 0)} {l}" for l in PRECEDENCE), file=out)
    if res.get('copies'):
        print(f"  {copies_note(res['copies'])}", file=out)
    for s in res['shadowed']:
        print(f"  overridden: {s['slug']} -- {s['by']['level']} "
              f"({s['by']['source']}) replaces {s['shadowed']['level']} "
              f"({s['shadowed']['source']})", file=out)
    for b in res['blocked']:
        print(f"  NOT overridden: {b['slug']} -- {b['kept']['level']} "
              f"({b['kept']['source']}) is severity: blocking, so the "
              f"{b['refused']['level']} practice does not replace it", file=out)
    for r in res['retired']:
        print(f"  not in force: {r['slug']} ({r['source']}) is status: "
              f"{bv._json_str(r['fm'].get('status'))}", file=out)
    for d in res.get('dangling', ()):
        print(f"  {'KEPT IN FORCE, ITS TARGET NOT HERE YET' if d.get('kept_in_force') else 'IN FORCE NOWHERE'}"
              f": {d['slug']} ({d['source']}) -- {d['why']}", file=out)
    if res.get('dangling'):
        print(f"  {len(res['dangling'])} deduplication(s) unreachable from "
              f"here -- rerun with --strict to fail on this", file=out)
    rstats = resident_stats(res, root)
    if rstats['practices']:
        who = ', '.join(f"{p['slug']} ({p['level']})" for p in rstats['practices'])
        detail = f"{len(rstats['practices'])} practice(s): {who}"
    else:
        detail = "no resident practices"
    print(f"resident block across all sources: ~{rstats['tokens']} of "
          f"{rstats['budget']} token budget ({detail})", file=out)
    if rstats['over_budget']:
        print(f"OVER BUDGET: the combined resident block is ~{rstats['tokens']} "
              f"tokens against a {rstats['budget']}-token cap -- demote or "
              f"retire a resident practice in one of the sources above before "
              f"this set is usable at session start.", file=out)


def main():
    args = sys.argv[1:]
    known = {'--json', '--repo', '--explain', '--strict', '--user-config',
             '--declared-paths'}
    repo, explain, user_config = str(ROOT), None, None
    for flag, target in (('--repo', 'repo'), ('--explain', 'explain'),
                         ('--user-config', 'user_config')):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"precedent resolve FAIL: {flag} needs a value.")
            value = args[i + 1]
            args = args[:i] + args[i + 2:]
            if target == 'repo':
                repo = value
            elif target == 'explain':
                explain = value
            else:
                user_config = value
    unknown = [a for a in args if a.startswith('--') and a not in known]
    if unknown:
        sys.exit(f"precedent resolve FAIL: unknown option(s) {', '.join(unknown)} -- "
                 f"known options are {', '.join(sorted(known))}.")
    if '--declared-paths' in args:
        # One line per declared source: path, base branch, level, name, and
        # why it cannot be checked ('' when it can). Never clones, fetches or
        # writes -- the freshness guard runs this on every session.
        for path, level, name, note in declared_source_paths(repo, user_config):
            base = _base_branch_of(path) if path and not note else ''
            print('\t'.join((path, base, level, name, note)))
        return 0

    try:
        sources = load_config(repo, user_config)
        # NO sources at all is not an empty resolved set, it is an unconfigured
        # repository -- and "resolved 0 practices" printed with exit 0 is the
        # same confident all-clear from a check that never ran that this
        # project has now been bitten by three times.
        if not sources:
            sys.exit(
                f"precedent resolve FAIL: no practice sources are declared for "
                f"{repo}. A repository using Precedent declares its universal and "
                f"shared sources in a tracked {REPO_CONFIG}; a person declares their "
                f"own individual set in their user-level config "
                f"({DEFAULT_USER_CONFIG}, or {USER_CONFIG_ENV}). Nothing was "
                f"resolved because nothing was asked for -- that is not an empty "
                f"answer, it is no question.")
        res = resolve(sources)
    except ResolveError as e:
        sys.exit(f"precedent resolve FAIL: {e}")

    # A missing source is reported, never silently absorbed: "personal
    # practices are missing" and "you have no personal practices" must not
    # look the same.
    for m in res['missing']:
        print(f"precedent resolve: the {m['level']} source {m['name']!r} is not "
              f"available ({m['reason']}). Running WITHOUT it -- the practices it "
              f"holds are not in force in this session.", file=sys.stderr)
    if (res['missing'] or res.get('dangling')) and '--strict' in args:
        return 1

    if explain:
        return _explain(explain, res, sources)

    rstats = resident_stats(res, repo)
    # A dedup pointing IN FORCE NOWHERE is real exposure -- a rule someone
    # believes is still binding is reachable by nobody, for this repo -- but
    # it is a PRE-EXISTING condition every consumer inherited silently, not
    # something this run caused. Flipping the default exit code for it would
    # turn every consumer's next `--check` red with no warning. --strict is
    # the same opt-in already used for a missing source, for the same
    # reason; the count above makes it visible either way.
    rc = 1 if ((res['missing'] or res.get('dangling')) and '--strict' in args) else 0
    # OVER BUDGET is not gated behind --strict: PRACTICE_ENGINE_PLAN.md's
    # "The Resident Budget" is explicit that exceeding the cap "fails the
    # build outright... mechanically, not by discipline" for the single-repo
    # case; a resolved set that blows the budget across sources is the same
    # failure and gets the same default.
    if rstats['over_budget']:
        rc = 1

    if '--json' in args:
        rows = [{'slug': p['slug'], 'level': p['level'], 'source': p['source'],
                 'tier': bv._json_str(p['fm'].get('tier', 'on-demand')),
                 'severity': bv._json_str(p['fm'].get('severity', 'default'))}
                for p in res['practices'].values()]
        print(json.dumps({
            'sources': sources,
            'practices': sorted(rows, key=lambda r: r['slug']),
            'overridden': [{'slug': s['slug'], 'by': s['by']['level'],
                            'was': s['shadowed']['level']} for s in res['shadowed']],
            'blocked': [{'slug': b['slug'], 'kept': b['kept']['level'],
                         'refused': b['refused']['level']} for b in res['blocked']],
            'missing': res['missing'],
            'dangling': [{'slug': d['slug'], 'source': d['source'],
                          'why': d['why'],
                          **({'withdrawn_to': d['withdrawn_to']}
                             if d.get('withdrawn_to') else {})}
                         for d in res.get('dangling', ())],
            # None when an individual source was declared (its fate is then
            # in 'missing' like any other source's). Otherwise says whether
            # "no individual practices" is a finding or merely a silence.
            'individual_status': INDIVIDUAL_STATUS,
            'resident': rstats,
        }, indent=2, sort_keys=True))
        if rstats['over_budget']:
            print(f"precedent resolve FAIL: combined resident block is "
                  f"~{rstats['tokens']} tokens, over the {rstats['budget']}-"
                  f"token cross-source cap.", file=sys.stderr)
        return rc
    _report(res, sources, root=repo)
    return rc


def _explain(slug, res, sources):
    p = res['practices'].get(slug)
    if p:
        print(f"{slug}: in force from the {p['level']} source "
              f"({p['source']}), {p['file']}")
    for s in res['shadowed']:
        # Match on BOTH ends: `--explain` on the practice that did the
        # overriding is the more natural question, and matching only the
        # target slug answered it with silence.
        if s['by']['slug'] == slug:
            print(f"  overrides the {s['shadowed']['level']} practice "
                  f"{s['shadowed']['slug']!r} at {s['shadowed']['file']}")
        elif s['slug'] == slug:
            print(f"  the {s['by']['level']} practice {s['by']['slug']!r} at "
                  f"{s['by']['file']} replaced this one; it is not in force")
    for b in res['blocked']:
        if b['slug'] == slug:
            print(f"  a {b['refused']['level']} practice at {b['refused']['file']} "
                  f"tried to override this and was refused: the "
                  f"{b['kept']['level']} practice is severity: blocking")
    if not p and not any(b['slug'] == slug for b in res['blocked']) \
            and not any(s['slug'] == slug for s in res['shadowed']):
        print(f"precedent resolve: no practice with slug {slug!r} in the resolved "
              f"set ({len(res['practices'])} practices from "
              f"{len(sources)} source(s)).")
        return 1
    return 0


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
