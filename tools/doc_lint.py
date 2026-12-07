#!/usr/bin/env python3
"""Markdown hygiene checks — strikethrough, links, acronyms

doc_lint.py — markdown hygiene checks (practice: doc-references-are-links).

Markdown hygiene checks, each born from a real bug (an outward-facing document
that rendered with unintended strikethrough; file references written as bare
backticks instead of links; a link converted to an HTML anchor for new-tab
behavior that GitHub silently neutered):

  1. ACCIDENTAL STRIKETHROUGH (error). GitHub renders `~text~` and `~~text~~` as
     <del> when the tildes flank properly. A lone `~` used for "approximately"
     (`~$5k`) is HARMLESS (it only ever *opens*, never closes) — the bug is when
     two tildes on a line pair into a strikethrough span. Detected EXACTLY with
     GitHub's own engine (cmark-gfm): a line is flagged only if it actually
     renders <del> AND does not use `~~` (double-tilde is treated as intentional
     strikethrough). Fix: use `≈` for "approximately", or --fix.

  2. UNLINKED FILE REFERENCE (warning). A backticked `*.md`/`*.py` filename that
     is not the text of a markdown link. Per the doc-reference convention, new
     text links its references. Warning-only (index docs legitimately carry many
     bare-backtick references); shown so you can link the ones you just touched.
     A span carrying whitespace is a COMMAND, and one carrying * or <> is a
     glob or a placeholder — see is_file_reference() for why neither is a
     finding.

  3. UNGLOSSED ACRONYM (warning) (practice: acronyms-glossary). If the repo has a GLOSSARY.md, this
     flags ALL-CAPS tokens in a changed doc that are NOT in it, not defined inline
     on the same line as `(TOKEN)`, and not a common word/unit — so you either
     expand the acronym on first use or add it to the glossary. Warning-only,
     deduped to one line per acronym; skipped entirely if there is no GLOSSARY.md
     (a repo without one opts out naturally).

  4. BROKEN RELATIVE LINK (error). A relative markdown link whose target does
     not exist, resolved from the linking FILE's own directory (not the repo
     root — the mistake that produced 96 of them here, in files one level
     down). A target carrying a `#fragment` is checked twice: the file must
     exist, and the fragment must match a heading in it -- GitHub's own slug
     rule, so `## Cost — the numbers` is `#cost--the-numbers`, two hyphens,
     because the dash is deleted and both of its spaces survive. Skips fenced
     blocks, code spans and URLs; skips templates/ and deck/, whose links
     deliberately name a tree that is not this repo's.

  5. HTML ANCHOR WITH target= (warning). GitHub's sanitizer strips target=
     (and most other attributes) from raw HTML anchors in rendered markdown,
     so an "open in new tab" link silently does nothing there (as of 2026-08;
     origin: a thread spent two commits adding target="_blank" and reverting
     it). Use a plain markdown link instead.

  7. FRONTMATTER NOT VALID YAML (error). A --- fence this repo's own,
     more forgiving reader accepts but a real YAML parser (PyYAML) rejects
     -- most often a title with a second, unquoted colon, which PyYAML reads
     as opening a nested mapping. Whole-file, not line-scoped: a bad fence is
     a property of the frontmatter block, not of one line inside it. Shares
     its parser with verify_harness.py's deep-check version of the same
     check (frontmatter_yaml.py) so a fix lands once. Skipped with a notice
     where PyYAML isn't installed, same as check 1 when cmark-gfm is absent.

  8. OPEN ITEM THAT SAYS NOTHING BLOCKS IT (error) (practice:
     todo-is-a-handoff). An unchecked box, a list item under an open-list
     heading ("What Is Not Yet Settled", "Open questions", "Next steps"), or
     an open todo/ item file, added by this change with no stated reason a
     session cannot clear itself: `(needs: decision -- who decides)`,
     purchase, access (refused), test, external, pr (linked), or
     `(out of scope: why)`. Line-scoped like checks 1 and 4; the heading
     vocabulary and reasons are OPEN_* settings a host shim may change, and
     `<!--checklist-->` marks a form's boxes as not open work. A file under
     precedent.json's `content_paths` (the person's own to-do list, notes
     or manuscript) is skipped, here and by the acronym scan of check 3.

SCOPE: by default, only files CHANGED vs the default branch (the convention is
"fix the parts you touch"; this also avoids editing frozen documents, where a
`~`→`≈` change would be content drift). Pass explicit files, or --all to scan
the whole tree (reports the legacy backlog; does not fail).
Explicit paths are resolved against the REPO ROOT and must exist — a path that
resolves to nothing is a hard error, not a skip (origin: a fixture outside the
repo was "checked", scanned nothing, and reported OK).
Frozen-document artifacts (name prefixes in FROZEN_PREFIXES, per repo) are
excluded from the default and --all selections — they are immutable records,
so a lint hit on one is unfixable by design (origin: committing a frozen
record failed the gate on its own internal `~` tildes). Passing one
explicitly still scans it.

Requires cmark-gfm for exact detection:  pip install cmarkgfm
(If absent, the strikethrough check is SKIPPED with a notice rather than guessing.)

STRICT (--all or named files only). --strict promotes every warning class
above to a failure and prints per-class and per-file counts — the work list
for the whole-tree markdown pass of a very deep check
(practices/very-deep-check.md, pass 3), which is the one caller that asked
to see the backlog. It REFUSES the changed-file default scope, because that
combination is the gate that was built and withdrawn on 2026-09-21 after it
refused a one-line edit over 111 pre-existing warnings. Never wire it into
a hook or a CI workflow; a light check stays non-strict.

Run:  python3 tools/doc_lint.py             # changed-vs-default-branch, gate
                                             # (fails only on lines the change
                                             # touched; the rest is reported
                                             # as pre-existing -- touched_lines)
      python3 tools/doc_lint.py --all        # whole repo, report-only
      python3 tools/doc_lint.py --strict --all   # whole repo, warnings fail
      python3 tools/doc_lint.py --strict --all --json   # the same, plus every
                                                 # (class, file) count on one JSON line
      python3 tools/doc_lint.py --fix FILE   # rewrite ~ -> ≈ on struck lines
(In a repo that vendors this the classic way, the path is
process/upstream/tools/doc_lint.py.)
"""
import bisect, json, re, sys, subprocess, pathlib, unicodedata
import frontmatter_yaml
import generated_blocks

def _git(args, cwd=None):
    return subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True).stdout.strip()

ROOT = pathlib.Path(_git(['rev-parse', '--show-toplevel'], cwd=pathlib.Path(__file__).resolve().parent)
                    or pathlib.Path(__file__).resolve().parents[2])


# The one copy of this helper, imported (2026-10-17): nine tools carried
# their own. precedent_check.py's `declared-base-branch` refuses a new one.
from declared_base_branch import declared_base_branch as _declared_base_branch  # noqa: E402

def default_branch():
    declared = _declared_base_branch(ROOT)
    if declared:
        return declared
    head = _git(['symbolic-ref', 'refs/remotes/origin/HEAD'], cwd=ROOT)
    if head:
        return head.rsplit('/', 1)[-1]
    for cand in ('main', 'master'):
        if _git(['rev-parse', '--verify', '--quiet', f'origin/{cand}'], cwd=ROOT):
            return cand
    return 'HEAD'

try:
    import cmarkgfm
    def renders_del(line):
        return '<del>' in cmarkgfm.github_flavored_markdown_to_html(line)
    HAVE_GFM = True
except Exception:
    HAVE_GFM = False

REF_RE = re.compile(r'`([^`]+\.(?:md|py))`')          # backticked filename in code span
TARGET_RE = re.compile(r'<a\s[^>]*\btarget\s*=', re.IGNORECASE)  # HTML anchor with target=


def is_file_reference(span):
    """-> True if a backticked span names a file a reader could click.

    REF_RE's `[^`]+` swallows a whole command line, so
    `python3 tools/doc_lint.py` was reported as an unlinked file reference
    — and there is no link that fixes it, because it is not a reference.
    The practice (doc-references-are-links) is about references a reader
    wants to OPEN; a command is text to type. Whitespace is the whole test:
    a path has none, an invocation always does.

    Measured before the change (2026-09-21, this tree): 177 of 2,323
    findings were command lines. That is a tenth of the backlog, and it
    mattered more than its size — --strict promotes this class to a
    failure, and a strict mode whose first act is to demand a fix nobody
    can make is a mode that gets run once. Same failure as the withdrawn
    --strict gate, one layer down: see main()'s --strict refusal.

    A glob or a placeholder is out for the same reason and was found the
    same way: `practices/*.md`, `gotchas/gotcha-<date>-<slug>.md`,
    `*_record.md` and `check_<slug>.py` name a SHAPE, not a file, and 148
    of what remained were those. Nothing exists to link them to."""
    return (not any(c.isspace() for c in span)
            and not any(c in span for c in '*<>?'))

# Immutable frozen records: excluded from default/--all selections (unfixable
# by design). Dependent repos list their frozen-artifact name prefixes here.
FROZEN_PREFIXES = ()

def drop_frozen(files):
    files = drop_records(files)
    if not FROZEN_PREFIXES:
        return files
    return [f for f in files if not pathlib.PurePath(f).name.startswith(FROZEN_PREFIXES)]


def drop_records(files):
    """Leave out the files this repository declares as records
    (precedent.json `record_paths`, read by precedent_resolve, its one
    reader): a call transcript or a dated audit keeps what was said or
    filed, and is not linted into something else (2026-10-10, a consumer's
    transcripts, refused on the speakers' own words). A file named
    explicitly on the command line is still linted, unless it came from the
    commit gate (--scope-changed). An engine with no
    resolver declares nothing: fewer exemptions, never more."""
    try:
        import precedent_resolve as _pr
        records = list(_pr.declared_record_paths(ROOT))
    except Exception:                                          # noqa: BLE001
        return files
    if not records:
        return files
    return [f for f in files
            if not any(f == r or (r.endswith('/') and f.startswith(r))
                       for r in records)]


_CONTENT_PATHS = {}


def is_content(path, root=None):
    """True when `path` is under one of the repository's declared
    `content_paths` (precedent.json, read by precedent_resolve, its one
    reader): the person's own material -- a personal to-do list, notes, a
    manuscript -- which the checks about session work skip. Here that is
    the open-item check (practice: todo-is-a-handoff) and the
    unglossed-acronym scan (practice: acronyms-glossary); the link,
    strikethrough and process-residue checks still read it, since those are
    about what a reader sees. An engine with no resolver declares nothing:
    fewer exemptions, never more."""
    root = pathlib.Path(root or ROOT).resolve()
    if root not in _CONTENT_PATHS:
        try:
            import precedent_resolve as _pr
            _CONTENT_PATHS[root] = (list(_pr.declared_content_paths(root)),
                                    _pr.in_declared_paths)
        except (ImportError, AttributeError):
            _CONTENT_PATHS[root] = ([], None)
    declared, match = _CONTENT_PATHS[root]
    return bool(declared) and match(path, declared)

# ---- acronym check (check 3) ----
ACRONYM_RE = re.compile(r'\b([A-Z]{2}[A-Z0-9]{0,4})\b')   # 2-6 chars, ≥2 leading letters
# A shouted phrase: three or more ALL-CAPS words (one letter counts: "A",
# "I"), separated by single spaces. scan_unglossed() says why.
# A shouted phrase stays one phrase across the punctuation a sentence
# carries -- a colon, brackets, a question mark, a dash, quotation marks --
# so long as a space sits between the words. Spaces alone were the rule
# until a draft placeholder shaped like "CONFIRM: THE TEAM (JANE DOE) IS THE
# OWNER" had its colon and brackets split it into short runs, and the
# surname was refused as an acronym, blocking a Produce in a consumer repo
# (Morgan, 2026-11-12: "phrases in caps shouldn't be treated as
# acronyms"). A comma still ends a run, so a list like "API, CLI, SDK" is
# still scanned.
SHOUT_WORD = r"[A-Z][A-Z0-9'’]*"
SHOUT_GAP = r"[:;()?!.\-–—\"“”]*\s+[(\"“”\-–—]*"
SHOUTED_RUN_RE = re.compile(rf"\b{SHOUT_WORD}(?:{SHOUT_GAP}{SHOUT_WORD}){{2,}}\b")
# Inside a quotation, two ALL-CAPS words in a row are already a person
# shouting: a quote keeps its own form, and Morgan's "PURE CONTENT" in
# promote-only's Story was refused as an acronym when the practice moved to a
# set too small to know "pure" as a word (2026-10-19).
QUOTED_SHOUT_RE = re.compile(r"\b[A-Z][A-Z0-9'’]*(?: [A-Z][A-Z0-9'’]*)+\b")
QUOTATION_RE = re.compile(r'"[^"\n]{3,}"|“[^”\n]{3,}”')
# A dot plus a lowercase extension immediately after the token: the token is
# a filename stem (LEDGER.md, MAP.md, SETUP.md), never an acronym to gloss.
FILENAME_STEM_RE = re.compile(r'\.[a-z][a-z0-9]{0,4}\b')
HTML_COMMENT_RE = re.compile(r'<!--.*?-->', re.S)
GLOSSARY_PATH = ROOT / 'GLOSSARY.md'
ACRONYM_SKIP_FILES = {'GLOSSARY.md'}
# Said beside every acronym finding: rewording correct text to get past
# this check is an exemption nobody records (2026-11-01: three months of
# sessions reworded glossed text before the check learned the other
# order).  (practice: upstream-fix)
ACRONYM_FALSE_ALARM_HINT = ('if the text already expands it, or quotes '
                            'someone, the check is wrong: fix tools/doc_lint.py, '
                            'never the text')
# Generated summary indexes whose generators drop every link from the copied
# prose on purpose (tools/summary_text.py -- a cut could land inside one, and
# each row already links its full item). A bare file name in one of their
# cells is the design, and hand-linking it fails the generator's drift check,
# so "link the ones you touched" is advice nobody can take there. Only the
# unlinked-reference warning is skipped; every other check still runs.
UNLINKED_SKIP_FILES = {'todo/TODO.md', 'todo/CLOSED.md', 'gotchas/INDEX.md'}
# Files every repository using Precedent has of its own. A practice or
# template ships into those repositories, so when one names `AGENTS.md` it
# means the reader's AGENTS.md, and no link written here can point there: a
# relative link reaches this repository's copy. WHY (2026-10-29, measured
# over practices/ and templates/): 164 of 437 unlinked-reference warnings
# there were these names, unfixable, and every session editing a practice
# learned to read past the whole list, real warnings included. Skipped only
# in shipped files (SHIPPED_PREFIXES); anywhere else the name is this
# repository's file and still warns.
READER_OWN_FILES = {
    'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'README.md', 'TODO.md',
    'MAP.md', 'MAP.source.md', 'GLOSSARY.md', 'GLOSSARY.source.md',
    'WHERE_THINGS_ARE.md', 'precedent.json', '.precedent/SESSION_PRACTICES.md',
}
SHIPPED_PREFIXES = ('practices/', 'templates/')


