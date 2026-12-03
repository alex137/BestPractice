#!/usr/bin/env python3
"""Whether each source repository in force is still CALLED what this repo calls it -- a rename redirects forever, so only the GitHub API can answer it

precedent_source_names.py -- answers one question a git command cannot:
is every practice-source repository in force here -- the ones this repo
declares and the ones the person's individual set brings in -- still CALLED
what this repo calls it?

WHY THIS EXISTS, AND THE INCIDENT THAT PRODUCED IT (practice:
cite-the-incident). A shared source was renamed on GitHub. A consuming repo
went on declaring it, cloning it, attaching it and materializing from it
under the OLD name, with every check green, for an unknown number of
sessions. Nothing failed, and nothing could have: GitHub redirects a renamed
repository indefinitely, so `git clone` succeeds, `git ls-remote` succeeds,
the sibling clone resolves, and the practices materialize correctly. The
CONTENT is right. Only the name is a ghost -- and every reference to it in
every vendored tree is one repository-settings change away from a 404 that
nobody can date. It surfaced on 2026-09-11 because a person recognised a
name he had retired, which is not a mechanism (practice:
convention-to-audit).

spec/SOURCE_NAMING.md predicted this in as many words -- the repository name
is the one of its four names where "nothing breaks immediately; a later
rename breaks every vendored reference". This is the part of that row that
can be mechanised: not preventing the rename, which no engine can do, but
noticing it afterwards instead of never.

WHAT ACTUALLY ANSWERS IT. Not git, which is exactly the problem: every git
operation follows the redirect silently and reports success. GitHub's REST
API carries the repository's CURRENT `full_name` in the response BODY, and
that is what this reads -- never the status code, never the final URL.
Measured 2026-09-11 in this container against a repository this session
could reach:

    GET /repos/alex137/bestpractice   -> 200, full_name "alex137/BestPractice"
    GET /repos/ALEX137/BESTPRACTICE   -> 200, full_name "alex137/BestPractice"

so the body carries the canonical name whether the request was redirected or
merely spelled differently, and reading the body makes the redirect question
irrelevant to correctness. The 301 a genuine rename returns WAS unverified
here until 2026-09-14, when a session measured it against a source
repository renamed three days earlier and found that the tool reported it
UNVERIFIED -- the one input it exists to recognise. api_full_name's
docstring carries the measurement; the fix is to stop following the
redirect, because the redirect itself is the answer.

The whole tool was run end to end against that same repository on the same
day, through a fixture source whose clone fetched `alex137/bestpractice`: it
reported SPELLING, naming `alex137/BestPractice`, plus the offline DRIFT row
below. A rename differs from that only in how far the two names diverge.

WHY IT IS NOT A precedent_check.py CHECK. Every check there is offline by
construction -- it runs in CI, in a bare checkout, on a plane. This one needs
the network and a credential for a private source, and a check that answers
"could not run" on most of the runs that invoke it teaches people to ignore
the gate (practice: checkable-gets-checked). It is wired instead into the one
moment a session is already online and already reconciling its sources: the
`Update Vendors` sequence (practice: vendor-update-runbook, step 8).

THE FAILURE THIS IS BUILT NOT TO HAVE. "Could not check" and "checked, the
name is current" must never render the same (practice: fail-gracefully). A
source whose API answer did not arrive is UNVERIFIED and says why; it is
never OK, and --check does not fail on it either -- a vendor update must not
be blocked by an unreachable network, and a person who reads UNVERIFIED knows
they have not been told the name is fine.

ONE ENVIRONMENT NOTE THAT WILL OTHERWISE READ AS A RENAME. In a hosted Claude
Code session, api.github.com answers **403** with a body naming `add_repo` for
every repository the session has not attached -- not 404. So "this repo does
not exist" and "this session may not ask" are indistinguishable from the
status code alone, and this tool reports both as UNVERIFIED with the body's
own words rather than guessing. Measured 2026-09-11.

A NAME THE SESSION READ FROM GITHUB ANOTHER WAY. Attaching a public set
with push access is how a hosted session lets this tool ask the API, and
the auto-mode classifier can refuse that attach as a permission grant (2 of
3 refused, 2026-09-30, from a consumer's Update Vendors). The session can
still list the repositories its account reaches -- `list_repos`, whose
`full_name` is GitHub's current name, a rename included -- and pass each one
with `--canonical OWNER/NAME`. A source whose API answer did not arrive is
then OK when the list carries its name exactly, SPELLING when only the case
differs, and stays UNVERIFIED when the list does not carry it: a name absent
from the list may have moved, or may be out of the account's reach, and
the list cannot say which. Where the API did answer, the API's answer wins.

One case is told apart before that (2026-12-03): a source whose own
precedent-source.json declares "visibility": "public", and whose origin git
reads now, is PUBLIC -- a pass with a note. It is in reach; another account
owns it, so no list this session holds carries it, and only its current name
is unconfirmable. It is never reported as possibly out of reach.

Run:
  python3 tools/precedent_source_names.py            # report
  python3 tools/precedent_source_names.py --canonical OWNER/NAME [...]
  python3 tools/precedent_source_names.py --check    # exit 1 on a RENAMED source
  python3 tools/precedent_source_names.py --repo PATH [--user-config PATH]
Exit: 0 always, except --check with a source whose name has moved.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

try:
    import precedent_resolve as pr                           # noqa: E402
except Exception as _e:                 # an engine tree too old to carry it
    pr = None
    _resolve_err = f'{type(_e).__name__}: {_e}'
else:
    _resolve_err = None

try:
    import precedent_source_credentials as psc               # noqa: E402
except Exception:                       # pragma: no cover - vendored trees
    psc = None                          # that predate the credentials module

API = 'https://api.github.com/repos/{owner}/{name}'
TIMEOUT = 20

# github.com only. A source on another host has no API this knows how to ask,
# and guessing one would produce a confident answer from the wrong server.
REMOTE_RE = re.compile(
    r'^(?:https://|git@)github\.com[:/](?P<owner>[^/]+)/(?P<name>[^/]+?)(?:\.git)?/?$')


def _git(args):
    """-> (ok, stdout). The exit code is consulted, never inferred from the
    output: `git remote get-url` on a non-repo prints to stderr and exits
    non-zero, and a caller reading stdout alone reads an empty string as an
    answer (AGENTS.md's most-repeated-bug gotcha)."""
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=30)
    except Exception as e:                                   # noqa: BLE001
        return False, f'{type(e).__name__}: {e}'
    return p.returncode == 0, (p.stdout or p.stderr).strip()


