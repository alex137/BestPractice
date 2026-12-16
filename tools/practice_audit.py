#!/usr/bin/env python3
"""Audits the practice-export layer for a repo that vendors one (this repo does not)

practice_audit.py — audit the practice-export layer
(practice: practice-export-loop; practice: scrub-gate; practice: layered-practice-packs).

Runs from a dependent repo, from its own vendored engine in tools/ (the
catalogue copy under process/upstream/ leaves tools/ out once the engine
carries this script, 2026-09-30). A repo
may install several practice layers ("packs" -- (practice: layered-practice-packs)): the generic
upstream at process/upstream/ tracked by process/manifest.json, plus any
domain packs vendored at process/<pack>/ tracked by process/manifest_<pack>.json.
This audit discovers every process/manifest*.json and runs the same three
checks against each manifest's own vendored tree — any FAIL exits non-zero:

  1. SCRUB (the leakage gate). Every text file under the manifest's
     upstream.vendored_at tree is scanned against that manifest's blocklist:
     upstream.scrub_blocklist if the key is present (a JSON null explicitly
     opts the pack out, with a notice), else the default
     process/scrub_blocklist.txt. Any hit FAILS: a vendored tree destined
     for another repo must be clean at all times, not just at check-in. A
     configured blocklist file that does not exist on disk FAILS — a
     configured-but-missing blocklist is a check that did not run, not a
     pass; only an explicit `scrub_blocklist: null` skips the check.

  2. DRIFT (baseline snapshots, practice: registry-source-of-truth). For each manifest entry with
     granularity "file": the local file's sha256 is compared to the recorded
     local_sha256 baseline. Changed while status is "synced" → FAIL — the
     local improvement must be exported to the vendored tree and re-baselined
     (--update-baseline), or the entry deliberately flipped to "diverged"
     (then it is listed as pending export, not failed). A bare
     --update-baseline never re-baselines a diverged entry, since its hash
     mismatch is what lists it as pending; --entry NAME (repeatable, a
     practice name or local_path) limits the update to the entries named,
     whatever their status, and fails on a name that matches nothing. This exists because
     "copy changes back" as a prose rule is exactly the kind of convention
     that gets skipped under pressure.

  3. INTEGRITY. Manifest and upstream paths exist; "section"-granularity
     entries' section_marker still occurs in local_path (warn-only — section
     tracking is approximate by design); "local-only" entries carry notes,
     and a change to one is never listed as pending export -- nothing
     upstream receives it.

  4. LAYOUT (root hygiene). Upstream-internal docs (INSTALL.md,
     PRACTICES.md, SETUP.md, ...) must not sit at the dependent repo's
     root — they belong only inside a vendored tree such as
     process/upstream/. A contributor browsing the root should see the
     project's own subject matter plus the instantiated files, nothing
     about BestPractice internals. A root file with one of these names
     FAILS unless a manifest records it as this repo's own document (an
     entry with that local_path). Runs once per audit, with exceptions
     collected across all manifests.

  5. LOADER (the catalogue is actually in force). A repo that vendors the
     practice catalogue (process/upstream/practices/) must also run the
     loader over it: precedent.json declares a `level: "universal"` source,
     and the root instructions file carries the generated loader block.
     Either missing FAILS. Without both, every vendored practice is text on
     disk that no session ever reads -- no resident block, no occasion
     index, no gates -- while the install looks complete and this audit,
     until 2026-09-23, passed. That is the classic INSTALL.md section 1
     install, retired that day as an install path: a real consumer ran it
     for a day, took an update, and its sessions reported the rules as "a
     vendored copy of the upstream catalogue, not something this repo
     adopted". The remedy is the migration, never an exemption: there is
     deliberately no flag or manifest key that silences this check.

  6. DECLINED (a decline covers the text it was made against, practice:
     current-rule-governs). An entry with status "declined" records an
     upstream practice this repo chose not to take, with the sha256 of the
     upstream file as it stood then (declined_upstream_sha256) and the
     reason in notes. When the vendored upstream file has changed since, or
     is gone, the decline no longer covers the rule in force and this FAILS
     until somebody decides again: adopt it, or keep declining and record
     the new hash with --redecide NAME. --update-baseline never does that for
     you, because re-baselining a decline unread is the failure this check
     exists for. A decline whose reason is a fact about this repository
     can name it instead (`declined_while`, --redecide NAME --while
     CONDITION): a changed tool then re-asks only when the condition stops
     holding; a changed practice still re-asks every time. Incident, 2026-09-24: a consumer declined upstream's
     merge-keyword practice as a "duplicate" of a personal rule; upstream
     then replaced it with a broader one, two later syncs carried the
     decline forward unread, and a session refused a command the rule in
     force plainly authorized.

  7. PROSE DECLINES (warn only). Check 6 can only see a decline recorded in
     a manifest. A decline written as prose in AGENTS.md or CLAUDE.md ("we
     declined X as a duplicate", "the personal pack wins on conflict") has
     no hash to compare, so this names each such line outside the generated
     loader block for a person to review: keep it if it still holds against
     the rules in force, record a decline in the manifest, or delete it.
     It is a guess from wording, which is why it warns and never fails.

  8. THE ENGINE IS VENDORED WHERE A REFRESH CAN REACH IT. A repo can run
     the loader (check 5 passes) with its engine sitting only under
     process/upstream/tools/ and no tools/ENGINE_MANIFEST.json -- the
     migration stopped before its step 7. Then "Update Vendors" has nothing
     to run `refresh` with, so no engine fix, hook fix or cleanup of the old
     install's leftovers ever reaches it. Measured 2026-09-24 in one of six
     installs, still carrying both retired workflows. FAILS until the
     migration is finished (spec/MIGRATING_EXISTING_INSTALLS.md step 7).

Run:  python3 tools/practice_audit.py                    # gate (all manifests)
      python3 tools/practice_audit.py --update-baseline  # re-record hashes (diverged entries left alone);
                                                    # exits on the re-baseline alone, and prints
                                                    # what the audit still fails on
      python3 tools/practice_audit.py --update-baseline --entry NAME  # only the entries named
      python3 tools/practice_audit.py --manifest process/manifest.json  # one manifest
      python3 tools/practice_audit.py --loader-notice    # check 5 only, never fails
                                                    # (what tools/bootstrap.sh prints at session start)
      python3 tools/practice_audit.py --redecide NAME    # after re-deciding a decline:
                                                    # record the upstream file's current hash
      python3 tools/practice_audit.py --redecide NAME --while renders-no-html
                                                    # ...declined while a condition holds: a
                                                    # changed tool re-asks only when it stops
"""
import hashlib, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import generated_blocks  # noqa: E402
_top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=HERE.parent,
                      capture_output=True, text=True).stdout.strip()
