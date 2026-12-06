#!/usr/bin/env python3
"""Whether this environment can reach its private practice sources, and the git credential helper that lets a SessionStart hook clone them without add_repo

precedent_source_credentials.py -- answers one question, and supplies the
one mechanism that follows from it: does this session need a git credential
to reach its PRIVATE practice sources, and does it have one?

WHY THIS EXISTS, AND WHAT WAS MEASURED (practice: cite-the-incident).
A private practice source -- someone's precedent-individual, a team's
precedent-team-* -- reaches a hosted session by being cloned. On Claude
Code's remote harness that clone needs read access granted per session by
the agent calling `add_repo`, and `add_repo` refuses across owners. On
2026-09-09, in a session whose initial source was `alex137/bestpractice`,
that refusal was reproduced as the session's very FIRST tool call:

    cross-tier adds are not supported in v1: requested
    "themorgan/precedent-individual" but session already has repos from
    owner(s) [alex137]

which closes the question TODO.md's `attach-private-sources` item left
open -- the initial source already counts as "has repos", so no ordering
of calls inside such a session can work. That session ran on the universal
catalogue alone: 0 team, 0 individual. Nothing was broken, and every
personal rule was silently absent, which is the failure mode AGENTS.md's
"no individual source resolved" gotcha already costs a working day to.

THE ROUTE THIS OPENS, AND EXACTLY HOW FAR IT IS VERIFIED. `add_repo` is
not the only way to hold a credential: an environment can carry one, and a
SessionStart hook can then clone with it, before any turn begins -- which
is the ordering the whole incident turns on. Measured 2026-09-09, in this
container, twice:

  * An authenticated HTTPS request to github.com LEAVES the sandbox and
    reaches GitHub's own authentication. `git ls-remote` with a deliberately
    invalid token answered `remote: Invalid username or token`, from GitHub,
    not a proxy error. So the transport is not what blocks a credentialed
    clone.
  * There is NO ambient credential for an arbitrary private repo: a bare
    `git ls-remote https://github.com/<private>` failed with
    `could not read Username for 'https://github.com'`, while the same call
    against a public repo succeeded. The harness's own git access is scoped
    to the repositories it attached.

A third measurement, of this file's own mechanism rather than the
environment: `git` invoked with the credential helper below and a
deliberately invalid PRECEDENT_GIT_TOKEN did NOT prompt for a username. It
sent the credential and GitHub rejected it -- `remote: Invalid username or
token` again, from the server. So the helper genuinely delivers a
credential to git, which is the part of this that could have been silently
inert.

VERIFIED 2026-09-10, closing the gap this paragraph used to hold open. A
real read-scoped PAT was set on the environment, and a brand-new container
came up with all four private sources already cloned before the first turn:
this tool reported OK, and precedent_resolve.py reported 146 practices from
6 sources (41 team, 13 individual) where the same repo had been resolving 89
from 1. No add_repo call was made or needed. So the whole path -- environment
variable, credential helper, SessionStart clone -- works end to end.

WHAT COST THREE DAYS, and it was never the token: the account held TWO
environments with the SAME NAME, and the values had been set on the one the
sessions were not running in. Three sessions across two fresh containers
measured zero PRECEDENT_* variables and concluded the runner did not pass
them through. Nobody asked how many environments the account had until
list_environments answered it in one call. Not established: whether the twin
was the whole cause, or the first save had also failed -- both fit what was
measured. The sequence is entry 29 in record/GOTCHAS_ARCHIVE.md.

A FOURTH, 2026-09-09, of the opt-in `inherit` mode: pointed at this
container's own GITHUB_TOKEN, a clone of a real cross-owner private set was
REFUSED by GitHub ("Invalid username or token"). That is the expected answer
-- a harness credential is scoped to the repositories the harness attached --
and it is why `inherit` is something a person asks for by name and never a
silent fallback. It does, however, take the measurement one notch further
than the invalid-token test above: a real credential was delivered and
evaluated by the server.

WHAT IT DOES NOT DO. It never reads, prints, logs or stores the token. The
credential reaches git through a helper that reads the environment variable
itself, at call time -- so the secret is never in a command line (visible in
`ps`), never in a clone's .git/config, and never in the config file the
bootstrap writes. Every path here is designed on the assumption that a
token written anywhere on disk is a token that will be committed by
somebody, eventually.

Run:
  python3 tools/precedent_source_credentials.py            # report
  python3 tools/precedent_source_credentials.py --check    # exit 1 if a
                                                           # source needs a
                                                           # credential and
                                                           # none is set
  python3 tools/precedent_source_credentials.py --repo PATH
Exit: 0 always, except --check with a source that needs a credential this
environment does not have (practice: fail-gracefully -- a missing token
degrades a session, and must never be what takes one down).
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

# The name is ours rather than GITHUB_TOKEN/GH_TOKEN on purpose. Both of
# those are already set in a Claude Code Remote container, scoped to the
# repositories the harness attached -- so falling back to them SILENTLY would
# send a credential that cannot work to a host that will reject it, and report
# the failure as "your token is wrong" rather than "you have not set one".
# An explicit name makes "no token here" a fact this tool can state.
TOKEN_ENV = 'PRECEDENT_GIT_TOKEN'
TOKEN_USER_ENV = 'PRECEDENT_GIT_TOKEN_USER'
DEFAULT_TOKEN_USER = 'x-access-token'

# ...and the opt-in that keeps the silent version from being reinvented.
# `PRECEDENT_GIT_TOKEN=inherit` means "use whatever git credential this
# container already carries". It is worth having because it costs one word to
# try and the answer is unambiguous either way -- the diagnosis in
# precedent_source_bootstrap.py distinguishes a REFUSED credential from an
# absent one, so an inherited token that lacks access says so in those words
# rather than looking like a missing setting.
#
# It is opt-in and never a fallback, which is the whole distinction: a token
# nobody chose to send, sent anyway, produces a failure that reads as the
# wrong problem. Asking for it by name means the person has accepted that the
# harness's own credential is probably scoped to the repositories the harness
# attached, and wants to find out.
INHERIT = 'inherit'
INHERITED_ENVS = ('GITHUB_TOKEN', 'GH_TOKEN')


def token_var(env=None):
    """-> the NAME of the environment variable that actually holds a usable
    token, or None. The name rather than the value, because that name is what
    the credential helper interpolates: the secret is read by the helper's own
    shell, never by this process."""
    env = os.environ if env is None else env
    declared = (env.get(TOKEN_ENV) or '').strip()
    if not declared:
        return None
    if declared != INHERIT:
        return TOKEN_ENV
    for name in INHERITED_ENVS:
        if (env.get(name) or '').strip():
            return name
    # `inherit` asked for something that is not there. Deliberately None, so
    # every caller treats it as "no credential" -- and assess() below says
    # which of the two states it is, since "you asked to inherit and there was
    # nothing to inherit" is a different fix from "you set nothing".
    return None

HERE = pathlib.Path(__file__).resolve().parent


# The environment variables that only a person who HAS an individual set, or
# is setting one up, would put in their environment.
INDIVIDUAL_SIGNAL_ENVS = (TOKEN_ENV, 'PRECEDENT_SOURCE_BASE_URL',
                          'PRECEDENT_INDIVIDUAL_REPO')


def individual_signals(env=None):
    """-> the evidence this environment carries that its person has an
    individual practice set: the names of the variables above that are set,
    and any individual clone already on disk under $HOME or /home/user.
    Empty means no evidence at all.

    Why this decides whether a missing set is "none" or "unknown". A hosted
    session reaches an individual set only through something the person set
    up -- a token, a base URL, a repo name -- or through a clone some earlier
    step left on disk. With none of those there was nothing that could have
    fetched a set, so a missing one is "this person has none", a definite
    answer. Until 2026-09-29 every hosted session with no user config was
    "unknown", and a consumer whose owner had no individual set printed a
    may-be-silently-missing warning above every reply, which taught everyone
    to skip warnings. The case this gives up: a person whose only route to
    their set is attaching it by hand mid-session, with no variable set. For
    them a failed fetch goes quiet; setting PRECEDENT_INDIVIDUAL_REPO brings
    the warning back."""
    real = env is None
    env = os.environ if env is None else env
    found = [name for name in INDIVIDUAL_SIGNAL_ENVS
             if (env.get(name) or '').strip()]
    home = pathlib.Path(env.get('HOME') or '~').expanduser()
    homes = {home}
    # A hosted session clones under /home/user while $HOME is /root, so
    # /home/user is looked at only in that layout, and only for the real
    # environment: a caller passing its own env gets an answer from that env
    # alone. A process given some other $HOME -- a test that points $HOME at
    # an empty directory to mean "this person has nothing" -- is not told
    # about a clone sitting in the machine's /home/user. Until 2026-09-29 it
    # was, and the harness's no-signal case failed in every hosted session
    # that had the individual set cloned.
    if real and home == pathlib.Path('/root'):
        homes.add(pathlib.Path('/home/user'))
    for home in sorted(homes):
        clone = home / 'precedent-individual'
        if (clone / 'practices').is_dir():
            found.append(str(clone))
    return found

ROOT = HERE.parent


def consuming_repo_root(engine_root=None):
    """-> the repo whose precedent.json this engine copy should read, which is
    NOT `HERE.parent` when the engine is vendored inside another repository.

    THE INCIDENT (practice: cite-the-incident). 2026-09-14, running the
    `Update Vendors` runbook in a consumer on the classic vendoring layout --
    the engine at `process/upstream/tools/`, the consumer's own precedent.json
    two levels up. `ROOT` there is `process/upstream`, and the vendored tree is
    a whole copy of THIS repository, precedent.json included. So the default
    root found a precedent.json, parsed it, resolved its `../precedent-team-*`
    paths against `process/upstream/` -- and reported three shared sources
    missing, by name, at paths like `<consumer>/process/precedent-shared-writing`
    that nothing has ever put anything at.

    That reading is the worst shape a wrong answer can take here, and it is
    worth being explicit about why. This module's whole job is to make "your
    private practices are silently absent" a sentence somebody can trust, and
    `precedent_source_names.py` imports it for the same reason. A false
    POSITIVE on that alarm is not a cosmetic bug: it is the alarm teaching its
    reader to ignore it (practice: checkable-gets-checked), on the one layout
    the runbook's own steps 7 and 8 are most often run on, by a session that
    passed no --repo because the runbook does not tell it to.

    HOW THE VENDORED CASE IS RECOGNISED, and why not by guessing. Not by
    looking for a parent that happens to contain a precedent.json -- in a
    workspace of sibling practice sets, every ancestor might. The consuming
    repo SAYS it vendored this tree: checkin.py records it in
    `<consumer>/process/manifest.json` as `upstream.vendored_at`, and that
    field resolving to this very directory is the claim, made by the consumer,
    that this engine copy belongs to it. Nothing is inferred from layout.

    Fails soft in every direction (practice: fail-gracefully): an unreadable
    manifest, an absent one, or a `vendored_at` pointing somewhere else all
    leave the old default untouched, so a repo that is not a vendoring
    consumer behaves exactly as before.
    """
    root = pathlib.Path(engine_root or ROOT).resolve()
    for ancestor in list(root.parents)[:6]:
        manifest = ancestor / 'process' / 'manifest.json'
        try:
            recorded = (json.loads(manifest.read_text(encoding='utf-8'))
                        .get('upstream', {}).get('vendored_at'))
        except (OSError, ValueError, AttributeError):
            continue
        if not recorded:
            continue
        try:
            if (ancestor / str(recorded)).resolve() == root:
                return ancestor
        except OSError:
            continue
    return root


def have_token(env=None):
    return token_var(env) is not None


def credential_helper(repo_url, env=None):
    """-> the credential-helper shell snippet for this url, or None when
    there is no token to use or no https url to use it on.

    THE SECRET IS NOT IN WHAT THIS RETURNS. The helper NAMES an environment
    variable; git runs the snippet, and the shell expands the variable inside
    the snippet's own process. So the value appears in no argument list and
    no file -- only in the environment it already lives in. That is what
    makes the same string safe to pass on a command line (credential_args
    below) AND to write into a clone's own config
    (persist_credential_helper): neither one records the token.
    """
    env = os.environ if env is None else env
    if not have_token(env):
        return None
    url = str(repo_url or '')
    # https only. A file:// fixture needs no credential, and handing one to
    # ssh:// or an arbitrary scheme would be offering a secret to whatever
    # transport happened to be configured.
    if not url.startswith('https://'):
        return None
    user = (env.get(TOKEN_USER_ENV) or '').strip() or DEFAULT_TOKEN_USER
    # The username IS interpolated into a shell snippet, so it is validated;
    # the token never is. GitHub accepts any username alongside a PAT, so a
    # value that fails this falls back rather than failing the clone.
    if not re.fullmatch(r'[A-Za-z0-9._-]+', user):
        user = DEFAULT_TOKEN_USER
    # Whichever variable actually holds the token -- PRECEDENT_GIT_TOKEN, or
    # the inherited one it pointed at. Interpolating the literal value of
    # PRECEDENT_GIT_TOKEN here would send the word "inherit" as a password.
    var = token_var(env)
    return ('!f() { test "$1" = get || exit 0; '
            f'echo username={user}; '
            f'echo "password=${var}"; }}; f')


def credential_args(repo_url, env=None):
    """-> the `git -c ...` flags that let one git invocation authenticate,
    or [] when there is no token to use or no https URL to use it on.

    `credential.helper=` (empty) first clears any helper configured
    elsewhere, so this is the only one consulted and a stale system helper
    cannot answer first."""
    helper = credential_helper(repo_url, env)
    if helper is None:
        return []
    return ['-c', 'credential.helper=', '-c', 'credential.helper=' + helper]


# WHY A CLONE NEEDS THE HELPER WRITTEN INTO IT, AND NOT ONLY PASSED TO THE
# CLONE COMMAND (practice: cite-the-incident). credential_args above covers
# ONE git invocation. The clone it produces carries no memory of it, so every
# later git command run inside that clone -- by a hook, by a person, by a
# tool that never heard of this module -- meets a private remote with no
# credential and fails with `could not read Username for 'https://github.com'`
# even though the token is sitting right there in the environment.
#
# Measured 2026-09-11, and it cost a session its first six tool calls. All
# four private sources were on disk and PRECEDENT_GIT_TOKEN was set.
# PRECEDENT_FRESHNESS_ALSO names those clones, so the freshness guard's
# pre-write mode fetched each one; the fetch failed; and the guard blocked --
# correctly, by its own rule that a check which could not run is not a check
# that passed. It then blocked AGAIN on every retry, because its
# once-per-session sentinel is only written after the checks pass. The
# session could run nothing but `git`.
#
# The diagnosis is the expensive part: the block names the SOURCE's base
# branch (`could not fetch origin/main`) while the project dir sits on a
# different branch entirely, so it reads as the project's own checkout being
# broken and sends you to the wrong repository.
#
# Writing the snippet into the clone's local config fixes it for every later
# caller at once, and writes no secret: the config records the variable's
# NAME. `--replace-all` twice rather than `--add` so re-running is idempotent
# -- a session-start hook runs this on every session, and an accumulating
# config would grow a helper entry per session forever.
def persist_credential_helper(clone_path, repo_url, env=None, run=None):
    """Write the credential helper into an existing clone's LOCAL git config,
    so git commands run inside it later can authenticate too.

    -> True when a helper was written, False when there was nothing to write
    (no token, not an https remote) or the writes failed. Never raises: a
    clone that is usable now must not be failed over a convenience for later.
    """
    helper = credential_helper(repo_url, env)
    if helper is None:
        return False
    runner = run or (lambda args: subprocess.run(
        args, capture_output=True, text=True).returncode == 0)
    base = ['git', '-C', str(clone_path), 'config']
    # An empty value FIRST resets the helper list, exactly as the `-c` pair
    # above does, so a system- or global-level helper cannot answer before
    # this one. Then the real snippet is appended.
    if not runner([*base, '--replace-all', 'credential.helper', '']):
        return False
    if not runner([*base, '--add', 'credential.helper', helper]):
        return False
    return True


def _declared_level(src):
    """precedent_resolve.declared_level -- `team` read as `shared` -- or
    the raw field where no resolver sits beside this copy."""
    pr = _engine_module('precedent_resolve')
    if pr is not None and hasattr(pr, 'declared_level'):
        return pr.declared_level(src)
    return src.get('level') if isinstance(src, dict) else None


def _read_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    except Exception:
        return None


# Spelled the same as precedent_resolve.py, precedent_identity.py and
# precedent_bootstrap_source.py, so the override means one thing everywhere.
USER_CONFIG_ENV = 'PRECEDENT_USER_CONFIG'


def _user_config_path(env=None):
    """-> the user-level config this session would read.

    PRECEDENT_USER_CONFIG is honoured for the same reason it is honoured in
    precedent_resolve.py, precedent_session_check.py, precedent_identity.py
    and precedent_time.py: it is how a person says "my config is not at the
    default path". This file was the one reporter in the engine that ignored
    it (found 2026-09-13), so somebody who had pointed that variable at a
    perfectly good config was told that the DEFAULT path -- a file they had
    deliberately not used -- declared no individual source, about a set that
    was resolving fine everywhere else.
    """
    env = os.environ if env is None else env
    explicit = (env.get(USER_CONFIG_ENV) or '').strip()
    if explicit:
        return pathlib.Path(explicit).expanduser()
    home = env.get('HOME') or str(pathlib.Path.home())
    return pathlib.Path(home) / '.config' / 'precedent' / 'config.json'


# WHERE THE PRIVATE SETS LIVE, WITHOUT A VARIABLE (2026-09-30).
# A private set's clone URL is <base>/<name>, and the base is the account
# that owns the sets. It is never written into precedent.json, since a public
# repository must not name that account, so it came from
# PRECEDENT_SOURCE_BASE_URL -- one more value a person had to set in every
# environment. For most people the account that owns the sets is the account
# the token belongs to, and GitHub will say which one that is. So, in order:
# the variable (still an override, for sets an organization owns); the value
# worked out before, kept in the user config (untracked, per machine); and
# the token's account, asked once and then kept. Agreed with a consumer
# session the same day, which asked for the caching so a failed lookup never
# silently loses the individual set on a later start.
BASE_URL_ENV = 'PRECEDENT_SOURCE_BASE_URL'
# The same override commit-identity.sh reads, so one fixture drives both.
GITHUB_USER_URL_ENV = 'PRECEDENT_GITHUB_USER_URL'
BASE_URL_CONFIG_KEY = 'source_base_url'


def token_account(env=None, timeout=10):
    """-> the login of the GitHub account the session's token belongs to, or
    ''. Asked through github_budget.call, the engine's one counted route to
    the GitHub API, which uses this module's own token choice; with none, the
    call goes out bare, which a credential-injecting proxy still answers.
    PRECEDENT_GITHUB_USER_URL, when set, is read instead -- a test fixture,
    the same override commit-identity.sh reads. Never raises."""
    env = os.environ if env is None else env
    override = (env.get(GITHUB_USER_URL_ENV) or '').strip()
    try:
        if override:
            import urllib.request
            with urllib.request.urlopen(override, timeout=timeout) as r:
                data = json.load(r)
        else:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import github_budget
            data, _err = github_budget.call('user', timeout=timeout)
        login = (data or {}).get('login')
    except Exception:                                       # noqa: BLE001
        return ''
    return login if isinstance(login, str) and re.fullmatch(r'[A-Za-z0-9-]+', login) else ''


def source_base_url(env=None, lookup=True):
    """-> (base URL or '', where it came from). See the note above."""
    env = os.environ if env is None else env
    explicit = (env.get(BASE_URL_ENV) or '').strip().rstrip('/')
    if explicit:
        return explicit, BASE_URL_ENV
    cfg_path = _user_config_path(env)
    cfg = _read_json(cfg_path)
    kept = cfg.get(BASE_URL_CONFIG_KEY) if isinstance(cfg, dict) else None
    if isinstance(kept, str) and kept.strip():
        return kept.strip().rstrip('/'), f'{cfg_path} ({BASE_URL_CONFIG_KEY})'
    if not lookup:
        return '', ''
    login = token_account(env)
    if not login:
        return '', ''
    base = f'https://github.com/{login}'
    try:
        data = cfg if isinstance(cfg, dict) else ({} if cfg is None else None)
        if data is not None:
            data[BASE_URL_CONFIG_KEY] = base
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    except OSError:
        pass
    return base, f'the account the token belongs to ({login})'


# A MISSING INDIVIDUAL SET IS NOT AN ACCESS FAILURE (2026-12-03).
# On a hosted session the git credential covers only the repositories
# attached to that session. So an individual set that exists and simply was
# not attached fails to clone with "Authentication failed", and so does one
# the person never made -- and both used to print the long 'set' message
# above every reply, telling the person to audit a credential that was fine.
# Nothing offline can tell those two apart; the session's own repository
# list (list_repos) can. The session records what it saw with
# `--individual-listed yes|no`, and the message is then one line: attach it,
# or "you may not have made one yet", with the page on making one.
INDIVIDUAL_GUIDE_URL = ('https://github.com/alex137/BestPractice/blob/main/'
                        'documentation/INDIVIDUAL_PRACTICE_SET.md')
INDIVIDUAL_LISTED_FILE = 'individual-listed.json'


def _individual_listed_path(env=None):
    return _user_config_path(env).parent / INDIVIDUAL_LISTED_FILE


def individual_listed(env=None):
    """-> True / False when the session recorded whether its repository list
    carries the individual set, else None (never recorded)."""
    data = _read_json(_individual_listed_path(env))
    v = data.get('listed') if isinstance(data, dict) else None
    return v if isinstance(v, bool) else None


def record_individual_listed(listed, env=None):
    """Write the session's answer from list_repos. -> the path written."""
    path = _individual_listed_path(env)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'listed': bool(listed)}, indent=2) + '\n',
                    encoding='utf-8')
    return path