def parse_remote(url):
    """-> (owner, name) for a github.com remote, else (None, None).

    A URL carrying credentials -- `https://` then `user:token`, an at-sign,
    then the host -- is stripped of them BEFORE matching, so a tokenised
    remote is parsed rather than silently skipped, and the token never
    reaches a return value that gets printed. (Spelled out in words rather
    than shown: the leak gate reads `<anything>@github.com` as an email
    address, correctly, and an example is not worth a false hit on every
    run.)"""
    url = (url or '').strip()
    url = re.sub(r'^(https://)[^/@]*@', r'\1', url)
    m = REMOTE_RE.match(url)
    return (m.group('owner'), m.group('name')) if m else (None, None)


def _git_reads(clone):
    """True when git can read `clone`'s origin now, prompting nobody."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    try:
        p = subprocess.run(['git', '-C', str(clone), 'ls-remote', '--exit-code',
                            'origin', 'HEAD'], capture_output=True, text=True,
                           timeout=30, env=env)
    except Exception:                                        # noqa: BLE001
        return False
    return p.returncode == 0


def declared_public_and_readable(clone):
    """-> a note when the source at `clone` says it is public (its own
    precedent-source.json, "visibility": "public") AND git can read its
    origin right now; else ''.

    WHY (2026-12-03). A hosted session's repository list carries only what
    the session's own account can reach. A public set another account owns
    is never on it, so a row built from that list alone told the person a
    set git had just fetched "may have been renamed or be out of this
    account's reach" -- and sessions relayed it as "I can't see it". A
    public repository git reads is in reach; only its current name is
    unconfirmable from here, which is a note, not a complaint."""
    clone = pathlib.Path(clone)
    try:
        vis = json.loads((clone / 'precedent-source.json').read_text(
            encoding='utf-8')).get('visibility')
    except (OSError, ValueError, AttributeError):
        return ''
    if str(vis or '').strip().lower() != 'public' or not _git_reads(clone):
        return ''
    return ('public (its precedent-source.json says so) and git reads it '
            'now, so it is in reach; it is owned by another account, so a '
            'hosted session\'s repository list does not carry it and its '
            'current name cannot be confirmed from here')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """An opener that reports a redirect instead of quietly following it.

    A 301 on this endpoint IS the finding -- see api_full_name."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api_full_name(owner, name, env=None):
    """-> (full_name, why-it-could-not-be-read, renamed).

    Reads `full_name` out of the response BODY. The status code says only
    that an answer came back; the body says what the repository is called
    now.

    `renamed` is True only when GitHub answered a REDIRECT for this name,
    which is conclusive on its own: a repository still called that does not
    redirect. Reporting the rename is the job; recovering the new name is a
    detail, and the two are separated here because the second one fails in
    the field while the first does not.

    Measured 2026-09-14 against `themorgan/precedent-team-maintainers`, a
    source repository genuinely renamed three days earlier -- the case the
    module docstring used to record as unreachable and therefore untested.
    GitHub answers 301 with `Location: .../repositories/<numeric id>`, and
    `urlopen` follows redirects by default, so the tool used to make a second
    request that some proxies refuse outright (403: "Numeric-ID repository
    paths are not supported through this proxy"). It then caught the
    HTTPError and reported UNVERIFIED -- "could not check" -- on precisely
    the input the tool exists to recognise, and `--check` exited 0.

    CONFIRMED IN THE FIELD the same day, after the fix landed, by a session
    that held BOTH names at once -- it had attached that source before the
    rename and re-attached it after. Running the shipped code against four
    real inputs: the renamed repository under its OLD name (RENAMED, carrying
    the 301), the same repository under its CURRENT name (OK, with the right
    `full_name`), an unrenamed source (OK), and a repository that does not
    exist (UNVERIFIED, a different message, not confused for a rename).
    **Reproducing that needs both names attached at once**, which only a
    session straddling the rename has; from anywhere else the API answers 403
    for the old name. A 403 on a re-run is an attachment state, not a
    regression here -- the two are indistinguishable from the status code, as
    the module docstring's environment note already says.
    """
    env = os.environ if env is None else env

    def _get(url, follow):
        req = urllib.request.Request(url, headers={
            'Accept': 'application/vnd.github+json',
            'User-Agent': 'precedent-source-names'})
        # The token is read into a header in this process and never printed,
        # logged or written to disk -- the same standing rule as
        # precedent_source_credentials.py's git helper, which keeps it out of
        # a command line and out of a clone's config. An HTTP header is
        # neither.
        token = _api_token(env)
        if token:
            req.add_header('Authorization', f'Bearer {token}')
        opener = (urllib.request.build_opener() if follow
                  else urllib.request.build_opener(_NoRedirect))
        with opener.open(req, timeout=TIMEOUT) as r:
            return json.load(r)

    try:
        body = _get(API.format(owner=owner, name=name), follow=False)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307, 308):
            loc = e.headers.get('Location') or ''
            try:
                moved = _get(loc, follow=True)
                full = (moved or {}).get('full_name')
                if full:
                    return full, None, True
            except Exception:                                # noqa: BLE001
                pass
            ident = loc.rsplit('/', 1)[-1] if loc else 'unknown'
            return None, (
                f'GitHub answered HTTP {e.code} for {owner}/{name}: that name '
                f'is a redirect, so it is NOT what this repository is called '
                f'now. The current name could not be read -- the redirect '
                f'points at the numeric-ID form (repository id {ident}), '
                f'which some proxies refuse. Open '
                f'https://github.com/{owner}/{name} in a browser; GitHub '
                f'lands on the current name.'), True
        detail = ''
        try:
            detail = (json.loads(e.read() or b'{}') or {}).get('message', '')
        except Exception:                                    # noqa: BLE001
            pass
        why = f'GitHub answered HTTP {e.code}' + (f': {detail}' if detail else '')
        if e.code == 403 and 'not enabled for this session' in detail:
            # A hosted session's proxy, not GitHub: it refuses the API -- and
            # github.com's own pages -- for every repository the session has
            # not attached, public ones included, so no request from here can
            # read the name. git still reads a public repo, but follows a
            # rename silently, which is the whole problem this tool exists
            # for. Measured 2026-09-28: the three public shared sets all
            # answered 403 until two were attached, and then 200. add_repo
            # with read access does not attach a public repository (git can
            # already read it); asking with push access does.
            why = (f'this session cannot ask GitHub about {owner}/{name}: the '
                   f'hosted session\'s proxy refuses the API, and github.com '
                   f'itself, for any repository it has not attached -- public '
                   f'ones too -- and git cannot show a rename because it '
                   f'follows redirects silently. To verify without attaching '
                   f'anything, list the account\'s repositories (list_repos) '
                   f'and pass this source\'s full_name with --canonical '
                   f'OWNER/NAME; or run it from a machine with a GitHub '
                   f'token, or open https://github.com/{owner}/{name} in a '
                   f'browser. Update Vendors does not attach a source for '
                   f'this check (vendor-update-runbook, 2026-11-02)')
        return None, why, False
    except Exception as e:                                   # noqa: BLE001
        return None, f'the API could not be reached ({type(e).__name__}: {e})', False
    full = body.get('full_name')
    if not full:
        return None, 'the API answered without a full_name field', False
    return full, None, False


