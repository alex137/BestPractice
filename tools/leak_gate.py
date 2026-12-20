#!/usr/bin/env python3
"""The push-time leak gate — structural rules always, private-term blocklist when configured

leak_gate.py — the hard-failing leak gate
(PRACTICE_ENGINE_PLAN.md, "The Verification Harness": "Leak gate — no
individual- or shared-level term appears anywhere in Precedent.
RPP's private-repo-scrub machinery generalized from words to sources,
hard-failing rather than warning.")

WHY THIS RUNS AT PUSH TIME AND NOT AT MERGE TIME. The plan originally put
this at phase 3 because Precedent was to be a fork, "private initially" --
a leak could be caught and force-pushed away before anyone outside could
see it. Precedent is now a branch of BestPractice, which is public, so
**every push is publication, into a repo we do not own**. There is no
grace period and nothing to force-push away. The gate therefore has to run
before the bytes leave the machine, not before a merge.

TWO LAYERS, AND ONLY ONE OF THEM CAN LIVE HERE.

  STRUCTURAL (this file, always on, runs in CI). Precedent holds universal
  practices and nothing else. Anything shaped like private-source content
  fails: a practice file outside practices/, a path belonging to an
  individual or shared set, a practice whose frontmatter claims a non-
  universal source, a personal email address, an absolute home directory.
  These patterns are safe to publish because they describe SHAPES, not
  anyone's actual vocabulary. A person whose own domain is public says so
  in their private list --
  `# leak-gate: public-email-domain <domain> -- why` -- and addresses
  there pass the email rule; nothing else about it changes.

  VOCABULARY, in two halves. This layer catches WORDS rather than shapes.

    The DEFAULT half (tools/leak-blocklist.default.txt) is committed and
    always applied -- terms that are unsafe to publish and safe to name,
    profanity first among them, in a repo whose documents are read by
    people outside the project. Nothing there is a secret, so committing it
    costs nothing.

    Its second job is the important one: it makes this layer actually RUN.
    Until 2026-09-06 the whole layer was skipped whenever
    PRECEDENT_LEAK_BLOCKLIST was unset -- every CI run, every fresh clone --
    so the code that loads, compiles and scans with patterns was exercised
    only by the harness, and the gate reported PARTIAL forever. A mechanism
    that runs only in its own tests is one nobody finds out is broken.

    The PRIVATE half catches private words -- client names, code words,
    internal identifiers -- and **that list cannot live in the repo it
    protects.** A blocklist of secret terms, committed to a public repo,
    publishes the secrets it exists to guard, and load_blocklist() refuses
    one located inside this repository for exactly that reason. This is the
    same reason (practice: scrub-gate) keeps the blocklist in the private
    dependent repo and scans the public vendored tree from there.

    It is named by PRECEDENT_LEAK_BLOCKLIST (a path outside this repo, e.g.
    in the individual set), and is MERGED with the default, never a
    replacement for it. With the variable unset the gate looks for
    `leak-blocklist.txt` in the individual source your user-level config
    names -- the location INSTALL.md section 8 already puts it -- so the
    layer runs without anyone exporting anything. The variable is an
    override, not the only route; --structural-only is still how a caller
    asks for the structural half by name. When it is not set the gate still reports OK -- the
    layer did run -- but says plainly that only the publishable half was
    checked. That sentence is not decoration: a clean scan against
    publishable terms is not evidence that no private word is present, and
    dropping it would leave the old silence with better wording.

  Once you HAVE a list, an unrun vocabulary layer must not exit 0 like a
  pass. `git config precedent.requireVocabulary true` in your clone (or
  --require-vocabulary) makes a missing PRECEDENT_LEAK_BLOCKLIST fatal, so
  losing the variable in a new shell fails the push instead of quietly
  downgrading it to the structural half.

  WRITE THE STEM, NOT THE WHOLE NAME. The two halves recognise different
  spellings: the allowlist matches `owner/name`, the patterns match the bare
  name. So a private repo whose pattern is its FULL name is guarded when
  written with a slash and naked when written short -- which is how a name
  leaked on 2026-09-07, as `<repo>-local`. Truncate each pattern to a
  distinctive head, and MEASURE the hit count against the tree before
  committing to the cut: a stem short enough to be an ordinary English word
  fires on innocent text, and a gate that cries wolf is a gate people
  switch off.

  To make the missing ones visible, a run with an owner declared also
  surveys the git clones on this disk and NOTES any repository under that
  owner whose bare name no pattern matches. It notes rather than refuses --
  a missing stem is latent risk, not a hit, and the content scan already
  covers what this tree says today. It is silent with no owner declared,
  which is also what keeps a private name out of a public CI log.
  Ordinary runs do not print it (since 2026-10-13; before, each blocklist
  had to say `stem-notes off` to stop it). `# visibility-audit: stem-notes
  on -- why` prints it on every run for the person whose file that is;
  --survey prints it regardless, and very_deep_check.py's visibility pass
  asks for it there, so the recommendation arrives inside a review somebody
  asked for rather than beside every push. A HIT is never silenceable by any of this.

  AND THE OTHER ANSWER TO THE SAME GAP, which refuses instead of reporting:
  `# visibility-audit: auto-cover-bare-names on -- why` makes every clone on
  this disk under a private-by-default owner, with no `allow` line, a
  whole-word pattern of its own. The bare name is then a hit, nobody has to
  write a stem, and nobody has to be asked to. Whole name only -- truncating
  to a stem is a judgment call that has to be measured against the tree, and
  no mechanism can make it. OFF by default, because unlike the note it can
  fail a push that passed yesterday.
  very_deep_check.py answers the same question from the other side, for the
  repositories this tree already NAMES, by asking GitHub which are private.

  WHEN IT FAILS, it also names the clone the private blocklist came from and
  how far behind its upstream that checkout is. A stale blocklist produces
  real-looking hits from a correct gate -- 2026-09-11, 30 of them, read as a
  defect in the tree and written into a pull request before anyone checked
  the clone's date. It never claims a clone is CURRENT, because an unfetched
  remote-tracking ref cannot show that, and it never fetches: a gate that
  reaches the network to grade itself can hang on a push.

CI runs the structural layer and the DEFAULT vocabulary half; it cannot run
the private half, having no access to a private list. That is a real limit, stated rather than papered over: CI is
the backstop that cannot be bypassed, the local hook is the one that knows
the words. Neither alone is the whole gate.

WHAT "WHAT A PUSH WOULD SEND" MEANS, since getting this wrong is how a
push-time gate passes on a publication. A push sends every COMMIT in the
range, not the tree they end at, so --range walks the range commit by
commit, reads each blob out of git rather than off disk, and scans every
commit MESSAGE too. --staged likewise reads the staged blob, not the
working-tree file. Three separate misses were found by testing this rather
than reading it -- see the comment above units_to_scan.

Run:
  python3 tools/leak_gate.py                  # whole tracked tree
  python3 tools/leak_gate.py --staged         # what is staged for commit
  python3 tools/leak_gate.py --range A..B     # what a push would send
  python3 tools/leak_gate.py --range "SHA --not --remotes"   # a new branch
  python3 tools/leak_gate.py --require-vocabulary            # fail if unrun
  python3 tools/leak_gate.py --explain        # what is checked, and what is not
Exit: 0 clean, 1 on any hit, on a misconfigured blocklist, or on an unrun
vocabulary layer this clone declared it needs.
"""
import json, os, pathlib, re, subprocess, sys

# THE CONSUMING REPO, not this file's parent. Vendored at
# <repo>/process/upstream/tools/, `parents[1]` is process/upstream/ -- so in
# the repositories that actually hold private content this gate scanned
# BestPractice's own mirrored tree and reported it clean, while the consuming
# repo's tracked files were never opened. Found 2026-09-07 refreshing a real
# consumer: it reported "893 unit(s) ... clean", which is BestPractice's file
# count, in a repo tracking 1060.
#
# precedent_check.py hit exactly this and fixed it the same way, with the
# same comment, months earlier -- and nobody carried the fix across to the
# gate whose whole job is keeping private content out of a public push. A
# false clean here is the one this project can least afford.
#
# `git rev-parse --show-toplevel` walks up from wherever this file sits to
# the enclosing repository, which is right in both layouts without knowing
# which one it is in. The literal parents[1] stays as the no-git fallback
# only, matching doc_lint.py and practice_audit.py.
#
# AND WITHOUT A GIT HOOK'S VARIABLES (2026-10-11). A push from a worktree --
# every Booked and Promote composes in one -- runs the pre-push hook with
# GIT_DIR set, and with GIT_DIR set and no GIT_WORK_TREE, git takes the
# directory it was asked from for the top. Asked from tools/, it answered
# tools/: the gate found no precedent.json there, so it never saw that the
# repository declares itself private, and refused two private repositories'
# landings for naming their owner's other private repositories.
_toplevel = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                           cwd=pathlib.Path(__file__).resolve().parent,
                           capture_output=True, text=True,
                           env={k: v for k, v in os.environ.items()
                                if k not in ('GIT_DIR', 'GIT_WORK_TREE',
                                             'GIT_INDEX_FILE', 'GIT_PREFIX',
                                             'GIT_COMMON_DIR')}).stdout.strip()
ROOT = pathlib.Path(_toplevel) if _toplevel else pathlib.Path(__file__).resolve().parents[1]
BLOCKLIST_ENV = 'PRECEDENT_LEAK_BLOCKLIST'

# The committed, publishable half of the vocabulary layer. See the header of
# the file itself for why this one may live inside the repo when the private
# one may not, and why its existence is what makes the vocabulary layer
# actually RUN rather than be skipped whenever no private list is configured.
DEFAULT_BLOCKLIST = pathlib.Path(__file__).resolve().parent / 'leak-blocklist.default.txt'

# Paths that must never exist in Precedent. Levels are repositories, not
# directories (the plan's "Source -- Who a Practice Belongs To"), so a
# directory shaped like a private set here means someone took the shortcut
# the plan exists to prevent.
#
# Until 2026-09-18 two more rules lived here, matching a path segment
# beginning `team-` or `precedent-(individual|team-)`: the name a private set
# HAD to carry was the tell a vendored copy could not hide. That was a name
# doing a file's work (practice: source-naming), and it refused a public
# planning document for being called TEAM_something. A private set is now
# recognised by two things it actually carries: the name its consumer
# DECLARES for it (a path segment equal to a declared shared source's name,
# or to the default individual name -- see private_set_names and scan) and
# the manifest it ships (a precedent-source.json saying `visibility:
# private` -- see SOURCE_MANIFEST). Both are files, both catch a set under
# any name at all, and neither refuses a document for its title.
FORBIDDEN_PATHS = [
    # re.I throughout: a directory a person names by hand -- Individual/,
    # Candidates/ -- is exactly as forbidden as its lowercase spelling, and
    # the case-sensitive versions of these passed every such path silently
    # until a deep-check audit planted one and watched the gate exit 0.
    (re.compile(r'(^|/)(individual|personal|private)/', re.I),
     'an individual-level directory -- individual practices live in their own '
     'private repo, never in Precedent'),
    (re.compile(r'(^|/)(candidates|outbox)/', re.I),
     'a candidates/outbox directory -- these hold unreviewed drafts that may '
     'carry private context (plan, Stage 2)'),
]

# The file a practice-set source carries at its root to say what it is; the
# resolver's SOURCE_MANIFEST, spelled here too because this gate must run
# vendored where the resolver is deliberately absent.
SOURCE_MANIFEST = 'precedent-source.json'
DEFAULT_INDIVIDUAL_NAME = 'precedent-individual'
# The levels whose sources are private by default. A level is compared only
# through _declared_level, so the pre-2026-09-18 spelling `team` reads as
# `shared` and the list never needs it.
PRIVATE_LEVELS = ('shared', 'individual')
# The resolver's alias table, for a tree this gate is vendored into without
# the resolver. verify_harness.py asserts it still equals
# precedent_resolve.LEVEL_ALIASES, so the two cannot drift; a leak gate that
# read an old-word private set as public would fail open.
_FALLBACK_LEVEL_ALIASES = {'team': 'shared'}