def individual_repo_slug(env=None):
    """-> 'owner/precedent-individual' where the account is known offline
    (PRECEDENT_INDIVIDUAL_REPO, else the kept base URL), else ''."""
    env = os.environ if env is None else env
    url = (env.get('PRECEDENT_INDIVIDUAL_REPO') or '').strip()
    if not url:
        base, _ = source_base_url(env, lookup=False)
        url = f'{base}/precedent-individual' if base else ''
    m = re.search(r'github\.com[/:]([^/]+)/([^/]+?)(?:\.git)?/?$', url)
    return f'{m.group(1)}/{m.group(2)}' if m else ''


def individual_absent_message(env=None):
    """-> the one line for a hosted session whose only unresolved source is
    the individual set, chosen by what the session recorded from list_repos."""
    slug = individual_repo_slug(env)
    repo = slug or '<your-account>/precedent-individual'
    listed = individual_listed(env)
    if listed is True:
        return (f'your individual practice set ({repo}) exists but is not '
                f'attached to this session -- attach it (add_repo {repo}, read '
                f'access) and your own rules load from the next turn. A set '
                f'it brings can be missing too and shows only once it is '
                f'here: run `python3 tools/precedent_session_check.py` after.')
    if listed is False:
        return (f'no individual practice set loaded, and you may not have made '
                f'one yet -- nothing is broken. How to make one, and what to '
                f'put in it: {INDIVIDUAL_GUIDE_URL}')
    return (f'your individual practice set did not load: either it is not '
            f'attached to this session or you have not made one yet. Check '
            f'list_repos for {repo}, then record which with '
            f'`python3 tools/precedent_source_credentials.py --individual-listed '
            f'yes|no`. Once it is attached, a set it brings may need '
            f'attaching too: `python3 tools/precedent_session_check.py` '
            f'names it. To make one: {INDIVIDUAL_GUIDE_URL}')