def _api_token(env):
    """The token value for an API call, or None.

    Deliberately NOT precedent_source_credentials.credential_helper(): that
    one hands git a snippet naming the variable, so the secret is never read
    here. An HTTPS header has no such indirection, so this reads the value --
    and nothing in this module ever puts it in a message."""
    if psc is None:
        return (env.get('PRECEDENT_GIT_TOKEN') or '').strip() or None
    var = psc.token_var(env)
    return (env.get(var) or '').strip() if var else None


def sources_to_check(repo, user_config=None):
    """-> [{level, name, path}] for every declared source that is a SEPARATE
    repository.

    A source whose resolved path is INSIDE the consuming repo is not one: a
    repo-local source is a directory in this tree, and this repo's own
    universal source is this repo. Neither has a name of its own on GitHub
    to have been renamed."""
    if pr is None:
        raise RuntimeError(
            f'precedent_resolve is not available here ({_resolve_err}), so the '
            f'declared sources could not be read. Every kind of repository '
            f'vendors it, so this engine copy is an old one: '
            f'run Update Vendors, or run this from the BestPractice clone.')
    root = pathlib.Path(repo).resolve()
    out = []
    # user_config is threaded through rather than left to the default,
    # because the default reads the machine's own ~/.config/precedent: a
    # fixture that does not pass one silently inherits the real individual
    # source and grades it (practice: fixture-owns-its-state -- and this
    # module's own harness case did exactly that before the argument
    # existed).
    for src in pr.load_config(repo, user_config=user_config):
        path = pathlib.Path(src['path']).resolve()
        if path == root or root in path.parents:
            continue
        out.append(src)
    return out