def _declared_level(src):
    """precedent_resolve.declared_level where the resolver is beside this
    gate, else the same reading from the fallback table above."""
    if not isinstance(src, dict):
        return None
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_resolve as _pr
        return _pr.declared_level(src)
    except Exception:                                           # noqa: BLE001
        return _FALLBACK_LEVEL_ALIASES.get(src.get('level'), src.get('level'))
    finally:
        sys.path.pop(0)


def private_set_names(root=None):
    """-> the names a vendored private set would be found under: every
    shared source this repo's precedent.json declares, plus the default
    individual name. Lowercased; matched whole against path segments."""
    names = {DEFAULT_INDIVIDUAL_NAME}
    cfg = pathlib.Path(root or ROOT) / 'precedent.json'
    try:
        data = json.loads(cfg.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return names
    for s in data.get('sources', []) or []:
        if _declared_level(s) in PRIVATE_LEVELS and isinstance(s.get('name'), str):
            if s.get('vendored') is True and _copy_says_public(root, s):
                # A public set copied in (spec/VENDORED_SHARED_SETS.md): its
                # folder name is no secret, and its manifest says so.
                continue
            names.add(s['name'].strip().lower())
    return names


def _copy_says_public(root, src):
    """True when the copy a vendored source entry points at carries a
    precedent-source.json that says "visibility": "public"."""
    path = pathlib.Path(str(src.get('path') or ''))
    if not str(path) or path.is_absolute():
        return False
    try:
        text = (pathlib.Path(root or ROOT) / path / 'precedent-source.json'
                ).read_text(encoding='utf-8')
    except OSError:
        return False
    return not _manifest_says_private(text)


def _manifest_says_private(text):
    """True when `text` is a source manifest declaring itself private, or
    declaring a level that is private by default. A manifest that cannot be
    parsed is reported too: a file by that name that is not a manifest is
    not something a public tree has a use for."""
    try:
        data = json.loads(text)
    except ValueError:
        return True
    if not isinstance(data, dict):
        return True
    vis = str(data.get('visibility') or '').strip().lower()
    if vis == 'private':
        return True
    return vis != 'public' and _declared_level(data) in PRIVATE_LEVELS

manifest_says_private = _manifest_says_private

# Exactly one path is exempt from the path rules, by full path, and it is
# not a loophole: it is the canonical SessionStart hook every consuming
# project is TOLD to install, at a name tools/precedent_resolve.py fixes in
# code (INDIVIDUAL_BOOTSTRAP_HOOK) and INSTALL.md publishes. Its basename
# begins with 'precedent-individual', and until 2026-09-18 the
# vendored-private-set rule matched any segment BEGINNING with that text --
# a rule that means a DIRECTORY holding a private set's content, matching a
# filename that merely starts the same way. The rule now matches a whole
# segment, so the hook passes on its own; the exemption stays as the record
# of where the engine looks.
#
# 2026-09-06: this fired the moment BestPractice installed its own copy of
# that hook, refusing a file the project's own instructions require. Exempting
# the one known path, rather than loosening the pattern to require a trailing
# '/', keeps the rule's full strength for every other name -- a file called
# precedent-individual-notes.md is still refused.
#
# The hook contains no private practice content: it is a wrapper naming the
# set's git remote, which this repository already publishes in a dozen spec
# documents. Whether THAT wider disclosure is intended is a separate open
# question (spec/PRELAUNCH_AUDIT.md raises it for the project's own prior notes repository);
# this exemption does not settle it and does not widen it.
#
# verify_harness.py asserts this string still equals precedent_resolve's own
# constant, so the exemption cannot drift from where the engine looks.
ALLOWED_PATHS = frozenset({'.claude/hooks/precedent-individual-bootstrap.sh'})

# Content shapes that are private by construction, and safe to name here
# because they are shapes rather than anyone's actual vocabulary.
FORBIDDEN_CONTENT = [
    # example.com/.org/.net are the reserved documentation domains, and a
    # GitHub noreply address is by construction not a private one -- both
    # appear in templates as placeholders and are not leaks. So are the
    # reserved top-level domains .invalid, .test, .example and .localhost
    # (RFC 2606): no mailbox can exist there. Added 2026-09-25, when a shared
    # set's test fixture, `check@example.invalid`, turned out to have been
    # failing this gate since the set's leak-gate workflow was retired --
    # found the first time the gate ran locally before a push.
    # Nor is user@IPv4 (2026-10-20): no mailbox lives at a bare address, and
    # the session proxy's own git remote, http://local_proxy@127.0.0.1:PORT/
    # git/owner/repo, was refused as one.
    (re.compile(r'\b(?!noreply@)[\w.+-]+@(?!example\.(?:com|org|net)\b)'
                r'(?!\d{1,3}(?:\.\d{1,3}){3}(?![\w.-]))'
                r'(?!users\.noreply\.github\.com\b)'
                r'(?![\w-]+(?:\.[\w-]+)*\.(?:invalid|test|example|localhost)(?![\w.-]))'
                r'[\w-]+\.[\w.-]+\b'),
     'an email address'),
    # Requires a real username SEGMENT after the prefix, not just the prefix:
    # without that, this rule matched its own source in this file and the gate
    # failed on a clean tree. A rule that cannot scan the file defining it is
    # a rule nobody will leave switched on. /home/user is this sandbox's own
    # working root, not a person's directory.
    (re.compile(r'(?:/Users/|/home/(?!user[/\s]|user$)|[A-Za-z]:\\\\Users\\\\)'
                r'[A-Za-z0-9._-]+[/\\]'),
     "an absolute path inside someone's home directory"),
    # Anchored to the END of the line (an optional quote/comment aside) so
    # this only matches a line that IS a `key: value` pair -- the shape a
    # leaked practice's frontmatter would actually have. Before this end
    # anchor existed, the pattern only checked the START of the line, so
    # ordinary capitalized prose beginning a line with "Source:" or "Level:"
    # -- a completely normal sentence or heading style, nothing to do with a
    # practice's frontmatter -- hard-failed the always-on structural gate
    # that runs in CI on every branch. Confirmed: "Source: Individual
    # contributions to this open-source library are always welcome" passed
    # clean before the case-insensitivity fix (case-sensitive "Source"
    # didn't match "source"), then started failing once that fix landed,
    # because nothing scoped the match to an actual frontmatter-shaped line.
    (re.compile(r'^\s*(source|level)\s*:\s*["\']?(individual|team)["\']?'
               r'\s*(#.*)?$', re.M | re.I),
     'a practice claiming a non-universal source'),
]

SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv'}
TEXT_SUFFIXES = {'.md', '.py', '.json', '.txt', '.sh', '.yml', '.yaml', '.html',
                 '.css', '.js', '.toml', '.cfg', '.template', ''}


def _git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args],
                          capture_output=True, text=True).stdout