# THE THREE WAYS THERE IS NO INDIVIDUAL SOURCE, WHICH ARE NOT ONE WAY
# (practice: cite-the-incident). _read_json returns None for a file that is
# ABSENT and for one that is PRESENT AND MALFORMED, and `.get('individual')`
# is falsy for a file that parsed perfectly well and simply does not name
# one. Three situations, three different remedies -- and every one of them
# was reported here with the single sentence "<path> declares no individual
# source", which for the absent case is a statement about a file that does
# not exist. Measured 2026-09-13 in a live container: no config file at all,
# and the reader was told the file declared nothing.
#
# precedent_resolve.py already draws two thirds of this line -- its
# individual_status codes `no-config-file` and `config-declares-none` -- and
# refuses outright to read a malformed config as an empty one ("a config the
# resolver cannot read is not an empty config"). `config-unreadable` is that
# third state named, in the reporter people actually read.
CONFIG_CODES = ('no-config-file', 'config-unreadable', 'config-declares-none')


def individual_config_state(env=None):
    """-> (path, code), where code is one of:
         'declared'             -- the config names an individual source
         'no-config-file'       -- the file is not there at all
         'config-unreadable'    -- it is there and did not parse as JSON
         'config-declares-none' -- it parsed and names no individual source
    """
    path = _user_config_path(env)
    if not path.exists():
        return path, 'no-config-file'
    cfg = _read_json(path)
    if cfg is None:
        return path, 'config-unreadable'
    ind = cfg.get('individual')
    if not isinstance(ind, dict) or not ind.get('path'):
        return path, 'config-declares-none'
    return path, 'declared'