def names_in_force(repo, user_config=None):
    """-> ([OWNER/NAME, ...], [level/name, ...]): the GitHub name of every
    source this tool will check, and the sources whose name could not be
    read offline. Read from each clone's origin, else from the declared
    `repo` URL; never from the network.

    WHY IT EXISTS (2026-11-02). Update Vendors' DONE output told the session
    to pass --canonical "per declared source". This tool checks every
    source IN FORCE, which includes what the person's individual set brings
    in, so a session that took the line at its word passed two names, and
    the individual source and the shared set it declares came back
    UNVERIFIED. DONE now prints the command with every name filled in."""
    names, unnamed = [], []
    for src in sources_to_check(repo, user_config=user_config):
        owner = name = None
        clone = pathlib.Path(src['path'])
        if (clone / '.git').exists():
            ok, url = _git(['git', '-C', str(clone), 'remote', 'get-url',
                            'origin'])
            if ok:
                owner, name = parse_remote(url)
        if not owner and src.get('repo'):
            owner, name = parse_remote(src['repo'])
        if owner:
            full = f'{owner}/{name}'
            if full not in names:
                names.append(full)
        else:
            unnamed.append(f"{src['level']}/{src['name']}")
    return names, unnamed


def assess(repo, env=None, user_config=None, canonical=()):
    """-> [row], one per separate-repository source, each carrying its own
    verdict. Never raises: a name check degrades the report, it does not take
    an update down (practice: fail-gracefully).

    `canonical`: full names the session read from GitHub by another route
    (list_repos), consulted only where the API did not answer -- see the
    module docstring."""
    env = os.environ if env is None else env
    listed = {str(c).strip().strip('/') for c in canonical or () if str(c).strip()}
    rows = []
    for src in sources_to_check(repo, user_config=user_config):
        row = {'level': src['level'], 'declared': src['name'],
               'path': src['path'], 'verdict': 'UNVERIFIED', 'detail': ''}
        rows.append(row)
        clone = pathlib.Path(src['path'])
        if not (clone / '.git').exists():
            row['detail'] = (f'no clone at {src["path"]}, so there is no '
                             f'remote to ask about')
            continue
        ok, url = _git(['git', '-C', str(clone), 'remote', 'get-url', 'origin'])
        if not ok:
            row['detail'] = f'the clone has no origin remote ({url})'
            continue
        owner, name = parse_remote(url)
        if not owner:
            row['detail'] = ('its origin is not a github.com remote, and no '
                             'other host has an API this knows how to ask')
            continue
        row['origin'] = f'{owner}/{name}'
        # The OFFLINE half, reported whether or not the API answers: the
        # declared name and the clone's own remote disagreeing is a drift
        # nothing else prints, and it costs no network to see.
        declared_repo = (src.get('repo') or '').rstrip('/').rsplit('/', 1)[-1]
        declared_repo = declared_repo[:-4] if declared_repo.endswith('.git') else declared_repo
        expected = declared_repo or src['name']
        if (pr.declared_level(src) if pr else src['level']) in ('shared', 'individual') \
                and name != expected:
            row['declared_drift'] = (
                f'precedent.json (or the user config) declares {expected!r} '
                f'while the clone fetches from {owner}/{name}')
        full, why, renamed = api_full_name(owner, name, env)
        if full is None:
            row['detail'] = why
            # A redirect is conclusive even when the new name cannot be read:
            # this is a RENAMED row with an incomplete detail, never an
            # UNVERIFIED one, and --check has to fail on it.
            if renamed:
                row['verdict'] = 'RENAMED'
                continue
            here = f'{owner}/{name}'
            same = [c for c in listed if c.lower() == here.lower()]
            if here not in listed and not same:
                public = declared_public_and_readable(clone)
                if public:
                    row['verdict'] = 'PUBLIC'
                    row['detail'] = f'{here} is {public}'
                    continue
            if not listed:
                continue
            if here in listed:
                row['verdict'] = 'OK'
                row['detail'] = (f'still {here}, as GitHub lists it in the '
                                 f'names this session supplied (--canonical); '
                                 f'the API itself was not reachable')
            elif same:
                row['verdict'] = 'SPELLING'
                row['current'] = same[0]
                row['detail'] = (f'the same repository, spelled {same[0]} in the '
                                 f'names this session supplied (--canonical) -- '
                                 f'git does not care and a reader might')
            else:
                row['detail'] = (f'{here} is not among the names this session '
                                 f'supplied (--canonical), so it may have been '
                                 f'renamed or be out of this account\'s reach -- '
                                 f'the list cannot say which. The API was not '
                                 f'reachable either: {why}')
            continue
        row['current'] = full
        cur_name = full.split('/', 1)[-1]
        cur_owner = full.split('/', 1)[0]
        if (cur_name, cur_owner) == (name, owner):
            row['verdict'] = 'OK'
            row['detail'] = f'still {full}'
        elif cur_name.lower() == name.lower() and cur_owner.lower() == owner.lower():
            row['verdict'] = 'SPELLING'
            row['detail'] = (f'the same repository, spelled {full} -- git does '
                             f'not care and a reader might')
        else:
            row['verdict'] = 'RENAMED'
            row['detail'] = (f'this repo fetches {owner}/{name}; GitHub calls '
                             f'it {full} now. The redirect is why nothing has '
                             f'failed, and why nothing will say so.')
    return rows