ROOT = pathlib.Path(_top) if _top else HERE.parents[3]
DEFAULT_BLOCKLIST = 'process/scrub_blocklist.txt'

TEXT_EXT = {'.md', '.py', '.sh', '.json', '.txt', '.yml', '.yaml', '.toml', '.template'}

# Docs that exist ONLY inside the vendored tree; finding one at the
# dependent repo's root means the install scattered files it should have
# contained (INSTALL.md §1, "root hygiene").
UPSTREAM_ONLY_DOCS = ['INSTALL.md', 'PRACTICES.md', 'SETUP.md', 'GITHUB_ACTIONS.md',
                      'MOBILE.md', 'METHOD.md', 'GIT.md']

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_blocklist(path):
    """-> ((patterns, exempt_prefixes) or None, reason). `path is None` is an explicit opt-out
    (`scrub_blocklist: null`) -- a deliberate choice, distinct from a
    configured path that simply doesn't exist on disk, which is a check
    that did not run, not a pass. Conflating the two (both used to return
    plain `None`) meant a manifest that never opted out, but whose
    blocklist file went missing -- a typo'd path, a file never committed --
    scrubbed nothing and reported success, same shape as the leak_gate.py
    bug this mirrors."""
    if path is None:
        return None, 'opt_out'
    if not path.exists():
        return None, 'missing'
    pats, exempt = [], []
    for i, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        # A leading "!" exempts a path prefix instead of adding a pattern.
        # Needed because a blocklist term can legitimately appear in the
        # vendored tree's own writing ABOUT that term -- upstream's decision
        # record explaining the leak-gate vocabulary quotes the very
        # identifiers it explains, and that arrived FROM upstream rather
        # than leaking TO it (2026-09-06, in a real consumer, where it was
        # the last thing standing between the repo and a clean gate). The
        # exemption sits in the blocklist because that is the one file a
        # consuming repo owns and reviews for exactly this question.
        if line.startswith('!'):
            exempt.append(line[1:].strip())
            continue
        try:
            pats.append(re.compile(line))
        except re.error as e:
            print(f"WARN: blocklist line {i} is not a valid regex ({e}): {line}")
    return (pats, tuple(exempt)), 'ok'

# The marker an empty blocklist prints; precedent_check.py's scrub-gate and
# precedent_push_check.py read it to report "not verified", never "passed".
EMPTY_BLOCKLIST = 'BLOCKLIST IS EMPTY'