# What each config state MEANS, one entry per code, and not one of them is
# "configure a credential": a token cannot write a config file, and it
# certainly cannot repair a syntax error in one.
_CONFIG_REMEDY = {
    'no-config-file': (
        'that file does not exist at all. $HOME here is this machine\'s own '
        'and persistent -- nothing clones an individual set into it at '
        'session start -- so an absent config means none was ever declared '
        'here. Copy config.json.sample from '
        'templates/practice-set-individual/, or point ' + USER_CONFIG_ENV +
        ' at a config you already have.'),
    'config-unreadable': (
        'that file EXISTS and did not parse as JSON -- so an individual '
        'source may well be declared in it and be unreadable. '
        'precedent_resolve.py refuses to read a config it cannot parse as an '
        'empty one, and so should you: fix the JSON. Do not read this as "no '
        'individual set", and do not reach for a credential.'),
    'config-declares-none': (
        'that file exists, parses, and names no individual source. That is a '
        'definite answer -- you have no individual set configured here -- and '
        'nothing is broken. Add an "individual" entry with a "path" to change '
        'it.'),
}


def _engine_module(name):
    """-> the engine module `name` beside this file, or None where this
    copy of the engine predates it."""
    try:
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        return __import__(name)
    except Exception:                                       # noqa: BLE001
        return None