def report(rows, out=sys.stdout):
    for r in rows:
        line = (f"{r['verdict']:<11}{r['level']}/{r['declared']} -- "
                f"{r['detail']}")
        print(line, file=out)
        if r.get('declared_drift'):
            print(f"{'DRIFT':<11}{r['level']}/{r['declared']} -- "
                  f"{r['declared_drift']}", file=out)
    renamed = [r for r in rows if r['verdict'] == 'RENAMED']
    unver = [r for r in rows if r['verdict'] == 'UNVERIFIED']
    if not rows:
        print('precedent_source_names: this repo declares no source that is a '
              'separate repository, so there is no name to check.', file=out)
        return
    print(f"precedent_source_names: {len(rows)} separate-repository source(s), "
          f"{len(renamed)} renamed, {len(unver)} NOT checked (an unchecked "
          f"source is not a passing one).", file=out)
    public = [r for r in rows if r['verdict'] == 'PUBLIC']
    if public:
        print(f"precedent_source_names: {len(public)} public source(s) git "
              f"reads but whose name this session cannot confirm -- in reach, "
              f"nothing to raise with the person.", file=out)


def main():
    ap = argparse.ArgumentParser(add_help=False)
    # Vendored-layout default (see precedent_source_credentials's
    # consuming_repo_root): on the process/upstream/ layout, ROOT is the
    # VENDORED tree, whose own precedent.json declares BestPractice's
    # sources at paths nothing in the consumer resolves -- three sources
    # silently UNVERIFIED on 2026-09-14, in the runbook step that exists
    # to stop a source going unchecked. Falls back to ROOT verbatim where
    # the credentials module is absent, which is a vendored tree old
    # enough not to have it.
    ap.add_argument('--repo', default=str(
        psc.consuming_repo_root(ROOT) if hasattr(psc, 'consuming_repo_root')
        else ROOT))
    ap.add_argument('--user-config', default=None)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--canonical', action='append', default=[],
                    metavar='OWNER/NAME')
    ap.add_argument('--help', '-h', action='store_true')
    args = ap.parse_args()
    if args.help:
        print((__doc__ or '').strip())
        return 0
    try:
        rows = assess(args.repo, user_config=args.user_config,
                      canonical=args.canonical)
    except Exception as e:                                   # noqa: BLE001
        print(f'precedent_source_names: could not read this repo\'s sources '
              f'({type(e).__name__}: {e}), so no name was checked.',
              file=sys.stderr)
        return 0
    report(rows)
    if args.check and any(r['verdict'] == 'RENAMED' for r in rows):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