def scrub(tree, blocklist_path, fails, label):
    loaded, reason = load_blocklist(blocklist_path)
    pats, exempt = loaded if loaded else (None, ())
    if reason == 'missing':
        fails.append(f"SCRUB: [{label}] blocklist configured at "
                     f"{blocklist_path.relative_to(ROOT)} but the file does not "
                     f"exist — the scrub did not run, which is not a pass. "
                     f"Write this repo's private words there, or, if it has "
                     f"none, set \"scrub_blocklist\": null under \"upstream\" "
                     f"in the manifest with a note saying why (an absent key "
                     f"means this default file)")
        print(f"scrub [{label}]: FAIL — configured blocklist "
              f"{blocklist_path.relative_to(ROOT)} is missing.")
        return
    if pats is None:
        print(f"scrub [{label}]: skipped — pack opted out (scrub_blocklist: null).")
        return
    # An empty list checks nothing, and "clean against 0 pattern(s)" read as
    # a pass everywhere it surfaced -- the push check's summary and a pull
    # request's "Scrub gate run" box (2026-10-13, a consumer whose blocklist
    # is comments only, on purpose). Not a failure: having no private words
    # yet is a state the repo chose. Not a pass either.
    if not pats:
        print(f"scrub [{label}]: {EMPTY_BLOCKLIST} — "
              f"{blocklist_path.relative_to(ROOT)} has no patterns, so nothing "
              f"was checked. Add this repo's private words to it when it has "
              f"some.")
        return
    hits = 0
    for path in sorted(tree.rglob('*')):
        if not path.is_file() or path.suffix.lower() not in TEXT_EXT:
            continue
        rel = path.relative_to(ROOT)
        if any(str(rel).replace('\\', '/').startswith(e) for e in exempt):
            continue
        for i, line in enumerate(path.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
            for pat in pats:
                if pat.search(line):
                    fails.append(f"SCRUB: {rel}:{i} matches blocklist /{pat.pattern}/: {line.strip()[:90]}")
                    hits += 1
                    break
    if not hits:
        extra = f", {len(exempt)} path exemption(s)" if exempt else ""
        print(f"scrub OK [{label}]: {tree.relative_to(ROOT)}/ clean against "
              f"{len(pats)} blocklist pattern(s){extra}.")

def layout(fails, claimed):
    stray = [n for n in UPSTREAM_ONLY_DOCS if (ROOT / n).exists() and n not in claimed]
    if stray:
        fails.append(
            "LAYOUT: upstream-internal doc(s) at the repo root: " + ", ".join(stray) +
            " — these belong only under process/upstream/. The root gets ONLY the"
            " instantiated files (AGENTS.md + harness pointer, MAP.md, TODO.md,"
            " GLOSSARY.md, GETTING_STARTED.md, the README entry block) — see"
            " process/upstream/INSTALL.md §1 'root hygiene'. Delete the strays (their"
            " content lives in process/upstream/); if one is genuinely this repo's own"
            " document, record it as a manifest entry with that local_path.")
    else:
        print("layout OK: no upstream-internal docs at the repo root.")

def _frontmatter(path):
    """-> {key: raw value} for a practice file's frontmatter, or {}. Kept
    to the flat `key: value` lines this check reads (status, in_force_at,
    slug, supersedes); a vendored tree may predate any shared reader."""
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return {}
    if not text.startswith('---'):
        return {}
    fm = {}
    for line in text.split('\n')[1:]:
        if line.strip() == '---':
            break
        m = re.match(r'^([a-z_]+):\s*(.*)$', line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm


def _successors(tree, slug):
    """Slugs of vendored practices that name `slug` in `supersedes:`."""
    out = []
    for f in sorted((tree / 'practices').glob('*.md')):
        sup = _frontmatter(f).get('supersedes', '')
        if re.search(r'["\s\[,]' + re.escape(slug) + r'["\s\],]', f' {sup} '):
            out.append(f.stem)
    return out


# A DECLINE CAN HOLD WHILE A CONDITION DOES (2026-10-13, a consuming
# repository). A decline whose reason is about this repository, not about
# the rule -- "we render no HTML" against tools/doc_html.py -- was asked
# again on every upstream edit to that tool: seven re-decisions with the
# same reason. An entry may name one of the conditions below in
# `declined_while` (--redecide NAME --while CONDITION records it); while it
# holds, an upstream change to a non-practice file does not re-ask, and the
# moment it stops holding the decline is asked again, changed file or not.
# A decline of a practice's own text still re-asks on every change to it:
# that is the rule itself moving, which no fact about this repository
# answers (practice: current-rule-governs). Only named conditions: a
# condition is code that can be checked, never a sentence to trust.
def _renders_no_html(repo, tree):
    """-> (holds, evidence): no tracked .html page of this repository's own
    (the vendored tree aside) and no render list in tools/doc_html_host.json."""
    r = subprocess.run(['git', '-C', str(repo), 'ls-files', '--', '*.html', '*.htm'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, 'git ls-files failed here'
    try:
        under = str(pathlib.Path(tree).resolve().relative_to(pathlib.Path(repo).resolve()))
    except ValueError:
        under = None
    pages = [f for f in r.stdout.splitlines()
             if not (under and (f == under or f.startswith(under + '/')))]
    if pages:
        return False, f'it now tracks {pages[0]}' + (
            f' and {len(pages) - 1} more page(s)' if len(pages) > 1 else '')
    host = pathlib.Path(repo) / 'tools' / 'doc_html_host.json'
    try:
        cfg = json.loads(host.read_text(encoding='utf-8')) if host.is_file() else {}
    except ValueError:
        return None, 'tools/doc_html_host.json is not valid JSON'
    if isinstance(cfg, dict) and (cfg.get('docs') or cfg.get('shim')):
        return False, 'tools/doc_html_host.json now lists pages to render'
    return True, ''


DECLINE_CONDITIONS = {
    'renders-no-html': ('this repository renders no HTML pages', _renders_no_html),
}


def decline_condition(repo, tree, name):
    """-> (holds, sentence): whether named condition `name` holds in `repo`,
    True/False, or None when it is unknown or cannot be read, with what was
    found."""
    known = DECLINE_CONDITIONS.get(name)
    if known is None:
        return None, (f'its declined_while names {name!r}, which is not a condition '
                      f'this tool knows ({", ".join(sorted(DECLINE_CONDITIONS))})')
    return known[1](repo, tree)


def stale_declines(manifest_path):
    """-> [(entry_name, sentence)] for every "declined" entry whose decision
    no longer covers the upstream file (practice: current-rule-governs).
    Shared with checkin.py so the update that moves the upstream file says
    so at once, instead of one audit later."""
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    label = manifest_path.stem.replace('manifest_', '').replace('manifest', 'upstream') or 'upstream'
    # The tree is the one beside the manifest, in the repo that owns it
    # (<repo>/process/manifest*.json), never this module's own ROOT: run
    # from the source clone by precedent_update.py --repo, ROOT is the
    # source, and every consumer's declines read as gone (2026-09-30, a
    # real consumer whose three declined files were all there, hashes
    # matching).
    repo, tree = _manifest_tree(manifest_path, manifest)
    out = []
    for e in manifest.get('entries', []):
        if e.get('status') != 'declined':
            continue
        name = f"{label}:{e.get('practice', '?')}"
        rel = e.get('upstream_path') or ''
        if not rel:
            out.append((name, 'declined with no upstream_path, so nothing can tell '
                              'when the practice it declined has moved on'))
            continue
        current, upstream = decline_basis(repo, tree, rel)
        if current is None:
            out.append((name, f'declined {rel}, which is no longer in the vendored tree '
                              f'(renamed, merged or removed upstream) -- find what carries '
                              f'that rule now and decide again'))
            continue
        cond = e.get('declined_while')
        if cond:
            holds, found = decline_condition(repo, tree, cond)
            if holds is False:
                out.append((name, f'declined {rel} while '
                                  f'{DECLINE_CONDITIONS[cond][0]}, and that no longer '
                                  f'holds: {found}. Read the current rule, adopt it or '
                                  f'decide again, then --redecide '
                                  f'{e.get("practice", "?")} (with --while only if '
                                  f'a condition still answers it)'))
                continue
            if holds is None:
                out.append((name, f'declined {rel}, but {found}. Fix the entry, or '
                                  f'decide again and --redecide '
                                  f'{e.get("practice", "?")}'))
                continue
            if not rel.startswith('practices/'):
                continue
        recorded = e.get('declined_upstream_sha256')
        if not recorded:
            out.append((name, f'declined {rel} with no declined_upstream_sha256, so '
                              f'nothing can tell whether the decision still covers it -- '
                              f'decide again against the current file, then --redecide '
                              f'{e.get("practice", "?")}'))
            continue
        if current == recorded:
            continue
        fm = _frontmatter(upstream) if upstream is not None else {}
        now = []
        status = fm.get('status', '')
        if status and status != 'active':
            where = fm.get('in_force_at', '')
            now.append(f'it is now status: {status}'
                       + (f', in force at {where}' if where and where not in ('null', 'none') else ''))
        slug = fm.get('slug') or pathlib.Path(rel).stem
        succ = _successors(tree, slug)
        if succ:
            now.append('superseded by ' + ', '.join(succ))
        out.append((name, f'declined {rel}, and that file has changed upstream since'
                          + (f' ({"; ".join(now)})' if now else '')
                          + '. The decline covers the old text only: read the current '
                          f'rule, adopt it or decide again, then --redecide '
                          f'{e.get("practice", "?")} and update notes with the new reason'
                          + ('' if rel.startswith('practices/') else
                             '; if the reason is a fact about this repository '
                             'that a check can answer, add --while '
                             + ' or --while '.join(sorted(DECLINE_CONDITIONS))
                             + ', and a change to this file stops asking')))
    return out


def redecide(manifest_paths, practice, condition=None):
    """Record the current upstream hash on one declined entry. The person
    re-deciding is expected to have updated `notes` in the same change;
    this only stops the check firing on a decision somebody actually made.
    With `condition`, one of DECLINE_CONDITIONS, it is recorded as the
    entry's declined_while, refused unless it holds now; without, any
    declined_while the entry had is removed, since the new decision was
    made without it."""
    if condition is not None and condition not in DECLINE_CONDITIONS:
        print(f"practice_audit --redecide: --while {condition!r} is not a condition "
              f"this tool knows ({', '.join(sorted(DECLINE_CONDITIONS))}).")
        return 1
    hits = 0
    for mp in manifest_paths:
        manifest = json.loads(mp.read_text(encoding='utf-8'))
        repo, tree = _manifest_tree(mp, manifest)
        for e in manifest.get('entries', []):
            if e.get('practice') != practice or e.get('status') != 'declined':
                continue
            current, _ = decline_basis(repo, tree, e.get('upstream_path') or '')
            if current is None:
                print(f"practice_audit --redecide: {practice}'s upstream_path "
                      f"{e.get('upstream_path')!r} is not in the vendored tree; point "
                      f"the entry at what carries the rule now first.")
                return 1
            if condition is not None:
                holds, found = decline_condition(repo, tree, condition)
                if not holds:
                    print(f"practice_audit --redecide: --while {condition} does not "
                          f"hold here ({found or 'it could not be read'}), so it cannot "
                          f"answer this decline. Nothing written.")
                    return 1
                e['declined_while'] = condition
            else:
                e.pop('declined_while', None)
            e['declined_upstream_sha256'] = current
            mp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                          encoding='utf-8')
            print(f"practice_audit --redecide: recorded the current hash of "
                  f"{e['upstream_path']} on {practice}"
                  + (f", declined while {DECLINE_CONDITIONS[condition][0]}"
                     if condition else '')
                  + ". Make sure notes says why it is still declined against "
                    "THIS version.")
            hits += 1
    if not hits:
        print(f"practice_audit --redecide: no entry with practice {practice!r} and "
              f"status 'declined'.")
        return 1
    return 0


def _manifest_tree(manifest_path, manifest):
    """-> (repo, vendored tree) for one process/manifest*.json: the repo that
    owns the manifest (<repo>/process/manifest*.json), never this module's
    own ROOT, which is the source clone when precedent_update.py runs this
    through checkin.py --repo."""
    repo = manifest_path.resolve().parents[1]
    return repo, repo / manifest.get('upstream', {}).get('vendored_at', 'process/upstream')


def decline_basis(repo, tree, rel):
    """-> (sha256, path or None): THE hash a decline of upstream file `rel`
    is judged against, or (None, None) when this repo receives no copy of it.
    --redecide records it and stale_declines() compares with it, so the two
    can never disagree (practice: current-rule-governs).

    It is upstream's text at the commit this repo takes, read from what the
    repo itself holds -- never from a source clone, whose working tree may
    sit on any branch, and which the consumer's own audit does not have:
      - a file in the vendored tree: that copy, which the catalogue mirror
        writes byte for byte from the commit being taken;
      - a tools/ file the copy leaves out (this repo vendors its own engine,
        checkin.py _copy_carries_tools): the hash tools/ENGINE_MANIFEST.json
        records for it, which is upstream's text as the engine refresh wrote
        it -- the same after a local edit to the file, which the manifest
        reads as drift against that hash.
    Until 2026-10-08 the second case hashed `ROOT/tools/...`, and ROOT is
    this module's repository: the consumer when --redecide ran there, the
    source clone's working tree when the update ran the check. The update
    missed a moved decline on its first run and asked about it again on
    every run after --redecide; a second --redecide undid a hand correction.
    A tools/ file the engine does not vendor reaches this repo by neither
    route, so there is no upstream text here to judge a decline by.

    The engine manifest answers for a tools/ file FIRST once the repo
    vendors its engine, even when the tree still holds a copy: that copy is
    a leftover the mirror no longer writes (2026-10-08, a consuming
    repository carried 99 of them under process/upstream/tools/), so a
    decline judged by it would never see upstream move."""
    if not rel:
        return None, None
    up = tree / rel
    if up.is_file() and not (rel.startswith('tools/') and _vendors_engine(repo)):
        return sha256(up), up
    if rel.startswith('tools/'):
        try:
            recorded = (json.loads((repo / 'tools' / 'ENGINE_MANIFEST.json').read_text(
                encoding='utf-8')).get('sha256') or {}).get(rel[len('tools/'):])
        except (OSError, ValueError, AttributeError):
            recorded = None
        if recorded:
            here = repo / rel
            return recorded, here if here.is_file() else None
    return None, None


def _vendors_engine(repo):
    """True when the catalogue copy leaves tools/ out of `repo` because its
    own tools/ holds the vendored engine: checkin._copy_carries_tools, the
    one answer, asked here rather than restated."""
    try:
        import checkin
    except Exception:  # noqa: BLE001 -- an install with no checkin.py beside this
        return False
    return not checkin._copy_carries_tools(repo)


def _upstream_file(tree, rel):
    """-> where upstream file `rel` lives in this repo.

    Normally inside the vendored tree. But since 2026-09-30 the catalogue
    copy leaves tools/ out once this repo vendors the engine into its own
    tools/ (checkin.py, _copy_carries_tools), so an entry pairing a host
    shim with its engine -- upstream_path "tools/doc_lint.py" -- found
    nothing in the tree and failed "upstream_path missing" in every such
    consumer, for a file sitting in the repo's own tools/. Found 2026-09-30
    taking that update into a consumer with nine such entries. A tools/
    path missing from the tree resolves to the repo's own copy."""
    up = tree / rel
    if rel and not up.exists() and rel.startswith('tools/') \
            and (ROOT / rel).exists():
        return ROOT / rel
    return up


def audit_manifest(manifest_path, update, fails, warns, pending, entries=None, matched=None):
    label = manifest_path.stem.replace('manifest_', '').replace('manifest', 'upstream') or 'upstream'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    up = manifest.get('upstream', {})
    tree = ROOT / up.get('vendored_at', 'process/upstream')
    if not tree.is_dir():
        fails.append(f"INTEGRITY: [{label}] vendored tree missing: {up.get('vendored_at')}")
        return 0
    if 'scrub_blocklist' in up:
        bl = None if up['scrub_blocklist'] is None else ROOT / up['scrub_blocklist']
    else:
        bl = ROOT / DEFAULT_BLOCKLIST
    scrub(tree, bl, fails, label)  # check 1 — always first: it guards the outbound tree

    changed = False
    for e in manifest.get('entries', []):
        name = f"{label}:{e.get('practice', '?')}"
        if e.get('status') == 'declined':
            # Check 6 handles these below. A decline has no local copy to
            # hash, and its notes are the only record of why.
            if not e.get('notes'):
                warns.append(f"[{name}] declined without notes — say why it was declined")
            continue
        # `or ''`, NOT a .get default: .get returns None for a key that is
        # PRESENT AND NULL, and `tree / None` raises TypeError rather than
        # failing the check -- so a manifest entry with no upstream
        # counterpart crashed the audit instead of being audited. Reported
        # 2026-09-21 by a consuming repo that added the first such entry
        # (a local-only action with nothing upstream to compare against)
        # and had to write "" rather than null to get past it. The manifest
        # is somebody else's file; it does not owe us a particular spelling
        # of absent.
        local = ROOT / (e.get('local_path') or '')
        upstream = _upstream_file(tree, e.get('upstream_path') or '')
        if not local.exists():
            fails.append(f"INTEGRITY: [{name}] local_path missing: {e.get('local_path')}")
            continue
        if e.get('upstream_path') and not upstream.exists():
            fails.append(f"INTEGRITY: [{name}] upstream_path missing: {e.get('upstream_path')}")
        status = e.get('status', 'synced')
        if status == 'local-only' and not e.get('notes'):
            warns.append(f"[{name}] local-only without notes — say why it stays local")
        gran = e.get('granularity', 'file')
        if gran == 'file':
            cur = sha256(local)
            # What --update-baseline accepts: with --entry, only the named
            # entries (any status); without, every entry except a diverged
            # one. A diverged entry is listed as pending export only while
            # its file differs from its baseline, so re-baselining it erases
            # the one signal that it still waits on an export. Found
            # 2026-10-07: a consuming repo accepted one shim with a bare run,
            # and five pending exports went silently to zero.
            named = entries is not None and (e.get('practice') in entries
                                              or e.get('local_path') in entries)
            if named and matched is not None:
                matched.update({e.get('practice'), e.get('local_path')} & set(entries))
            accept = update and (named or (entries is None and (status != 'diverged'
                                                            or not e.get('local_sha256'))))
            if update and entries is None and status == 'diverged' \
                    and e.get('local_sha256') and e.get('local_sha256') != cur:
                print(f"  left [{name}] {e['local_path']}: 'diverged', still pending "
                      f"export -- name it with --entry to re-baseline it")
            if accept:
                if e.get('local_sha256') != cur:
                    # Name every re-baselined entry: a 'synced' entry re-baselining
                    # here means its drift was never exported — silent absorption
                    # once masked a missed export for days. A 'diverged' entry is a
                    # deliberate, permanent "never export this" marker (practice:
                    # registry-source-of-truth) — a hash mismatch alone (which can be a
                    # stale baseline, not a new edit) is never grounds to infer the
                    # divergence is resolved, so status is re-baselined but left
                    # untouched here; flip it to 'synced' by hand once you have
                    # actually confirmed the divergence is gone.
                    print(f"  re-baselined [{name}] {e['local_path']}"
                          + ("  <-- was 'synced' and drifted: export the change to the vendored tree"
                             if status == 'synced' and e.get('local_sha256') else "")
                          + ("  <-- was 'diverged': status left as-is, hash only re-baselined; "
                             "flip to 'synced' by hand if the divergence is actually resolved"
                             if status == 'diverged' else ""))
                    e['local_sha256'] = cur
                    changed = True
            elif not e.get('local_sha256'):
                warns.append(f"[{name}] no baseline hash — run --update-baseline")
            elif cur != e['local_sha256']:
                if status == 'synced':
                    fails.append(f"DRIFT: [{name}] {e['local_path']} changed since baseline while "
                                 f"status='synced' — export the change to {up.get('vendored_at', 'the vendored tree')} "
                                 f"and --update-baseline, or flip the entry to 'diverged'")
                elif status != 'local-only':
                    # A local-only file has nothing upstream to receive it,
                    # so its changes are never "pending export" -- reporting
                    # them so listed host configuration (a shim's registry,
                    # a settings file's additions) as owed upstream on every
                    # run, which is how a consuming repo came to carry five
                    # permanent false entries (found 2026-10-07).
                    pending.append(f"[{name}] {e['local_path']} (status={status}) — pending export")
        elif gran == 'section':
            marker = e.get('section_marker', '')
            if marker and marker not in local.read_text(encoding='utf-8', errors='ignore'):
                # A repo's own session-start steps moved out of the engine's
                # tools/bootstrap.sh into tools/bootstrap.local.sh
                # (2026-10-01), and an entry that still names bootstrap.sh
                # warned on every run with no hint where its section went
                # (2026-10-10, a consumer). Say where, when it is there.
                moved = ''
                # joinpath, not the slash spelling: a repo need not have the
                # file, and vendored-engine-file-refs-resolve reads that
                # spelling as a companion the engine must ship.
                local_sh = (ROOT / 'tools').joinpath('bootstrap.local.sh')
                if (e['local_path'] == 'tools/bootstrap.sh' and local_sh.is_file()
                        and marker in local_sh.read_text(encoding='utf-8', errors='ignore')):
                    moved = (" -- it is in tools/bootstrap.local.sh, where a repo's "
                             "own session-start steps live: set this entry's "
                             "local_path to tools/bootstrap.local.sh")
                warns.append(f"[{name}] section_marker not found in {e['local_path']}: '{marker}'{moved}")

    if update and changed:
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f"practice_audit [{label}]: baselines updated.")

    # check 6 -- a decline covers the upstream text it was made against
    stale = stale_declines(manifest_path)
    for name, sentence in stale:
        fails.append(f"DECLINED: [{name}] {sentence}")
    n_declined = sum(1 for e in manifest.get('entries', []) if e.get('status') == 'declined')
    if n_declined and not stale:
        print(f"declined OK [{label}]: {n_declined} decline(s), each still made "
              f"against the current upstream file.")
    return len(manifest.get('entries', []))

PROSE_DECLINE_PATTERNS = [
    re.compile(r'\b(?:declin|defer)\w*\b[^.\n]{0,80}\b(?:duplicate|practice|upstream)\b', re.I),
    re.compile(r'\bduplicate of\b', re.I),
    re.compile(r'\bwins? (?:on|in) (?:a |any |every )?conflicts?\b', re.I),
]


def prose_declines(root):
    """-> [(path, line_no, text)] for hand-written lines in the root
    instructions files that read like a decline or a blanket precedence
    clause (check 7). The generated loader block is skipped: it is rebuilt
    from the practices on every sync and is never where a stale decision
    hides."""
    hits = []
    for name in ('AGENTS.md', 'CLAUDE.md'):
        f = root / name
        if not f.is_file():
            continue
        lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
        for i, (line, generated) in enumerate(
                zip(lines, generated_blocks.mask(lines)), 1):
            if not generated and any(p.search(line) for p in PROSE_DECLINE_PATTERNS):
                hits.append((name, i, line.strip()[:110]))
    return hits


LOADER_MARKER = generated_blocks.LOADER_BEGIN
MIGRATION_DOC = ('https://github.com/alex137/BestPractice/blob/staging/'
                 'spec/MIGRATING_EXISTING_INSTALLS.md')


def loader_gaps(root):
    """What stops the vendored catalogue from being in force, as a list of
    plain sentences -- empty when it is in force, or when this repo vendors
    no catalogue at all (a pack-only layer has nothing for a loader to
    load). Shared with checkin.py, so the update that vendors the catalogue
    says the same thing this audit fails on."""
    if not (root / 'process' / 'upstream' / 'practices').is_dir():
        return []
    gaps = []
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        cfg = None
    sources = cfg.get('sources', {}) if isinstance(cfg, dict) else {}
    if isinstance(sources, dict):
        sources = list(sources.values())
    try:
        import precedent_resolve as _pr
        declared_level = _pr.declared_level
    except Exception:                                           # noqa: BLE001
        # No resolver beside this copy: `universal` has no older spelling,
        # so the raw field answers this one question exactly.
        def declared_level(s):
            return s.get('level') if isinstance(s, dict) else None
    if not any(declared_level(s) == 'universal' for s in sources or []):
        gaps.append('precedent.json declares no `level: "universal"` source, so '
                    'nothing resolves process/upstream/practices/')
    if not any(LOADER_MARKER in (root / n).read_text(encoding='utf-8', errors='replace')
               for n in ('AGENTS.md', 'CLAUDE.md') if (root / n).is_file()):
        gaps.append('neither AGENTS.md nor CLAUDE.md carries the generated '
                    'loader block, so no session is ever shown a practice')
    return gaps


ENGINE_MANIFEST = 'tools/ENGINE_MANIFEST.json'


def engine_gap(root):
    """Check 8: a sentence when this repo loads the vendored catalogue but
    never vendored the engine at its own tools/, else None. Silent where
    check 5 already fails -- a classic install is told to migrate, whole,
    and this is one step of that -- and where no catalogue is vendored.
    Shared with checkin.py, like loader_gaps."""
    if not (root / 'process' / 'upstream' / 'practices').is_dir():
        return None
    if loader_gaps(root) or (root / ENGINE_MANIFEST).is_file():
        return None
    return (f'{ENGINE_MANIFEST} does not exist, so the loader engine was never '
            f'vendored at this repo\'s own tools/ (the migration stopped '
            f'before its step 7). "Update Vendors" cannot run a refresh here, '
            f'so no engine fix, hook fix or cleanup of the old install\'s '
            f'leftover workflows ever reaches this repo. Finish the '
            f'migration: ' + MIGRATION_DOC)


def loader(fails):
    gaps = loader_gaps(ROOT)
    if not gaps:
        print("loader OK: the vendored catalogue is resolved and loaded "
              "(or no catalogue is vendored).")
        return
    fails.append(
        "LOADER: this repo vendors Precedent's practice catalogue but does not "
        "run it -- " + "; and ".join(gaps) + ". NONE of the vendored practices "
        "are in force in sessions here. This is the classic install "
        "(INSTALL.md section 1), which is retired. Migrate the repo onto the "
        "loader, whole, in one change: " + MIGRATION_DOC)


def audit(update=False, only=None, entries=None):
    fails, warns, pending = [], [], []
    matched = set()
    if only:
        manifests = [ROOT / only]
    else:
        manifests = sorted((ROOT / 'process').glob('manifest*.json'))
    if not any(m.exists() for m in manifests):
        # Distinguish "this repo does not vendor anything" from "this repo
        # vendors something and lost its manifest". Both used to FAIL, so the
        # audit was permanently red in the upstream repo itself -- which is
        # not a dependent repo and has nothing to export from. A permanently
        # red gate stops being read, and then it is absent when a real
        # dependent repo drops its manifest.
        process = ROOT / 'process'
        if (not only and (ROOT / 'tools/ENGINE_MANIFEST.json').is_file()
                and (ROOT / 'precedent/universal/practices').is_dir()
                and process.is_dir() and {p.name for p in process.iterdir()} == {'practice_hooks.json'}):
            print('practice_audit NOT APPLICABLE: loader install with only its generated hook registry in process/.')
            return 0
        if not process.is_dir() and not only:
            print("practice_audit NOT APPLICABLE: this repo vendors no practice "
                  "layer (no process/ directory), so there is no export loop to "
                  "audit. This is the expected state in Precedent itself and in "
                  "any project installed onto the loader (INSTALL.md section 0), "
                  "which vendors its catalogue at precedent/universal/ instead.")
            return 0
        print("practice_audit FAIL: process/ exists but there is no manifest at "
              "process/manifest*.json — a vendored tree with no manifest is "
              "unaudited (see process/upstream/INSTALL.md §5)")
        return 1
    n = 0
    claimed = set()
    for m in manifests:
        if not m.exists():
            print(f"practice_audit FAIL: no manifest at {m}")
            return 1
        n += audit_manifest(m, update, fails, warns, pending, entries, matched)
        claimed |= {e.get('local_path')
                    for e in json.loads(m.read_text(encoding='utf-8')).get('entries', [])}
    if entries is not None:
        unknown = sorted(set(entries) - matched)
        if unknown:
            # A mistyped name must not read as accepted: nothing was, for it.
            fails.append("UPDATE: --entry matched no manifest entry (by practice name or "
                         "local_path), so nothing was re-baselined for: " + ", ".join(unknown))
    layout(fails, claimed)  # check 4 — root hygiene, once per audit
    loader(fails)           # check 5 — the catalogue is actually in force
    gap = engine_gap(ROOT)  # check 8 — a refresh can reach the engine
    if gap:
        fails.append("ENGINE: " + gap)
    for name, i, text in prose_declines(ROOT):  # check 7 — warn only
        warns.append(f"{name}:{i} reads like a decline or a blanket precedence "
                     f"clause written as prose, which check 6 cannot see. Review "
                     f"it against the rules in force: keep it if it still holds, "
                     f"record a decline as a 'declined' manifest entry, or "
                     f"delete it -- {text}")

    for p in pending:
        print(f"pending: {p}")
    for w in warns:
        print(f"WARN: {w}")
    if update:
        # --update-baseline answers for the baselines alone. Until
        # 2026-10-08 it ended on the whole gate's verdict, so a stale decline
        # elsewhere in the manifest closed a re-baseline that had just been
        # written with "FAIL -- 2 error(s)", read in a consuming repository
        # as a refusal: two independent fixes, coupled. What the gate finds
        # is still printed, every line, and the audit run bare still fails
        # on it; only a failure of the re-baseline itself fails this run.
        own = [f for f in fails if f.startswith('UPDATE:')]
        rest = [f for f in fails if f not in own]
        for f in rest:
            print(f"STILL FAILING THE AUDIT: {f}")
        for f in own:
            print(f"FAIL: {f}")
        if own:
            print(f"\npractice_audit --update-baseline FAIL — {len(own)} error(s).")
            return 1
        print(f"practice_audit --update-baseline OK: {len(manifests)} manifest(s), "
              f"{n} entries"
              + (f"; the audit itself still fails on the {len(rest)} finding(s) "
                 f"above -- run it bare once they are fixed"
                 if rest else "") + ".")
        return 0
    for f in fails:
        print(f"FAIL: {f}")
    if fails:
        print(f"\npractice_audit FAIL — {len(fails)} error(s).")
        return 1
    print(f"practice_audit OK: {len(manifests)} manifest(s), {n} entries; "
          f"{len(pending)} pending export; {len(warns)} warning(s).")
    return 0

if __name__ == '__main__':
    args = sys.argv[1:]
    # `--help` is what anyone types first; before 2026-09-06 this ran the
    # whole audit instead of answering. The module docstring is the usage.
    if any(a in ('--help', '-h') for a in args):
        print((__doc__ or '').strip())
        sys.exit(0)
    if '--loader-notice' in args:
        # Session start's copy of check 5: printed to stdout, where the
        # SessionStart hook puts it in front of the session, and exit 0
        # whatever it finds -- a bootstrap that blocks startup is worse
        # than what it reports.
        gaps = loader_gaps(ROOT)
        if gaps:
            print("PRECEDENT IS NOT RUNNING IN THIS REPO. It vendors the practice "
                  "catalogue under process/upstream/, but " + "; and ".join(gaps) +
                  ". None of those practices is in force in this session -- do not "
                  "tell anyone they are. Say so to the person first thing, and "
                  "offer the migration (the classic install is retired): "
                  + MIGRATION_DOC)
        gap = engine_gap(ROOT)
        if gap:
            print("PRECEDENT'S ENGINE WAS NEVER VENDORED HERE: " + gap
                  + " Say so to the person first thing, and offer to finish "
                    "the migration.")
        sys.exit(0)
    only = None
    if '--manifest' in args:
        only = args[args.index('--manifest') + 1]
    if '--redecide' in args:
        i = args.index('--redecide')
        if i + 1 >= len(args):
            sys.exit('practice_audit: --redecide needs the entry\'s practice name')
        paths = [ROOT / only] if only else sorted((ROOT / 'process').glob('manifest*.json'))
        cond = None
        if '--while' in args:
            j = args.index('--while')
            if j + 1 >= len(args):
                sys.exit('practice_audit: --while needs a condition: '
                         + ', '.join(sorted(DECLINE_CONDITIONS)))
            cond = args[j + 1]
        sys.exit(redecide(paths, args[i + 1], cond))
    entries = None
    if '--entry' in args:
        entries = [args[i + 1] for i, a in enumerate(args) if a == '--entry' and i + 1 < len(args)]
        if '--update-baseline' not in args or len(entries) != args.count('--entry'):
            sys.exit('practice_audit: --entry NAME goes with --update-baseline, once per entry')
    sys.exit(audit(update='--update-baseline' in args, only=only, entries=entries))