def deleted_declared(repo_root=None, env=None):
    """-> [(name, info)] for each shared set this repo's precedent.json
    declares that is deleted (precedent_resolve.declared_deleted_sets, the
    one reader), with the person's own deleted sets read from the user
    config `env` names.

    A deleted set is skipped by the session-start clone on purpose, so it is
    never an unresolved source. Reported 2026-10-09 from a consumer: two
    deleted sets were counted here as "did not resolve ... a credential IS
    set ... look at what git said", and the session went looking for a git
    or proxy fault behind a clone nothing had attempted."""
    env = os.environ if env is None else env
    pr = _engine_module('precedent_resolve')
    if pr is None or not hasattr(pr, 'declared_deleted_sets'):
        return []
    try:
        return pr.declared_deleted_sets(repo_root or ROOT,
                                        user_config=_user_config_path(env))
    except Exception:                                       # noqa: BLE001
        return []


def _deleted_note(repo_root, env):
    """-> ' ' + the one-line note on declared deleted sets, or ''."""
    pr = _engine_module('precedent_resolve')
    found = deleted_declared(repo_root, env)
    if not found or pr is None:
        return ''
    return ' Not counted: ' + pr.deleted_sets_note(found)


def _git_said(unresolved, env):
    """-> ' ' + what git said the last time session start tried to clone
    each unresolved source (precedent_source_bootstrap's clone notes), or ''
    when nothing was kept. The bootstrap's stderr scrolls past at session
    start; this is where a later gate can still read it."""
    psb = _engine_module('precedent_source_bootstrap')
    if psb is None or not hasattr(psb, 'read_clone_failures'):
        return ''
    notes = psb.read_clone_failures(env)
    said = []
    for _level, name, _why in unresolved:
        n = notes.get(name)
        if isinstance(n, dict) and n.get('output'):
            when = f" at {n['when']}" if n.get('when') else ''
            said.append(f"{name}{when}: {' '.join(str(n['output']).split())}")
    if not said:
        return ''
    return (' What git said when session start last tried to clone it -- '
            + ' | '.join(said) + '.')