def _git_ok(*args):
    """Run git and fail loudly on a nonzero exit. `_git` swallows errors,
    which is right for the tree scan and wrong everywhere a bad revision
    would otherwise read as "nothing to check" -- an empty scan is the same
    silent all-clear this gate exists to refuse."""
    r = subprocess.run(['git', '-C', str(ROOT), *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"leak gate FAIL: `git {' '.join(args)}` failed "
                 f"({r.stderr.strip() or 'no message'}). A gate that cannot read what "
                 f"it is gating has not passed.")
    return r.stdout


def _lines(text):
    return [l for l in text.split('\n') if l.strip()]


# --- what gets scanned -------------------------------------------------------
#
# A unit is (display, relpath_or_None, text_or_None). The path rules run on
# relpath, the content and blocklist rules on text.
#
# WHY THIS IS NOT SIMPLY "THE FILES ON DISK". A push publishes every commit
# it sends, not the tree those commits happen to end at, and the working tree
# is not what git transmits. Three misses were found by testing exactly that,
# each of which reported a clean pass on a push that published a blocked term:
#
#   1. `--range` used `git diff A..B`, the NET diff. A file added in one
#      commit and deleted in a later one in the same push does not appear in
#      it at all -- and its blob is published regardless, readable forever at
#      the commit that added it.
#   2. Both `--range` and `--staged` then read the WORKING TREE copy of each
#      name. A file staged with a private term and cleaned up afterwards, or
#      committed and then reverted, scanned as clean.
#   3. Commit messages were never scanned. They are published verbatim, and
#      a message is exactly where a session narrates what it was working on.
#
# So range mode walks the range commit by commit and reads blobs out of git,
# and staged mode reads the staged blob (`:path`) rather than the file.


def units_to_scan(mode, rev_range):
    if mode == 'staged':
        units = []
        for rel in sorted(set(_lines(_git_ok('diff', '--cached', '--name-only',
                                             '--diff-filter=ACMR')))):
            units.append((rel, rel, _blob(f':{rel}') if is_texty(rel) else None))
        return units

    if mode == 'range':
        # A MERGE IS READ FOR WHAT IT ADDS, AND NO BLOB IS HELD (2026-12-18).
        # This walked each merge with `diff-tree -m`, which lists every file
        # that differs from EITHER parent, and kept every blob's text in one
        # list. A landing of 34 merges of branches cut from an old main
        # listed thousands of files per merge, the gate grew past 13 GB and
        # the kernel killed it, five times in one evening, with no output.
        # `-c` lists only the files that differ from EVERY parent: a merge's
        # own content (a conflict resolution, a file added in the merge).
        # A file that matches one parent is that parent's content, and
        # rev-list puts every commit of that parent not already behind the
        # range's base in the range too, where it is scanned in its own
        # right; behind the base, it is already published. And the units
        # are a lazy sequence: each blob is read when the scan reaches it
        # and dropped after, so memory stays at one file, not the range.
        specs, seen = [], set()
        commits = _lines(_git_ok('rev-list', *rev_range.split()))
        for sha in commits:
            short = sha[:9]
            # The message is published with the commit. Scan it as text; it
            # has no path, so the path rules do not apply to it.
            specs.append((f'{short} (commit message)', None, ('msg', sha)))
            names = _lines(_git_ok('diff-tree', '-r', '-c', '--no-commit-id',
                                   '--root', '--name-only', '--diff-filter=ACMR', sha))
            for rel in sorted(set(names)):
                if (sha, rel) in seen:
                    continue
                seen.add((sha, rel))
                specs.append((f'{short}:{rel}', rel,
                              ('blob', f'{sha}:{rel}') if is_texty(rel) else None))
        return _LazyUnits(specs)

    # Tracked files PLUS untracked, non-ignored ones. A file that is one
    # `git add` away from being published is exactly what someone running
    # this by hand wants to know about; reporting "clean" because it is
    # not staged yet is the wrong answer to the question being asked.
    # (Caught by testing the path rules with untracked fixtures and
    # watching them pass.)
    names = sorted({n for n in (_lines(_git('ls-files'))
                                + _lines(_git('ls-files', '--others',
                                              '--exclude-standard')))})
    units = []
    for rel in names:
        text = None
        full = ROOT / rel
        if is_texty(rel) and full.exists():
            try:
                text = full.read_text(encoding='utf-8')
            except (UnicodeDecodeError, OSError):
                text = None
        units.append((rel, rel, text))
    return units


class _LazyUnits:
    """The units of a range, read one at a time. Iterating yields the same
    (display, rel, text) triples a list did, reading each text from git as
    it is reached, so the scan holds one file's text at a time however long
    the range is. Iterable more than once (the gate re-scans after a
    blocklist refresh) and sized, for the OK line's count."""

    def __init__(self, specs):
        self._specs = specs

    def __len__(self):
        return len(self._specs)

    def __iter__(self):
        for display, rel, how in self._specs:
            if how is None:
                text = None
            elif how[0] == 'msg':
                text = _git_ok('log', '-1', '--format=%B', how[1])
            else:
                text = _blob(how[1])
            yield display, rel, text


def _blob(spec):
    """The content git holds at `spec` (`:path`, or `<sha>:path`), not the
    working tree's copy. Returns None for anything that is not decodable
    text -- a submodule entry, a binary, a path git cannot resolve."""
    r = subprocess.run(['git', '-C', str(ROOT), 'show', spec],
                       capture_output=True)
    if r.returncode != 0:
        return None
    try:
        return r.stdout.decode('utf-8')
    except UnicodeDecodeError:
        return None


# The default blocklist necessarily CONTAINS the words it bans, so scanning
# it would hard-fail the gate on its own list -- the same self-match trap the
# home-directory content rule above already carries a comment about, and the
# reason the profanity terms were briefly base64-encoded instead. One fixed,
# committed path, skipped by name.
#
# This is NOT the `!path` exemption _parse_blocklist refuses. That one is
# caller-supplied and arbitrary, and exempting an arbitrary path from a leak
# scan is how a leak gets out. This is the single file whose entire purpose
# is to hold these strings, it is reviewed like any other committed file,
# and it may hold only publishable terms by its own header -- a private term
# put here would be published by the commit itself, long before any scan.
SCAN_EXEMPT = {'tools/leak-blocklist.default.txt'}

# A REPO'S OWN ROOT MANIFEST IS NOT A LEAK OF ITS OWNER (2026-09-21,
# practice: cite-the-incident). These three files exist, at a repo root, to
# say who owns the repo and how it is configured. identity.json's whole
# content is a name, an email and a timezone. Flagging them for containing
# an email address is the rule firing on a file doing its job.
#
# Measured: a session installing leak-gate.yml into two real practice sets
# smoke-tested it first and got exit 1 on arrival -- 7 and 13 hits, of which
# 3 in each were `precedent.json: an email address`. Nothing was wrong with
# either repo. The FORBIDDEN_CONTENT layer is written on this file's own
# stated premise, "Precedent holds universal practices and nothing else",
# which is true of BestPractice's public tree and false of a practice set
# that legitimately records its owner.
#
# ROOT ONLY, and that is the whole safety argument. A manifest NESTED inside
# another repository is a vendored copy of somebody's private set, which is
# a real leak and is still caught -- by this exemption not applying, and
# separately by the SOURCE_MANIFEST check above, which fires on exactly that
# shape. The exemption is for `precedent.json`, never `vendor/x/precedent.json`.
#
# NOT EXEMPTED HERE, deliberately: the `candidates/`, `individual/`,
# `personal/` and `private/` DIRECTORY rules, which the same smoke test also
# tripped. Those need a judgment about which repo kinds may legitimately
# carry such a directory, and the obvious discriminators do not work --
# BestPractice itself carries BOTH precedent.json and precedent-source.json,
# so file presence cannot tell a public universal tree from a private set,
# and keying a LEAK gate off self-declared `visibility` is the precise bug
# corrected in leak-gate.yml.template the day before. Left for a decision
# rather than guessed at. See todo-2026-09-21-structural-leak-rules-assume-
# bestpractices-own-tree.
OWNER_MANIFESTS_AT_ROOT = frozenset({
    'precedent.json', 'precedent-source.json', 'identity.json',
})


def is_texty(rel):
    p = pathlib.Path(rel)
    if p.as_posix() in SCAN_EXEMPT:
        return False
    return p.suffix.lower() in TEXT_SUFFIXES and not any(d in p.parts for d in SKIP_DIRS)


# --------------------------------------------------------------------------
# Repo references: an ALLOWLIST, because a blocklist cannot block what nobody
# typed into it
# --------------------------------------------------------------------------
#
# The vocabulary layer is a list of literal strings, so it blocks exactly the
# names somebody remembered. That is the wrong default for repository names
# specifically, and it failed in both directions on one day, 2026-09-07: it
# missed a private repository nobody had listed, and it blocked two names
# that had since become public. Detection after the fact now exists
# (very_deep_check.py's visibility audit, which asks the GitHub API), but a
# push gate cannot ask the network -- it has to work offline and in CI.
#
# So for repository references the default is inverted. Declare an OWNER
# whose repositories are private unless stated otherwise, and every
# `owner/name` mention is refused unless it carries a reason:
#
#     # visibility-audit: private-owner <account> -- repos private by default
#     # visibility-audit: allow <account>/<repo> -- why this one may be named
#
# The example uses placeholders on purpose: this file is public, and writing
# a real account into it would be the rule leaking through its own manual.
#
# The set of names you may mention is small, stable and known to you. The set
# of repositories you might create is unbounded and grows without anyone
# thinking about the blocklist. Inverting the default puts the work where the
# knowledge is: naming a new private repo in a public tree now requires one
# line saying why, instead of requiring that somebody once predicted it.
#
# Both declarations live as COMMENTS in the private blocklist file, which is
# already the per-person place where "which names matter" is decided, and are
# read by very_deep_check.py's audit from the same file -- one declaration,
# two consumers, rather than a second file to keep in sync.
PRIVATE_OWNER_RE = re.compile(
    r'#\s*visibility-audit:\s*private-owner\s+([A-Za-z0-9][\w-]*)\s*--\s*(.+)$')
ALLOW_REF_RE = re.compile(
    r'#\s*visibility-audit:\s*allow\s+([A-Za-z0-9][\w-]*/[\w.-]+)\s*--\s*(.+)$')

# A line that ANNOUNCES itself as a directive and parses as neither is a hard
# failure, not a comment. Both patterns above are single-line `re.match`
# against a stripped line -- there is no continuation syntax and never was --
# so a reason pushed onto the next comment line silently drops the whole
# directive. On an `allow` line that fails safe (the repository becomes
# refused). On the `private-owner` line it voids the ENTIRE repo-reference
# allowlist while the gate still prints OK, which is the fail-open shape this
# file exists to refuse.
#
# Characterized 2026-09-11 (Buenos Aires) by direct test, not by reading:
# `allow a/b -- reason` parses; `allow a/b -- reason that` followed by a
# continuation comment line parses with the reason TRUNCATED at the line end;
# `allow a/b --` with the reason on the next line parses as NOTHING AT ALL.
# The truncation case is deliberately left alone: it is lossy, not unsafe, and
# nothing can tell a deliberately terse reason from a wrapped one.
#
# The announce pattern is what makes a typo detectable at all. Before it, a
# misspelled directive was indistinguishable from an ordinary comment -- the
# file said a rule was configured and the parser saw prose.
# A third directive, and the only one that turns something OFF. The stem
# survey below NOTES every private-by-default clone on this disk whose bare
# name no pattern matches -- latent risk, reported on every run, because the
# moment to add a stem is while the repository is in front of you. That is
# right for a person who maintains their own blocklist and wrong for one who
# does not: Morgan, 2026-09-12, on being offered a stem for the third time --
# "I feel like I keep on getting errors and warnings and questions about it
# ... I just want to ignore it, UNTIL I tell you explicitly to add something
# to a blocklist." The notes do not go away, they MOVE: `--survey` prints
# them regardless, and very_deep_check.py's visibility pass calls it, so the
# recommendation arrives during a review somebody asked for instead of
# beside every push.
#
# It lives in the private blocklist because that file is already the
# per-person place where "which names matter" is decided. One person
# switching their notes off leaves everybody else's exactly as they were --
# which a git config could not promise, since a config is per container and
# dies with it.
STEM_NOTES_RE = re.compile(
    r'#\s*visibility-audit:\s*stem-notes\s+(on|off)\s*--\s*(.+)$')

# A fourth directive, and the one that does the work the notes only asked
# for. With the survey silenced, a private repository's BARE name had
# nothing covering it until somebody wrote a stem by hand -- which is the
# request the notes existed to make, and the request Morgan does not want to
# receive. Turning this on covers those names automatically: every clone on
# this disk under a private-by-default owner, with no `allow` line, becomes a
# whole-word pattern of its own, and naming one in the tree is a HIT.
#
# Morgan, 2026-09-12, after asking for the notes to stop: "there is ONE THING
# I want to stop from leaking: private repo names." So the name is refused
# rather than reported -- a refusal needs no decision from him, which is the
# whole point.
#
# WHOLE NAME, NEVER A TRUNCATION. A hand-written stem is truncated to a
# distinctive head so it also catches derived spellings, and choosing where
# to cut is a judgment call that has to be measured against the tree -- an
# over-short stem fires on ordinary English and a gate that cries wolf gets
# switched off. Nothing automatic can make that call, so it does not try: the
# exact repository name, on word boundaries. That covers the form somebody
# actually types and leaves the truncation to a person who wants one.
#
# OPT-IN, because it can fail a push that used to pass. Default off leaves
# every other person's gate exactly as it was.
AUTO_COVER_RE = re.compile(
    r'#\s*visibility-audit:\s*auto-cover-bare-names\s+(on|off)\s*--\s*(.+)$')

# A fifth directive, and the only one that narrows a CONTENT rule. The
# built-in "an email address" rule refuses every address, because Precedent's
# own tree should carry none. A consuming repo's product can carry one on
# purpose: a browser add-on's Firefox ID must be shaped like an address, and a
# real one carried its owner's domain into the manifest and its store listing,
# so its push check refused every push with nothing wrong in the repo
# (2026-10-01). The owner then decided the domain is public anyway.
#
# Whether a person's domain is private is a fact about that PERSON, so it is
# declared in that person's own list, beside the allow lines above -- not
# per consuming repo, where it would have to be repeated in each one and could
# disagree. A subdomain counts (mail.<domain>); a domain that merely ENDS in
# the same letters does not. It never touches a blocklist pattern: a term
# somebody banned stays banned, whatever this line says.
#
# ITS OWN PREFIX, `# leak-gate:`, not `# visibility-audit:`, and that is the
# rollout. One person's list is read by the gate vendored in every repo they
# work in, at whatever engine each carries, and an engine that predates a
# directive refuses an unknown `visibility-audit:` line as unparsed -- one new
# line in the list would have turned every older repo's push check red. An
# older engine reads `# leak-gate:` as a comment, so the address is refused
# there exactly as before until that repo's next update.
PUBLIC_EMAIL_DOMAIN_RE = re.compile(
    r'#\s*leak-gate:\s*public-email-domain\s+'
    r'([A-Za-z0-9][\w-]*(?:\.[\w-]+)+)\s*--\s*(.+)$')
LEAK_GATE_ANNOUNCE_RE = re.compile(r'#\s*leak-gate:')

VIS_AUDIT_ANNOUNCE_RE = re.compile(r'#\s*visibility-audit:')


def repo_policy_errors(path):
    """-> [(line_no, line, why)] for directive lines that parse as neither.

    Line 0 means a whole-file finding rather than one line. Returns [] for an
    unreadable file: whether the blocklist exists at all is somebody else's
    error to report, and raising two errors for one cause helps nobody."""
    out, n_allow, n_owner = [], 0, 0
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return out
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if LEAK_GATE_ANNOUNCE_RE.match(line):
            if not PUBLIC_EMAIL_DOMAIN_RE.match(line):
                out.append((i, line, 'not a recognized directive. Expected '
                                     '`leak-gate: public-email-domain <domain> '
                                     '-- reason`, the reason on the same line'))
            continue
        if not VIS_AUDIT_ANNOUNCE_RE.match(line):
            continue
        if PRIVATE_OWNER_RE.match(line):
            n_owner += 1
        elif ALLOW_REF_RE.match(line):
            n_allow += 1
        elif STEM_NOTES_RE.match(line) or AUTO_COVER_RE.match(line):
            pass
        elif re.search(r'--\s*$', line):
            out.append((i, line, 'the reason is empty. A reason must sit on '
                                 'the SAME line as the directive -- there is '
                                 'no continuation syntax, so a reason on the '
                                 'next comment line drops this directive '
                                 'entirely'))
        elif '--' not in line:
            out.append((i, line, 'no ` -- reason` separator. A reason is '
                                 'mandatory on every directive'))
        else:
            out.append((i, line, 'not a recognized directive. Expected '
                                 '`private-owner <account> -- reason`, '
                                 '`allow <owner>/<name> -- reason`, '
                                 '`stem-notes on|off -- reason` or '
                                 '`auto-cover-bare-names on|off -- reason`'))
    # Allow lines with nothing switched on are not a weaker configuration --
    # they are somebody having authorized disclosures under a rule that is not
    # running. Every one of them reads as deliberate and enforces nothing.
    if n_allow and not n_owner:
        out.append((0, '', f'{n_allow} `allow` line(s) are declared but NO '
                           f'`private-owner` line parses, so the '
                           f'repo-reference allowlist is INERT and every '
                           f'allow line is authorizing a rule that never '
                           f'runs. Declare a private-owner line, or remove '
                           f'the allow lines'))
    return out


def _ref_key(ref):
    """-> the one comparison key for an owner/name: every allowed map is
    keyed by it and every lookup asks by it, so a spelling's case never
    decides whether a repository is allowed (practice: upstream-fix;
    tools/precedent_repo_id.py)."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    try:
        from precedent_repo_id import repo_key
    except ImportError:
        # This file is also copied on its own, into a repository with no
        # engine beside it; there, owner/name folded is the same key.
        return 'github.com/' + str(ref).strip().strip('/').lower()  # repo-name-compare: ok -- fallback when the helper is absent
    return repo_key(ref) or str(ref).strip().lower()


def parse_repo_policy(path):
    """-> (private_owners, allowed_refs) from a blocklist file's comments."""
    owners, allowed = {}, {}
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return owners, allowed
    for line in text.splitlines():
        line = line.strip()
        m = PRIVATE_OWNER_RE.match(line)
        if m:
            owners[m.group(1).lower()] = m.group(2).strip()
            continue
        m = ALLOW_REF_RE.match(line)
        if m:
            allowed[_ref_key(m.group(1))] = m.group(2).strip()
    return owners, allowed


def with_own_repo(policy, root):
    """-> `policy` with this repository's own owner/name allowed: a
    repository naming itself, in itself, discloses nothing (2026-10-10, a
    private consumer refused a commit for writing its own name)."""
    owners, allowed = policy
    own = _remote_ref(root)
    if not own:
        return policy
    return owners, {**allowed, _ref_key(f'{own[0]}/{own[1]}'): 'this repository itself'}


def own_repo_private(policy, root):
    """-> (owner/name, private, why) for this repository: what its own
    precedent.json declares first, its owner's private-by-default policy
    only when it declares nothing. (None, None, None) when neither says and
    its origin cannot be read.

    The declaration first (2026-10-14): precedent-shared-writing declares
    itself public, its owner is private by default, and its failure line
    read "is private ..., so this push publishes nothing by itself" -- a
    line that lets a session take a real leak in a public tree as harmless."""
    own = _remote_ref(root)
    name = f'{own[0]}/{own[1]}' if own else None
    declared, said = declared_visibility(pathlib.Path(root))
    if declared in ('public', 'private'):
        return name or 'this repository', declared == 'private', said
    if not own:
        return None, None, None
    private = own[0].lower() in (policy[0] or {})
    return name, private, ('its owner is declared private by default' if private
                           else "its owner is not declared private")


def parse_public_email_domains(path):
    """-> {domain: reason} the blocklist declares public. A line with no
    reason does not parse, so it declares nothing."""
    out = {}
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, AttributeError):
        return out
    for line in text.splitlines():
        m = PUBLIC_EMAIL_DOMAIN_RE.match(line.strip())
        if m:
            out[m.group(1).lower().rstrip('.')] = m.group(2).strip()
    return out