def received_practice_files(root=None):
    """-> {'practices/<slug>.md'} for each practice this repository received
    from another source: listed in its MANIFEST.json (a consuming repo's
    record of what precedent_sync_views.py materialized) at any level but
    repo-local. An edit there is overwritten by the next sync, so a bare
    file name in one is its source's to link, not this repo's; the
    unlinked-reference warning skips them. WHY (2026-10-10, a consumer's
    update): two individual-set practices' Story sections gave eight
    "is not a link" lines in every repo that received them, at every
    update, naming files of another repository that no link here could
    reach. Every other check still runs on them."""
    try:
        man = json.loads(((root or ROOT) / 'MANIFEST.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return set()
    out = set()
    for row in man.get('practices') or [] if isinstance(man, dict) else []:
        if isinstance(row, dict) and row.get('slug') and \
                row.get('level') not in (None, 'repo-local'):
            out.add(f"practices/{row['slug']}.md")
    return out
# common words / units / universally-known tech that are never worth glossing:
ACRONYM_STOP = {
    'THE','AND','FOR','NOT','BUT','ALL','ONE','TWO','OUR','YOU','WHO','WHY','HOW','NEW',
    'OLD','YES','OFF','ITS','ETC','NB','OK','AKA','VS','IE','EG','AM','PM','PER','TBD',
    'TODO','MAP','README','FIG','FIGS','NOTE','OPEN','DONE','DRAFT','AGENTS',
    'PDF','HTML','CSS','JSON','CSV','XML','SVG','PNG','JPG','API','URL','URI','CLI','GUI',
    'UI','UX','OS','CPU','GPU','RAM','SDK','HTTP','HTTPS','USB','LED','ID','IP','AI',
    'USA','US','UK','EU','UN','USD','ROI','IRR','NPV','CAGR','CEO','CTO',
    'MJ','MW','MN','GW','KW','KWH','WH','NM','KM','MM','CM','HZ','KHZ','MHZ','GHZ','DB',
    'DBM','PSI','HP','KG','LB','KT','KN','GB','MB','TB','AC','DC','NE','NW','SSE','SSW',
    # NOTE on what does NOT belong here: ordinary English words this repo
    # happens to write in caps for emphasis (ONLY, BEGIN, BOTH, FAIL...).
    # A first pass at the 101-warning problem added about forty of them by
    # hand, which is a list that grows forever and is wrong the first time
    # somebody shouts a word nobody thought of. `looks_like_a_word()`
    # decides that from the repo's own corpus instead -- see its docstring.
    # This set is only for tokens the corpus CANNOT settle: units, and
    # acronyms so widely known that expanding them is noise rather than
    # clarity.
    #
    # Universally known in a software repository; expanding them on first
    # use in every document is noise, not clarity.
    'PR','PRS','CI','CD','VCS','UTC','YAML','TOML','DOM','JS','TS','LLM','LLMS',
    'HTML5','REST','SQL','SSH','TLS','SSL','ENV','REPO','REGEX','DIFF','SHA','UUID',
    'TL','DR','NA','IO','CWD','STDIN','STDOUT','STDERR',
    # Deliberately NOT here: 'MS'. Reconsidered after a second look --
    # unlike US/UK/EU (no other common reading in English prose) it carries
    # real competing meanings (Multiple Sclerosis, Mississippi, Master of
    # Science) that this stoplist would silently stop flagging everywhere
    # this engine is vendored, not just in a software-tooling context. The
    # document that tripped this (create-word-doc.md's "verified on MS
    # Word") already glosses a real acronym inline elsewhere in the same
    # file ("Office Open XML (OOXML)") -- the fix for that one line is
    # glossing it the same way at the source, not a blanket stoplist entry.
}

def load_known_acronyms():
    """Acronyms already documented: GLOSSARY.md bold tokens + the stoplist. Returns None
    (check disabled) if the repo has no GLOSSARY.md."""
    if not GLOSSARY_PATH.exists():
        return None
    known = set(ACRONYM_STOP)
    gloss = GLOSSARY_PATH.read_text(encoding='utf-8', errors='ignore')
    # A term a practice defines is listed by the generated glossary as a
    # plain table cell, not in bold, and is just as documented: BP, the
    # universal source's name, is defined once upstream for every repository
    # (2026-11-01).
    for m in re.finditer(r'^\|\s*([A-Z][A-Z0-9]{1,5})\s*\|', gloss, re.M):
        known.add(m.group(1))
    for m in re.finditer(r'\*\*([^*]+)\*\*', gloss):
        for tok in re.split(r'[/\s,]+', m.group(1)):
            tok = tok.strip(' .…-').upper()
            if tok:
                known.add(tok)
    return known

# ---- broken relative link check (check 4; practice: doc-references-are-links)
#
# A link is only a reference if it lands somewhere. 96 links in this repo did
# not (2026-09-06): the great majority were `practices/*.md` files written
# with root-relative targets -- `](tools/doc_lint.py)` from a file that lives
# in `practices/`, resolving to `practices/tools/doc_lint.py` and returning a
# 404 for every reader of the practice file itself. `doc-references-are-links`
# asked for links and nothing checked they resolved, so the convention broke
# quietly for as long as it existed. practice: convention-to-audit.
LINK_RE = re.compile(r'\[([^\]\n]*)\]\(([^)\s]+?)(?:\s+"[^"]*")?\)')
CODE_SPAN_RE = re.compile(r'`[^`]*`')
# Directories whose markdown deliberately links against a tree that is not
# this repo's own, so an unresolvable target there is correct, not broken:
#
#   templates/  -- a skeleton instantiated INTO another repo. Its links name
#                  files that will exist there (`tools/build_views.py` in a
#                  bootstrapped practice set, `approvers.json` in a shared set),
#                  never files beside the template.
#   deck/*/slides/ -- deck/build_deck.py resolves a slide's asset paths from
#                  the DECK root, not the slide's own directory, so
#                  `assets/loop.svg` is right for the builder and wrong for a
#                  reader browsing the raw file. The builder is the audience.
#   evals/     -- an eval fixture is a RECORD of what a model was shown and
#                  answered, not this repo's own prose. A prompt embeds a
#                  snapshot of the generated loader block, whose links are
#                  written for the repo root the fixture describes, not for
#                  the fixture's own directory; and the snapshot is frozen at
#                  the catalogue it was taken from, so a link that has since
#                  moved is correct history, not rot. Editing one to satisfy
#                  a link check would falsify the record the eval rests on --
#                  the same reason a vendored practices/ tree is exempt from
#                  headline capitalization. Found 2026-09-07: merging one
#                  such eval put 80 "broken" links into a gate that had been
#                  clean, none of them fixable without rewriting evidence.
LINK_CHECK_EXEMPT_DIRS = ('deck/', 'evals/')

# ...and the directories where only the PATH half of that argument holds.
#
# The exemption above is about a target that names a tree this repo does not
# have. It says nothing about a FRAGMENT on a target that resolves right here,
# and templates/ is full of those: a template's prose links up and out of
# itself into this repo's own documents, and `../../INSTALL.md` is this repo's
# INSTALL.md for every reader of the raw template. When the destination
# resolves, no "it means the instantiated tree" reading saves a fragment that
# names no heading in it -- the reader lands at the top of the right document
# and nobody reports it.
#
# THE INCIDENT (practice: cite-the-incident). templates/document-project/
# README.md linked INSTALL.md's old "#1-installing-into-a-repo-that-already-
# has-its-own-process" after that heading was reworded to "## 1. Install Into
# a Dependent Repo". Every other reference in the tree was repointed with the
# rename; this one was not, because it sits under templates/ where the link
# check returned [] before reading a single link. It was found on 2026-09-11
# by a person reading the template, from a consuming repo -- which is not a
# mechanism (practice: convention-to-audit). Measured when this split was
# written: six fragment links under templates/ resolve to a real file here,
# one of them broken, and zero links anywhere in the tree carry a fragment
# INTO templates/ -- so this costs one finding and no false positives.
#
# deck/ and evals/ deliberately stay wholly exempt. An eval's frozen snapshot
# is the case this must not touch: a stale anchor there is correct history,
# and the fix a gate would demand is rewriting the evidence.
ANCHOR_CHECKED_EXEMPT_DIRS = ('templates/',)


# Anchors. A link's fragment is as breakable as its path and breaks more
# quietly: editing a heading silently invalidates every link into it, and the
# reader lands at the top of the right document instead of at a 404, so
# nobody reports it. Nine were dead here when this was written (2026-09-06),
# one of them pointing at an INSTALL.md section number that no longer exists
# and six at headings that had simply been reworded since. practice:
# convention-to-audit.
#
# GitHub's rule (github-slugger): lowercase, drop every character that is not
# alphanumeric, hyphen, underscore or space, then spaces to hyphens, then
# `-1`, `-2` for repeats. Note what that does to a dash set off by spaces --
# the dash goes, its two spaces stay, and the anchor gets a DOUBLE hyphen.
HEADING_RE = re.compile(r'#{1,6}\s+(.*)')
HTML_ANCHOR_ID_RE = re.compile(r'<a\s[^>]*(?:name|id)\s*=\s*"([^"]+)"', re.I)
SETEXT_RE = re.compile(r'^(?:=+|-{2,})\s*$')
_INLINE_MD = [(re.compile(r'`([^`]*)`'), r'\1'),
              (re.compile(r'\[([^\]]*)\]\([^)]*\)'), r'\1'),
              (re.compile(r'\*\*([^*]*)\*\*'), r'\1'),
              (re.compile(r'\*([^*]*)\*'), r'\1'),
              (re.compile(r'__([^_]*)__'), r'\1'),
              (re.compile(r'<[^>]+>'), '')]
_anchor_cache = {}


def slug_keeps(ch):
    """Whether GitHub keeps `ch` in a heading anchor: its rule is Ruby's
    [^\\p{Word}\\- ] removed, and \\p{Word} is letters, marks, decimal digits
    and connector punctuation. Python's \\w leaves the marks out, so a pointed
    Hebrew heading ("נָבוֹן") lost its vowel points here while GitHub's id
    kept them, and a working link read as broken (2026-10-05, a consumer's
    manuscript table of contents)."""
    if ch in '- ':
        return True
    cat = unicodedata.category(ch)
    return cat[0] in 'LM' or cat in ('Nd', 'Pc')


def heading_slug(text):
    """GitHub's anchor for one heading's raw markdown text."""
    for rx, rep in _INLINE_MD:
        text = rx.sub(rep, text)
    return ''.join(c for c in text.strip().lower() if slug_keeps(c)).replace(' ', '-')


def document_anchors(path):
    """The set of anchors `path` offers, or None if that cannot be known.

    None rather than an empty set for a document using setext headings
    (`Title` over `=====`), which this does not parse: an unknown anchor set
    must not read as "the anchor is missing". Nothing in this repo uses
    them, so the guard costs nothing and stops the check inventing failures
    in a document written a way it does not understand."""
    key = str(path)
    if key in _anchor_cache:
        return _anchor_cache[key]
    out, seen, incode, prev = set(), {}, False, ''
    for line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        if line.lstrip().startswith(('```', '~~~')):
            incode, prev = not incode, ''
            continue
        if incode:
            continue
        if prev.strip() and SETEXT_RE.match(line):
            out = None
            break
        m = HEADING_RE.match(line)
        if m:
            a = heading_slug(m.group(1))
            n = seen.get(a, 0)
            seen[a] = n + 1
            out.add(a if n == 0 else f'{a}-{n}')
        out.update(x.lower() for x in HTML_ANCHOR_ID_RE.findall(line))
        prev = line
    _anchor_cache[key] = out
    return out


def index_entry_base(p):
    """-> the directory an index entry file's links are written against, or
    None when `p` is no such entry.

    An index kept as a directory (practice: shared-index-is-a-directory)
    holds one file per heading and per table row, one or two levels below
    the view they are joined into, and each keeps its text word for word --
    so its links are relative to the VIEW, not to the entry's own folder.
    Read from the entry's folder, every row of a split index would report
    'no such file'. The directory is X/ beside a view X.md that
    precedent_migrate_views.py --join writes, or MAP.source/ and
    GLOSSARY.source/, which build_views.py joins into MAP.md and GLOSSARY.md
    beside them."""
    p = pathlib.Path(p)
    for a in (p.parent, p.parent.parent):
        if a == a.parent:
            break
        if a.name.endswith('.source'):
            return a.parent
        view = a.parent / (a.name + '.md')
        try:
            head = view.read_text(encoding='utf-8', errors='ignore')[:600]
        except OSError:
            continue
        if re.search(r'^generated_by:\s*["\']?tools/precedent_migrate_views\.py',
                     head, re.M):
            return a.parent
    return None


def check_broken_links(path):
    """[(lineno, target, why)] links in `path` that land nowhere.

    Skips fenced blocks and inline code spans (a link written inside
    backticks is a value being documented, not a reference), absolute URLs
    and mailto:. A bare `#anchor` is resolved against this file itself."""
    rel = str(path).replace('\\', '/')
    if rel.startswith(LINK_CHECK_EXEMPT_DIRS):
        return []
    # A MIRRORED tree is exempt too, and it is exempt for a stronger reason
    # than the directories above: its links are not broken upstream and
    # cannot be fixed here. An INSTALL.md §0 install vendors the catalogue
    # to precedent/universal/practices/, verbatim and unrewritten (§1's
    # materialize() rewrites links; §0's plain copy does not), so every
    # `../tools/...` and `../spec/...` in a practice file resolves at
    # <repo>/practices/ and nowhere near where it actually landed. That put
    # dozens of unactionable findings into every §0 install's light check,
    # permanently -- reported, correctly, as nobody's to fix, which is a
    # thing a person reads once and then stops reading.
    #
    # Asked of precedent_resolve.mirrored_prefixes() via VENDORED_PREFIXES,
    # not added to the constant above: that is the one place the question
    # "what does this repo mirror" is answered, and a second list is how the
    # first one goes stale (practice: upstream-fix, registry-source-of-truth).
    # Only the LINK check is skipped here -- every other doc_lint finding in
    # a mirror still prints, split out of the gate by _split_vendored().
    #
    # NO LONGER SKIPPED, ONLY KEPT OUT OF THE GATE (Morgan, 2026-10-08:
    # checks stop skipping vendored files silently). That silence is how 320
    # broken links shipped in every consumer's copy with nobody seeing one:
    # BestPractice's own check judged by a stale rule, and every consumer's
    # check looked away. A mirror's broken link is found now, and
    # _split_vendored() prints it under the "upstream's to fix" note
    # instead of failing this repo's gate.
    # Paths exempt, fragments still checked -- see ANCHOR_CHECKED_EXEMPT_DIRS.
    #
    # A TEMPLATE IS A TEMPLATE WHEREVER IT IS VENDORED. The directory is
    # read relative to the SOURCE the file belongs to, not to this repo:
    # a consumer's process/upstream/templates/document-project/AGENTS.md is
    # upstream's templates/document-project/AGENTS.md, and its
    # `[gotchas/](gotchas/)` names the instance's gotchas/, exactly as it
    # does in BestPractice's own tree, where this same rule already passes
    # it. Read against the consumer's root instead, it was "no such file"
    # on every Update Vendors run (2026-10-08), as a finding upstream could
    # not fix either, because upstream's link is right. The instance does
    # not exist in either tree, so a missing path here is skipped for that
    # reason and nothing else; a fragment on a target that does resolve is
    # still checked, as it is upstream. Only this exemption follows the
    # source root -- every other link in a mirror is still reported.
    anchors_only = _source_relative(rel).startswith(ANCHOR_CHECKED_EXEMPT_DIRS)
    p = ROOT / path
    base = index_entry_base(p)
    out, incode = [], False
    for i, line in enumerate(p.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
        if line.lstrip().startswith(('```', '~~~')):
            incode = not incode
            continue
        if incode:
            continue
        clean = CODE_SPAN_RE.sub(lambda m: ' ' * len(m.group(0)), line)
        for _label, target in LINK_RE.findall(clean):
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            bare, _, frag = target.partition('#')
            if base is not None and not bare:
                continue    # an anchor in the view, which the view's own check reads
            dest = p if not bare else ((base or p.parent) / bare)
            if bare and not dest.exists():
                if not anchors_only:
                    out.append((i, target, 'no such file'))
                continue
            if not frag or dest.suffix.lower() != '.md':
                continue
            # An anchor into a tree that is not this repo's is as
            # unresolvable-on-purpose as a path into one. A destination
            # under ANCHOR_CHECKED_EXEMPT_DIRS is NOT that case: it is a
            # real file here, with real headings, so a fragment naming none
            # of them is broken whichever document points at it.
            try:
                drel = str(dest.resolve().relative_to(ROOT.resolve()))
            except ValueError:
                continue
            drel = drel.replace('\\', '/')
            if drel.startswith(LINK_CHECK_EXEMPT_DIRS) or _is_vendored(drel):
                continue
            have = document_anchors(dest)
            if have is not None and frag.lower() not in have:
                out.append((i, target, f'no heading makes #{frag} in {drel}'))
    return out


# The corpus rule. An initialism has no ordinary lowercase form -- nobody
# writes "ci" or "rpp" mid-sentence -- while a word being SHOUTED for
# emphasis is a word the same repository writes in lowercase constantly.
# That difference is measurable from the repository's own prose, and it is
# what actually separates the two classes; a hand-maintained list of
# English words is a proxy for it that grows forever and is wrong the first
# time somebody shouts a word nobody thought of.
#
# Measured on this repo, 2026-09-06: NOT appears 22 times in caps and 1,899
# in lowercase; ONLY 4 and 689; LOADER 38 and 181. Against that, RPP is 45
# and 0, CI 30 and 0, LLM 11 and 0, VCS 8 and 0. There is no overlap worth
# arguing about, which is why a plain ratio is enough and a dictionary is
# not needed.
LOWERCASE_WORD_RE = re.compile(r'\b([a-z]{2,8})\b')
# Above this share of lowercase uses, the token is a word being shouted.
# 0.4 rather than 0.5 because the caps count is inflated by headings and
# filename stems, which are the same token doing a different job.
WORD_FORM_RATIO = 0.4
# Below this many distinct ALL-CAPS tokens, the corpus cannot tell a
# shouted English word from an initialism -- see corpus_is_decisive().
# 50 is the smallest round number well clear of what a repo carrying
# only a README and a template or two produces (single digits), and far
# below what any repo with a materialized catalogue produces.
CORPUS_MIN_TOKENS = 50
_corpus_cache = None


def corpus_word_forms():
    """{TOKEN: lowercase_share} over this repo's own tracked markdown.

    Built once per process, lazily -- it costs ≈0.1s over ≈150 files here,
    and only the acronym check needs it. Fails to an empty map rather than
    raising: with no corpus the check simply falls back to the stoplist,
    which is the behaviour it had before this existed."""
    global _corpus_cache
    if _corpus_cache is not None:
        return _corpus_cache
    lower, caps = {}, {}
    # TRACKED markdown alone is not the corpus, and reading it as one broke
    # a fresh install. `git ls-files` returns only what is committed, so a
    # repo that has just materialized its `practices/` tree -- 97 files of
    # real prose, untracked until the install commit -- measures its
    # vocabulary against whatever two files it happened to start with. The
    # old `or list(ROOT.rglob(...))` fallback covered "ls-files returned
    # nothing" and not this, which is the case that actually happens: two
    # tracked files is not nothing, it is just not a corpus. Union both.
    paths = []
    try:
        listed = _git(['ls-files', '*.md'], cwd=ROOT).splitlines()
        paths = [ROOT / f for f in listed]
    except Exception:
        pass
    try:
        seen_paths = {p.resolve() for p in paths}
        for f in ROOT.rglob('*.md'):
            if f.resolve() not in seen_paths:
                paths.append(f)
    except OSError:
        pass
    for f in paths:
        try:
            text = f.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for w in LOWERCASE_WORD_RE.findall(text):
            lower[w] = lower.get(w, 0) + 1
        for w in ACRONYM_RE.findall(text):
            caps[w] = caps.get(w, 0) + 1
    _corpus_cache = {tok: lower.get(tok.lower(), 0)
                     / (lower.get(tok.lower(), 0) + n)
                     for tok, n in caps.items() if n}
    return _corpus_cache


def corpus_is_decisive():
    """True when this repo's own prose is a big enough corpus for
    `looks_like_a_word()` to mean anything.

    An empty or near-empty corpus does not make `looks_like_a_word()`
    return "don't know" -- it returns False, which is the same answer it
    gives for a genuine initialism, so every ordinary English word anybody
    shouted reads as an unglossed acronym. That is not a theoretical
    degradation: it is what a correct fresh install looked like on
    2026-09-11, red on words inside the VENDORED catalogue that the adopter
    did not write and cannot fix. A caller that cannot decide must say so
    (practice: fail-gracefully) rather than fall back to the behaviour this
    measurement was built to replace."""
    return len(corpus_word_forms()) >= CORPUS_MIN_TOKENS


def looks_like_a_word(tok):
    """True when this repository's own prose writes `tok` in lowercase far
    more often than in caps -- i.e. it is an English word being shouted,
    not an initialism. See corpus_word_forms() for the measurement."""
    return corpus_word_forms().get(tok, 0.0) >= WORD_FORM_RATIO


# A roman numeral ("Part II", book-joseph's own "Part I" / "Part II") is
# numbering notation, not an acronym -- there is nothing in "II" for a
# document to gloss, the same way a filename stem (LEDGER.md) or a
# self-naming title (SETUP.md) isn't one either. Validated structurally,
# against the canonical grammar, rather than enumerated: a hand-kept list
# of "numerals someone used" is wrong the first time a later Part goes
# past whatever the list covers -- the same reasoning looks_like_a_word()
# is corpus-based rather than a wordlist for.  (practice: acronyms-glossary)
#
# TRADEOFF, stated rather than hidden: a token that is BOTH a well-formed
# roman numeral and a real acronym (MD, VI, XI...) reads as a numeral here
# and stops being flagged. Checked against ACRONYM_STOP's own entries:
# none collide (its unit/acronym abbreviations -- CM, CD, DC, CI -- are
# never used here in numeral position). Revisit if a real short acronym
# that is also a valid roman numeral turns up unglossed in the wild.
ROMAN_NUMERAL_RE = re.compile(r'M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})')


def looks_like_roman_numeral(tok):
    """True when `tok` is a well-formed roman numeral (I, II, ... XIV, ...),
    checked against the numeral grammar itself, not a list of numerals."""
    m = ROMAN_NUMERAL_RE.fullmatch(tok)
    return bool(m) and m.group(0) != ''


def looks_like_placeholder(tok):
    """True when `tok` is three or more letters running in alphabet order
    (XYZ, ABC, QRST, WXYZ) -- the letters a writer reaches for to stand in
    for "some task" or "some department", never an initialism anybody
    could gloss. A grammar, not a stoplist: the next run nobody listed
    (LMN) is caught too, and a real acronym (TBD, ZQX) never reads as one.

    Found 2026-10-13: a proposal saying "Please do XYZ" and "don't touch
    department QRST" failed the acronym check in a consuming repo, which
    papered over it with two GLOSSARY rows saying "not an abbreviation"."""
    return len(tok) >= 3 and all(
        ord(b) - ord(a) == 1 for a, b in zip(tok, tok[1:]))


# A date or time format written in its letters: YYYY-MM-DD, DD/MM/YY,
# HH:MM. Each letter run stands for a digit field, so none of them is an
# initialism anybody could gloss. Read as a whole pattern, two or more
# fields joined by - / : or ., so a lone DD or YY elsewhere is still
# checked. Found 2026-11-19: a consumer's SOP notes quoting a doc title
# ending "YYYY-MM-DD" had YYYY and DD refused, and that blocked a Produce.
DATE_FIELD = r'(?:Y{2}|Y{4}|M{1,4}|D{1,2}|H{1,2}|S{1,2})'
DATE_FORMAT_RE = re.compile(rf'\b{DATE_FIELD}(?:[-/:.]{DATE_FIELD})+\b')


# A proper name led by a word in capitals: "the ATCO Pest Control video".
# The capitals are part of the name, which is already the fullest form the
# document can give, so there is nothing to expand (Morgan, 2026-11-19:
# proper nouns need no definition). Read narrowly, so a real acronym in a
# sentence is still caught: the capitals word comes right after a word in
# lowercase, two or more Title-Case words follow it, and the line is not a
# heading (headings are Title Case throughout, so they would read as names).
# An opening bracket or quotation mark may sit between: a name ("ATCO
# Pest Control").
PROPER_NAME_AFTER_RE = re.compile(r"(?:[ \t]+[A-Z][a-z][A-Za-z'’&-]*){2,}")
PROPER_NAME_BEFORE_RE = re.compile(r"(?:^|[\s(])[a-z][A-Za-z'’-]*[ \t]+[(\"“]*$")


def starts_a_proper_name(line, start, end):
    """True when the capitals token at line[start:end] leads a proper name:
    "created the ATCO Pest Control video", "a call with PCI Pest Control".
    See PROPER_NAME_AFTER_RE for the narrow reading and why. False on a
    heading line, and where the token stands alone ("the SEO plan") or
    inside a Title-Case run it does not start ("Weekly Technical SEO
    Audit")."""
    if line.lstrip().startswith('#'):
        return False
    return bool(PROPER_NAME_AFTER_RE.match(line, end)
                and PROPER_NAME_BEFORE_RE.search(line[:start]))


# Letters then a run of digits: an item's code, never an initialism. See
# looks_like_an_id().
ID_CODE_RE = re.compile(r'[A-Z]{2,4}[0-9]{2,}')


def looks_like_an_id(tok):
    """True when `tok` is two to four capitals followed by two or more
    digits (GS69, FF216, RIG2024): the code a team gives an article, a
    ticket or a batch, with a client's initials in front. Nobody can gloss
    one, because it names a single item, not a phrase. One digit stays
    checked, so a real acronym carrying a number (MP3, HTML5) still is.

    Found 2026-11-18: a consuming repository's article reviews name each
    article by its code ("GS69 - How Central Ohio Seasons Shape Bed Bug
    Activity"), and seven of them were refused as unglossed acronyms,
    blocking a Produce that had nothing to do with them."""
    return ID_CODE_RE.fullmatch(tok) is not None


# A code span, or one that wraps onto the next line or two: markdown lets an
# inline code span run across a soft line break inside a paragraph, and a
# document wrapped at 72 columns does it whenever a long command lands at
# the margin. A blank line ends a paragraph, and with it any span. The
# single-line form is listed first so a span that closes on
# its own line is consumed whole, and its closing backtick is never read as
# the opening of a wrapped one.
_CODE_SPAN_OR_WRAPPED_RE = re.compile(
    r'(?<!`)`(?!`)[^`\n]*(?<!`)`(?!`)'
    r'|(?<!`)`(?!`)[^`\n]*\n(?:[^`\n]*[^`\s][^`\n]*\n)?[^`\n]*(?<!`)`(?!`)')


def blank_wrapped_code_spans(text):
    """`text` with every inline code span that wraps across lines replaced
    by blanks, its newlines kept so line numbers still point at the right
    line. Fenced blocks are left alone -- a backtick inside one is content,
    not markdown.

    Found 2026-09-28: vendor-update-runbook's step 10(i) wraps
    `python3 tools/precedent_practice_refs.py --withdrawn --changed-since
    HEAD --staged` across two lines, and a line-at-a-time scan read the
    second half as prose, so HEAD was reported as an unglossed acronym in
    every consumer that took the update."""
    lines, out, run, fenced = (text or '').split('\n'), [], [], False

    def flush():
        if run:
            joined = '\n'.join(run)
            out.append(_CODE_SPAN_OR_WRAPPED_RE.sub(
                lambda m: re.sub(r'[^\n]', ' ', m.group(0))
                if '\n' in m.group(0) else m.group(0), joined))
            run.clear()
    for line in lines:
        if line.lstrip().startswith('```'):
            flush()
            fenced = not fenced
            out.append(line)
        elif fenced:
            out.append(line)
        else:
            run.append(line)
    flush()
    return '\n'.join(out)


# A line that starts a new unit of its own, never the continuation of the
# paragraph above it: a heading, a table row, a list item.
_UNIT_START_RE = re.compile(r'\s*(?:#|\||[-*+] |\d+[.)] )')
_UNIT_ALONE_RE = re.compile(r'\s*(?:#|\|)')


def paragraphs(text):
    """[(first line number, joined text, offset of each line in it)] -- the
    prose of `text` one paragraph at a time, its wrapped lines joined with a
    space, so a check that reads a unit at a time sees a quotation, a code
    span, an expansion or a name that a line break splits. Fenced blocks and
    blockquotes are left out (the scan skips both); headings, table rows,
    list items and each line of YAML front matter start a unit of their own.

    A blockquote is somebody else's words, quoted verbatim: a document
    cannot gloss an acronym inside one without altering the quote, and
    shouting inside one is the quoted person's emphasis (precedent-
    individual's name-the-branch practice quotes an all-caps message, and
    PLEASE, DO and LIKE were reported as unglossed acronyms).

    Found 2026-11-20: a consumer quoted Morgan's "the MS WORD version ONLY"
    with the line break inside the quotation, and a line-at-a-time scan
    never saw the quotation, so MS was refused and a Produce stopped. A
    line-at-a-time read gets every wrapped construct wrong the same way;
    joining the paragraph fixes the family, not the one case."""
    units, cur, fenced, front = [], None, False, False
    for i, line in enumerate((text or '').split('\n'), 1):
        if line.strip() == '---' and (i == 1 or front):
            # YAML front matter: every line is a field of its own.
            front, cur = i == 1, None
            continue
        if front:
            units.append((i, line, [0]))
            continue
        if line.lstrip().startswith('```'):
            fenced, cur = not fenced, None
            continue
        if fenced or not line.strip() or line.lstrip().startswith('>'):
            cur = None
            continue
        if cur is None or _UNIT_START_RE.match(line):
            cur = [i, line, [0]]
            units.append(cur)
            if _UNIT_ALONE_RE.match(line):
                # A heading or a table row never runs on into the next line.
                cur = None
        else:
            cur[2].append(len(cur[1]) + 1)
            cur[1] += ' ' + line.strip()
    return [tuple(u) for u in units]


def scan_unglossed(text, known, path=None):
    """[(lineno, TOKEN)] — every ALL-CAPS token in `text` that is not a
    known acronym, not glossed inline as `LONG FORM (TOK)`, not a filename
    stem, and not the document's own name.

    THE ONE DETECTOR. tools/precedent_check.py's `acronyms-glossary` check
    used to carry its own copy of this loop, under a docstring promising
    "one detector, two callers" — and then drifted from it exactly as that
    docstring said it must not: two filters added here (filename stems,
    a document naming itself) fixed doc_lint's report and left the
    enforced check still failing on `LEDGER.md`. Both callers now go
    through this function, so a filter added here reaches the gate."""
    doc_name = pathlib.PurePath(path).stem.upper() if path else None
    # HTML comments are guidance to whoever edits the file, never content
    # the document asserts, and no reader ever sees them rendered -- so an
    # ALL-CAPS word used for emphasis inside one ("use this LOADER variant
    # for a fresh install", in templates/AGENTS.md.loader.template) is not
    # an acronym anybody can gloss. Blanked rather than removed so line
    # numbers still point at the right line.
    text = HTML_COMMENT_RE.sub(lambda m: '\n' * m.group(0).count('\n'), text or '')
    text = blank_wrapped_code_spans(text)
    out, seen = [], set()
    for first, line, starts in paragraphs(text):
        clean = _decontent(line)
        shouted = [r.span() for r in SHOUTED_RUN_RE.finditer(clean)]
        # A date or time format (YYYY-MM-DD): see DATE_FORMAT_RE.
        shouted += [r.span() for r in DATE_FORMAT_RE.finditer(clean)]
        for q in QUOTATION_RE.finditer(clean):
            shouted += [(q.start() + r.start(), q.start() + r.end())
                        for r in QUOTED_SHOUT_RE.finditer(q.group(0))]
            # A quoted sentence -- five words or more, at least two of them
            # ordinary lowercase words -- is a person's words, verbatim, and
            # cannot gloss an acronym without altering them, as a blockquote
            # cannot. A short quoted term ("API key") and a quoted Title-Case
            # title are still scanned. Found 2026-12-07: a quoted "... outside
            # of AWS" in an open item was refused.
            said = q.group(0).strip('"“”').split()
            if len(said) >= 5 and sum(w.islower() for w in said) >= 2:
                shouted.append(q.span())
        for m in ACRONYM_RE.finditer(clean):
            tok = m.group(1)
            if tok in known or tok in seen:
                continue
            if any(a <= m.start() and m.end() <= b for a, b in shouted):
                # Three or more ALL-CAPS words in a row, spaces between: a
                # person shouting a phrase, not an initialism. Morgan writes
                # in capitals for emphasis, and practices quote him inline;
                # reach-or-ask's Story quoted "... IT IS A HUGE TOKEN ORDEAL
                # ..." and ORDEAL was refused, so the quote had to be cut
                # (2026-10-17). Spaces only, so a list like "API, CLI and
                # SDK" is still scanned.
                continue
            if tok == doc_name:
                # A document naming itself in its own title (SETUP.md's
                # "# SETUP — guided install"). Not an acronym, and the one
                # person who cannot fix it is the person editing that file.
                continue
            if looks_like_a_word(tok):
                # An English word this repo shouts for emphasis, not an
                # initialism. Decided from the corpus, not a wordlist --
                # see looks_like_a_word().
                continue
            if looks_like_roman_numeral(tok):
                # "Part II" -- numbering notation, not an acronym. See
                # looks_like_roman_numeral()'s own comment for why this is
                # a grammar check and not a list of numerals.
                continue
            if looks_like_placeholder(tok):
                # "Please do XYZ" -- placeholder letters, not an acronym.
                # See looks_like_placeholder() for why this is a grammar.
                continue
            if looks_like_an_id(tok):
                # "GS69", "FF216" -- an item's code, not an acronym. See
                # looks_like_an_id().
                continue
            if starts_a_proper_name(clean, m.start(), m.end()):
                # "the ATCO Pest Control video" -- a proper name, which
                # needs no definition. See starts_a_proper_name().
                continue
            if FILENAME_STEM_RE.match(clean, m.end()):
                # An ALL-CAPS filename stem is a file reference, not an
                # acronym: LEDGER.md, MAP.md, TODO.md, AGENTS.md. This
                # repo's own report was 101 "unglossed acronyms", of which
                # the largest group was file names split at the dot.
                # Glossing "LEDGER" is not a thing anyone can do; the
                # reference is already covered by the unlinked-reference
                # check.
                continue
            # Glossed right here — covers THIS use, and every later bare
            # use in the same document. Recording `seen` only on the
            # violation branch (the bug this replaces) meant a correctly
            # glossed first use never protected a second, later mention.
            seen.add(tok)
            if f'({tok})' in clean:
                continue
            if expanded_after(tok, clean, m.end()):
                continue
            out.append((first + bisect.bisect_right(starts, m.start()) - 1,
                        tok))
    return out


# "BP [BestPractice]" or "BP (BestPractice)": the expansion right after the
# acronym, its words' capitals spelling the acronym's letters in order, so
# "BP (see below)" is never taken for one. The check knew only the other
# order, "BestPractice (BP)", and a quotation that glossed the acronym this
# way failed a Produce (2026-11-01); quoted words keep their form, so the
# check has to read them as they are.  (practice: acronyms-glossary)
_TRAILING_EXPANSION_RE = re.compile(r'\s*[(\[]([^)\]\n]{2,80})[)\]]')


def expanded_after(tok, line, pos):
    m = _TRAILING_EXPANSION_RE.match(line, pos)
    if not m:
        return False
    caps = ''.join(c for w in re.findall(r"[A-Za-z][A-Za-z']*", m.group(1))
                   for c in (w[0].upper() + ''.join(x for x in w[1:] if x.isupper())))
    letters = [c for c in tok if c.isalpha()]
    it = iter(caps)
    return bool(letters) and all(c in it for c in letters) and caps[:1] == letters[0]


def _decontent(line):
    """Strip code spans, self-referential link labels, and link/URL targets so
    acronyms inside them aren't scanned. A self-referential link -- label
    identical to its own target, e.g. `[docs-team/BUSINESS-MODEL-CONCEPTS.md]
    (docs-team/BUSINESS-MODEL-CONCEPTS.md)`, the convention this repo's own
    doc-references-are-links practice produces -- is dropped whole; a
    hyphenated filename used this way (BUSINESS-MODEL-CONCEPTS.md) otherwise
    split into spurious ALL-CAPS fragments (MODEL) at every hyphen, since the
    old version stripped only the `](target)` half and left the repeated
    filename as scannable label text. A descriptive label that DIFFERS from
    its target (`[the ZQX report](file.md)`) still isn't self-referential, so
    its acronym is still caught."""
    line = re.sub(r'`[^`]*`', ' ', line)
    line = re.sub(r'\[([^\]]*)\]\(\1\)', ' ', line)
    line = re.sub(r'\]\([^)]*\)', '] ', line)
    line = re.sub(r'https?://\S+', ' ', line)
    return line


# ---- unsourced-quantity check (OPT-IN; docs-track-models extension) ----
# practice: docs-track-models
# Every quantity in a document should be generated by code, cited to an
# external source, or explicitly marked as an unsourced estimate. In any
# mature repo the bulk of the corpus predates that discipline -- MEASURE
# BEFORE GATING: in the origin repo, ~91% of quantity tokens were
# unexplained, so a repo-wide gate would fail forever and be switched off
# within a day. It is therefore OPT-IN per document: a document places
# <!--numbers:gated--> alone on a line and is then held to the rule. New
# outward-facing work opts in at birth; the legacy corpus is a report
# (--numbers-report), not a gate.
#
# Exemptions inside a gated document:
#   * inside a generated block, either marker style (generated -- best;
#     tools/generated_blocks.py says what counts as one)
#   * a line carrying an http(s) citation      (externally sourced)
#   * <!--rom--> on the line                   (declared unsourced estimate)
NUM_UNIT = (r"(?:m|km|mi|nmi|ft|kt|mph|kg|lb|MW|kW|kWh|MJ|kJ|h|hr|min|%|L|gal)")
QTY_RE = re.compile(r"(?<![\w.])(?:[≈~]\s?)?\d[\d,]*(?:\.\d+)?\s?(?:" + NUM_UNIT
                    + r")(?![\w/])|\$\s?\d[\d,]*(?:\.\d+)?[MBk]?")
GATE_MARKER = "<!--numbers:gated-->"


def opts_in(text):
    """True only if the gate marker is ALONE on its own line. Matching the
    bare string anywhere is wrong: a document that merely MENTIONS the marker
    -- a runbook, a task list, this file -- would opt itself in and then fail
    on every quantity it discusses. (That is exactly what happened on the
    first run, on the repo's task file, from the note announcing the check.)"""
    return any(l.strip() == GATE_MARKER for l in text.splitlines())


# A citing URL must actually cite the quantity, not merely share its line --
# a whole-line exemption let an unrelated URL anywhere on the line (a footer
# link, an unrelated reference) exempt a number nowhere near it. Require
# nothing but filler punctuation/whitespace (and an optional markdown link's
# own brackets) between the quantity and the URL that cites it, in EITHER
# direction: "500 mph (https://...)", "500 mph -- https://...", "[500
# mph](url)" all qualify; "500 mph, unrelated link: https://..." does not,
# because "unrelated link:" is content, not filler.
FILLER_RE = re.compile(r"^[\s,;:()\[\]—–-]*$")
URL_RE = re.compile(r"https?://\S+")


def _cited_by_nearby_url(line, qty_start, qty_end, urls):
    for u_start, u_end in urls:
        if u_end <= qty_start and FILLER_RE.match(line[u_end:qty_start]):
            return True
        if qty_end <= u_start and FILLER_RE.match(line[qty_end:u_start]):
            return True
    return False


def check_quantities(text):
    """[(line_no, quantity)] for quantities that are neither generated, cited,
    nor <!--rom-->-marked. Only meaningful for a document that opts in."""
    out = []
    outside = generated_blocks.blank(text)
    for i, line in enumerate(outside.splitlines(), 1):
        if "<!--rom-->" in line:
            continue
        urls = [m.span() for m in URL_RE.finditer(line)]
        for m in QTY_RE.finditer(line):
            if urls and _cited_by_nearby_url(line, m.start(), m.end(), urls):
                continue
            out.append((i, m.group(0).strip()))
    return out



def tracked_md():
    return _git(['ls-files', '*.md'], cwd=ROOT).split()

def merge_base():
    ref = f'origin/{default_branch()}'
    return _git(['merge-base', 'HEAD', ref], cwd=ROOT) or ref

def changed_md():
    base = merge_base()
    committed = _git(['diff', '--name-only', '--diff-filter=d', base, '--', '*.md'], cwd=ROOT).split()
    worktree = _git(['diff', '--name-only', '--diff-filter=d', '--', '*.md'], cwd=ROOT).split()
    return sorted(set(committed) | set(worktree))

ALL_LINES = object()   # sentinel: every line of the file is this change's
                       # (a distinct object -- None would collide with
                       # "absent from the diff", i.e. untouched)

def touched_lines(base):
    """{path: set(lineno)} -- the lines the change since `base` ADDED or
    rewrote in each markdown file (working tree included, renames
    followed); an untracked file maps to ALL_LINES.

    "Gate on what you touched" is a rule about lines, not files. A rename
    or a link repoint touches a file without touching the finding on line
    400 that was there before the change, and a mass move -- eighty files
    renamed, five hundred links repointed in one commit (2026-09-17, a
    repository reshaping itself along product boundaries) -- surfaced the
    whole legacy backlog of those files as gate failures: tildes, residue
    and dangling links that nobody in that change had written. A gate that
    fails on what a change did not do teaches people to bypass it. So a
    finding on a line the diff did not touch is reported as pre-existing
    and does not fail the gate; `--all` still reports the backlog in full,
    and an explicit path argument still gates the whole file.

    Each touched line maps to the text the hunk REMOVED (its pre-image),
    so a caller can ask whether a finding on the new line was already
    present on the old one -- a link repointed inside a sentence that
    carried a `[verify]` before the change did not add the `[verify]`.
    Returns {path: {lineno: removed_text}}; an untracked file maps to
    ALL_LINES."""
    touched, cur, hunk_lines, removed = {}, None, [], []

    def close_hunk():
        if cur is not None and hunk_lines:
            text = '\n'.join(removed)
            for ln in hunk_lines:
                touched[cur][ln] = text

    for line in _git(['diff', '-M', '-U0', base, '--', '*.md'], cwd=ROOT).splitlines():
        if line.startswith('+++ '):
            close_hunk(); hunk_lines, removed = [], []
            p = line[4:]
            cur = None if p == '/dev/null' else (p[2:] if p.startswith('b/') else p)
            if cur is not None:
                touched.setdefault(cur, {})
        elif line.startswith('@@') and cur is not None:
            close_hunk(); hunk_lines, removed = [], []
            m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', line)
            if m:
                start = int(m.group(1))
                n = 1 if m.group(2) is None else int(m.group(2))
                hunk_lines = list(range(start, start + n))
        elif line.startswith('-') and not line.startswith('---') and cur is not None:
            removed.append(line[1:])
    close_hunk()
    for p in _git(['ls-files', '--others', '--exclude-standard', '--', '*.md'], cwd=ROOT).split():
        touched[p] = ALL_LINES
    return touched

def iter_prose_lines(path):
    """Yield (lineno, text) for lines outside fenced code blocks."""
    incode = False
    for i, line in enumerate((ROOT / path).read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
        if line.lstrip().startswith('```'):
            incode = not incode
            continue
        if not incode:
            yield i, line

# NOT named HEADING_RE: line 189 already defines one, for anchor
# resolution, and redefining it here silently broke every anchor check
# in the harness the moment this was added (2026-09-06). A module-level
# name is a shared namespace; the second definition simply wins.
HEADING_LEVEL_RE = re.compile(r'^(#{1,6})\s+\S')


def scan_heading_skips(path):
    """[(lineno, from_level, to_level, text)] for every heading that jumps
    more than one level deeper than the heading before it.

    One detector, two callers -- this function and precedent_check.py's
    `heading-outline` gate -- the same discipline scan_unglossed() follows,
    for the same reason: the warning and the gate drifting apart is how a
    check stops meaning anything.

    WHAT THIS DELIBERATELY DOES NOT CHECK, measured rather than assumed.
    "The first heading is an H1" is not a rule here: 80 of this repo's 153
    tracked markdown files open at `##`, so it is not the convention and
    encoding it would be inventing one. "Siblings share a rank" is not
    mechanically decidable either -- a section legitimately nests deeper
    than the one before it. What IS decidable, and is the whole defect
    worth catching, is the skip: `##` followed by `####` has no `###` to
    belong to, so the outline it renders is wrong in any table of contents
    that reads it, and no reader can tell which level was meant."""
    out = []
    prev = None
    for i, line in iter_prose_lines(path):
        m = HEADING_LEVEL_RE.match(line)
        if not m:
            continue
        level = len(m.group(1))
        if prev is not None and level > prev + 1:
            out.append((i, prev, level, line.strip()[:80]))
        prev = level
    return out


def iter_prose_paragraphs(path):
    """Yield (start_lineno, paragraph_text) for each blank-line-delimited
    span of prose lines outside fenced code blocks. GFM strikethrough (a
    tilde span) can open on one line and close on a LATER line within the
    same paragraph -- GitHub renders the whole span as one <del>, but
    testing renders_del() one line at a time never sees it, since neither
    half alone contains a matching pair of tildes. This is what lets
    check_file() additionally test a whole paragraph at once, which is what
    actually matches how the renderer sees the document."""
    incode = False
    para_lines, para_start = [], None
    for i, line in enumerate((ROOT / path).read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
        if line.lstrip().startswith('```'):
            incode = not incode
            if para_lines:
                yield para_start, '\n'.join(para_lines)
                para_lines, para_start = [], None
            continue
        if incode:
            continue
        if line.strip() == '':
            if para_lines:
                yield para_start, '\n'.join(para_lines)
                para_lines, para_start = [], None
            continue
        if para_start is None:
            para_start = i
        para_lines.append(line)
    if para_lines:
        yield para_start, '\n'.join(para_lines)

def check_frontmatter(path):
    """Real-YAML frontmatter check, folded into the light pass rather than
    left deep-only (practice: two-check-levels, Install section: "JSON/YAML
    syntax ... folds into the light name rather than inventing a third
    gate"). Whole-file, not line-scoped -- a bad fence is a property of the
    frontmatter block, not of any one line inside it -- so it gates on the
    file being in scope, the same way check_findability does. None if
    PyYAML is not installed (skipped with a notice, same as the
    strikethrough check when cmark-gfm is missing) or the frontmatter is
    valid; the parser itself is frontmatter_yaml.py, shared with
    verify_harness.py's own copy of this check so the two never drift."""
    text = (ROOT / path).read_text(encoding='utf-8', errors='ignore')
    return frontmatter_yaml.frontmatter_yaml_error(text)


def check_index_clause(path):
    """-> why a practice file's index_clause is refused, or None.

    build_views.py refuses an on-demand practice's index_clause over its
    INDEX_CLAUSE_MAX when the clause was written or changed in this repo,
    but only when somebody runs it, and in a practice set that is the
    Debut's full check. A clause written too long was committed, pushed and
    landed, then refused at the Debut, more than once
    (2026-10-02, name-the-branch at 92 characters). This asks the
    builder's own question, through its own function, at the commit the
    clause is written in -- the doc-lint gate runs this light pass on every
    commit, and the quick push check runs it again. A clause nobody touched
    is left alone, exactly as the builder leaves it (practice:
    gates-fail-fast)."""
    parts = pathlib.PurePath(path).parts
    if 'practices' not in parts or not str(path).endswith('.md'):
        return None
    try:
        import build_views as _bv
        import split_practices as _sp
        fm, sections = _sp._read_practice_file(ROOT / path)
        over = _bv.over_long_index_clauses([(fm, sections, ROOT / path)], ROOT)
    except Exception:                                        # noqa: BLE001
        return None
    if not over:
        return None
    return (f"index_clause is {over[0][1]} characters, over the "
            f"{_bv.INDEX_CLAUSE_MAX}-character limit -- shorten it here; the "
            f"views build refuses it, and in a practice set that is the Debut")


# An open item that is really a fix in another repository (practice:
# todo-is-a-handoff, 2026-10-06). In one consumer four items sat for one to
# two weeks reading "blocked on push access to X" or "needs a change in the
# engine", each an hour's fix the session that filed it could have opened as
# a pull request upstream. Such an item may stay open only to wait on that
# pull request, so it has to link one.
UPSTREAM_LINK_RE = re.compile(r'github\.com/[\w.-]+/[\w.-]+/(?:pull|issues)/\d+')
# ...or a Prompt Please saved in the item for the person to take upstream
# when it suits them (Morgan, 2026-10-08: "sometimes it's urgent ... they can
# fix it BUT they also must do a prompt please so the user can easily bring
# it upstream at his convenience later"): a heading naming it, then a fence.
UPSTREAM_PROMPT_RE = re.compile(
    r'^#{2,4}[ \t]+Prompt Please\b[^\n]*\n(?:(?!^#{1,4}[ \t]).*\n)*?^(?:```|~~~)',
    re.M | re.I)


def upstream_handoff(text):
    """True when an open item hands its upstream fix over: it links the pull
    request or issue, or it carries a Prompt Please section with the
    paste-ready block in a fence."""
    return bool(UPSTREAM_LINK_RE.search(text) or UPSTREAM_PROMPT_RE.search(text))
UPSTREAM_FIX_TOOL = 'python3 tools/upstream_fix.py'
_HANDOFF_PATH_RE = re.compile(r'(?<![\w./-])(todo/todo-[\w.-]+\.md)\b')


def handoff_reference_holds(root, detail, names=()):
    """True when `detail`, the record of a fix owed upstream, points at a
    handover a session with READ access alone can make: a link to the pull
    request or issue, or the repo-relative path of an open todo/ item that
    hands the fix over (upstream_handoff) and names each of `names`.

    THE ONE ANSWER for every gate that records a fix owed upstream
    (upstream_edits.py, the kept-divergence block verdicts,
    precedent_check's upstream-fix). WHY (2026-12-02, a consumer and its
    coordinator): upstream-fix took a saved Prompt Please, while the other
    two took only a URL. A session that can read BestPractice but not
    write to it could satisfy one gate and not the others, so sessions
    reached for a push to BestPractice and were refused. A practice set
    that is publicly readable needs no write access to be proposed to."""
    detail = str(detail or '')
    if re.search(r'https?://\S+', detail):
        return True
    root = pathlib.Path(root)
    for rel in _HANDOFF_PATH_RE.findall(detail):
        try:
            text = (root / rel).read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        st = re.search(r'^status:[ \t]*["\']?([\w-]+)', text, re.M)
        if (st.group(1) if st else 'open') != 'open' or not upstream_handoff(text):
            continue
        if all(n in text for n in names):
            return True
    return False
# The provenance sentence tools/todo_migrate.py writes into every item it
# migrated. It names a vendored tool and says nothing about a fix: measured
# 2026-10-06 in a consumer, it alone made 180 of its open items read as
# upstream fixes.
_MIGRATION_STAMP_RE = re.compile(
    r'migrated from TODO\.md by tools/todo_migrate\.py\.?', re.I)


_LINK_TARGET_RE = re.compile(r'\]\([^)\s]*(?:\s+"[^"]*")?\)')
# A fenced block, then an inline code span: the two places a command is
# written down to be run.
_CODE_FENCE_RE = re.compile(r'^([ \t]*)(`{3,}|~{3,})[^\n]*\n.*?^\1\2[ \t]*$',
                            re.M | re.S)
_CODE_SPAN_RE = re.compile(r'(`+)(?!`)(.+?)(?<!`)\1(?!`)', re.S)
# The program argument of an interpreter: `python3 tools/x.py`, `bash
# tools/bootstrap.sh`, `/usr/bin/env python3 -I ../Engine/tools/y.py`.
# Only that one argument -- a path passed later on the same line is a file
# the command reads or changes, and still counts as named.
_RUN_PROGRAM_RE = re.compile(
    r'(?<![\w.-])((?:[\w./-]*/)?(?:python(?:3(?:\.\d+)?)?|bash|sh|php|node))'
    r'((?:[ \t]+-[\w-]+)*)[ \t]+(?![-"\'`])[^\s`\'"]+')


def _drop_run_programs(text):
    """`text` with every interpreter's program argument removed from its
    code spans and fenced blocks, so running a vendored tool is not read as
    naming it. The program is replaced by a placeholder, never dropped, so
    the second pass over a fence's text finds the same argument again
    rather than taking the next flag's value for a program."""
    def strip(chunk):
        return _RUN_PROGRAM_RE.sub(lambda m: m.group(1) + m.group(2) + ' PROGRAM',
                                   chunk)
    text = _CODE_FENCE_RE.sub(lambda m: strip(m.group(0)), text)
    return _CODE_SPAN_RE.sub(lambda m: strip(m.group(0)), text)


def check_upstream_item(path, root=None):
    """-> why an open item about an upstream fix is refused, or None.

    Fires on a `todo/todo-*.md` whose frontmatter `status` is open (missing
    counts as open, as build_todo_index.py reads it), with no github.com
    pull-request or issue link, when (a) its text names a path this repo
    vendors, or (b) its stated reason -- the `blocked_on` or `waiting_on`
    field -- names a repository it takes a source from. What is vendored,
    and from where, is precedent_engine_freshness's vendored_entries() and
    source_mentions(), never a list of its own.

    A path counts in the body only where the text names it, never as a
    link's address alone: a link to a vendored file is reading.

    Deliberately no keywords: "vendor" and "access" matched real outside
    blockers in a consumer (a vendor's quote, access to a website). And
    repository names count only in the stated reason, because in the body
    they are mostly links to upstream reading (two of the three body hits in
    the same consumer were a pointer to an upstream file).

    Running a vendored tool is using it, the same way a link's address is
    reading it: a path that is the program argument of an interpreter
    (python, python3, bash, sh, php, node) inside a code span or a fenced
    block does not count (2026-10-08: a consumer's item that said to run
    `python3 tools/open_failures.py --file ...` was refused, and had to link
    the tool instead of writing the command). The same path in prose, in a
    link's text, or as a later argument of the command still counts.

    Two more readings that are not the subject (2026-10-10, a consumer's
    Update Vendors): a fenced block is quoted material -- a check's verbatim
    output names its own script -- so nothing inside a fence counts; and an
    item whose stated reason names its blocker, and that blocker is no
    repository a source comes from (waiting_on: the person), says what it
    waits on, so a vendored path in its body does not make it an upstream
    fix. The consumer's item asked whether the person grandfathers three
    commits, quoted the check's output, and was refused for it."""
    root = pathlib.Path(root or ROOT)
    p = pathlib.PurePosixPath(str(path))
    if p.parent.name != 'todo' or not (p.name.startswith('todo-') and p.suffix == '.md'):
        return None
    text = (root / path).read_text(encoding='utf-8', errors='ignore')
    fm = re.match(r'---\n(.*?)\n---', text, re.S)
    head = fm.group(1) if fm else ''
    status = re.search(r'^status:[ \t]*["\']?([\w-]+)', head, re.M)
    if (status.group(1) if status else 'open') != 'open' or upstream_handoff(text):
        return None
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_engine_freshness as _pef
        entries = _pef.vendored_entries(root)
        names = _pef.source_mentions(root)
    except Exception:                                        # noqa: BLE001
        return None
    # A link's address is reading, not the thing being fixed: an item that
    # links the vendored install runbook to say "follow this" is not
    # waiting on a change to it (a consumer's check-in item, 2026-10-07,
    # refused for a one-line note until it linked an unrelated pull
    # request). Only the address goes; the link's own text still counts,
    # so "[tools/doc_lint.py](...) misreads a fence" is still caught.
    reason = ' '.join(v.strip().strip('"\'') for v in re.findall(
        r'^(?:blocked_on|waiting_on):(.*)$', head, re.M))
    reason = re.sub(r'\b(?:null|none|~)\b', '', reason, flags=re.I).strip()
    if reason and not any(re.search(r'(?<![\w.-])' + re.escape(n) + r'(?![\w-])',
                                    reason, re.I) for n in names):
        return None
    body = _CODE_FENCE_RE.sub('', _drop_run_programs(
        _LINK_TARGET_RE.sub('](', _MIGRATION_STAMP_RE.sub('', text))))
    lead = r'(?:(?<=\.\./)|(?<![\w./-]))'
    named = None
    for e in entries:
        local = e['local']
        tail = r'/[^\s)`\'"\]>]*' if local.endswith('/') else r'(?![\w-])'
        m = re.search(lead + re.escape(local.rstrip('/')) + tail, body)
        if m:
            named = m.group(0).rstrip('.,;:')
            break
    if named is None:
        named = next((n for n in names if re.search(
            r'(?<![\w.-])' + re.escape(n) + r'(?![\w-])', reason, re.I)), None)
        if named is None:
            return None
    target = named if _pef.origin_of(root, named) else 'PATH'
    return (f"open, about a fix in another repository ({named}), and links no "
            f"pull request or issue -- fix it upstream now: request access if "
            f"needed, open the PR, link it here (`{UPSTREAM_FIX_TOOL} {target}` "
            f"sets it up); or, when it cannot wait, keep the local fix and save "
            f"the upstream one here as a `## Prompt Please` section with the "
            f"paste-ready block in a fence")


# An open item nobody said was blocked (practice: todo-is-a-handoff,
# 2026-10-12). In a downstream engineering repo a session wrote a spec whose
# "What Is Not Yet Settled" list and an unchecked box queued checks a few web
# searches would have finished -- the edition of a standard, a material's
# strength, a clearance. The rule already said "if this session could finish
# it, do it", but nothing made a session notice that an unsettled list in a
# deliverable, or a `- [ ]`, IS an open item. When the person said "do the
# checks", the searches turned up two facts that killed the design, in
# minutes. So every open item a change adds has to say what it waits on.
#
# The vocabulary below is the engine's default; a consumer's host shim may
# set any of these OPEN_* names to its own (practice: engine-plus-host-shims).
#
# A heading (level two or deeper; a level-one heading is a title) that
# STARTS with one of these -- after an optional "What is", "The" or "Still"
# -- opens an open list: the list items under it, down to the next heading
# of the same or a higher level, are open items. Anchored at the start
# because measured against this repo, a loose match took practice titles
# like "A TODO is a handoff" for lists of open work.
OPEN_LIST_HEADINGS = [
    r'open (?:questions?|items?|issues?|points?|work)',
    r'not yet', r'unsettled', r'unresolved', r'outstanding', r'pending',
    r'to ?-?do', r'todos?', r'next steps?', r'follow[ -]?ups?',
    r'still to (?:do|check|decide|settle)', r'remaining work',
]
# The reasons that make an item a handoff rather than a deferral: the word
# a writer puts first, and the words that read as the same thing. A fix in
# another repository is not one, and neither is access the session can ask
# for -- the practice's own Rule; so `access` means access asked for and
# refused, or that no request can get.
OPEN_ITEM_REASONS = {
    'decision': ['decision', 'approval', 'sign-off', 'signoff', 'choice'],
    'purchase': ['purchase', 'money', 'budget', 'funding', 'spend', 'order'],
    'access': ['access'],
    'test': ['test', 'physical test', 'measurement', 'measure', 'prototype',
             'hardware', 'lab'],
    'external': ['external', 'reply', 'response', 'third party', 'party'],
    'pr': ['pr', 'pull request'],
    'out-of-scope': ['out of scope', 'out-of-scope'],
}
# The directory a repo keeps one file per open item in; None for none.
OPEN_ITEM_DIR = 'todo'
# The `batch` of items an unattended job files (tools/open_failures.py): the
# job could not do the work, which is the handoff the rule asks for.
OPEN_ITEM_JOB_BATCHES = ('failures',)
# Marks boxes that are a form or a runbook's steps, not open work: on an
# item's line it exempts that item, on a line of its own the document.
OPEN_ITEM_EXEMPT = '<!--checklist-->'
# Trees whose boxes are forms for someone else to fill: issue and pull
# request templates, and the templates a consumer installs.
OPEN_ITEM_SKIP_PREFIXES = ('.github/', 'templates/')

_OPEN_MARKER_RE = re.compile(
    r'\b(needs|blocked[ _-]on|waiting[ _-]on|out[ _-]of[ _-]scope)[ \t]*:[ \t]*(.*)',
    re.I | re.S)
_BOX_RE = re.compile(r'^\s*(?:[-*+]|\d{1,9}[.)])\s+\[ \]\s+(?P<text>\S.*)$')
_DONE_BOX_RE = re.compile(r'^\s*(?:[-*+]|\d{1,9}[.)])\s+\[[xX]\]')
_LIST_RE = re.compile(r'^ {0,3}(?:[-*+]|\d{1,9}[.)])\s+(?P<text>\S.*)$')
_ANY_LIST_RE = re.compile(r'^\s*(?:[-*+]|\d{1,9}[.)])\s')
_ATX_RE = re.compile(r'^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$')
_PR_LINK_RE = re.compile(r'github\.com/[\w.-]+/[\w.-]+/(?:pull|issues)/\d+')
OPEN_ITEM_HOWTO = (
    'could this session do it now? If yes, do it and take the line out; if '
    'not, write what it needs at the end of the item, as `(needs: decision '
    '-- who decides)`, or purchase, access (refused), test, external (who), '
    'pr (the link), out of scope (why). A fix in another repository, or '
    'access you can request, is not a reason')


def _heading_opens_list(text):
    words = '|'.join(OPEN_LIST_HEADINGS)
    return bool(re.match(r'[*_\s]*(?:\d+[.)]\s*)?(?:what(?:\'s|\s+is|\s+are|'
                         r'\s+remains?)?\s+|the\s+|still\s+)?(?:' + words
                         + r')(?![\w-])', text, re.I))


def open_item_reason(item):
    """-> None when `item` (the item's text, continuation lines joined)
    names what blocks it in a form a check can read, else why not."""
    m = _OPEN_MARKER_RE.search(item)
    if not m:
        return 'names nothing it waits on'
    if re.match(r'out[ _-]of[ _-]scope', m.group(1), re.I):
        cat, rest = 'out-of-scope', m.group(2)
    else:
        reason = re.sub(r'^(?:an?|the)\s+', '', m.group(2).strip(), flags=re.I)
        cat = rest = None
        for name, words in OPEN_ITEM_REASONS.items():
            for w in sorted(words, key=len, reverse=True):
                hit = re.match(re.escape(w) + r'(?![\w-])', reason, re.I)
                if hit:
                    cat, rest = name, reason[hit.end():]
                    break
            if cat:
                break
        if cat is None:
            said = re.split(r'[)\n]', m.group(2).strip())[0][:60]
            return f'"{said}" is not a reason this session cannot do it'
    if cat == 'pr':
        return None if _PR_LINK_RE.search(item) else 'names a pull request and links none'
    detail = re.sub(r'[\s)\].:;,—–-]+', ' ', rest).strip()
    if len(re.findall(r'\w', detail)) < 3:
        return f'says {cat} but not whose or which'
    return None


def check_open_items(path, root=None):
    """-> [(lineno, why)] for each open item in `path` that does not say
    what blocks it (practice: todo-is-a-handoff).

    An open item is an unchecked box (`- [ ]`), a top-level list item under
    a heading OPEN_LIST_HEADINGS matches ("What Is Not Yet Settled", "Open
    questions", "Next steps"), or, in OPEN_ITEM_DIR, an item file whose
    status is open. A list item passes when its text carries `needs:`,
    `blocked on:` or `waiting on:` followed by one of OPEN_ITEM_REASONS and
    a few words naming whose or which (a `pr` reason needs the link
    instead), or `out of scope:` and why. An item file passes when its
    `blocked_on` or `waiting_on` says something, or it is a decision, or its
    disposition is `ask` or `parked` -- the person's to raise or drop -- or
    it links the pull request or issue it waits on (upstream_handoff), or an
    unattended job filed it (OPEN_ITEM_JOB_BATCHES). Its
    body is the item's own working, so boxes there are not scanned.

    Line-attributed, so the commit gate fails only the items a change adds
    or rewrites (touched_lines); a moved item is not new. Skipped: fences
    and indented code, generated blocks, a generated file (`generated_by`
    in its frontmatter), a received practice file, a file under the
    repository's declared `content_paths` (is_content: the person's own
    to-do list or notes, whose boxes are theirs, not a session's queue),
    and anything marked OPEN_ITEM_EXEMPT."""
    root = pathlib.Path(root or ROOT)
    rel = str(path).replace('\\', '/')
    try:
        text = (root / path).read_text(encoding='utf-8', errors='ignore')
    except OSError:
        return []
    lines = text.split('\n')
    fm = re.match(r'---\n(.*?)\n---\n', text, re.S)
    head = fm.group(1) if fm else ''
    if (re.search(r'^generated_by:', head, re.M) or rel in _received()
            or rel.startswith(OPEN_ITEM_SKIP_PREFIXES)
            or is_content(rel, root)):
        return []
    p = pathlib.PurePosixPath(rel)
    if (OPEN_ITEM_DIR and str(p.parent) == OPEN_ITEM_DIR
            and p.name.startswith('todo-') and p.suffix == '.md'):
        def field(name):
            m = re.search(r'^' + name + r':[ \t]*(.*)$', head, re.M)
            v = (m.group(1) if m else '').strip().strip('"\'')
            return '' if v.lower() in ('', 'null', 'none', '~') else v
        if ((field('status') or 'open') != 'open' or field('blocked_on')
                or field('waiting_on') or field('kind') == 'decision'
                or field('disposition') in ('ask', 'parked')
                or field('batch') in OPEN_ITEM_JOB_BATCHES
                or upstream_handoff(text)):
            return []
        at = next((i for i, l in enumerate(lines, 1)
                   if re.match(r'(?:blocked_on|status):', l)), 1)
        return [(at, 'an open item that states no blocked_on or waiting_on -- '
                     + OPEN_ITEM_HOWTO)]
    if any(l.strip() == OPEN_ITEM_EXEMPT for l in lines):
        return []
    skip = [a or b for a, b in zip(generated_blocks.mask(lines),
                                   generated_blocks.code_mask(lines))]
    if fm:
        for k in range(fm.group(0).count('\n')):
            skip[k] = True
    out, open_level = [], None
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if skip[i]:
            i += 1
            continue
        h = _ATX_RE.match(line)
        if h:
            level = len(h.group(1))
            if level > 1 and _heading_opens_list(h.group(2)):
                open_level = level
            elif open_level is not None and level <= open_level:
                open_level = None
            i += 1
            continue
        box = _BOX_RE.match(line)
        listed = _LIST_RE.match(line) if open_level is not None else None
        if (box or listed) and not _DONE_BOX_RE.match(line):
            item, j = [line], i + 1
            while (j < n and lines[j].strip() and not skip[j]
                   and not _ANY_LIST_RE.match(lines[j]) and not _ATX_RE.match(lines[j])):
                item.append(lines[j])
                j += 1
            body = ' '.join(s.strip() for s in item)
            words = (box or listed).group('text')
            if OPEN_ITEM_EXEMPT not in body and not words.lstrip('*_').startswith('~~'):
                why = open_item_reason(body)
                if why:
                    out.append((i + 1, f'"{line.strip()[:60]}" {why} -- '
                                       f'{OPEN_ITEM_HOWTO}'))
            i = j
            continue
        i += 1
    return out


_RECEIVED = []


def _received():
    if not _RECEIVED:
        _RECEIVED.append(received_practice_files())
    return _RECEIVED[0]


def check_file(path, fix=False, known=None):
    strikes, unlinked, unglossed, targeted = [], [], [], []
    changed_lines = {}
    # No corpus_is_decisive() guard HERE, deliberately: this caller's output
    # is a WARNING and precedent_check.py's is a gate, and a guard that
    # suppresses the detector suppresses the controls that prove it works
    # (three of verify_harness.py's stated cases build tiny fixture repos
    # whose corpora are small by construction). The gate carries it.
    if (known is not None and path not in ACRONYM_SKIP_FILES
            and not is_content(path)):
        # One detector, shared with precedent_check.py's acronyms-glossary
        # gate — see scan_unglossed's docstring for the drift this closed.
        unglossed = scan_unglossed(
            (ROOT / path).read_text(encoding='utf-8', errors='ignore'),
            known, path)
    received = str(path).replace('\\', '/') in _received()
    shipped = str(path).replace('\\', '/').startswith(SHIPPED_PREFIXES)
    outward = is_declared_output(path)
    for i, line in iter_prose_lines(path):
        if HAVE_GFM and renders_del(line) and '~~' not in line:
            if fix:
                changed_lines[i] = line.replace('~', '≈')
            else:
                strikes.append((i, line.strip()[:100]))
        # unlinked refs: a `file.md` code span not immediately followed by ](
        for m in REF_RE.finditer(line):
            after = line[m.end():m.end()+2]
            if (after != '](' and is_file_reference(m.group(1)) and not received
                    and str(path).replace('\\', '/') not in UNLINKED_SKIP_FILES
                    and not (shipped and m.group(1) in READER_OWN_FILES)
                    and not (outward and m.group(1).lstrip('./').startswith(
                        PROCESS_PREFIXES))):
                unlinked.append((i, m.group(1)))
        # target= anchors: GitHub strips the attribute from rendered HTML (check 4);
        # code spans stripped first so documenting the rule doesn't trip it
        if TARGET_RE.search(re.sub(r'`[^`]*`', ' ', line)):
            targeted.append((i, line.strip()[:100]))
    if fix and changed_lines:
        lines = (ROOT / path).read_text(encoding='utf-8', errors='ignore').splitlines()
        for i, new in changed_lines.items():
            lines[i-1] = new
        (ROOT / path).write_text('\n'.join(lines) + '\n', encoding='utf-8')

    # A strikethrough span that only renders across a paragraph -- the loop
    # above tests one line at a time and never catches this, since neither
    # half of the span alone contains a matching tilde pair. Only meaningful
    # in report mode: --fix already handles the same-line case above, and a
    # cross-line span is not safe to auto-fix without knowing which physical
    # line owns the opening tilde and which owns the closing one.
    if HAVE_GFM and not fix:
        already = {ln for ln, _ in strikes}
        for start, para in iter_prose_paragraphs(path):
            if '~~' in para or start in already:
                continue
            if renders_del(para):
                strikes.append((start, para.splitlines()[0].strip()[:100]
                                + ' [strikethrough spans multiple lines]'))
    return strikes, unlinked, unglossed, targeted, len(changed_lines)


# ---- deliverable/record split (check 6; practice `deliverables-look-like-output`) ----
#
# A reader-facing document looks like its finished output; audit apparatus,
# decision provenance, verification bookkeeping, and history lore live in the
# paired record doc (*_diligence.md / *_record.md / *_decision.md), linked
# once. Origin: a flagship study in the first dependent repo accreted a
# claims-to-source table, a verification record, an unattributed "user
# decision", and menu-retirement lore -- the fourth recurrence of the same
# leak -- and the written rule alone had not held; the owner asked for the
# mechanical guard. Companion rule: an inclination to write a verify-later
# flag means GO VERIFY NOW; only an externally-blocked item may remain open,
# in the record's open tail.
RECORD_NAME_RE = re.compile(
    r"(_diligence|_record|_decision|_notes|_index|_ledger|README|TODO|MAP|"
    r"GLOSSARY|AGENTS|CLAUDE|PRACTICES|INSTALL|SETUP|METHOD|GIT|MOBILE)",
    re.I)
# `decisions` is here for the same reason `practices` and `spec` are: a dated
# decision record IS the apparatus this check routes things into, so linting
# one as a deliverable flags it for containing exactly its own subject matter.
# (practice: deliverables-look-like-output)
# `evals` joins them for a different reason worth stating: an eval fixture is
# not a document at all, it is a RECORD of what a model was shown. Its prompts
# quote the practice catalogue verbatim -- including the catalogue's own words
# about claims-to-source tables and verification records -- so a residue check
# reads the QUOTED text as this repo's own apparatus. Editing the quote to
# satisfy the check would change what the model was shown and invalidate the
# recorded answers beside it. Found 2026-09-07, merging one such eval: 40
# residue findings, every one of them inside quoted catalogue text.
RECORD_DIR_RE = re.compile(
    r"(^|/)(process|archive|sent|templates|deck|practices|spec|decisions|evals)(/|$)")
RESIDUE_PATTERNS = [
    (re.compile(r"\[verify\b", re.I),
     "verify-later flag -- verify now, or record the externally-blocked "
     "item in the record doc's open tail"),
    (re.compile(r"[\[(]\s*TBV\b", re.I), "verify-later flag -- same rule"),
    (re.compile(r"claims.to.source", re.I),
     "claims-to-source apparatus belongs in the record doc"),
    (re.compile(r"verification record", re.I),
     "verification bookkeeping belongs in the record doc"),
    (re.compile(r"\buser (decision|rule|direction)\b", re.I),
     "decision provenance belongs in the record doc, with the decider "
     "named"),
    (re.compile(r"retired from the (menu|table|study|set)", re.I),
     "history lore belongs in the record doc or version control"),
    # The same leaks written as prose rather than as a bracketed flag: each
    # of these reached a published page that the bracketed patterns above
    # passed (2026-10-01). (practice: deliverables-look-like-output)
    (re.compile(r"\b(?:from memory|as recalled)\b", re.I),
     "a figure recalled rather than sourced is a verify-later flag in prose "
     "-- verify now, or list it in the record doc's open tail"),
    (re.compile(r"\b(?:until|not yet) (?:checked|verified)\b", re.I),
     "verify-later flag in prose -- same rule"),
    (re.compile(r"\b(?:next|a later|a future) revision\b", re.I),
     "a note about the document's own future belongs in the record doc"),
    (re.compile(r"search.engine snippets?|egress.blocked", re.I),
     "how a figure was checked is verification bookkeeping; it belongs in "
     "the record doc"),
    # A document arguing with its own earlier versions, which the reader was
    # never shown: a "What changed" section, "version 0.6 asked ...",
    # "carried over from version 0.6", "this revision". All four reached a
    # published brief on 2026-11-17 and none of the patterns above matched.
    # (practices: docs-are-current-state, abstract-first)
    (re.compile(r"^#{1,6}\s.*\b(?:what(?:'s| has)? changed|"
                r"changes (?:from|since) (?:the )?(?:version|last|previous|earlier|prior)|"
                r"change ?log|revision history)\b", re.I),
     "a document's own change history belongs in the record doc or version "
     "control, never in a section of the document"),
    (re.compile(r"\b(?:carried over|condensed|unchanged|changed) from "
                r"(?:(?:the|an) )?(?:earlier|previous|prior|last) "
                r"(?:version|draft|revision|text)\b|"
                r"\b(?:carried over|condensed|unchanged|changed) from version \d|"
                r"\bversion \d+(?:\.\d+)+ (?:asked|said|scaled|sized|defined|"
                r"placed|cites?|cited|used|had|assumed|gave)\b", re.I),
     "comparing the document with an earlier version the reader has not "
     "seen -- state what is true now; the change goes in the record doc"),
    (re.compile(r"\b(?:this|the (?:current|present)) revision\b", re.I),
     "a note about the document's own revision belongs in the record doc"),
    (re.compile(r"\bopen tail\b|\bthe record carries\b", re.I),
     "pointing the reader at the record's apparatus -- the footer's one "
     "link to the record is enough"),
]


RECORD_MARKER = "<!--record-doc-->"


def is_record_doc(path):
    if (RECORD_NAME_RE.search(pathlib.Path(path).name)
            or RECORD_DIR_RE.search(str(path).replace("\\", "/"))):
        return True
    try:
        head = (ROOT / path).read_text(errors="ignore")[:2048]
    except OSError:
        return False
    return RECORD_MARKER in head


def is_declared_internal(path):
    """True when the repo has declared its reader-facing documents
    (precedent.json `output_paths`) and `path` is not one of them.

    The residue patterns are written for a deliverable. Run over a working
    document they misfire on the rules themselves: a voice rulebook's "don't
    reconstruct a quote from memory" reads as a recalled figure. A consumer
    whose generated rulebook prompt failed the landing check on exactly that
    line, though it had declared only README.md and GETTING_STARTED.md as
    published, is where this came from (2026-10-10). A repo that declares
    nothing keeps the old behaviour, where every non-record doc is judged.
    (practice: deliverables-look-like-output)"""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import title_case
    if not title_case.output_paths_declared(ROOT):
        return False
    return not title_case.is_outward(path, ROOT)


# A DOCUMENT FOR OUTSIDE READERS NEVER LINKS THE PROCESS (2026-10-30). The
# shared writing set's deliverables-carry-no-process refuses a link into
# process/ or practices/ from a declared output document, and this warned
# that the same path, left unlinked, "is not a link": a consumer moving onto
# declared exports carried a standing warning on every output path that
# named one. In a declared output document such a path stays unlinked.
PROCESS_PREFIXES = ('process/', 'practices/')


def is_declared_output(path):
    """True when precedent.json declares `output_paths` and `path` is one
    of them: a document an outside reader sees. False when title_case.py,
    which reads that declaration, is not beside this file: a consumer
    vendoring doc_lint alone keeps the warning, never a crash."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    try:
        import title_case
    except ImportError:
        return False
    if not title_case.output_paths_declared(ROOT):
        return False
    return bool(title_case.is_outward(path, ROOT))


CHANGE_HISTORY_WHY = ("a document's own change history belongs in the record "
                      "doc or version control, never in a section of the document")


def is_change_form(path):
    """True for a pull request form: GitHub's pull_request_template.md, or a
    file under a PULL_REQUEST_TEMPLATE directory. Its "What changed" heading
    asks the author what their pull request changes; it is not the form
    recounting its own earlier versions, which is what the change-history
    pattern is for. That pattern arrived 2026-11-17 and refused this
    repository's own form the first time anyone edited it, two days later."""
    parts = [x.lower() for x in pathlib.PurePath(str(path)).parts]
    return bool(parts) and (parts[-1] == 'pull_request_template.md'
                            or 'pull_request_template' in parts[:-1])


def check_residue(path):
    """[(lineno, message)] process-residue hits in a deliverable doc."""
    if is_record_doc(path) or is_declared_internal(path):
        return []
    out = []
    form = is_change_form(path)
    # Was r"\]\([^)]*_(record|diligence)\.md\)" -- only two of the six
    # record-doc name suffixes is_record_doc() (and RECORD_NAME_RE) already
    # recognize. A line that is legitimately just a link to
    # thing_decision.md, thing_notes.md, thing_index.md or thing_ledger.md
    # was falsely flagged as residue and failed the gate, since none of
    # those four matched this narrower, separately-maintained pattern.
    # The second alternative covers a repo whose decision records live in a
    # `decisions/` directory under dated names (`2026-09-06-some-slug.md`)
    # rather than under a `_decision.md` suffix -- the shape Precedent itself
    # uses. Without it, a deliverable that correctly links its decision record
    # instead of restating the decision fails this gate for doing the right
    # thing. (practice: deliverables-look-like-output)
    link_re = re.compile(r"\]\([^)]*(?:_(?:record|diligence|decision|notes"
                         r"|index|ledger)\.md|decisions/[^)]*\.md)\)", re.I)
    for i, line in iter_prose_lines(path):
        if link_re.search(line):
            continue        # the one allowed reference: a link to the record
        for pat, why in RESIDUE_PATTERNS:
            if form and why == CHANGE_HISTORY_WHY:
                continue
            if pat.search(line):
                out.append((i, why))
    return out



# ---- unrendered tables (check 7; practice `tabular-shared-renderer`) ----
# A document whose tables have several columns ships as a sortable HTML
# render, but the render gate only knows documents already registered for
# one, so a new document never registered slipped past every check (origin
# 2026-10-02: a product specification with eight multi-column tables landed
# as markdown only; the reader caught it). The host names its registry:
# RENDER_REGISTRY is a callable returning the repo-relative markdown paths
# registered for a render, or None to skip the check. A new document fails
# the gate; an existing one only warns, so the legacy corpus never blocks.
# A document whose tables are not worth sorting says so with the opt-out
# marker anywhere in its text.
RENDER_REGISTRY = None
RENDER_MIN_COLUMNS = 3
RENDER_OPT_OUT = "<!--no-render-->"
_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def widest_table(path):
    """Column count of the widest pipe table in a markdown file (0 if none)."""
    try:
        lines = (ROOT / path).read_text(errors="ignore").splitlines()
    except OSError:
        return 0
    widest, fence = 0, False
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence or i == 0 or not _TABLE_SEP_RE.match(line) or "|" not in line:
            continue
        head = lines[i - 1].strip()
        if "|" not in head:
            continue
        cells = [c for c in head.strip("|").split("|")]
        widest = max(widest, len(cells))
    return widest


def added_md():
    """Markdown files this change adds: new since the merge base, or untracked."""
    base = merge_base()
    committed = _git(['diff', '--name-only', '--diff-filter=A', base, '--', '*.md'], cwd=ROOT).split()
    untracked = _git(['ls-files', '--others', '--exclude-standard', '--', '*.md'], cwd=ROOT).split()
    return set(committed) | set(untracked)


def check_unrendered(files):
    """[(path, columns)] documents with a multi-column table and no render."""
    if RENDER_REGISTRY is None:
        return []
    registered = {str(p).replace("\\", "/") for p in RENDER_REGISTRY()}
    out = []
    for f in files:
        rel = str(f).replace("\\", "/")
        if rel in registered or is_record_doc(rel) or _is_vendored(rel):
            continue
        # A piece of an index kept as a directory is a fragment of the view
        # it joins into, which is the document a render belongs to; asked of
        # its _head.md, the gate refused a split map (2026-10-12).
        if index_entry_base(ROOT / rel) is not None:
            continue
        cols = widest_table(rel)
        if cols < RENDER_MIN_COLUMNS:
            continue
        try:
            if RENDER_OPT_OUT in (ROOT / rel).read_text(errors="ignore"):
                continue
        except OSError:
            continue
        out.append((rel, cols))
    return out


# ---- findability check (check 5; practice `search-by-purpose`) ----
#
# An analysis nobody can find is an analysis that gets redone -- or, worse,
# silently contradicted by a later thread that never saw it. The generic
# failure: prior work is filed under the vocabulary of WHY it was done, while
# the searcher uses the vocabulary of HOW the thing works, so each search
# returns a clean, complete-looking result set with the other half absent.
#
# "Search both vocabularies" is advice a hurried reader skips. What is
# mechanically checkable is the weaker but durable property: a document
# carrying generated numbers should be reachable from at least one index a
# reader actually consults. That does not force the right search, but it
# guarantees the target of that search exists somewhere findable.
#
# Configure INDEX_FILES for the host repo's own index documents. Scoped like
# every other check here -- gate on what you touched, --all reports the
# backlog, so a legacy corpus never blocks.
# This repo's index documents. AGENTS.md carries the quick index a
# session actually consults; MAP.md is generated from the practices and
# indexes those, so a spec document is reachable only through the quick index.
#
# WHERE_THINGS_ARE.md joined the list on 2026-09-14, and it had to: the quick
# index was split that day, with the dozen rows sessions reach for constantly
# left in AGENTS.md and the other 76 moved there (practice: reduction-pass,
# step 3). The split immediately turned three wired documents red here --
# spec/ENFORCEMENT.md, spec/CHANGES_TO_TELL_ALEX.md and
# documentation/DAILY_HABITS.md -- which was this check working correctly:
# their rows really had left AGENTS.md. Nothing became less findable, because
# AGENTS.md's short table links straight to the full one, so the fix is to
# name both halves of the index rather than to put the rows back.
INDEX_FILES = ["MAP.md", "CLAUDE.md", "AGENTS.md", "WHERE_THINGS_ARE.md"]

# Where the (document, block, model) registry lives. A document is "carrying
# generated numbers" if it appears in that registry.
GENERATED_REGISTRY = "tools/doc_sync.py"


def wired_docs():
    """Documents registered in the generated-block registry, or [] if absent."""
    for cand in (ROOT / GENERATED_REGISTRY,
                 pathlib.Path(__file__).resolve().parent / "doc_sync.py"):
        if not cand.exists():
            continue
        try:
            import importlib.util, io
            spec = importlib.util.spec_from_file_location("_dl_ds", cand)
            mod = importlib.util.module_from_spec(spec)
            real, sys.stdout = sys.stdout, io.StringIO()
            try:
                spec.loader.exec_module(mod)
            finally:
                sys.stdout = real
            return sorted({d for d, _n, _m in getattr(mod, "PAIRS", [])})
        except Exception:
            return []
    return []


def check_findability(docs):
    """Return [(doc, note)] for wired docs linked from no index."""
    blob = ""
    for name in INDEX_FILES:
        pth = ROOT / name
        if pth.exists():
            blob += pth.read_text(errors="ignore")
    out = []
    for d in docs:
        text = blob
        readme = (ROOT / d).parent / "README.md"
        if readme.exists():
            text += readme.read_text(errors="ignore")
        if pathlib.Path(d).name not in text:
            out.append((d, "carries generated numbers but is linked from none of "
                        + ", ".join(INDEX_FILES) + ", or its directory README"))
    return out


# A consuming repo mirrors this whole upstream tree at process/upstream/, and
# every file in it belongs to upstream: the consumer may not edit it (the
# mirror overwrites any change) and cannot fix what is wrong there. So a
# finding inside it is real information and must never be the thing that
# fails the consumer's own gate.
#
# 2026-09-06, exactly this: an engine refresh shipped the new skipped-heading
# check into two consumers whose vendored copy of upstream's own AGENTS.md
# still had the h1 -> h3 that upstream had already fixed five commits
# earlier. Both repos' doc_lint went red on a heading in a file they are
# forbidden to touch, with no action available except waiting for a catalogue
# mirror that is deliberately on hold. Reported loudly, counted separately,
# never fatal -- practice fail-gracefully: keep going, and tell the person.
# WHICH prefixes are mirrors is not this file's question to answer, and
# hardcoding the answer got it wrong for half the install models. The literal
# below is INSTALL.md §1's layout. A §0 install mirrors somewhere else
# entirely -- the vendored catalogue sits at whatever path precedent.json's
# `universal` source names -- so a §0 consumer taking a routine catalogue
# update went red on 109 broken relative links, every one of them inside a
# mirror and pointing at a file that exists upstream and not in the consumer.
# Exactly the failure the paragraph above says must never happen, caused by
# the constant meant to prevent it. Ask the engine instead; the constant
# survives only as the fallback for a tree with no importable engine.
# (practice: upstream-fix -- the fix is asking the one authority, not adding a
# second path to the list and waiting for the third.)
_VENDORED_PREFIXES_FALLBACK = ('process/upstream/',)


def _vendored_prefixes():
    """-> tuple of repo-relative prefixes whose contents this repo mirrors.

    precedent_resolve.mirrored_prefixes() is THE place this is answered
    (its own docstring carries the reasoning). It never raises, so the only
    thing guarded here is the import: doc_lint.py ships into trees where the
    rest of the engine may not be present."""
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import precedent_resolve as pr
    except Exception:
        return _VENDORED_PREFIXES_FALLBACK
    # An empty answer is honoured, not second-guessed: mirrored_prefixes()
    # returns () for a repo that genuinely mirrors nothing (a source set, a
    # fresh repo), and substituting the fallback there would re-assert the
    # §1 layout in exactly the repos that do not have it.
    return tuple(pr.mirrored_prefixes(ROOT))


VENDORED_PREFIXES = _vendored_prefixes()


def _is_vendored(rel):
    return str(rel).startswith(VENDORED_PREFIXES)


def _source_relative(rel):
    """`rel` as its own source's tree names it: a vendored file loses the
    mirror prefix it sits under (a mirror's prefix is its source's root,
    per mirrored_prefixes()); this repo's own file is returned as it is."""
    rel = str(rel)
    for prefix in sorted(VENDORED_PREFIXES, key=len, reverse=True):
        if rel.startswith(prefix):
            return rel[len(prefix):]
    return rel


def _split_vendored(lines):
    """-> (ours, theirs). A finding line starts '  <path>:<line>: ...'."""
    ours, theirs = [], []
    for line in lines:
        (theirs if _is_vendored(line.strip().split(':', 1)[0]) else ours
         ).append(line)
    return ours, theirs


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    flags = {a for a in sys.argv[1:] if a.startswith('-')}
    fix = '--fix' in flags
    # --scope-changed: keep the touched-lines scope EVEN WHEN paths are
    # named. Without it, naming a path switches the gate to the whole file,
    # and that asymmetry is a live defect rather than a subtlety --
    # .claude/hooks/doc-lint-gate.sh always names the staged files, so the
    # commit gate refused commits over findings on lines the change never
    # touched. Reported 2026-09-21 by a repo where a pre-existing broken
    # link already on main would have blocked every commit.
    #
    # It is the same failure the withdrawn --strict had, reached from the
    # other direction, and the same rule applies: a gate whose first act is
    # to refuse work nobody just broke is a gate somebody switches off.
    scope_changed = '--scope-changed' in flags
    # --strict: the SWEEP mode. Every class this tool can see fails, warnings
    # included, and the run prints a work list instead of a 40-line sample.
    # It belongs to one caller -- practices/very-deep-check.md's pass 3 --
    # and to a session reading the whole tree on purpose.
    #
    # IT IS NOT A GATE, AND THE REFUSAL BELOW IS WHAT KEEPS IT FROM BECOMING
    # ONE. A strict mode promoting the warning classes to gating was built
    # and withdrawn the same hour on 2026-09-21: measured against
    # INSTALL.md, a one-line edit that added nothing was refused over 111
    # unlinked references that had been there for weeks (Morgan, on being
    # shown the measurement: "Ok so let's not use --strict."). Scoping the
    # promotion to touched lines does not rescue it either -- the warning
    # classes are not line-attributed the way the gating classes are. The
    # same failure arrived again from the other direction a day later, as
    # whole-file scope in the commit hook (see --scope-changed above).
    #
    # So strict is built where it works -- a sweep somebody asked for,
    # reading everything, fixing a slice -- and refuses the scope that made
    # it a gate: the changed-file default. Nothing may wire it into a hook,
    # a commit gate, or a CI workflow.
    strict = '--strict' in flags
    unknown = flags - {'--fix', '--all', '--scope-changed', '--numbers-report',
                       '--strict', '--json'}
    if unknown:
        # A silently ignored flag is worse than a rejected one: before this
        # check, `doc_lint.py --strict` ran the ordinary lint and exited 0,
        # and documentation/GITHUB_ACTIONS.md told adopters to run exactly
        # that as their by-hand markdown check. It passed every time,
        # checking what it always checks, for as long as the flag did not
        # exist (found 2026-09-21).
        print(f"doc_lint FAIL: unknown option(s): {', '.join(sorted(unknown))}")
        print("(run --help for the ones this tool takes; an option it does "
              "not know is refused rather than ignored, because an ignored "
              "flag reads as a check that ran)")
        return 2
    if '--json' in flags and not strict:
        print("doc_lint FAIL: --json only shapes --strict's sweep summary; "
              "pass --strict with it.")
        return 2
    if strict and not ('--all' in flags or args):
        print("doc_lint FAIL: --strict needs a scope -- pass --all, or name "
              "the files.")
        print("(--strict is the very-deep-check sweep, not a gate. Applied "
              "to the changed-file default it becomes the gate that was "
              "built and withdrawn on 2026-09-21, which refused a one-line "
              "edit over 111 pre-existing warnings. Never wire it into a "
              "hook or a CI workflow.)")
        return 2
    if '--all' in flags:
        files, gate = drop_frozen(tracked_md()), False
    elif args:
        files, gate = args, True
        missing = [f for f in files if not (ROOT / f).exists()]
        if missing:
            for f in missing:
                print(f"doc_lint FAIL: file not found under repo root {ROOT}: {f}")
            print("(explicit paths are resolved against the repo root — a missing "
                  "file scanned as 'OK' is a silent no-op)")
            return 2
        if '--scope-changed' in flags:
            # The commit gate (doc-lint-gate.sh) names the staged files; a
            # declared record among them is left as filed, as above.
            files = drop_records(files)
    else:
        files, gate = drop_frozen(changed_md()), True

    if not HAVE_GFM:
        print("doc_lint: cmark-gfm not installed — strikethrough check SKIPPED "
              "(pip install cmarkgfm). Running reference check only.")
    if not frontmatter_yaml.HAVE_YAML:
        print("doc_lint: PyYAML not installed — frontmatter-validity check "
              "SKIPPED (pip install pyyaml).")

    if '--numbers-report' in flags:
        rows, gated = [], 0
        for f in drop_frozen(tracked_md()):
            pth = ROOT / f
            if not pth.exists():
                continue
            t = pth.read_text(errors='ignore')
            if opts_in(t):
                gated += 1
            n = len(check_quantities(t))
            if n:
                rows.append((n, f, opts_in(t)))
        rows.sort(reverse=True)
        print(f"UNSOURCED-QUANTITY REPORT — {sum(r[0] for r in rows):,} unexplained "
              f"quantities across {len(rows)} file(s); {gated} opted in with "
              f"{GATE_MARKER}")
        for n, f, g in rows[:25]:
            print(f"  {n:5d}  {'[gated] ' if g else '        '}{f}")
        return 0

    known = None if fix else load_known_acronyms()
    total_strikes = total_unlinked = total_unglossed = total_targeted = total_fixed = 0
    strike_lines, unlinked_lines, unglossed_lines, target_lines = [], [], [], []
    unsourced_lines, residue_lines, broken_link_lines = [], [], []
    skip_lines, frontmatter_lines, index_lines = [], [], []
    upstream_lines, open_lines = [], []
    for f in files:
        if not (ROOT / f).exists():
            continue
        fm_err = check_frontmatter(f)
        if fm_err:
            frontmatter_lines.append(f"  {f}: {fm_err}")
        ix_err = check_index_clause(f)
        if ix_err:
            index_lines.append(f"  {f}: {ix_err}")
        up_err = check_upstream_item(f)
        if up_err:
            upstream_lines.append(f"  {f}: {up_err}")
        for i, why in check_residue(f):
            residue_lines.append(f"  {f}:{i}: {why}")
        for i, why in check_open_items(f):
            open_lines.append(f"  {f}:{i}: {why}")
        for i, target, why in check_broken_links(f):
            broken_link_lines.append(f"  {f}:{i}: -> {target}  ({why})")
        for i, frm, to, txt in scan_heading_skips(f):
            skip_lines.append(f"  {f}:{i}: h{frm} -> h{to} (no h{frm + 1} "
                              f"between them): {txt}")
        s, u, g, t, nf = check_file(f, fix=fix, known=known)
        total_fixed += nf
        for i, txt in s:
            strike_lines.append(f"  {f}:{i}: {txt}")
        for i, ref in u:
            unlinked_lines.append(f"  {f}:{i}: `{ref}` is not a link")
        for i, tok in g:
            unglossed_lines.append(f"  {f}:{i}: {tok}")
        for i, txt in t:
            target_lines.append(f"  {f}:{i}: {txt}")
        total_strikes += len(s); total_unlinked += len(u); total_unglossed += len(g)
        total_targeted += len(t)
        txt = (ROOT / f).read_text(errors='ignore')
        if opts_in(txt):
            for i, q in check_quantities(txt):
                unsourced_lines.append(f"  {f}:{i}: {q!r} is neither generated, "
                                       "cited, nor <!--rom--> -marked")

    if fix:
        print(f"doc_lint --fix: rewrote ~ -> ≈ on {total_fixed} accidental-strikethrough line(s).")
        return 0

    if strike_lines:
        print(f"ACCIDENTAL STRIKETHROUGH — {total_strikes} line(s) render <del> on GitHub "
              f"(use ≈ for 'approximately', or --fix):")
        print('\n'.join(strike_lines))
    if unlinked_lines:
        print(f"\nUNLINKED FILE REFERENCES — {total_unlinked} (warning; link the ones you touched):")
        print('\n'.join(unlinked_lines[:40]))
        if total_unlinked > 40:
            print(f"  … and {total_unlinked - 40} more")
    if unglossed_lines:
        print(f"\nUNGLOSSED ACRONYMS — {total_unglossed} (warning; expand on first use or add to "
              f"GLOSSARY.md; {ACRONYM_FALSE_ALARM_HINT}):")
        print('\n'.join(unglossed_lines[:40]))
        if total_unglossed > 40:
            print(f"  … and {total_unglossed - 40} more")
    if target_lines:
        print(f"\nTARGET= ANCHORS — {total_targeted} (warning; GitHub strips target= from "
              f"rendered HTML, as of 2026-08 — use a plain markdown link):")
        print('\n'.join(target_lines[:40]))
        if total_targeted > 40:
            print(f"  … and {total_targeted - 40} more")

    if skip_lines:
        print(f"\nSKIPPED HEADING LEVELS — {len(skip_lines)} (FAIL; a heading "
              "more than one level below the one before it has no parent, so the "
              "outline it renders is wrong):")
        print('\n'.join(skip_lines[:40]))

    if unsourced_lines:
        print(f"\nUNSOURCED QUANTITIES — {len(unsourced_lines)} in documents that "
              f"opted in with {GATE_MARKER} (FAIL; generate it, cite it, or mark "
              "the line <!--rom-->):")
        print('\n'.join(unsourced_lines[:40]))

    if frontmatter_lines:
        print(f"\nFRONTMATTER NOT VALID YAML — {len(frontmatter_lines)} file(s) "
              f"({'FAIL' if gate else 'backlog report'}; the fence says YAML, "
              "so a real parser has to accept it -- this repo's own reader "
              "is more forgiving and will not catch this):")
        print('\n'.join(frontmatter_lines[:40]))
        if len(frontmatter_lines) > 40:
            print(f"  … and {len(frontmatter_lines) - 40} more")

    if index_lines:
        print(f"\nINDEX LINE OVER THE LIMIT — {len(index_lines)} file(s) "
              f"(FAIL; the views build refuses a newly written one):")
        print('\n'.join(index_lines[:40]))

    if upstream_lines:
        print(f"\nOPEN ITEM WAITING ON AN UPSTREAM FIX — {len(upstream_lines)} "
              f"file(s) ({'FAIL' if gate else 'backlog report'}; another "
              "repository is not a blocked_on reason, and neither is access "
              "you can request):")
        print('\n'.join(upstream_lines[:40]))

    if open_lines:
        print(f"\nOPEN ITEM THAT SAYS NOTHING BLOCKS IT — {len(open_lines)} "
              f"item(s) ({'FAIL' if gate else 'backlog report'}; an open, "
              "unsettled or next-step item, or an unchecked box, is a handoff "
              "only when it names what it waits on -- practice: "
              "todo-is-a-handoff):")
        print('\n'.join(open_lines[:40]))
        if len(open_lines) > 40:
            print(f"  … and {len(open_lines) - 40} more")

    if (not strike_lines and not unlinked_lines and not unglossed_lines
            and not target_lines and not unsourced_lines and not broken_link_lines
            and not skip_lines and not frontmatter_lines and not index_lines
            and not upstream_lines and not open_lines):
        print(f"doc_lint OK: {len(files)} file(s) checked — no accidental strikethrough, "
              f"no broken relative links, no unlinked references, no unglossed "
              f"acronyms, no target= anchors, no skipped heading levels, no "
              f"invalid frontmatter.")

    # check 5: findability. Gate mode checks only documents in scope, so a new
    # analysis must be indexed; --all reports the legacy backlog.
    _wired = wired_docs()
    _scope = set(files)
    findability = [(d, n) for d, n in check_findability(_wired)
                   if (not gate) or d in _scope]
    if findability:
        print(f"\nUNFINDABLE ANALYSES — {len(findability)} document(s) carrying "
              f"generated numbers are not linked from "
              f"{', '.join(INDEX_FILES)} or a directory README "
              f"({'FAIL' if gate else 'backlog report'}; an analysis nobody can "
              f"find gets redone or silently contradicted):")
        for d, n in findability[:40]:
            print(f"  {d}: {n}")
        if len(findability) > 40:
            print(f"  … and {len(findability) - 40} more")

    if broken_link_lines:
        print(f"\nBROKEN RELATIVE LINKS — {len(broken_link_lines)} link(s) "
              f"land nowhere ({'FAIL' if gate else 'backlog report'}; a "
              "reference that 404s is not a reference — check the path is "
              "relative to THIS file's directory, not the repo root, and "
              "that a #fragment still matches a heading):")
        print('\n'.join(broken_link_lines[:40]))
        if len(broken_link_lines) > 40:
            print(f"  … and {len(broken_link_lines) - 40} more")

    if residue_lines:
        print(f"\nPROCESS RESIDUE IN DELIVERABLES — {len(residue_lines)} "
              f"line(s) ({'FAIL' if gate else 'backlog report'}; a "
              "reader-facing document looks like its output — apparatus, "
              "decision provenance, and open verification items live in the "
              "paired record doc):")
        print('\n'.join(residue_lines[:40]))
        if len(residue_lines) > 40:
            print(f"  … and {len(residue_lines) - 40} more")

    # check 7: a multi-column table with no sortable render. A document this
    # change adds fails the gate; one it only edits is reported.
    unrendered = check_unrendered(files)
    _added = added_md() if (gate and unrendered) else set()
    unrendered_new = [(d, c) for d, c in unrendered if d in _added]
    if unrendered:
        print(f"\nTABLES WITH NO SORTABLE RENDER — {len(unrendered)} document(s) "
              f"hold a table of {RENDER_MIN_COLUMNS}+ columns and are not "
              f"registered for a render ({'FAIL for a new document' if gate else 'backlog report'}; "
              f"register the document with the renderer, or mark it "
              f"{RENDER_OPT_OUT} if its tables are not worth sorting):")
        for d, c in unrendered[:40]:
            print(f"  {d}: widest table {c} columns" + ("  [new]" if (d, c) in unrendered_new else ""))
        if len(unrendered) > 40:
            print(f"  … and {len(unrendered) - 40} more")

    # gate: strikethrough always fails in scope; unsourced quantities fail only
    # in documents that explicitly opted in, so the legacy corpus never blocks;
    # process residue (check 6) fails on any deliverable in scope. Skipped
    # heading levels fail too: the whole tracked tree had exactly one when the
    # check was written (in generated output, since fixed), so there is no
    # legacy backlog to grandfather and nothing to soften this to a warning.
    #
    # Findings inside the vendored upstream tree are split out here rather
    # than filtered at the scan: the consumer still SEES them (they are
    # printed above, in full) and can report them upstream, but they cannot
    # fail a gate in the one repo that has no way to act on them. See
    # VENDORED_PREFIXES for the incident.
    fatal = []
    # Line scope (see touched_lines): in the default gate a finding fails
    # only on a line this change added or rewrote. An explicit path argument
    # gates the whole file, and --all reports everything.
    if gate and (scope_changed or not args):
        _base = merge_base()
        # A BASE THAT DOES NOT RESOLVE MEANS NO SCOPE, AND AN EMPTY SCOPE
        # GATES NOTHING WHILE REPORTING OK. merge_base() falls back to the
        # literal `origin/<default>` string when `git merge-base` fails, and
        # diffing against a ref that does not exist yields nothing -- so a
        # fresh container before its first fetch, or a checkout whose origin
        # is missing, prints "0 file(s) checked" and exits 0. That reads
        # exactly like a clean tree.
        #
        # Found 2026-09-21 while testing --scope-changed, by a fixture whose
        # own origin was misconfigured: the case that was supposed to FAIL
        # passed, and the fixture was wrong rather than the flag -- but the
        # silence it revealed is real, and it matters more now that
        # .claude/hooks/doc-lint-gate.sh is the only thing checking Markdown
        # before a shared branch. Still fails open, deliberately, because
        # refusing every commit on an unfetched checkout is worse -- but it
        # no longer does so quietly.
        if not _git(['rev-parse', '--verify', '--quiet', _base], cwd=ROOT):
            print(f"doc_lint NOTE: {_base} does not resolve in this "
                  f"checkout, so 'what this change touched' cannot be "
                  f"computed and NOTHING IS BEING GATED. This is not a "
                  f"clean bill. Fetch the base branch and re-run, or pass "
                  f"the file paths without --scope-changed to check them "
                  f"whole.", file=sys.stderr)
        scope = touched_lines(_base)
    else:
        scope = None
    loc_re = re.compile(r'^\s*(.+?):(\d+): ')

    def pre_image_has(kind, finding, removed):
        """Did the hunk's removed text already carry this finding? Then the
        change moved or reworded the line without adding the defect."""
        if kind == 'residue':
            return any(pat.search(removed) for pat, _why in RESIDUE_PATTERNS)
        if kind == 'strike':
            return HAVE_GFM and renders_del(removed)
        if kind == 'broken':
            m = re.search(r': -> (\S+) ', finding)
            return bool(m) and m.group(1) in removed
        if kind == 'open':
            # The same item, moved or with its neighbors edited: not new.
            m = re.search(r':\d+: "(.*?)" ', finding)
            return bool(m) and m.group(1) in removed
        return False

    def this_change(finding, kind):
        if scope is None:
            return True
        m = loc_re.match(finding)
        if not m:
            return True
        t = scope.get(m.group(1))
        if t is ALL_LINES:
            return True
        if t is None or int(m.group(2)) not in t:
            return False
        return not pre_image_has(kind, finding, t[int(m.group(2))])

    # EVERY fail-class group, listed exhaustively. The first version of this
    # loop omitted skip_lines, which silently disarmed the skipped-heading
    # check for the repo's own content too -- the finding still printed
    # "FAIL" and the run still exited 0. Caught by the negative control that
    # plants a real heading skip here; without that control it would have
    # shipped as a passing gate that checks nothing.
    pre_existing = []
    for kind, group in (('strike', strike_lines), ('unsourced', unsourced_lines),
                        ('residue', residue_lines), ('broken', broken_link_lines),
                        ('skip', skip_lines), ('open', open_lines)):
        mine = [x for x in group if this_change(x, kind)]
        pre_existing.extend(x for x in group if not this_change(x, kind))
        ours, theirs = _split_vendored(mine)
        fatal.extend(ours)
        if theirs:
            print(f"\n  NOTE: {len(theirs)} further finding(s) of this kind "
                  f"are inside the vendored upstream tree "
                  f"({', '.join(VENDORED_PREFIXES)}). They are upstream's to "
                  f"fix and this repo may not edit them, so they do not fail "
                  f"this gate. Hand each one upstream: `{UPSTREAM_FIX_TOOL} "
                  f"PATH` opens the fix where it lives, or save a Prompt "
                  f"Please for it in todo/ (practice: upstream-fix):")
            print('\n'.join(theirs[:10]))
            if len(theirs) > 10:
                print(f"  … and {len(theirs) - 10} more")
    if pre_existing:
        print(f"\n  NOTE: {len(pre_existing)} finding(s) above sit on lines this "
              f"change did not touch (pre-existing in a changed or renamed "
              f"file); they are backlog, not a failure of this change -- fix "
              f"them when you next edit those lines, or run --all for the "
              f"whole report:")
        print('\n'.join(pre_existing[:10]))
        if len(pre_existing) > 10:
            print(f"  … and {len(pre_existing) - 10} more")
    if strict:
        # Every class, gating and warning alike, and the per-file counts a
        # sweep needs to pick its slice -- the 40-line samples above are for
        # a reader fixing what they just touched, not for one grinding a
        # backlog down. Ordered worst-first for the same reason.
        classes = (('accidental strikethrough', strike_lines),
                   ('broken relative link', broken_link_lines),
                   ('invalid frontmatter', frontmatter_lines),
                   ('index line over the limit', index_lines),
                   ('open item waiting on an upstream fix', upstream_lines),
                   ('open item naming no blocker', open_lines),
                   ('skipped heading level', skip_lines),
                   ('process residue', residue_lines),
                   ('unsourced quantity', unsourced_lines),
                   ('unlinked file reference', unlinked_lines),
                   ('unglossed acronym', unglossed_lines),
                   ('target= anchor', target_lines))
        per_file = {}
        found = 0
        for _name, group in classes:
            found += len(group)
            for finding in group:
                head = finding.strip().split(':', 1)[0]
                per_file[head] = per_file.get(head, 0) + 1
        for doc, _n in findability:
            per_file[doc] = per_file.get(doc, 0) + 1
        found += len(findability)
        if '--json' in flags:
            # Every finding's class and file, counted, on one line a tool
            # can read: the very deep check's WARNINGS section judges each
            # (class, file) group and needs all of them, not the worst 40
            # the summary below prints (practice: very-deep-check).
            by_class = {}
            for name, group in classes:
                for finding in group:
                    head = finding.strip().split(':', 1)[0]
                    row = by_class.setdefault(name, {})
                    row[head] = row.get(head, 0) + 1
            for doc, _n in findability:
                row = by_class.setdefault('unfindable analysis', {})
                row[doc] = row.get(doc, 0) + 1
            print('doc_lint strict json: ' + json.dumps(
                {'scanned': len(files), 'classes': by_class}, sort_keys=True))
        if not found:
            print(f"\ndoc_lint --strict OK: {len(files)} file(s), every class "
                  f"clean -- warnings included.")
            return 0
        print(f"\ndoc_lint --strict FAIL: {found} finding(s) across "
              f"{len(per_file)} file(s), in {len(files)} scanned. Warnings "
              f"count here; they do not elsewhere.")
        print("\n  by class:")
        for name, group in classes:
            if group:
                print(f"    {len(group):6d}  {name}")
        if findability:
            print(f"    {len(findability):6d}  unfindable analysis")
        print("\n  by file, worst first:")
        for f, n in sorted(per_file.items(), key=lambda kv: (-kv[1], kv[0]))[:40]:
            print(f"    {n:6d}  {f}")
        if len(per_file) > 40:
            print(f"    … and {len(per_file) - 40} more file(s)")
        print("\n  This is a work list for a sweep somebody asked for "
              "(practice: very-deep-check),\n  not a gate: fix a slice, "
              "commit it, and run it again. Nothing is expected to\n  clear "
              "it in one pass, and an index document carrying bare "
              "references may be\n  right to -- judge each one.")
        return 1

    fatal.extend(f"  {d}: widest table {c} columns, no sortable render (new document)"
                 for d, c in unrendered_new)
    if gate and (fatal or findability or frontmatter_lines or index_lines
                 or upstream_lines):
        _where = ("on lines this change touched" if scope is not None
                  else "in the file(s) named")
        print(f"\ndoc_lint FAIL: {len(fatal)} gating finding(s) {_where}" + (f", {len(findability)} unfindable analysis(es)" if findability else "")
              + (f", {len(frontmatter_lines)} file(s) with invalid frontmatter" if frontmatter_lines else "")
              + (f", {len(index_lines)} index line(s) over the limit" if index_lines else "")
              + (f", {len(upstream_lines)} open item(s) waiting on an upstream fix" if upstream_lines else "")
              + ":")
        print('\n'.join(fatal[:40]))
        return 1
    return 0

# A CONSUMER'S LINT RUNS WITH ITS OWN SETTINGS (2026-10-04). A consumer
# configures this engine from a host shim (its record-class names, index
# files, render registry...), but the push check runs this file directly,
# so none of that reached the gate that matters most: a folder the consumer
# had exempted failed its push. As tools/model_audit.py does, a consumer
# names its shim in tools/doc_lint_host.json ({"shim": "path/to/shim.py"})
# and running this file runs the shim. The shim loads this engine under its
# own module name, so this hand-off never runs twice.
HOST_FILE = 'tools/doc_lint_host.json'


def _host_shim():
    f = ROOT / HOST_FILE
    if not f.is_file() or not (ROOT / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        return None
    try:
        shim = json.loads(f.read_text(encoding='utf-8')).get('shim')
    except ValueError as e:
        sys.exit(f'doc_lint FAIL: {HOST_FILE} is not valid JSON ({e})')
    if not shim:
        return None
    p = ROOT / shim
    if not p.is_file():
        sys.exit(f'doc_lint FAIL: {HOST_FILE} names shim {shim}, which does not exist')
    return p


# THE COMMIT GATE'S REFUSAL IS WRITTEN HERE, NOT IN THE HOOK (2026-10-07).
# .claude/hooks/doc-lint-gate.sh used to carry this text itself. A hook is a
# file Claude Code's auto mode holds for a person's yes, so every rewording
# of it -- one sentence on 2026-10-06 -- became a question in every
# repository at its next Update Vendors, asked of someone who could not
# judge a wording change. The hook now pipes this tool's findings back in
# with --hook-reason and passes on what comes out, so the wording rides the
# engine and only a change to what the hook does still asks.
# The hook refuses the WHOLE Bash command before any of it starts: in
# `git add ... && git commit ... && git push` nothing ran, and a session
# that read a refusal as covering only its last step told its person work
# was committed when it was not (2026-10-03, 2026-10-05).
NOTHING_RAN = ('Nothing in the refused command ran -- not the commit, and not any step\n'
               'before or after it in the same command (an add or a push included). Fix\n'
               'what is named below, make the add and the commit in a call of their own,\n'
               'check `git status`, then push separately.')


def hook_reason(outcome, out):
    """-> the whole text the commit gate refuses with, `out` being what the
    lint printed; None for an outcome this tool does not word."""
    if outcome != 'refused':
        return None
    return (
        'doc_lint.py FAILED on the Markdown staged for this commit, so the\n'
        'commit was refused.\n\n'
        f'{NOTHING_RAN}\n\n'
        'The Markdown lint no longer runs in GitHub Actions\n'
        '(2026-09-21) -- this hook is what replaced it, which makes it the only\n'
        'thing standing between a formatting error and the shared branch.\n\n'
        f'{out.rstrip()}\n\n'
        'Fix what it names, re-stage, and commit again. Nothing lets a commit past\n'
        'this; do not work around it by unstaging the Markdown. If the lint itself\n'
        'is wrong, fix doc_lint.py.')


def _hook_reason_main(argv):
    """`--hook-reason OUTCOME`: the gate's refusal text for OUTCOME, the
    run's output read from stdin. Exit 2 when the outcome is not one this
    tool words, so the hook falls back to its own short line."""
    outcome = argv[argv.index('--hook-reason') + 1] if argv.index('--hook-reason') + 1 < len(argv) else ''
    text = hook_reason(outcome, sys.stdin.read())
    if text is None:
        return 2
    print(text)
    return 0


if __name__ == '__main__' and '--hook-reason' in sys.argv[1:]:
    sys.exit(_hook_reason_main(sys.argv[1:]))

if __name__ == '__main__' and _host_shim() is not None:
    import runpy
    _shim = _host_shim()
    sys.argv[0] = str(_shim)
    runpy.run_path(str(_shim), run_name='__main__')
    sys.exit(0)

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