def _missing_reason(path, name=None):
    """precedent_resolve.missing_source_reason -- "not cloned at <path>"
    when nothing is there -- or the old wording from a tree vendored before
    it existed."""
    pr = _engine_module('precedent_resolve')
    fn = getattr(pr, 'missing_source_reason', None) if pr else None
    if fn is None:
        return f'{path} has no practices/ directory'
    return fn(str(path), name)


def _copy_or_source_present(path, src):
    """True when a declared shared source is on disk: its practices/, or,
    for a copy taken for its exports alone, the files it exports
    (precedent_resolve.vendored_copy_present). A tree vendored before that
    helper existed falls back to the same test, inline."""
    pr = _engine_module('precedent_resolve')
    fn = getattr(pr, 'vendored_copy_present', None) if pr else None
    if fn is not None:
        return fn(path, src)
    if src.get('vendored') is True and src.get('exports_only') is True:
        return path.is_dir() and any(path.iterdir())
    return (path / 'practices').is_dir()


def unresolved_private_sources(repo_root=None, env=None):
    """-> [(level, name, why)] for every PRIVATE-level source this repo
    expects and this session does not have on disk.

    Declaration is what makes a shared source expected; for an individual set
    there is nothing in any repo to declare it (that is the whole point of
    it living in a user-level config), so the expectation is structural: a
    hosted session that has no individual config has either not got one or
    could not fetch it, and the two are worth telling apart out loud."""
    env = os.environ if env is None else env
    root = pathlib.Path(repo_root or ROOT)
    out = []

    cfg = _read_json(root / 'precedent.json') or {}
    deleted = {n for n, _ in deleted_declared(root, env)}
    for src in cfg.get('sources', []) or []:
        # 'shared' since 2026-09-18; 'team' is the old spelling a config
        # written before then still carries. Until 2026-09-29 this read only
        # 'team', so every set declared the current way was skipped and a
        # missing shared set was never reported -- the retired word hid the
        # bug (practice: rename-updates-links). Read through the resolver's
        # one reader since 2026-10-09, so neither word is spelled here.
        if _declared_level(src) != 'shared':
            continue
        if str(src.get('name') or '').strip() in deleted:
            # Deleted, so never cloned: not unresolved (deleted_declared).
            continue
        path = (root / str(src.get('path', ''))).resolve()
        if not _copy_or_source_present(path, src):
            # A set copied into this repository is never attached or cloned:
            # a missing copy is made by Update Vendors, and saying "attach
            # it" would send the session after the wrong fix.
            why = (f"{src.get('path')} is declared as copied in "
                   f"(\"vendored\": true) and is not there -- run Update "
                   f"Vendors to make the copy"
                   if src.get('vendored') is True
                   else _missing_reason(path, src.get('name')))
            out.append(('shared', str(src.get('name') or path.name), why))

    user_cfg, code = individual_config_state(env)
    # On a hosted session with no sign anywhere that this person has an
    # individual set, nothing is expected, so nothing is unresolved (see
    # individual_signals). A local machine keeps its own answer below: there
    # an absent config was already definite, and says how to declare one.
    if code in ('no-config-file', 'config-declares-none') \
            and (env.get('CLAUDE_CODE_REMOTE') or '').strip() == 'true' \
            and not individual_signals(env):
        return out
    if code == 'no-config-file':
        out.append(('individual', 'precedent-individual',
                    f'{user_cfg} does not exist'))
    elif code == 'config-unreadable':
        out.append(('individual', 'precedent-individual',
                    f'{user_cfg} exists and did not parse as JSON'))
    elif code == 'config-declares-none':
        out.append(('individual', 'precedent-individual',
                    f'{user_cfg} exists and declares no individual source'))
    else:
        entry = (_read_json(user_cfg) or {}).get('individual') or {}
        if not (pathlib.Path(str(entry.get('path', ''))) / 'practices').is_dir():
            # The one individual failure that IS about access or retirement:
            # the config named a path, and the clone is not at it.
            out.append(('individual',
                        str(entry.get('name') or 'precedent-individual'),
                        _missing_reason(entry.get('path'), entry.get('name'))))
    return out