def _address_is_public(address, public_domains):
    """True when the address's domain is a declared public domain or a
    subdomain of one. The same domain with more after it, or with more
    letters before it, is neither."""
    if not public_domains or '@' not in address:
        return False
    dom = address.rsplit('@', 1)[1].lower().rstrip('.')
    return any(dom == d or dom.endswith('.' + d) for d in public_domains)


def stem_notes_enabled(path):
    """-> True only if the blocklist says `stem-notes on`.

    Default OFF since 2026-10-13 (Morgan: "Let's do #1"). The routine notes
    are what leak-gate-is-background says a session never brings to the
    person, and with the default on, every blocklist had to carry an opt-out
    line or its owner was shown them on every push -- two of three practice
    sets did not carry it. --survey still prints them, which is how the very
    deep check raises them, in a review somebody asked for. Silencing them
    never silences a hit (practice: leak-gate-is-background)."""
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, AttributeError):
        return False
    for line in text.splitlines():
        m = STEM_NOTES_RE.match(line.strip())
        if m:
            return m.group(1).lower() == 'on'
    return False


def auto_cover_enabled(path):
    """-> True only if the blocklist says `auto-cover-bare-names on`.

    Default OFF, like stem_notes_enabled, and for a stronger reason: this one can fail a push
    that passed yesterday, so it is never switched on under anybody without
    them writing the line."""
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, AttributeError):
        return False
    for line in text.splitlines():
        m = AUTO_COVER_RE.match(line.strip())
        if m:
            return m.group(1).lower() == 'on'
    return False


def auto_private_name_patterns(refs, owners, allowed):
    """-> [(compiled pattern, name)] for private clones' bare names.

    Scope: the checkouts on this disk plus the person's own written list
    (listed_private_refs, since 2026-10-14) -- the only inventories available
    offline -- and the same two exclusions as the survey it replaced: a
    repository under an owner nobody declared private, and one carrying an
    `allow` line, which is somebody having accepted that the name may appear.
    """
    out = []
    for owner, name in sorted(refs):
        if owner.lower() not in owners:
            continue
        if _ref_key(f'{owner}/{name}') in allowed:
            continue
        out.append((re.compile(r'\b' + re.escape(name) + r'\b', re.I), name))
    return out


def repo_ref_hits(text, owners, allowed):
    """-> [(line_no, owner/name)] for references that are not allowed."""
    if not owners:
        return []
    alt = '|'.join(re.escape(o) for o in sorted(owners))
    # Two entry points, and missing the second made the rule nearly useless:
    # the lookbehind that keeps `a/acct/x` from matching ALSO rejected
    # `github.com/acct/x`, because the character before the owner is `/`
    # there too -- and a URL is the likeliest way a repository name ever
    # appears. Caught by the stated case for it, not by reading.
    pat = re.compile(r'(?:github\.com/|(?<![\w./-]))(' + alt + r')/([A-Za-z][\w.-]*?)'
                     r'(?=[\s)\]"\'`,;:]|\.git\b|/|$)', re.I)
    out = []
    for m in pat.finditer(text):
        ref = f'{m.group(1)}/{m.group(2)}'
        if _ref_key(ref) in allowed:
            continue
        out.append((text.count('\n', 0, m.start()) + 1, ref))
    return out


# --- Stem coverage: which private repos have no pattern at all ----------
#
# THE GAP THIS CLOSES. The allowlist above catches `owner/name`; the
# vocabulary patterns catch the BARE name. Only the first works for a
# repository nobody has written a pattern for -- so a private repo with no
# stem is guarded in its qualified form and naked in its short one, which is
# exactly how the 2026-09-07 leak got out: `<repo>-local`, no slash anywhere.
#
# WHY THE SCOPE IS "CLONES ON THIS DISK". Enumerating an account's
# repositories is not available -- `/user/repos` answers "sessions are bound
# to their configured repositories" -- and very_deep_check.py deliberately
# scopes its own audit to what the TREE names, on the ground that an unnamed
# repository is not a leak. Both are right and both miss the same case: a
# private repo you are working in right now, whose name has not reached this
# tree YET. A session working in one has it attached, and that is the moment
# its name is most likely to be typed into a document. So this takes the
# third scope, the only one that needs no network: the sibling checkouts.
#
# IT NOTES, IT DOES NOT REFUSE. A missing stem is latent risk, not a hit --
# the content scan already covers what this tree actually says, and failing
# a push over a directory sitting next to it would block work that leaks
# nothing. practice: fail-gracefully -- report what could not be guaranteed
# rather than either crying wolf or going quiet.
#
# IT CANNOT RUN IN CI, BY CONSTRUCTION, and that is deliberate: it needs the
# private blocklist's owner declaration, which CI never has. Printing a
# private repository's name into a public build log would be this rule
# leaking through its own mechanism.
_REMOTE_RE = re.compile(
    r'github\.com[:/]([A-Za-z0-9][\w-]*)/([A-Za-z][\w.-]*?)(?:\.git)?/?$')


# A GIT HOOK POINTS GIT AT ITS OWN REPOSITORY (2026-10-10). Run from a
# pre-push or pre-commit hook, git sets GIT_DIR and friends, and every
# `git -C <other clone>` then answers about the repository being pushed:
# each sibling's origin read as this repository's, and the blocklist
# clone's HEAD reported as the commit being pushed. A call about ANOTHER
# repository runs without them (the same list as
# precedent_regenerate.HOOK_GIT_ENV, which hit this on 2026-10-04).
_HOOK_GIT_ENV = ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE', 'GIT_PREFIX',
                 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY',
                 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_QUARANTINE_PATH')


def _foreign_env():
    """-> os.environ without the variables a git hook sets."""
    return {k: v for k, v in os.environ.items() if k not in _HOOK_GIT_ENV}


def _remote_ref(repo_dir):
    """-> (owner, name) from a clone's origin URL, or None."""
    try:
        r = subprocess.run(['git', '-C', str(repo_dir), 'config', '--get',
                            'remote.origin.url'],
                           capture_output=True, text=True, timeout=10,
                           env=_foreign_env())
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    m = _REMOTE_RE.search(r.stdout.strip())
    return (m.group(1), m.group(2)) if m else None


def local_clone_refs(root):
    """-> {(owner, name)} for this checkout and every sibling git clone.

    Siblings, because that is how a session holds more than one repository:
    `add_repo` puts each beside the others. A directory that is not a git
    checkout, or whose remote is not GitHub, is skipped silently -- this is
    a best-effort survey of what happens to be on disk, not an inventory.
    """
    root = pathlib.Path(root)
    candidates = [root]
    # A WORKTREE'S SIBLINGS ARE THE WRONG ONES. `git worktree add` can put a
    # checkout anywhere -- a scratch directory, say -- and then root.parent
    # holds none of the other clones. 2026-09-28: a push check run from a
    # worktree under a session's scratchpad passed a private repository's
    # name into a public set's commit, while the same gate run from the main
    # clone flagged it. So the main checkout's siblings are surveyed too,
    # found from the worktree's shared git directory.
    parents = [root.parent]
    try:
        r = subprocess.run(['git', '-C', str(root), 'rev-parse',
                            '--path-format=absolute', '--git-common-dir'],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            main_parent = pathlib.Path(r.stdout.strip()).parent.parent
            if main_parent != root.parent:
                parents.append(main_parent)
    except (OSError, subprocess.SubprocessError):
        pass
    for parent in parents:
        try:
            candidates += [d for d in sorted(parent.iterdir()) if d.is_dir()]
        except OSError:
            pass
    # SIBLINGS ARE NOT ALL OF THEM, and this container is the proof: a
    # person's individual practice set is cloned wherever their user-level
    # config says, which here is $HOME/precedent-individual while this repo
    # and all three shared-set clones sit under /home/user. Surveying siblings
    # alone found four of the five repositories on this disk and missed the
    # private one -- so its name was never auto-blocklisted and never
    # reported as uncovered, which is the exact shape of the bug this
    # session was handed in gotchas/gotcha-2026-09-14-the-session-start-identity-block-reaches-every-precedent-rep.md (the session-start
    # identity block, same wrong assumption, same missed repository).
    #
    # Asked of the resolver, which is what knows where the declared sources
    # actually are. Guarded, because leak_gate.py ships into trees where the
    # rest of the engine may not be importable, and best-effort, because
    # this is a survey of what happens to be on disk.
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_resolve
        for src in precedent_resolve.load_config(root):
            path = src.get('path')
            if path:
                candidates.append(pathlib.Path(path).expanduser())
    except Exception:
        pass
    refs = set()
    for d in candidates:
        # A sibling this process may not read is not a clone it can name
        # (2026-10-14: GitHub's runner keeps an unreadable directory in
        # /tmp, and `.exists()` raised PermissionError there instead of
        # answering False, so the gate crashed rather than skipping it).
        try:
            if not (d / '.git').exists():
                continue
        except OSError:
            continue
        ref = _remote_ref(d)
        if ref:
            refs.add(ref)
    return refs


# THE PERSON'S OWN LIST OF PRIVATE REPOSITORIES (2026-10-14). The clones on
# this disk were the only inventory auto-cover had, so a private name was
# refused only in a session that happened to hold that repository. On
# 2026-10-06 a session without one wrote a private consuming repository's
# name into a public engine docstring, and nothing caught it until a session
# that did hold the clone ran this gate eight days later. GitHub will not list
# an account's repositories from a session ("sessions are bound to their
# configured repositories"), so the inventory is written down: one
# `owner/name` per line in this file, beside the person's blocklist in their
# own private source, read in every session whatever is cloned. A separate
# file rather than a new directive line on purpose: an engine older than a
# directive refuses the whole blocklist over it, and one older than this
# file simply never opens it.
PRIVATE_REPOS_NAME = 'private-repos.txt'
_LISTED_REF_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9][\w.-]*)$')