# THE THIRD CAUSE THIS FILE CANNOT MEASURE, AND WHY IT IS SAID ANYWAY.
# Every message below assumed an unresolved source is an ACCESS problem --
# no credential, a refused one, a session rooted under the wrong owner --
# and offered the credential remedy for all of them. A source whose
# repository has been RETIRED produces an identical reading and that remedy
# is wrong for it: no token will ever clone a repo that is gone, so the
# reader is sent to configure access for something that does not exist.
#
# Telling the two apart needs a network call, and this tool must work
# offline and in continuous integration -- so it does not guess. It names
# the possibility and the different remedy, which costs one sentence and is
# the whole difference between a reader who checks precedent.json and one
# who spends an afternoon on a token.
#
# Written 2026-09-10, retiring precedent-team-tms: a set built for a pilot
# nobody started, that no repo declared in anger, whose one practice moved
# to the set whose subject it always was. The first real retirement of a
# practice source, and the first time this message was wrong.
_RETIRED_CLAUSE = (
    'AND IF THE SOURCE WAS RETIRED: a deleted repository reads exactly like '
    'an unreachable one here, and no credential fixes it. Check whether '
    'precedent.json still declares a source somebody has since retired -- if '
    'so the fix is to remove that declaration, not to configure access.')


# ...and what goes THERE INSTEAD when the only thing unresolved is the
# individual set and the reason is its user-level config. Retirement is not
# the question then: no repo's precedent.json declares an individual source
# at all, so there is no declaration to go and check
# (tools/precedent_resolve.py's privacy boundary). What IS worth saying is
# the thing that makes an absent or half-written config ambiguous on a
# hosted session, and it is not obvious from the file: the bootstrap writes
# the config only AFTER a clone succeeds (precedent_source_bootstrap.py's
# ensure_source), so "no config" is also exactly what a clone that failed
# leaves behind.
_CONFIG_HOSTED_CLAUSE = (
    'WHAT THE CONFIG STATE MEANS HERE: the session-start bootstrap writes the '
    'user config only after a clone SUCCEEDS, so this is also the fingerprint '
    'a failed clone leaves -- read git\'s own output rather than assuming the '
    'token is wrong (precedent_source_bootstrap.py names a REFUSED credential '
    'separately from an absent one). And if the hook never ran at all -- a '
    'session rooted one directory ABOVE the repo runs none of its hooks, '
    'silently -- then nothing tried, and no credential was ever the question. '
    'Retirement is not the question either: no repo declares an individual '
    'source, so there is no declaration to remove.')


def assess(repo_root=None, env=None):
    """-> (verdict, message). verdict is one of:
         'ok'       -- every private source this repo expects is on disk
         'missing'  -- one or more are absent AND no credential is set
         'set'      -- one or more are absent while a credential IS set, so
                       the token is not what is missing
         'individual-absent' -- a hosted session whose only unresolved
                       source is the individual set: either not attached, or
                       never made. One line; --check exits 0.
         'unconfigured' -- the only thing unresolved is the individual set,
                       and the cause is the user-level config rather than
                       anything a credential reaches. NOT 'missing': --check
                       still exits 0, because no credential and no repository
                       is in the wrong state.
    """
    env = os.environ if env is None else env
    unresolved = unresolved_private_sources(repo_root, env)
    deleted_note = _deleted_note(repo_root, env)
    if not unresolved:
        return 'ok', (f'every private practice source this repo expects is on '
                      f'disk; {TOKEN_ENV} is not needed here' + deleted_note)
    said = _git_said(unresolved, env)
    named = ', '.join(f'{level}/{name}' for level, name, _ in unresolved)
    detail = '; '.join(why for _, _, why in unresolved)

    # WHY THIS IS DECIDED BEFORE THE TOKEN IS EVEN LOOKED AT.
    # Every branch below explains an unresolved source as an ACCESS problem
    # -- absent credential, refused credential, retired repository -- and
    # offers a remedy from that family. When the ONLY thing unresolved is the
    # individual set, and the reason is the user-level config rather than a
    # clone that is not where the config says, not one of those remedies
    # applies: no token, no add_repo and no un-retiring writes a file into
    # $HOME. Reported 2026-09-13 from a container that had a token set and a
    # reachable private repo, where the SET message sent the reader to audit
    # a credential that was working the whole time and to consider a
    # retirement that had not happened.
    #
    # WHAT IS NOT CLAIMED, and the line is deliberate. On a HOSTED session
    # an absent or empty config is ambiguous: the bootstrap writes it only
    # after a successful clone, so a clone that failed for want of a
    # credential leaves exactly this state. So the two config states a failed
    # clone can produce keep the access path there, with _CONFIG_HOSTED_CLAUSE
    # in place of the retirement one, and only a config that will not PARSE
    # -- which no credential has ever fixed -- takes the new verdict in every
    # environment. On a local machine $HOME is the person's own and nothing
    # clones into it at session start, so all three are definite answers.
    cfg_path, cfg_code = individual_config_state(env)
    individual_only = all(level == 'individual' for level, _, _ in unresolved)
    config_only = cfg_code in CONFIG_CODES and individual_only
    hosted = (env.get('CLAUDE_CODE_REMOTE') or '').strip() == 'true'
    # A hosted session missing only its individual set while a credential IS
    # set: one line, never the access essay below (see INDIVIDUAL_GUIDE_URL's
    # note). A config that will not parse is still its own answer, since no
    # attach fixes that; with no credential at all, the MISSING message
    # below still says to set one.
    if (hosted and individual_only and cfg_code != 'config-unreadable'
            and token_var(env)):
        return 'individual-absent', (individual_absent_message(env)
                                     + deleted_note)
    # ...AND WHEN IT IS NOT THE ONLY ONE MISSING, the same line still follows
    # the others. Reported from a consumer, 2026-12-06: with a shared set
    # missing too, session start named that set's attach call and said of
    # the individual set only that the config "declares no individual
    # source"; the set was listed, unattached, and the set it brings was
    # missing behind it, and each surfaced one step at a time.
    also = ''
    if (hosted and not individual_only
            and cfg_code in ('no-config-file', 'config-declares-none')
            and any(level == 'individual' for level, _, _ in unresolved)):
        also = ' ALSO, YOUR INDIVIDUAL SET: ' + individual_absent_message(env)
    tail = _RETIRED_CLAUSE
    if config_only:
        if cfg_code == 'config-unreadable' or not hosted:
            return 'unconfigured', (
                f'the individual practice source did not resolve, and this is '
                f'not an access problem: {cfg_path} -- '
                f'{_CONFIG_REMEDY[cfg_code]} {TOKEN_ENV} is not involved '
                f'either way, so do not change it on account of this line.'
                + deleted_note)
        tail = _CONFIG_HOSTED_CLAUSE

    var = token_var(env)
    if var:
        via = ('' if var == TOKEN_ENV
               else f' (inherited from {var}, because {TOKEN_ENV}={INHERIT})')
        return 'set', (
            f'{len(unresolved)} private source(s) did not resolve ({named}), '
            f'and a credential IS set{via} -- so a missing credential is not '
            f'the explanation. Look at what git said when it tried: '
            f'precedent_source_bootstrap.py names a REFUSED credential '
            f'separately from an absent one, and an inherited harness token '
            f'is refused for most repositories because it is scoped to the '
            f'ones the harness attached. '
            + tail +
            f' Sources: {detail}.' + said + also + deleted_note)
    if (env.get(TOKEN_ENV) or '').strip() == INHERIT:
        return 'missing', (
            f'{len(unresolved)} private source(s) did not resolve ({named}). '
            f'{TOKEN_ENV}={INHERIT} asked to use this container\'s own git '
            f'credential, and none of {", ".join(INHERITED_ENVS)} is set -- so '
            f'there was nothing to inherit and no credential was sent. Set '
            f'{TOKEN_ENV} to a real token instead. Sources: {detail}.'
            + said + also + deleted_note)
    return 'missing', (
        f'{len(unresolved)} private source(s) did not resolve ({named}), and '
        f'{TOKEN_ENV} is not set in this environment. Until one of the two is '
        f'fixed, every practice those sources hold is SILENTLY absent and this '
        f'session is applying the universal catalogue alone. Reasons: {detail}. '
        f'Set {TOKEN_ENV} in the environment configuration (INSTALL.md section 8) '
        f'so the SessionStart hook can clone without add_repo, or start a '
        f'session rooted in the private repo itself. '
        # The two cases this line CANNOT tell apart, said out loud rather than
        # left to be misread (2026-09-09: a resumed session measured zero
        # PRECEDENT_* variables in a container that predated the change, and
        # the identical MISSING line read as "the token does not work").
        f'IF YOU JUST SET IT: an environment variable does not reach a session '
        f'that is already running, and this line looks exactly the same for '
        f'"never set" and "set after this container started" -- start a NEW '
        f'session and check `env | grep -c PRECEDENT` before concluding '
        f'anything about the token itself. '
        + tail + said + also + deleted_note)


def remind(repo_root=None, env=None, prefix='precedent_source_credentials'):
    """-> a single line for another tool to print, or None when there is
    nothing worth saying. Callers print at the moment they run: the vendor
    update, the session check, the source-freshness report. Written once
    here so three tools cannot drift into three different wordings
    (practice: engine-plus-host-shims)."""
    verdict, message = assess(repo_root, env)
    if verdict == 'ok':
        return None
    return f'{prefix}: {message}'


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=(__doc__ or '').splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', default=str(consuming_repo_root()),
                    help='the repository whose precedent.json declares the '
                         'sources (default: this one)')
    ap.add_argument('--check', action='store_true',
                    help='exit 1 when a private source is missing and no '
                         'credential is set')
    ap.add_argument('--base-url', action='store_true',
                    help='print where the private sets live (<base>/<name>): '
                         'PRECEDENT_SOURCE_BASE_URL, else the value kept in '
                         'the user config, else the token\'s account; empty '
                         'when none is known')
    ap.add_argument('--individual-listed', choices=('yes', 'no'),
                    help='record whether this session\'s repository list '
                         '(list_repos) carries the person\'s '
                         'precedent-individual, so a missing one is reported '
                         'as "not attached" or "not made yet"')
    args = ap.parse_args(argv)
    if args.individual_listed:
        path = record_individual_listed(args.individual_listed == 'yes')
        print(f'source credentials: recorded at {path} -- the individual set '
              f'is {"listed" if args.individual_listed == "yes" else "not listed"}')
    if args.base_url:
        print(source_base_url()[0])
        return 0

    verdict, message = assess(args.repo)
    print(f'source credentials: {verdict.upper()} -- {message}')
    if verdict == 'missing' and args.check:
        return 1
    return 0


if __name__ == '__main__':
    if any(a in ('--help', '-h') for a in sys.argv[1:]):
        print((__doc__ or '').strip())
        sys.exit(0)
    sys.exit(main())