def listed_private_refs(bl_path):
    """-> {(owner, name)} from PRIVATE_REPOS_NAME beside `bl_path`: one
    `owner/name` per line, `#` starting a comment. No file, no list."""
    try:
        text = (pathlib.Path(bl_path).parent / PRIVATE_REPOS_NAME).read_text(
            encoding='utf-8')
    except (OSError, TypeError):
        return set()
    out = set()
    for raw in text.splitlines():
        m = _LISTED_REF_RE.match(raw.split('#', 1)[0].strip())
        if m:
            out.add((m.group(1), m.group(2)))
    return out


def unlisted_private_clones(root, bl_path, owners, allowed):
    """-> sorted ['owner/name'] for clones on this disk under a declared
    private-by-default owner, with no `allow` line, that PRIVATE_REPOS_NAME
    does not list yet: covered in this session because they are here, and
    in no other session until they are written down."""
    listed = {_ref_key(f'{o}/{n}') for o, n in listed_private_refs(bl_path)}
    return sorted(f'{o}/{n}' for o, n in local_clone_refs(root)
                  if o.lower() in (owners or {})
                  and _ref_key(f'{o}/{n}') not in (allowed or {})
                  and _ref_key(f'{o}/{n}') not in listed)


def uncovered_repo_stems(refs, owners, allowed, patterns):
    """-> [(owner, name)] whose BARE name no blocklist pattern matches.

    Only repositories under a declared private-by-default owner, and never
    one carrying an `allow` line: an allow line is somebody stating that the
    name may appear, so blocklisting its stem would refuse the exposure they
    just accepted.
    """
    out = []
    for owner, name in sorted(refs):
        if owner.lower() not in owners:
            continue
        if _ref_key(f'{owner}/{name}') in allowed:
            continue
        if any(p.search(name) for p in patterns):
            continue
        out.append((owner, name))
    return out


def declared_visibility(root):
    """-> ('public'|'private'|None, why) from the repo's own precedent.json.

    THE GATE'S ENTIRE PREMISE IS PUBLICATION -- its own refusal says so: "a
    push is a publication, and it cannot be taken back." That is true of the
    upstream repository and false of a private consumer, where nothing in the
    tree is published by pushing it.

    Found the moment the ROOT fix above started scanning consumers for real,
    2026-09-07: a private consuming repo lit up with 111 hits for naming the
    owner's own private repositories inside a repository that is itself
    private. Shipping the ROOT fix without this would have turned every
    private consumer's gate red for content that was never at risk -- and a
    gate that cries wolf in every install is a gate people switch off, which
    is how the real one stops being read.

    What still guards the export path from a private consumer is
    practice_audit.py's scrub over the vendored tree: that is the content
    which actually leaves, and it is gated where it leaves.

    An ABSENT field is not treated as private. Omitting it counts as public
    everywhere else in the engine (build_views.py's repo_is_public), for the
    reason that the failure is asymmetric: assuming public costs a few false
    hits, assuming private costs a permanent publication.
    """
    cfg = root / 'precedent.json'
    # A practice set declares its visibility in precedent-source.json, the
    # file its own skeleton writes and documents ("the gate recognises a
    # private set by this file's visibility"). Read only precedent.json, a
    # freshly bootstrapped private individual set read as undeclared, so the
    # gate refused every push of it for holding its own blocklist (very deep
    # check, 2026-10-11). precedent.json still wins where both say something.
    src = root / 'precedent-source.json'
    src_v = None
    try:
        src_v = (json.loads(src.read_text(encoding='utf-8')).get('visibility')
                 or '').strip().lower() if src.is_file() else None
    except (OSError, ValueError, AttributeError):
        src_v = None
    if not cfg.exists():
        if src_v in ('public', 'private'):
            return src_v, f'precedent-source.json declares visibility: {src_v}'
        return None, 'no precedent.json'
    try:
        data = json.loads(cfg.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        return None, f'precedent.json unreadable ({e})'
    v = (data.get('visibility') or '').strip().lower()
    if v in ('public', 'private'):
        return v, f'precedent.json declares visibility: {v}'
    if src_v in ('public', 'private'):
        return src_v, f'precedent-source.json declares visibility: {src_v}'
    return None, 'precedent.json declares no visibility'


def _parse_blocklist(path, allow_inside_repo=False):
    """Compile one blocklist file to patterns. Shared by both halves so the
    default list and a private one cannot drift in how they are read."""
    pats = []
    for i, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('!'):
            sys.exit(f"leak gate FAIL: {path}:{i} starts with '!'. Path "
                     f"exemptions are a practice_audit.py scrub feature and "
                     f"are deliberately NOT honoured here -- exempting a path "
                     f"from a leak scan is how a leak gets out. Remove the "
                     f"line, or keep the two files separate if the scrub "
                     f"genuinely needs the exemption.")
        try:
            pats.append(re.compile(line, re.I))
        except re.error as e:
            sys.exit(f"leak gate FAIL: {path}:{i} is not a valid regex ({e}): {line}")
    return pats


def load_default_blocklist():
    """The committed, publishable patterns -- always applied.

    A missing or empty default file is FATAL, not a silent downgrade. This
    file is the reason the vocabulary layer runs at all on an ordinary
    clone, so losing it would silently restore the exact state it was added
    to remove: a layer that never runs outside its own tests."""
    if not DEFAULT_BLOCKLIST.is_file():
        sys.exit(f"leak gate FAIL: the default blocklist {DEFAULT_BLOCKLIST} is "
                 f"missing. It is committed and always applied; without it the "
                 f"vocabulary layer silently stops running on every clone that "
                 f"has no private list.")
    pats = _parse_blocklist(DEFAULT_BLOCKLIST)
    if not pats:
        sys.exit(f"leak gate FAIL: the default blocklist {DEFAULT_BLOCKLIST} has no "
                 f"patterns. An empty list reports as a vocabulary-layer pass while "
                 f"checking nothing.")
    return pats


# Set by load_blocklist() when a PRIVATE list is configured, read only by
# _stale_blocklist_clone_note() on the failure path. A module global rather
# than a fourth return value because load_blocklist()'s three-tuple is read
# by verify_harness.py in two places, and widening a signature to carry a
# diagnostic is how a diagnostic ends up in everybody's call site.
_PRIVATE_BLOCKLIST_PATH = None


def _stale_blocklist_clone_note():
    """-> str or None: what to say about the private blocklist's own clone.

    practice: upstream-fix, cite-the-incident. 2026-09-11: the leak gate
    reported 30 undeclared-repo hits against this tree, and a session read
    them as a real defect in the tree and filed a TODO item for it. The tree
    was fine. Its clone of the private set was four hours old, from before a
    repository rename added the allowlist line those 30 references needed --
    so the gate was right about its input and the input was stale. The same
    30 hits reproduce exactly by pointing the variable at that file's own
    previous commit.

    The failure is indistinguishable from a real one by construction: a
    correct gate, correct output, stale input. So the gate says where its
    input came from and how old it is, and never guesses which side is
    wrong -- the sibling-clone gotcha in AGENTS.md is the general case, and
    its whole lesson is that the reflex ("this tree is wrong") points the
    expensive way.

    Deliberately does NOT fetch. A gate that reaches the network to grade
    itself can hang on a push, and this runs on every push. It reports what
    is knowable locally and names the one command that settles it
    (practice: fail-gracefully -- a diagnostic that cannot be produced is
    skipped, never fatal).
    """
    path = _PRIVATE_BLOCKLIST_PATH
    if path is None:
        return None

    def git(*args):
        """-> (rc, stdout). Both, always: `rev-parse` prints the ref it was
        asked for and exits non-zero, so stdout alone answers confidently
        and wrongly -- the most-repeated bug in this project (AGENTS.md)."""
        try:
            r = subprocess.run(['git', '-C', str(path.parent), *args],
                               capture_output=True, text=True, timeout=15,
                               env=_foreign_env())
        except (OSError, subprocess.SubprocessError):
            return 1, ''
        return r.returncode, r.stdout.strip()

    rc, root = git('rev-parse', '--show-toplevel')
    if rc != 0 or not root:
        return None  # not a clone: somebody's loose file, nothing to say

    rc, head = git('log', '-1', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M')
    head = head if rc == 0 and head else 'unknown'

    # A bare pull refuses in a practice-set clone the session-start refresh
    # left engine output in (2026-09-30); name the command that works.
    bring = f'git -C {root} pull --ff-only'
    if (pathlib.Path(root) / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import precedent_engine_freshness as _pef
            bring = _pef.refresh_remedy(pathlib.Path.cwd(), root)
        except Exception:                                    # noqa: BLE001
            pass
    rc, behind = git('rev-list', '--count', 'HEAD..@{u}')
    if rc == 0 and behind.isdigit() and int(behind) > 0:
        return (f"  the blocklist came from {root}, whose checkout is "
                f"{behind} commit(s) BEHIND its upstream (HEAD {head}). A hit "
                f"naming something renamed or allowed recently is that, not "
                f"this tree. Run `{bring}` and re-run "
                f"before treating any of the above as real.")
    return (f"  the blocklist came from {root}, HEAD {head}. That is the "
            f"clone's own commit, not proof it is current -- its "
            f"remote-tracking ref may be as stale as the checkout. If a hit "
            f"above names something renamed or allowed recently, run "
            f"`{bring}` and re-run before treating it "
            f"as real.")


def _try_refresh_private_blocklist_clone(timeout=20):
    """One bounded `git pull --ff-only` attempt on the private blocklist's
    own clone. -> True if it is now at its upstream tip (fast-forwarded, or
    was already there); False if there is nothing to try, or the pull is
    refused (dirty tree, diverged, no upstream, network failure, timeout).

    practice: upstream-fix, cite-the-incident. 2026-09-20: the gate reported
    110 undeclared-repo hits, all false, all in a file the session had not
    touched -- the private clone was behind an upstream rename, the exact
    shape _stale_blocklist_clone_note() above already names. The note
    correctly pointed at `git -C <root> pull --ff-only`; the common case is
    that command succeeding, which nothing until now did automatically.

    Called ONLY once real hits exist, from main() below -- never at the top
    of an ordinary run. That is deliberate: _stale_blocklist_clone_note()'s
    own docstring declines to fetch because this gate "runs on every push"
    and a network call there would cost every clean push a round-trip. A
    push with no hit never reaches this function, so that push still never
    touches the network; only a run that was already about to fail pays for
    one bounded attempt, on the chance the failure is stale input rather
    than a real leak.

    Never forces anything a person has to decide: a dirty tree, or a real
    divergence (local commits ahead as well as behind, exactly 2026-09-20's
    case), is left untouched, and this function simply declines rather than
    guessing which side to keep -- the same refusal
    tools/precedent_source_bootstrap.py's own sync already makes for the
    same reason.
    """
    path = _PRIVATE_BLOCKLIST_PATH
    if path is None:
        return False
    root = path.parent

    def git(*args):
        try:
            r = subprocess.run(['git', '-C', str(root), *args],
                               capture_output=True, text=True, timeout=timeout,
                               env=_foreign_env())
        except (OSError, subprocess.SubprocessError):
            return 1, ''
        return r.returncode, r.stdout.strip()

    rc, _ = git('rev-parse', '--show-toplevel')
    if rc != 0:
        return False  # not a clone: somebody's loose file, nothing to pull
    rc, dirty = git('status', '--porcelain')
    if rc != 0 or dirty.strip():
        return False  # somebody's working copy; not this gate's call to touch
    rc, _ = git('pull', '--ff-only', '--quiet')
    return rc == 0


INDIVIDUAL_BLOCKLIST_NAME = 'leak-blocklist.txt'


def discovered_blocklist_path():
    """-> the individual source's own leak-blocklist.txt, or None.

    WHY THIS EXISTS. The private list has always been reachable only through
    PRECEDENT_LEAK_BLOCKLIST, exported by hand -- so every fresh shell, every
    fresh container and every new session started with the vocabulary layer
    downgraded, and the remedy was a path somebody had to go find. The list
    was on disk the whole time, at the location INSTALL.md section 8 already names.
    Reading it there costs nothing and removes the whole class of "export
    this variable first" friction that made the gate feel like noise.

    It resolves the user-level config DIRECTLY rather than through
    precedent_resolve.load_config(), which SELF-HEALS: on a hosted session
    that helper re-clones the individual source into whatever HOME it is
    handed, so a fixture built to hold "no private source" turns itself into
    "a private source resolved" mid-run (AGENTS.md gotcha, 2026-09-08). A
    gate must observe the environment, never repair it.
    """
    cfg = pathlib.Path(os.environ.get('HOME', '~')).expanduser() / '.config' / 'precedent' / 'config.json'
    if not cfg.is_file():
        return None
    import json as _json
    try:
        data = _json.loads(cfg.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    raw = ((data.get('individual') or {}).get('path') or '').strip()
    if not raw:
        return None
    path = pathlib.Path(raw).expanduser() / INDIVIDUAL_BLOCKLIST_NAME
    return path if path.is_file() else None


def _private_list_expected(root=None):
    """-> True when something says this person or repository has a private
    blocklist that this run could not read: the user-level config names an
    individual set, git config asks for the vocabulary layer, or
    precedent.json declares a private source. False means nobody declared
    one, and the notice says so instead of sending a new person to look
    for a list they never had (2026-10-17)."""
    cfg = pathlib.Path(os.environ.get('HOME', '~')).expanduser() / '.config' / 'precedent' / 'config.json'
    try:
        import json as _json
        data = _json.loads(cfg.read_text(encoding='utf-8'))
        ind = data.get('individual') or {}
        if isinstance(ind, dict) and (ind.get('path') or ind.get('repo_url')):
            return True
    except (OSError, ValueError, AttributeError):
        pass
    try:
        if _require_vocabulary_configured():
            return True
    except Exception:                                        # noqa: BLE001
        return True
    return _private_sources_declared(root)


def discovered_neighbour_blocklists(root=None):
    """-> [path] the `leak-blocklist.txt` of every repository checked out
    beside this one.

    WHY THIS EXISTS (2026-10-01). A session working in a private repository
    carried that repository's names into this public tree through a pull
    request: a filename and a comment in an engine, test sentences and a
    practice's story all quoted the private repo. This gate passed it,
    because the only private list it reads is the person's individual
    source's -- it had never heard the private repo's vocabulary. The same
    day it refused a clean merge because a private shared set was cloned
    beside it and its list, on disk the whole time, was never read.

    Whatever text a session holds came from the repositories on its disk,
    and the repositories checked out beside this one are those. So every
    neighbour that keeps a `leak-blocklist.txt` at its root -- an individual
    source, a shared set, a private consumer -- contributes its list.
    Adding a list can only make the gate stricter, never quieter.
    """
    root = pathlib.Path(root or ROOT).resolve()
    # A worktree's siblings are the wrong ones (local_clone_refs says why):
    # the merge check runs in a throwaway worktree under the temp directory,
    # so the main clone's siblings are read too, and the main clone is not
    # its own neighbour either.
    selves, parents = {root}, [root.parent]
    try:
        r = subprocess.run(['git', '-C', str(root), 'rev-parse',
                            '--path-format=absolute', '--git-common-dir'],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            main_root = pathlib.Path(r.stdout.strip()).resolve().parent
            selves.add(main_root)
            if main_root.parent not in parents:
                parents.append(main_root.parent)
    except (OSError, subprocess.SubprocessError):
        pass
    out = []
    for parent in parents:
        try:
            siblings = sorted(parent.iterdir())
        except OSError:
            continue
        for d in siblings:
            try:
                if d.resolve() in selves or not (d / '.git').exists():
                    continue
            except OSError:
                continue
            p = d / INDIVIDUAL_BLOCKLIST_NAME
            if p.is_file() and p not in out:
                out.append(p)
    return out


def resolve_blocklist_path():
    """-> (path, how) where how is 'env', 'individual source' or None.

    The environment variable still wins, so a caller can point the gate at a
    different list, and --structural-only still opts out by name."""
    raw = os.environ.get(BLOCKLIST_ENV, '').strip()
    if raw:
        return pathlib.Path(raw).expanduser(), 'env'
    found = discovered_blocklist_path()
    if found:
        return found, 'individual source'
    return None, None


def load_blocklist():
    """-> (patterns, source_description, private_configured).

    Always includes the committed default patterns; adds the private list
    when PRECEDENT_LEAK_BLOCKLIST names one. The third value reports whether
    the PRIVATE half was configured, which is what --require-vocabulary and
    the reporting below key off -- the default half is never in question."""
    default_pats = load_default_blocklist()
    path, how = resolve_blocklist_path()
    # Neighbours' lists add to whichever private list is in force; a path
    # already named by the environment or the individual source is not read
    # twice.
    named = path.resolve() if path is not None and path.exists() else None
    extra = [p for p in discovered_neighbour_blocklists()
             if p.resolve() != named]
    extra_pats, extra_desc = [], []
    for p in extra:
        pp = _parse_blocklist(p)
        if pp:
            extra_pats += pp
            extra_desc.append(f'{p} ({len(pp)})')
    if path is None:
        if extra_pats:
            return (default_pats + extra_pats,
                    ' + '.join([f'{DEFAULT_BLOCKLIST.name} ({len(default_pats)})']
                               + extra_desc),
                    True)
        return default_pats, f'{DEFAULT_BLOCKLIST.name} ({len(default_pats)} pattern(s))', False
    if not path.exists():
        sys.exit(f"leak gate FAIL: {BLOCKLIST_ENV} points at {path}, which does not "
                 f"exist. A configured-but-missing blocklist is a check that did not "
                 f"run; it is not a pass. Fix the path or unset the variable "
                 f"deliberately.")
    try:
        resolved = path.resolve()
        resolved.relative_to(ROOT)
    except ValueError:
        pass  # outside the repo, which is the point
    else:
        # A repository that declares itself private is the one place a
        # private list belongs -- it is the individual source that holds the
        # list, pushed by its owner. Refusing there made every push from
        # precedent-individual fail the push check before the private
        # stand-down below was ever reached (found 2026-09-25, the first
        # time a session pushed to it with the gate in force).
        if declared_visibility(ROOT)[0] != 'private':
            sys.exit(f"leak gate FAIL: the blocklist at {path} is INSIDE Precedent. A list "
                     f"of private terms committed to a public repo publishes the terms it "
                     f"exists to protect. Keep it in the private set "
                     f"(see practice: scrub-gate) and point {BLOCKLIST_ENV} at it there.")
    # practice_audit.py's scrub reads the same file format and honours a
    # leading `!` as a path exemption. This gate deliberately does NOT --
    # see _parse_blocklist, which refuses it for both halves.
    pats = _parse_blocklist(path)
    global _PRIVATE_BLOCKLIST_PATH
    _PRIVATE_BLOCKLIST_PATH = path
    if not pats:
        sys.exit(f"leak gate FAIL: the blocklist at {path} contains no patterns. A "
                 f"configured-but-empty blocklist reports as a vocabulary-layer PASS "
                 f"while checking nothing, which is the one outcome this gate must "
                 f"never produce. Add at least one term, or unset {BLOCKLIST_ENV} "
                 f"deliberately and rely on the default list alone.")
    return (default_pats + pats + extra_pats,
            ' + '.join([f'{DEFAULT_BLOCKLIST.name} ({len(default_pats)})',
                        f'{path} ({len(pats)})'] + extra_desc),
            True)


def structural_path_exemptions(root=None):
    """-> {path_prefix: reason} a repo has DECLARED, with a reason, as a
    deliberate directory the structural path rules must not flag.

    WHY THIS EXISTS (2026-09-21, practice: cite-the-incident). The
    FORBIDDEN_PATHS rules above are written on this file's own stated
    premise -- "Precedent holds universal practices and nothing else" --
    which is true of BestPractice's public tree and false of every repo the
    same gate is now vendored into. A practice SET legitimately carries a
    tracked `candidates/` outbox: that is where its drafts live. Measured:
    a session installing leak-gate.yml into two real practice sets found it
    RED ON ARRIVAL, on `candidates/.gitkeep` among others, with nothing
    wrong in either repo.

    WHY A DECLARED EXEMPTION RATHER THAN SCOPING BY REPO KIND, which was the
    obvious alternative and is the one this deliberately does not do. Both
    ways of asking "what kind of repo is this?" fail here:

      - FILE PRESENCE cannot tell a public universal tree from a private
        set. BestPractice itself carries BOTH precedent.json and
        precedent-source.json; so do all three of Morgan's shared sets,
        measured the same day.
      - SELF-DECLARED `visibility` must never gate a LEAK check. That is
        precisely the bug corrected in leak-gate.yml.template the day
        before, where two repos that are public on GitHub declared
        themselves private. The workflow now asks GitHub -- but this file
        also runs in a local pre-push hook, where no GitHub context exists.

    So the rule never weakens for a class of repo. A repo that needs such a
    directory says so ONCE, in writing, with a reason a person can read --
    the same discipline `ci_workflow_outside_vendoring_exempt` already uses,
    and the same reason: an exemption nobody can see is a hole.

    A prefix matches on a path SEGMENT boundary, so `candidates` exempts
    `candidates/x.md` and never `candidates-private/x.md`. Read from
    precedent.json, falling back to precedent-source.json for a set that has
    only the one. A malformed file yields {} -- the gate keeps scanning, and
    nothing is exempted by a parse error.
    """
    root = pathlib.Path(root or '.')
    out = {}
    for name in ('precedent.json', SOURCE_MANIFEST):
        f = root / name
        if not f.is_file():
            continue
        try:
            cfg = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for e in (cfg.get('leak_structural_exempt') or []):
            if isinstance(e, dict) and e.get('path') and e.get('reason'):
                out[str(e['path']).strip('/')] = str(e['reason'])
    return out


def _path_is_exempt(rel, exemptions):
    """True when `rel` sits under a declared exempt prefix, on a segment
    boundary. `candidates` covers `candidates/a/b.md`, never
    `candidates-private/b.md` and never `docs/candidates/b.md` -- a prefix
    is anchored at the repo root, because that is where a person reading
    the declaration will expect it to apply."""
    for prefix in exemptions:
        if rel == prefix or rel.startswith(prefix + '/'):
            return True
    return False


def scan(units, blocklist, repo_policy=(None, None), auto_names=(),
         private_names=None, structural_exempt=None, public_email_domains=None):
    owners, allowed = repo_policy
    if private_names is None:
        private_names = private_set_names()
    if structural_exempt is None:
        structural_exempt = structural_path_exemptions()
    hits = []
    for display, rel, text in units:
        if rel is not None and rel not in ALLOWED_PATHS:
            # PATH rules only. A declared exemption says "this DIRECTORY is
            # deliberate here"; it has never said anything about the file's
            # CONTENT, and the content rules below still run on every byte.
            if not _path_is_exempt(rel, structural_exempt):
                for pat, why in FORBIDDEN_PATHS:
                    if pat.search(rel):
                        hits.append((display, 0, why, rel))
            segments = [seg.lower() for seg in rel.split('/')]
            for seg in segments[:-1]:
                if seg in private_names:
                    hits.append((display, 0,
                                 f'a vendored copy of the private practice set '
                                 f'{seg!r} -- a declared shared or individual '
                                 f'source never lives inside another repository',
                                 rel))
                    break
            if segments[-1] == SOURCE_MANIFEST and text is not None \
                    and _manifest_says_private(text):
                hits.append((display, 0,
                             f'a private practice set\'s own {SOURCE_MANIFEST} -- the '
                             f'set it describes is being vendored into a public tree',
                             rel))
        if text is None:
            continue
        owner_manifest = rel in OWNER_MANIFESTS_AT_ROOT
        for pat, why in FORBIDDEN_CONTENT:
            if owner_manifest and why == 'an email address':
                continue          # see OWNER_MANIFESTS_AT_ROOT above
            for m in pat.finditer(text):
                if why == 'an email address' and _address_is_public(
                        m.group(0).strip(), public_email_domains):
                    continue      # see PUBLIC_EMAIL_DOMAIN_RE above
                line_no = text.count('\n', 0, m.start()) + 1
                hits.append((display, line_no, why, m.group(0).strip()[:70]))
        for pat in blocklist:
            for m in pat.finditer(text):
                line_no = text.count('\n', 0, m.start()) + 1
                hits.append((display, line_no, f'blocklist /{pat.pattern}/',
                             m.group(0).strip()[:70]))
        # Auto-covered bare names are reported apart from blocklist
        # patterns on purpose: the remedy differs. A blocklist hit is a term
        # somebody chose to ban; this one is a private repository's own name,
        # and the two answers are "scrub the name" or "say it may appear".
        for pat, name in auto_names:
            for m in pat.finditer(text):
                line_no = text.count('\n', 0, m.start()) + 1
                hits.append((display, line_no,
                             f'private repository name "{name}" (auto-covered: '
                             f'a clone under a private-by-default owner, with '
                             f'no `# visibility-audit: allow` line). Scrub it, '
                             f'or add an allow line saying why it may appear',
                             m.group(0).strip()[:70]))
        for line_no, ref in repo_ref_hits(text, owners or {}, allowed or {}):
            hits.append((display, line_no,
                         'undeclared repo reference (owner is private by '
                         'default; add a `# visibility-audit: allow ' + ref +
                         ' -- why` line to the blocklist if this may be named)',
                         ref))
    return hits


KNOWN_FLAGS = {'--explain', '--staged', '--range', '--require-vocabulary',
               '--structural-only', '--survey'}


def _require_vocabulary_configured():
    """Opt-in, per clone: `git config precedent.requireVocabulary true`.

    WHY THIS EXISTS. Without it the vocabulary layer fails OPEN. Someone who
    has a blocklist, and is relying on it, loses it the moment a shell starts
    without the variable set -- a new terminal, a cron job, a cloud session --
    and the gate prints PARTIAL and exits 0, so the push goes through. On a
    branch of a public repo, "the check silently did not run" and "the check
    passed" must not be the same exit code once you have said you have a list.
    The setting lives in git config rather than in a tracked file because
    whether a person HAS an individual set is itself a fact about that
    person, not about this repository."""
    v = _git('config', '--get', 'precedent.requireVocabulary').strip().lower()
    return v in ('1', 'true', 'yes', 'on')


def _private_sources_declared(root=None):
    """-> True when precedent.json declares a source whose practice text is
    private -- an individual or shared set.

    THE HOLE THIS CLOSES, and it is in the docstring above. That one says the
    setting lives in git config because "whether a person HAS an individual
    set is a fact about that person, not about this repository." True, and
    incomplete: whether THIS REPOSITORY resolves private sources at all is a
    fact about the repository, it is declared in a tracked file, and it
    survives a fresh container -- which the git config does not.

    2026-09-08, the incident: a session in a fresh container could not attach
    either private source, so the vocabulary layer had no blocklist to load.
    No git config existed to make that fatal, so the gate printed PARTIAL,
    exited 0, and the push went through with only the structural rules
    applied -- into a public repository. The session reported it afterwards,
    accurately and too late. **"The check silently did not run" and "the
    check passed" were the same exit code**, which is the exact failure the
    requireVocabulary docstring says must not happen; the setting just was
    not reachable in the environment where it mattered.

    So the requirement is derived here as well as configured. A repository
    that declares no private source is unaffected -- it never had a
    vocabulary layer to lose.
    """
    import json as _json
    cfg = pathlib.Path(root or ROOT) / 'precedent.json'
    if not cfg.is_file():
        return False
    try:
        data = _json.loads(cfg.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        # A malformed precedent.json is somebody else's error to report, and
        # guessing "no private sources" here would fail open in exactly the
        # direction this function exists to close (practice: fail-gracefully).
        return True
    return any(_declared_level(s) in PRIVATE_LEVELS
               for s in data.get('sources', []))


def _private_sources_resolved(root=None):
    """-> (any_resolved, names_that_did_not) for the declared private sources.

    THE CORRECTION THIS MAKES, 90 minutes after the first version landed and
    on a real report from a session it blocked. Requiring the blocklist
    whenever precedent.json DECLARES a private source refuses every session
    that could not attach one -- and in this repository that is a live,
    unexplained, intermittent condition (see AGENTS.md on cross-owner adds).

    **The first version had the threat model backwards.** Private vocabulary
    reaches a session by the session READING the private sources' text. A
    session that could not attach them never read a word of it and has
    nothing from them to leak; the dangerous session is the one that DID
    attach them and is now writing to a public tree. So resolution, not
    declaration, is what should require the list.

    What the blanket refusal actually bought was not safety. It relocated the
    work: the blocked session's remedy was to hand a patch to another session,
    which is more error-prone than the push it replaced -- and its commit
    "dies with the container", which is repo-is-memory losing outright.

    The residual risk when the sources did not resolve is a private term that
    reached the session some other way, typically the person's own messages.
    That is real, small, unchanged from the behaviour before 2026-09-08, and
    named out loud in the notice rather than silently accepted.
    """
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_resolve as _pr
    except ImportError:
        # Vendored into a source set, where precedent_resolve is deliberately
        # absent. Fall back to declaration: such a repo has no multi-source
        # resolve to ask about (practice: fail-gracefully).
        return _private_sources_declared(root), []
    try:
        sources = _pr.load_config(str(root or ROOT))
        res = _pr.resolve(sources)
    except Exception:
        # A resolve that cannot run is not evidence that nothing resolved.
        # Fail toward the strict side: assume the private text IS in context.
        return True, []
    missing = {(m or {}).get('name') for m in res.get('missing', [])}
    private = [s for s in sources
               if _declared_level(s) in PRIVATE_LEVELS]
    unresolved = [s.get('name') for s in private if s.get('name') in missing]
    resolved = [s.get('name') for s in private if s.get('name') not in missing]
    return bool(resolved), unresolved


def main():
    args = sys.argv[1:]
    if '--explain' in args:
        print(__doc__)
        return 0
    mode, rev_range = 'tree', None
    if '--staged' in args:
        mode = 'staged'
    if '--range' in args:
        i = args.index('--range') + 1
        if i >= len(args):
            sys.exit('leak gate FAIL: --range needs a revision range, e.g. origin/main..HEAD')
        mode, rev_range = 'range', args[i]
        args = args[:i - 1] + args[i + 1:]
    # An unknown flag must not be ignored. `--stage` (a typo for --staged)
    # silently scanned the whole tree and exited 0, which answers a question
    # the caller did not ask with a confident all-clear.
    unknown = [a for a in args if a.startswith('--') and a not in KNOWN_FLAGS]
    if unknown:
        sys.exit(f"leak gate FAIL: unknown option(s) {', '.join(unknown)} -- known "
                 f"options are {', '.join(sorted(KNOWN_FLAGS))}.")

    # --structural-only is the ONE way to ask for the structural half alone,
    # and it is deliberately explicit: continuous integration has no private
    # blocklist and never will, so it opts out BY NAME in a tracked workflow
    # file rather than every other caller failing open by default. The
    # workflow that uses it is already called "Leak gate (structural)".
    structural_only = '--structural-only' in args
    _priv_resolved, _priv_unresolved = _private_sources_resolved()
    require_vocab = (not structural_only
                     and ('--require-vocabulary' in args
                          or _require_vocabulary_configured()
                          or _priv_resolved))
    blocklist, source, configured = load_blocklist()
    # AND --structural-only MUST ACTUALLY DROP THEM (2026-09-21, practice:
    # cite-the-incident). Until today the flag only cleared `require_vocab`
    # -- whether the vocabulary layer was REQUIRED -- and never touched
    # whether it was APPLIED. So a caller asking for "the structural half
    # alone", in the words of this very block, still got every private
    # pattern load_blocklist() happened to find.
    #
    # Measured in this repo, same tree, same commit: `leak_gate.py` and
    # `leak_gate.py --structural-only` printed the IDENTICAL line, both
    # "15 blocklist pattern(s) ... default (6) + <private set> (9)". The
    # flag changed nothing it claimed to change.
    #
    # Why it matters beyond tidiness, and this is how it was found: a
    # session refused to install leak-gate.yml off a local pass, because
    # the gate's verdict was not reproducible across environments. A CI
    # runner resolves no private set and so scans 6 patterns; a developer's
    # machine resolves one and scans 15 -- under the same flag, the one the
    # workflow passes. Local red predicted nothing about CI, and local
    # green predicted nothing either. A gate whose answer depends on where
    # it ran is not a gate anyone can act on.
    if structural_only:
        # THE DEFAULT HALF STAYS. Corrected within the hour: the first
        # version of this dropped BOTH halves, which over-shot. The default
        # list is COMMITTED and publishable -- its own header says so, and
        # profanity is the first thing in it -- so it is exactly as safe on
        # a CI runner as in this repo, and the harness asserts that a word
        # from it still fails the gate under this flag. What CI cannot have,
        # and what made the verdict differ by machine, is the PRIVATE half.
        # So: drop that one, keep the default.
        _d = load_default_blocklist()
        blocklist = _d
        source = (f'{DEFAULT_BLOCKLIST.name} ({len(_d)} pattern(s)); '
                  f'private half skipped (--structural-only)')
        configured = False
    units = units_to_scan(mode, rev_range)
    # The repo-reference allowlist is read from the SAME private file as the
    # vocabulary patterns, so a clone with no private blocklist configured
    # gets no owner policy either -- and says so through the existing
    # PARTIAL reporting, rather than silently enforcing nothing.
    _bl_path, _bl_how = resolve_blocklist_path()
    # ...AND UNDER --structural-only IT IS NOT READ AT ALL. Dropping the
    # vocabulary patterns was only the first of THREE ways the private half
    # reached a run that asked for the structural half alone (found by a
    # sibling session measuring the flag against a real set, 2026-09-21, and
    # this is the one its report named): the repo-reference policy and its
    # owner rules come out of the same private file, so a machine that
    # resolves one enforced `undeclared repo reference` and a CI runner did
    # not. Same flag, different verdict, which is the whole defect.
    if structural_only:
        _bl_path = None
    if _bl_path is not None and _bl_path.is_file():
        _errs = repo_policy_errors(_bl_path)
        if _errs:
            for _ln, _txt, _why in _errs:
                where = f'{_bl_path}:{_ln}' if _ln else str(_bl_path)
                print(f'leak gate FAIL: {where}: {_why}.'
                      + (f'\n    {_txt}' if _txt else ''), file=sys.stderr)
            sys.exit('leak gate FAIL: the repo-reference policy in '
                     f'{_bl_path} does not parse. This is a hard failure and '
                     'not a NOTE: a directive that does not parse is '
                     'indistinguishable from an ordinary comment, so the gate '
                     'would otherwise print OK while enforcing less than the '
                     'file says.')
        _policy = with_own_repo(parse_repo_policy(_bl_path), ROOT)
    else:
        _policy = ({}, {})
    _vis, _why = declared_visibility(ROOT)
    if _vis == 'private':
        print(f'leak gate NOT APPLICABLE: {_why}, so pushing this tree '
              f'publishes nothing and there is no leak for this gate to '
              f'prevent. This is a stand-down, NOT a pass -- it inspected '
              f'nothing. Content leaving here goes upstream as a pull '
              f'request against a public source, whose own leak gate scans '
              f'it on arrival; a loader install has no export scrub of its '
              f'own, so review anything bound for upstream by hand.')
        return 0

    # The bare-name half, and the one that actually stops a private name
    # reaching a public tree. It is derived from the clones on this disk
    # rather than from anything anybody wrote down, which is the point:
    # nobody has to predict the name of a repository they created today.
    # THE SECOND WAY, and the subtlest: these are derived from the CLONES ON
    # THIS DISK, so they are environment state by construction -- the exact
    # thing --structural-only exists to remove. `_bl_path` being None above
    # already empties this, since `_policy[0]` is then empty; it is spelled
    # out here so the next reader does not restore one without the other.
    _auto = (auto_private_name_patterns(local_clone_refs(ROOT)
                                        | listed_private_refs(_bl_path), _policy[0],
                                        _policy[1])
             if (not structural_only and _policy[0] and _bl_path is not None
                 and auto_cover_enabled(_bl_path)) else [])
    _public = (parse_public_email_domains(_bl_path)
               if _bl_path is not None and _bl_path.is_file() else {})
    hits = scan(units, blocklist, _policy, _auto, public_email_domains=_public)

    # SELF-CORRECT THE COMMON CASE. A private blocklist clone that is
    # simply behind makes a real tree look like it leaks something that
    # was renamed or allowed upstream since this clone's last pull
    # (2026-09-11 and 2026-09-20 both). One bounded fast-forward attempt,
    # tried only now that there is a hit to lose by NOT trying it, fixes
    # that -- see _try_refresh_private_blocklist_clone()'s own docstring
    # for why this never runs on a clean push. Recomputing blocklist,
    # source, configured, _policy and _auto here means everything below --
    # the allowlist notes, the stem-gap survey, the hit list itself, and
    # _stale_blocklist_clone_note() -- reports the refreshed reality
    # rather than the stale one. A refused pull (dirty tree, real
    # divergence) changes nothing: hits stays exactly what it was.
    # THE THIRD WAY, and the worst of them: this reloads the FULL blocklist,
    # which silently undid the --structural-only swap above the moment a run
    # had any hit at all. So the flag worked on a clean tree and stopped
    # working on exactly the runs whose verdict mattered -- a detector
    # verified only against a clean tree is indistinguishable from a broken
    # one. There is nothing for it to self-heal under this flag anyway: no
    # private clone is being consulted.
    if hits and not structural_only and _try_refresh_private_blocklist_clone():
        blocklist, source, configured = load_blocklist()
        if _bl_path is not None and _bl_path.is_file():
            _policy = with_own_repo(parse_repo_policy(_bl_path), ROOT)
            _auto = (auto_private_name_patterns(local_clone_refs(ROOT)
                                                | listed_private_refs(_bl_path),
                                                _policy[0], _policy[1])
                     if (_policy[0] and auto_cover_enabled(_bl_path)) else [])
            _public = parse_public_email_domains(_bl_path)
        hits = scan(units, blocklist, _policy, _auto, public_email_domains=_public)

    # SAY WHEN THE ALLOWLIST IS OFF. It only does anything once somebody
    # declares an owner private-by-default, and a clone that never did would
    # otherwise get a clean "OK" covering a rule that inspected nothing --
    # the fail-open shape this gate's own vocabulary layer already learned to
    # announce. Printed on every run, pass or fail.
    if not (_policy[0] or {}):
        # NAME WHICH STATE THIS IS. The two have opposite remedies and this
        # notice used to render identically for both (2026-09-10): a session
        # that could not reach the private blocklist read the committed
        # default, found no private-owner line in IT, and announced that
        # none is declared -- which a reader takes as "you never set this
        # up". A real declaration had been sitting in the private list the
        # whole time, switched on. The wrong reading cost a TODO entry
        # asserting the allowlist was unconfigured and a handoff to another
        # session to go configure it, both written off this one line, while
        # the run's own summary named the fallback file two lines later
        # (practice: fail-gracefully -- match the telling to the reader).
        if not configured and not _private_list_expected():
            # NOBODY DECLARED ONE (2026-10-17). A new person with no
            # individual set was told to go and find "your private
            # blocklist" and set PRECEDENT_GIT_TOKEN, for a list they never
            # had (very deep check, install rehearsal).
            print(f'leak gate NOTE: the repo-reference allowlist is off: '
                  f'this run read {source}, the committed default, because '
                  f'no private blocklist is declared here (no individual '
                  f'practice set is configured on this machine, and this '
                  f'repository declares no private source). Nothing is '
                  f'missing; a private list, if you make one, goes in your '
                  f'individual set as {INDIVIDUAL_BLOCKLIST_NAME} '
                  f'(documentation/PER_MACHINE_SETUP.md).',
                  file=sys.stderr)
        elif not configured:
            print(f'leak gate NOTE: the repo-reference allowlist is INERT '
                  f'HERE because this run read {source} -- the committed '
                  f'fallback -- and not your private blocklist, which was '
                  f'not reachable in this session. This says NOTHING about '
                  f'whether you have declared a private owner: that '
                  f'declaration lives in the list this run could not load. '
                  f'Export PRECEDENT_LEAK_BLOCKLIST (or set '
                  f'PRECEDENT_GIT_TOKEN so the sources clone at session '
                  f'start) and re-run before concluding anything.',
                  file=sys.stderr)
        else:
            print(f'leak gate NOTE: no `# visibility-audit: private-owner '
                  f'<account>` is declared in {source}, so the '
                  f'repo-reference allowlist is INERT -- a private '
                  f'repository named in this tree would not be caught by '
                  f'it. Declare one there to switch it on.',
                  file=sys.stderr)
    else:
        # The other half of the same question. The allowlist above is on, so
        # every `owner/name` mention is covered -- these are the repositories
        # whose BARE name nothing covers, which is the form that actually
        # leaked.
        # ROUTINE NOTES ARE OPT-IN, HITS ARE NOT (2026-10-13; opt-out
        # before). Ordinary runs stay quiet unless the blocklist says
        # `stem-notes on`; --survey asks for the survey by name, which is how
        # very_deep_check.py's visibility pass gets it. Nothing here touches
        # whether a real hit fails the push.
        _survey = '--survey' in args
        _notes_on = _survey or (_bl_path is not None and stem_notes_enabled(_bl_path))
        _gaps = (uncovered_repo_stems(local_clone_refs(ROOT), _policy[0],
                                      _policy[1], blocklist)
                 if _notes_on else [])
        for _owner, _name in _gaps:
            print(f'leak gate NOTE: {_owner}/{_name} is a clone on this disk '
                  f'under a private-by-default owner, and NO blocklist pattern '
                  f'matches its bare name "{_name}". Its qualified form is '
                  f'refused by the allowlist; the short form somebody actually '
                  f'types is not. Add a stem for it -- truncate to a '
                  f'distinctive head and measure the hit count before '
                  f'committing to the cut. This is a note, not a hit: nothing '
                  f'in this tree says the name today.', file=sys.stderr)

    for display, line, why, sample in hits:
        where = f"{display}:{line}" if line else display
        print(f"LEAK: {where}: {why} -- {sample!r}")

    scope = {'tree': 'the tracked tree', 'staged': 'the staged changes',
             'range': f'the range {rev_range}'}[mode]
    if hits:
        own, private, why = own_repo_private(_policy, ROOT)
        if private:
            where = (f"{own} is private ({why}), "
                     f"so this push publishes nothing by itself; a private name in "
                     f"it still travels wherever its content is copied or vendored.")
        elif own:
            where = (f"{own} is treated as public ({why}), so this push is "
                     f"a publication, which cannot be taken back.")
        else:
            where = ("This repository's origin could not be read, so the push is "
                     "treated as a publication, which cannot be taken back.")
        print(f"\nleak gate FAIL: {len(hits)} hit(s) in {scope}. Nothing is pushed. "
              + where)
        note = _stale_blocklist_clone_note()
        if note:
            print("Before acting on these:\n" + note)
        return 1

    # The vocabulary layer ALWAYS runs now -- the committed default list is
    # applied on every invocation, so "the layer did not run" is no longer a
    # reachable state and is no longer reported as one. What is still worth
    # saying is which HALVES ran: a clean scan against publishable terms is
    # not evidence that no PRIVATE word is present, and that sentence has to
    # survive the change or this is just the old silence with better wording.
    print(f"leak gate OK: {len(units)} unit(s) in {scope} clean against "
          f"{len(FORBIDDEN_PATHS)} path rule(s), {len(FORBIDDEN_CONTENT)} content "
          f"rule(s) and {len(blocklist)} blocklist pattern(s) from {source}.")
    if configured:
        return 0

    print(f"  Note: the private half of the vocabulary layer did not run "
          f"({BLOCKLIST_ENV} is unset), so publishable terms were checked and "
          f"private ones were not. Expected in CI, which has no access to a "
          f"private list. Said out loud rather than left to inference: a clean "
          f"scan against the default list is not evidence that no private word "
          f"is present.")
    if _priv_unresolved and not _priv_resolved:
        # The declared-but-unresolved case: allowed, and never quietly. The
        # session could not read the private text, so it has nothing from
        # there to leak -- but a private term can still have reached it
        # another way, most plausibly the person's own messages, and that is
        # the residual risk somebody should carry knowingly.
        print(f"  AND: {', '.join(sorted(n for n in _priv_unresolved if n))} "
              f"did not resolve this session, so no blocklist was reachable "
              f"at all -- this is not a misconfiguration you can fix from "
              f"here.\n"
              f"  The push is allowed BECAUSE the private text was never in "
              f"context: a session that could not read those sources has "
              f"nothing from them to leak.\n"
              f"  What is NOT covered: a private term that reached this "
              f"session some other way, most plausibly your own messages. "
              f"Say so in the reply -- somebody should carry that knowingly "
              f"rather than find it later.")
    if require_vocab:
        # Name WHICH of the three triggers fired. The message used to assert
        # the git-config one unconditionally, so once the requirement could
        # also be derived from precedent.json it sent a reader to a setting
        # that was not set and could not be unset -- a guard misreporting its
        # own reason (practice: control-asserts-which-failure).
        if '--require-vocabulary' in args:
            why = ("--require-vocabulary was passed on this run")
            fix = ("drop the flag, or set " + BLOCKLIST_ENV)
        elif _require_vocabulary_configured():
            why = ("this clone has declared that it HAS a private-term "
                   "blocklist (`git config precedent.requireVocabulary true`)")
            fix = ("set " + BLOCKLIST_ENV + " to your blocklist in your "
                   "individual set, or unset the git config deliberately")
        else:
            why = ("a private practice source RESOLVED this session, so its "
                   "text is in context and a private term could reach this "
                   "tree through it")
            fix = ("set " + BLOCKLIST_ENV + " to the blocklist in that same "
                   "source -- you have the repository, so you have the file. "
                   "Continuous integration, which has no private list by "
                   "design, passes --structural-only instead")
        print(f"\nleak gate FAIL: {why}, and {BLOCKLIST_ENV} is not set. "
              f"An unrun vocabulary layer is a failure, not a partial pass: "
              f"'the check silently did not run' and 'the check passed' must "
              f"not be the same exit code on a tree that publishes. To fix it, "
              f"{fix}.")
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
