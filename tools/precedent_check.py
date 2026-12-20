#!/usr/bin/env python3
"""The ENFORCED loading channel — runs every practice's `checked_by` script

precedent_check.py — the ENFORCED loading channel, made real (phase 4).

PRACTICE_ENGINE_PLAN.md, "How an Agent Knows Which Practices to Load", names
four channels. Three were built in phase 2 and 3; this is the fourth:

    **Enforced.** Practices with `checked_by` are never loaded at all. The
    check's failure message *is* the rule, delivered at the moment of
    violation.

Before this existed, `checked_by:` was a *claim*: a string naming a script
that existed. The harness verified the file was there and nothing else, so
eight practices reported enforcement that nobody had ever seen fire. Tested
one by one at the start of phase 4, the eight came apart:
`readers-vocabulary` named a linter with no vocabulary check in it at all;
`acronyms-glossary` named a check that only ever warns; the two practices
naming `doc_sync.py` and the two naming `practice_audit.py` named gates that
were RED on this repository, for reasons that had nothing to do with either
practice. A claim nobody tested is worth less than no claim, because it
reads as coverage.

So this module is deliberately not "a script that checks practices". It is a
registry with one entry per enforced practice, and every entry owes two
things:

  * **a failure message that IS the rule.** On a violation the practice's
    own `## Rule` is printed, read through the same code path every other
    channel uses (`split_practices._read_practice_file`, via
    `precedent_show`'s reader) — never a paraphrase that can drift from it.
  * **a test that proves it fires.** tools/verify_harness.py plants a real
    violation for every registered slug in a throwaway repository and
    asserts the exit status, then asserts the unplanted baseline is clean.
    A slug registered here without a case there fails the harness.

A CHECK THAT CANNOT RUN REPORTS THAT IT DID NOT RUN. Every graceful-failure
path here ends in SKIPPED with a reason, never in a pass. This repository
has been bitten four times by the opposite -- a scan with an empty input set
printing OK -- and the whole point of an enforced practice is that its check
is the only thing standing where the prose used to be.

A RULE THIS REPO HAS SAID DOES NOT BIND IT REPORTS **EXEMPT**, and reports
it by name with the recorded reason. `not_binding` in precedent.json is
where a consuming repo declares that a pair -- this repo, this rule -- has
no relationship (precedent_resolve.load_not_binding). Until 2026-09-10 that
declaration did nothing to this module's run: only the reachability check
read it, so an exempted practice was still checked, still violated, still
counted, and there was no way for a consuming repo to declare a practice
non-binding and get a clean check. `severity: blocking` still cannot be
exempted. See load_exemptions().

"THE CHECK RAN" AND "THE PRACTICE IS IN FORCE" ARE TWO DIFFERENT THINGS,
and this module treats them as one. Said plainly because the difference is
invisible from the output, and a session has been misled by it:

  the check ran         a practices/<slug>.md file EXISTS -- at any status
                        -- here, or (in a practice set, since 2026-10-30)
                        in a source the set's precedent.json declares; or
                        the check carries binds_publishers and this
                        repo publishes practices. That is the whole of
                        run()'s gate: `_practice_file(slug) is None`, which
                        looks for the file and reads nothing inside it.
  the practice is in    the file exists AND its frontmatter `status` is in
  force                 force. A file at `deduplicated` or `retired` is not
                        in force, is excluded from every generated view,
                        and STILL SWITCHES ITS CHECK ON.

LEFT THAT WAY DELIBERATELY, decided 2026-09-13. Enforcing a withdrawn
practice is harmless -- the rule is either in force one level up
(`deduplicated`) or nobody wants it anywhere (`retired`, rare and loud), and
in neither case does running the check make something wrong happen.
binds_publishers now covers the cases that motivated the question. Changing
the gate to read `status` would be a behaviour change nobody asked for, in
every consuming repo at once, and `rule_of()` needs the file to exist in
order to print anything at all.

THE CONSEQUENCE THAT COSTS SOMETHING, which is why this is written down
rather than shrugged at: **a session verifying that a local re-declaration is
no longer load-bearing cannot do it by deduplicating the file and seeing the
check still pass.** File presence alone produces that result, so the weak
test "confirms" the removal while proving nothing. The decisive test is
removing the file entirely. That is how a shared set's re-declared
catalogue-carries-stories copy was actually verified on 2026-09-13; the
weaker test would have passed just as readily on a copy that was still the
only thing switching the check on.

Scopes, because a practice is not always a property of a file:

  tree      a property of the repository as it stands (an index exists, the
            generated views are current). Always runs.
  change    a property of what a change adds or edits (a new practice
            carries its incident). Runs against the files in scope.
  turn-end  a property of the state you wanted AFTER an operation (nothing
            unpushed, no published history rewritten). Excluded from the
            default run -- mid-work it is not a violation -- and run by
            --turn-end, which is where a Stop hook calls it.

Run:
  python3 tools/precedent_check.py                  # tree + change scopes
  python3 tools/precedent_check.py --turn-end       # the end-of-turn scope
  python3 tools/precedent_check.py --only SLUG      # one practice (A,B for several)
  python3 tools/precedent_check.py --practice-file-checks
                                                    # the checks whose subject
                                                    # is a published practice
                                                    # file (the quick check's)
  python3 tools/precedent_check.py --paths A B      # explicit change scope
  python3 tools/precedent_check.py --all            # change scope = whole tree,
                                                    # AND every tree-scope check
                                                    # (implies --full-sweep)
  python3 tools/precedent_check.py --full-sweep     # every tree-scope check,
                                                    # not just this commit's
                                                    # touched + rotation slice
  python3 tools/precedent_check.py --stale-exemptions  # not_binding entries
                                                    # whose check would now
                                                    # pass or skip without them
  python3 tools/precedent_check.py --list           # what is registered
  python3 tools/precedent_check.py --explain        # what each check does NOT check
  python3 tools/precedent_check.py --strict         # a SKIP, or a thing a
                                                    # check COULD NOT VERIFY,
                                                    # is a failure

A bare run does NOT sweep every `tree`-scope check every time (Morgan,
2026-09-18): each run covers a check whose own practice file or a matching
applies_to path was touched this commit, plus a rotating 1/10th slice of
whatever's left, so a check skipped this commit is covered within 10
commits -- guaranteed by the commit count, never left to chance. See
_scoped_tree_slugs()'s own docstring for the exact rule. `change`-scope
checks are unaffected; they already self-limit to the diff, every run.
"""
import ast, collections, difflib, functools, io, json, os, pathlib, posixpath, re, subprocess, sys

# `git rev-parse --show-toplevel`, not `Path(__file__).resolve().parents[1]`:
# this module runs two ways -- self-hosted at THIS repo's own tools/
# (parents[1] is correct there) and vendored into a dependent repo at
# process/upstream/tools/ (parents[1] resolves to process/upstream/ itself
# in that layout, not the dependent repo's real root). A tree-scope check
# meant to scan the CONSUMING repo -- migration-scrubs-vocabulary is the one
# that surfaced this, in a real dependent-repo migration, 2026-09-03 --
# silently scanned process/upstream/'s own tree instead and reported a
# false-clean SKIPPED, never seeing the dependent repo's real files, no
# matter how the check itself was invoked. `git rev-parse --show-toplevel`
# walks up from wherever this file actually sits to the enclosing git
# repository's root, which is correct in both layouts without needing to
# know which one it's in -- doc_lint.py and practice_audit.py already use
# this same resolution for the same reason (this module's own `_git` helper,
# defined below, isn't used here -- it returns the full CompletedProcess,
# not the string ROOT needs, and isn't defined yet at this point in the
# file). The literal `parents[N]` stays as a last-resort fallback for the
# no-git case only (matching those two tools' own pattern), never as the
# primary path.
_toplevel = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                           cwd=pathlib.Path(__file__).resolve().parent,
                           capture_output=True, text=True).stdout.strip()
ROOT = pathlib.Path(_toplevel) if _toplevel else pathlib.Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
# Where this module physically sits. In the classic INSTALL.md section 1
# layout that is <repo>/process/upstream/tools/, NOT <repo>/tools/ -- ROOT
# is deliberately the consuming repo's own root (see the long comment
# above), so `ROOT / 'tools' / x` names a directory the vendored audit
# tools are not in. Every check that reaches for a sibling tool goes
# through _tool_path() rather than assuming one layout or the other.
_HERE_TOOLS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import split_practices as sp

# practice: one-formatter-per-quantity -- every moment in time this project
# writes down comes from ONE module, in the person's zone, carrying its
# offset. Never a bare datetime.date.today(): that is the container's UTC.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import precedent_time  # noqa: E402
# The one registry of files read from a set's own folder
# (spec/SET_COPY_CARRIES_WHAT_THE_ENGINE_READS_PLAN.md).
import precedent_set_files as _psf  # noqa: E402
import generated_blocks  # noqa: E402
try:                                     # practice: upstream-fix
    from precedent_repo_id import same_repo  # noqa: E402
except ImportError:
    # This file is also copied on its own, into a fixture or a repository
    # with no engine beside it; there, folded text is the same test.
    def same_repo(a, b):
        def norm(x):
            return str(x or '').strip().rstrip('/').removesuffix('.git').lower()  # repo-name-compare: ok -- fallback when the helper is absent
        return bool(norm(a)) and norm(a) == norm(b)


# Which trees this repo MIRRORS from somewhere else, and therefore may not
# edit. precedent_resolve.mirrored_prefixes() is the one place that question
# is answered -- its own docstring carries the reasoning and the incident.
# Several checks here need it, and each of them used to hardcode
# 'process/upstream/', which is INSTALL.md §1's layout and invisible to a §0
# install. Cached because it reads files and is asked once per check.
#
# It never raises, so the only thing guarded is the import: precedent_check.py
# ships into source sets, which vendor it without precedent_resolve.py.
_MIRRORED_CACHE = {}
_RECEIVED_CACHE = {}


def _received_owners(repo=None):
    """-> {path or prefix: owner} for the files this repo received rather
    than wrote -- precedent_practice_refs.received_owners(), the one answer,
    cached. {} when it cannot be imported, so nothing is dropped and every
    finding still reports."""
    key = str(repo or ROOT)
    if key not in _RECEIVED_CACHE:
        try:
            import precedent_practice_refs as ppr
            _RECEIVED_CACHE[key] = ppr.received_owners(repo or ROOT)
        except Exception:                           # practice: fail-gracefully
            _RECEIVED_CACHE[key] = {}
    return _RECEIVED_CACHE[key]


def _received_owner(rel, repo=None):
    """Who wrote `rel`, when this repo received it; None when it is this
    repo's own."""
    if not rel:
        return None
    try:
        import precedent_practice_refs as ppr
    except Exception:                               # practice: fail-gracefully
        return None
    return ppr.received_owner(rel, _received_owners(repo))


def _declared_level(src):
    """precedent_resolve.declared_level -- a declared source's level, with
    the older `team` read as `shared` -- the one way a check here compares a
    level. Guarded like _mirrored: without a resolver beside this copy only
    the raw field is there."""
    try:
        import precedent_resolve as pr
    except Exception:                                           # noqa: BLE001
        return src.get('level') if isinstance(src, dict) else None
    return pr.declared_level(src)


def _mirrored(repo):
    """-> tuple of repo-relative prefixes this repo mirrors; () if none."""
    key = str(repo)
    if key not in _MIRRORED_CACHE:
        try:
            import precedent_resolve as pr
            _MIRRORED_CACHE[key] = tuple(pr.mirrored_prefixes(repo))
        except Exception:
            _MIRRORED_CACHE[key] = ('process/upstream/',)
    return _MIRRORED_CACHE[key]


# --------------------------------------------------------------------------
# The one code path: a failure message is the practice's own Rule.
# --------------------------------------------------------------------------

def rule_of(slug):
    path = _practice_file(slug)
    if path is None:
        # Two very different reasons a slug has no practice file, and saying
        # "no practice file" for both reads as a broken install for the one
        # that is working exactly as designed. A practice_backed=False check
        # enforces a property of the ENGINE and never had a catalogue
        # practice; a practice_backed one whose file is absent is either a
        # withheld private source or a genuine gap.
        reg = CHECKS.get(slug) or {}
        if not reg.get('practice_backed', True):
            return (f'({slug} enforces a property of the engine itself, not a '
                    f'catalogue practice -- there is no practices/{slug}.md by '
                    f'design. The check\'s own description above is the rule.)')
        # A check that binds a PUBLISHER runs in a source set, where the
        # practice text is upstream BY DESIGN rather than missing -- see
        # run()'s gate. The failure message is still the rule; it just has
        # to name where the rule is, because this repo cannot print it.
        if reg.get('binds_publishers') and _publishes_practices():
            where = _upstream_practice_url(slug) or (
                f'practices/{slug}.md in the repository this engine was '
                f'vendored from')
            return (f'(this repo PUBLISHES practices and does not vendor '
                    f'{slug}\'s own text, so the Rule cannot be printed here. '
                    f'It binds what this repo publishes all the same. Read it '
                    f'at: {where})')
        # Same shape, other gate: a check this repo opted into by keeping the
        # registry that carries the rule (check()'s `binds_when`). The text is
        # upstream by design here too -- the repo declared a number, it did not
        # vendor the practice -- so name where to read it rather than reporting
        # a gap the repo does not have.
        opted = [rel for rel in (reg.get('binds_when') or ())
                 if (ROOT / rel).exists()]
        if opted:
            where = _upstream_practice_url(slug) or (
                f'practices/{slug}.md in the repository this engine was '
                f'vendored from')
            return (f'(this repo opted into {slug} by keeping '
                    f'{opted[0]}, and does not vendor the practice\'s own '
                    f'text, so the Rule cannot be printed here. The finding '
                    f'above carries the remedy. Read the Rule at: {where})')
        return f'(no practice file for {slug})'
    try:
        _fm, sections = sp._read_practice_file(path)
    except sp.PracticeFileError as e:
        return f'({slug}: {e})'
    return sections.get('rule', '').strip() or f'(no Rule recorded for {slug})'


class NotApplicable(Exception):
    """Raised by a check that could not run. Reported as SKIPPED, never PASS."""


class Finding:
    """`where` is what prints; the file a finding is about is `path` when a
    check passes one, else `where` up to its first colon (the "file:line"
    most checks write). The runner reads it to drop findings on files this
    repo received, and --changed-files-only to keep findings on the change.

    `cause` is the path whose change produced the finding, when that is not
    the file it sits in: a stranded mention sits in a file the change never
    touches, and is still that change's doing. --changed-files-only keeps a
    finding whose cause this change deleted or renamed."""

    def __init__(self, where, detail, path=None, cause=None):
        self.where, self.detail = where, detail
        self.path = path
        self.cause = cause

    def file(self):
        if self.path is not None:
            return self.path
        return str(self.where or '').split(':', 1)[0].strip()

    def __str__(self):
        return f'{self.where}: {self.detail}' if self.where else self.detail


class Unverified(Finding):
    """Something a check LOOKED AT and could not resolve -- not a violation,
    and emphatically not a pass.

    A check answers a question about this repository, and some of what it is
    pointed at lives outside it: a generated file mirrored in from the repo
    that builds it names a source no clone here contains. Reporting that as a
    violation blames a header that is correct, and reporting it as a pass
    claims a verification that never happened -- the two failures the
    2026-09-12 report of generated-edit-goes-upstream caught between them,
    one per attempted wording.

    Printed as COULD NOT VERIFY, by file, on every run, and counted
    separately in the summary. It does not fail the run: nobody in the repo
    holding the mirror can act on it, and a finding nobody can act on is how
    a gate becomes wallpaper (practice: checkable-gets-checked). `--strict`
    does fail on it, alongside a skipped check, for a caller that has decided
    could-not-verify is not good enough here.

    practice: fail-gracefully -- clause 1, "never let a degraded result look
    complete"."""


CHECKS = {}


def check(slug, scope, what, blind_to, advisory=False, practice_backed=True,
          binds_publishers=False, binds_when=(), selects_on=(),
          judges_received=False, advisory_term=None, existence_only=False,
          selects_on_removal=False, skips_in_sets=None):
    """Register a check. `blind_to` is what it does NOT catch, printed by
    --explain -- a check's limits belong beside it, not in a document that
    drifts from it.

    `practice_backed=False` marks a check that enforces a property of the
    engine itself rather than a catalogue practice, so it has no
    `practices/<slug>.md` to be in force. Every other check is gated on
    its practice actually resolving in THIS repo (see `run()`): this file
    is vendored into consuming repos, and a check for a practice a
    consumer does not have is a finding it can never act on.

    `binds_publishers=True` marks a check whose subject is the practice
    FILES a repo publishes, so it binds any repo that publishes a
    practices/ tree even where that practice's own text is not vendored
    in. It exists because the gate below, correct for a consumer, is
    exactly wrong for a practice SOURCE set: a source set's practices/
    holds its own practices only, so every other level's check skips
    there -- permanently, since it resolves no sources and materializes
    nothing into itself. (Since 2026-10-30 a set's checks also see the
    practices of the sources it declares -- _declared_source_practice_dirs
    -- so this flag now matters where those are not on disk, as in a set's
    own CI.) Measured 2026-09-12 in a shared source: 12 checks
    passed and 42 SKIPPED, all 42 for that one reason. The cost was
    already paid once -- a practice file there shipped a relative link to
    a file materialization does not copy, live in the publishing set and
    dead in every repo that received the catalogue, and the rule that
    catches exactly that was one of the 42. A consuming repo found it, a
    sync late (practice: cite-the-incident).

    Set it only where the check's subject really is the published
    practice tree, and only where the check is known to FUNCTION in a
    source set -- the flag removes the gate, it does not make a check
    that needs resolved sources suddenly work without them.

    `binds_when` is a tuple of repo-relative paths whose PRESENCE is the
    repo's own opt-in, and lifts the same gate. Some rules are carried by
    a registry file a repo maintains rather than by the practice text: a
    repo that wrote a number down has asked for it to be enforced, and
    making it ALSO vendor the practice file is a second, undocumented
    condition nobody meets on purpose.

    The cost, measured 2026-09-22: `precedent-individual` declares its
    surfaces and their ceilings in `tools/session_load_budgets.json` and
    does not carry `practices/session-load-budget.md`. So `AGENTS.md`
    sat at 2,276 tokens against the 1,800 that registry declares -- 476
    tokens, 26% over -- with every check green, and the skip line read
    "this check belongs to a source this repo does not resolve", which is
    true of the practice and wrong about the registry: the registry was
    right there.
    It surfaced because somebody ran `tools/session_load_trend.py` by
    hand.

    The same reasoning as `binds_publishers` and the same bar: set it
    only where the named file really is the subject, and only where the
    check FUNCTIONS without the practice text -- a check whose findings
    quote a Rule the repo cannot read has not been helped by running.
    `rule_of` still prints "(no practice file for ...)" there, so a check
    binding this way owes its whole remedy in its own finding text, the
    way this one's does.

    `selects_on_removal=True` selects this check whenever the change deletes
    or renames a file away, whatever it touched otherwise. A check whose
    subject is what a removal strands -- rename-updates-links -- applies to
    `**` and so was reachable only by the rotation: a consumer commit
    moving about twenty files ran it as "not run this invocation", and a
    stale path in a stylesheet comment reached the merge check
    (2026-10-07).

    `selects_on` is a tuple of path globs naming the files this check's
    verdict actually depends on. A commit touching any of them SELECTS this
    check for that run, the same way a practice's own `applies_to` globs
    already select a practice-backed one (`_scoped_tree_slugs`, tier 2).

    WHY IT EXISTS, and it is the hole `practice_backed=False` opened
    without anyone noticing. Tier 2 reads its globs off
    `practices/<slug>.md` -- and a check enforcing a property of the ENGINE
    has no practice file by design. So every one of those checks fell
    straight through to tier 3, the rotation, and could be reached ONLY by
    its turn coming up: no file you touched could ever summon it. Measured
    2026-09-22, on 18 of them at once.

    The cost, same day: a fix to `.claude/hooks/freshness-guard.sh` landed
    in that copy and not in the template every other repo installs.
    `dogfooded-hooks-match-template` exists for precisely that, was not in
    that commit's rotation slice, and stayed silent. It surfaced only
    because a session ran it by name on a hunch -- which is not a mechanism
    (practice: upstream-fix). One commit later and the drifted template
    would have shipped.

    An over-broad glob costs a little runtime; a missing one leaves the
    rotation exactly as it was. So this only ever ADDS selection, and
    getting it wrong is never how a check stops running.

    `advisory=True` is distinct from a practice's own frontmatter
    `severity:` field (precedent_resolve.py's `severity: blocking`, about
    which SOURCE wins when two levels disagree) -- this is about whether
    THIS enforced check's own findings fail the run. Not exposed as a CLI
    flag or a general mechanism: a check is advisory only when a specific,
    dated incident justifies it (see parallel-artifact-ledger's own
    comment, 2026-09-05), the same bar checkable-gets-checked sets for
    leaving a practice advisory-only in the first place.

    `advisory_term` says whether that is forever, and every advisory check
    must give one (`advisory-checks-declare-their-term` enforces it):

      {'term': 'permanent', 'why': '...'}
          the check flags something only a person can judge, so it warns
          and never stops work, by design;
      {'term': 'temporary', 'waiting_for': '...', 'owner': '...',
       'revisit': 'YYYY-MM-DD'}
          it should stop work one day, but switching that on now would
          break something nobody can fix yet. Past `revisit` it is
          reported until someone switches it on, moves the date with a
          reason, or makes it permanent -- it never switches itself, the
          same design as a practice's `expires:`.

    WHY (2026-10-05): frontmatter-field-order was made advisory on
    2026-09-26 "until the practice sets have taken the engine update", a
    condition written only in a docstring, with no date and no owner. A
    temporary advisory looked exactly like a permanent one, so nothing came
    back to it, and nothing in any update ran the fixer it waited for
    (spec/PRACTICE_STANDING_AND_RECHECK_PLAN.md, Part 1 step 3).

    `existence_only=True` marks a check that confirms a practice's own
    machinery exists and can never report that the practice went
    unfollowed. layered-practice-packs does not count such a check as a
    route to a session: the routing audit passed as reachable through one
    for a month while nothing ever prompted anyone to run it
    (gotcha-2026-10-05-a-practice-routed-only-by-its-own-files-is-never-
    shown-to-anyone).

    `skips_in_sets` is the reason a check's subject is a project repo's,
    which a practice SET is not, so the check reports SKIPPED there with
    that reason. Needed once a set's checks see the rules its declared
    sources carry (_declared_source_practice_dirs, 2026-10-30): measured
    across the three sets that day, four universal checks went red in
    every one for a file a set does not keep by design, beside real
    findings nobody had seen. A sentence, never True: the skip line is
    the only place a reader learns why.

    `judges_received=True` keeps this check's findings on files the repo
    RECEIVED -- another source's materialized practice or check, the
    vendored engine, a mirrored tree (precedent_practice_refs.py's
    received_owners()). Every other check has those findings dropped by
    run(), once, and counted in a note naming the source that owns them:
    that source's own run judges the file, and an edit here lasts until the
    next sync. Before 2026-09-29 each check had to remember that skip on its
    own, and checks-use-generated-blocks went live without it and judged a
    consumer's received check files. Set it only on a check whose subject
    IS the received copy -- a hand edit that diverged from what was shipped,
    or a received file that fails to resolve here -- because that finding
    is the consumer's to act on (revert the edit, refresh the copy)."""
    def deco(fn):
        CHECKS[slug] = dict(slug=slug, scope=scope, fn=fn, what=what,
                            blind_to=blind_to, advisory=advisory,
                            practice_backed=practice_backed,
                            binds_publishers=binds_publishers,
                            binds_when=tuple(binds_when),
                            selects_on=tuple(selects_on),
                            judges_received=judges_received,
                            advisory_term=advisory_term,
                            existence_only=existence_only,
                            selects_on_removal=selects_on_removal,
                            skips_in_sets=skips_in_sets)
        return fn
    return deco


# The commit-identity checks the engine ships in tools/ (2026-10-10), which
# register_materialized_checks() registers beside the materialized ones.
ENGINE_IDENTITY_CHECKS = ('check_commit_author.py', 'check_commit_dates.py')


def register_materialized_checks():
    """Register one CHECKS entry per `tools/checks/check_*.py` script this
    repo's sources materialized into it (precedent_materialize.py writes
    them there from every declared source's own tools/checks/).

    WHY THIS EXISTS. Until this ran, nothing anywhere invoked those
    scripts. `precedent_materialize.py` copied them in, `precedent_land.py`
    refused to land a shared or individual practice without one, and
    `spec/PRIVATE_ENFORCEMENT_BRIEF.md` told a private set how to write
    them -- and then a consuming repo held fourteen real, tested check
    scripts (nine in precedent-shared-repo-maintenance, five in
    precedent-individual, as of 2026-09-06) that no command ever ran. The
    enforced channel was live for the universal catalogue and hollow for
    exactly the sources an adopting team writes for itself.

    The contract every one of those scripts already keeps, and this
    depends on: no arguments; `ROOT` derived from its own location
    (`<repo>/tools/checks/check_x.py` -> `<repo>`), so it audits the repo
    it was materialized INTO, not its source; exit 0 and print nothing
    when clean; exit 1 and print the finding when violated; exit 2 for
    "could not run" (reported SKIPPED, never PASS, per this module's own
    rule). Any other exit status is the script's own bug and is reported
    as ERROR, which is neither a pass nor a violation.

    The slug is taken from whichever practice's `checked_by` names the
    script, so a finding names the practice and prints its Rule like
    every other check here -- falling back to the filename only when no
    practice claims it (a hand-dropped orphan, which the consuming repo's
    own materialized-tree check is the thing that catches)."""
    # Built a segment at a time, deliberately: the literal spelling
    # `ROOT / 'tools' / '<name>'` is exactly what the
    # vendored-engine-file-refs-resolve check scans for, and this
    # directory is one a source materializes rather than one the engine
    # ships — a hardcoded reference to it would be a false violation on
    # every repo that has no per-source check scripts at all.
    # Two directories, because a source's check script reaches this repo by
    # two different routes:
    #
    #   tools/checks/       -- what precedent_materialize.py WROTE here, from
    #                          every source this repo resolves. The normal
    #                          case, in any consuming repo.
    #   local/tools/checks/ -- a repo-local source's own scripts, read in
    #                          place. A repo that IS one of its own sources
    #                          (Precedent itself: `path: "."`) cannot
    #                          materialize into itself -- materialize()
    #                          refuses that by name, since its output
    #                          directory would be the source's only copy --
    #                          so nothing ever copies these to tools/checks/.
    #
    # Built a segment at a time, deliberately: the literal spelling
    # `ROOT / 'tools' / '<name>'` is exactly what the
    # vendored-engine-file-refs-resolve check scans for, and these are
    # directories a source supplies rather than ones the engine ships -- a
    # hardcoded reference would be a false violation on every repo with no
    # per-source check scripts at all.
    checks_dirs = [(ROOT / 'tools').joinpath('checks'),
                   (ROOT / 'local').joinpath('tools', 'checks')]
    checks_dirs = [d for d in checks_dirs if d.is_dir()]
    # The two commit-identity checks are ENGINE files since 2026-10-10, one
    # copy in tools/ for every repository (check_commit_dates.py's header
    # says why). Registered first, so a stale copy a source still
    # materializes under tools/checks/ never runs in their place.
    engine_scripts = [(ROOT / 'tools').joinpath(n) for n in ENGINE_IDENTITY_CHECKS]
    engine_scripts = [f for f in engine_scripts if f.is_file()]
    if not checks_dirs and not engine_scripts:
        return
    claimed = {}
    for d in ((ROOT / 'practices'), (ROOT / 'local' / 'practices')):
        for f in sorted(d.glob('*.md')):
            try:
                fm, _sections = sp._read_practice_file(f)
            except sp.PracticeFileError:
                continue
            cb = (fm.get('checked_by') or '').strip().strip('"').strip("'")
            if cb.endswith('.py') and ('/checks/' in cb or pathlib.PurePath(cb).name
                                       in ENGINE_IDENTITY_CHECKS):
                claimed[pathlib.PurePath(cb).name] = fm.get('slug', f.stem)

    # One script per FILENAME, and the materialized copy wins. The two
    # locations require different `ROOT` depths from the same file --
    # `tools/checks/x.py` counts three parents up to the repo root,
    # `local/tools/checks/x.py` four -- and a script hardcodes whichever
    # one it was written for. A repo-local source that is ALSO materialized
    # therefore has two byte-identical copies of every check, exactly one
    # of which resolves ROOT correctly, and this used to run both and let
    # alphabetical order decide which finding you saw: `local/...` sorts
    # before `tools/...`, so the WRONG one won every time.
    #
    # 2026-09-06, in a real consuming repo: two of its own repo-local
    # checks reported `no book-*/ directory exists` and `README.md: file
    # does not exist` about files sitting in plain view. Both scripts were
    # correct; run from `local/tools/checks/` their ROOT resolved to
    # `<repo>/local`, where indeed neither exists. Preferring the
    # materialized copy is right in both directions -- a repo that cannot
    # materialize into itself (Precedent's own `path: "."` source) has no
    # `tools/checks/` at all, so its `local/` scripts still run in place,
    # which is what they are written for.
    by_name = {f.name: f for f in engine_scripts}
    for d in checks_dirs:
        for s in sorted(d.glob('check_*.py')):
            by_name.setdefault(s.name, s)   # checks_dirs is in preference order
    for script in sorted(by_name.values()):
        slug = claimed.get(script.name, script.stem)
        if slug in CHECKS:          # a built-in check already owns this slug
            continue
        rel = str(script.relative_to(ROOT)).replace('\\', '/')

        def _run_script(ctx, _script=script, _rel=rel):
            r = subprocess.run([sys.executable, str(_script)],
                               cwd=str(ROOT), capture_output=True, text=True)
            out = (r.stdout + r.stderr).strip()
            if r.returncode == 0:
                return []
            if r.returncode == 2:
                raise NotApplicable(out or f'{_rel} reported it could not run')
            if r.returncode != 1:
                raise RuntimeError(
                    f'{_rel} exited {r.returncode} (expected 0 clean, 1 '
                    f'violated, or 2 could-not-run): {out or "no output"}')
            # Keep the script's findings and drop its own header and its
            # own copy of the Rule: the runner prints the Rule for every
            # check here, through one code path, so letting the script's
            # copy through too would print it twice and let the two
            # spellings drift.
            return script_findings(_rel, out, ROOT)

        CHECKS[slug] = dict(
            slug=slug, scope='tree', fn=_run_script,
            selects_on=script_selects_on(script),
            what=f'whatever {rel} checks — a check script supplied by one '
                 f'of this repo\'s own practice sources',
            blind_to=f"anything {rel} does not look at; its own limits are "
                     f"documented in its docstring, not here",
            advisory=False, practice_backed=True,
            # practice: session-load-budget's own binds_when reasoning,
            # applied here: a repo that keeps a materialized check SCRIPT
            # tracked has opted into enforcing it, whether or not it also
            # carries the practice's own (often private) prose. Without
            # this, run()'s "practice not in force" gate skipped every
            # fallback-slug script unconditionally -- found 2026-09-22 in
            # BestPractice, which permanently tracks check_commit_author.py
            # and check_buenos_aires_dates.py (commit 9d16b6ae; both engine
            # files in tools/ since 2026-10-10) with no
            # practices/*.md for either (that text is precedent-individual's,
            # private): `precedent_check.py --only check_commit_author`
            # reported SKIPPED "this check belongs to a source this repo
            # does not resolve" even under --full-sweep, on every commit,
            # regardless of its actual history -- the enforced channel this
            # whole function exists to open was dead on arrival for exactly
            # the two checks it was written to carry. The push gate
            # (commit-identity-push-gate.sh) was unaffected -- it runs the
            # script directly -- but its own comment assumed
            # precedent_check.py "runs both, but on a rotation slice",
            # which was false; this makes it true.
            binds_when=(rel,),
            # Its one finding is labelled with the SCRIPT's path, which is
            # itself a received file in every consumer, not with the file
            # the script judged. Dropping findings on received files by
            # path would silence every source-supplied check in every
            # consuming repo, so this keeps them all.
            judges_received=True)


# A CHECK SCRIPT'S INPUTS. A script check is selected by its practice's
# applies_to (tier 2 of _scoped_tree_slugs), which names the file the
# practice is ABOUT -- not everything the script reads. A consumer's check
# that every practice naming a page is listed on that page read the practice
# files' applies_to; a new practice naming the page landed without its row,
# no file the change touched matched the page's glob, the rotation left the
# check for a later commit, and main went red after a Produce (a consumer's
# root-issues report, 2026-10-19). Two ways in, both only ever ADDING
# selection, like `selects_on` on a built-in check:
#   - declared: a top-level `SELECTS_ON = ("glob", ...)` in the script,
#     read without running it;
#   - inferred: a script that reads practices' `applies_to` depends on every
#     practice file, so it is selected whenever one changes.
_PRACTICE_FILE_GLOBS = ('practices/*.md', 'local/practices/*.md')
_READS_APPLIES_TO = re.compile(r"""['"]applies_to['"]|applies_to\s*:""")


def script_selects_on(script):
    """-> the globs that select check script `script` for a run: its own
    SELECTS_ON declaration, plus the practice files when it reads
    `applies_to`."""
    import ast
    try:
        text = pathlib.Path(script).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return ()
    globs = []
    try:
        body = ast.parse(text).body
    except SyntaxError:
        body = []
    for node in body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'SELECTS_ON'):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue
            if isinstance(value, str):
                value = (value,)
            globs += [g for g in value if isinstance(g, str) and g != '**']
    if _READS_APPLIES_TO.search(text):
        globs += [g for g in _PRACTICE_FILE_GLOBS if g not in globs]
    return tuple(globs)


# A finding line that opens with a path the repository has: `x.md:12: ...`,
# `x.md: ...` or `x.md is ...`. Read as that path, never as a word.
_FINDING_PATH_RE = re.compile(r'^([\w./@+-]+?)(?::\d+)?(?::|\s|$)')


def script_findings(rel, out, root):
    """-> the Findings in a check script's output, one per finding, each
    labelled with the file it names where it names one the repository has,
    else with the script.

    WHY (2026-10-07, a consuming repository). Until then a script's findings
    were bundled into ONE finding labelled with the script's own path. A
    push judges only what it changes (--changed-files-only), and on the push
    that brings a newly synced check its script IS a changed file -- so every
    finding about the rest of the repository came along with it: a one-file
    note was refused over a book kept as a source and a settings hook nobody
    had touched. Labelled with the file each one names, the same rule judges
    them as it judges every other check: a finding on a file the push
    changes still refuses; the rest wait for the full check, which a Debut
    runs on the whole repository.

    A finding is a line at the output's outermost indentation; a line
    indented deeper continues the one above it. The script's header line
    (VIOLATION:) and its own copy of the Rule are dropped, since the runner
    prints the Rule for every check through one code path."""
    raw = []
    for line in out.splitlines():
        if line.strip().rstrip(':').lower() == 'the rule':
            break
        if line.strip().startswith('VIOLATION:') or not line.strip():
            continue
        raw.append(line)
    if not raw:
        return [Finding(rel, 'reported a violation with no detail')]
    depth = min(len(l) - len(l.lstrip()) for l in raw)
    groups = []
    for line in raw:
        if groups and len(line) - len(line.lstrip()) > depth:
            groups[-1].append(line.strip())
        else:
            groups.append([line.strip()])
    found = []
    root = pathlib.Path(root)
    for g in groups:
        text = '\n    '.join(g)
        m = _FINDING_PATH_RE.match(g[0])
        path = m.group(1).rstrip('.,;') if m else ''
        if path and '/' in path or (path and '.' in path.strip('.')):
            if (root / path).exists():
                found.append(Finding(path, text[len(m.group(0)):].lstrip(' :')
                                     if text.startswith(path) else text))
                continue
        found.append(Finding(rel, text))
    return found


def _practice_file(slug):
    """Where `rule_of` would find this slug's practice file, or None.

    The three layouts a practice file can be in, in the order they are
    searched: the materialized `practices/` tree (what
    precedent_materialize.py writes from every resolved source), a
    repo-local source's own `local/practices/`, and
    `process/upstream/practices/` -- the classic pre-Precedent vendoring
    layout INSTALL.md §1 still installs, where the catalogue never lands
    at the repo root at all. rule_of() searched only the first two, so in
    a §1 dependent repo every violation printed "(no practice file for
    ...)" where the Rule belonged -- and the whole design of this module
    is that the failure message IS the rule.

    A fourth place, in a practice SET only: the `practices/` of each
    source the set itself declares in precedent.json -- for every set,
    universal at `../BestPractice`. A set materializes nothing, so its
    `practices/` holds its own catalogue and none of universal's, and until
    2026-10-30 every universal check skipped there as "not in force": a
    session rooted in a set read universal's rules at session start and
    ran 3 of its 45 checks. The set's own declaration is what puts those
    rules in force for it, so it is what switches their checks on; the
    person's individual set is not read here, so a set's gate does not
    depend on who runs it (Morgan, 2026-10-30: "Act. Let's build this")."""
    for rel in (('practices', f'{slug}.md'),
                ('local', 'practices', f'{slug}.md'),
                ('process', 'upstream', 'practices', f'{slug}.md')):
        p = ROOT.joinpath(*rel)
        if p.exists():
            return p
    if _publishes_practices():
        for src in _declared_source_practice_dirs():
            p = src / f'{slug}.md'
            if p.exists():
                return p
    return None


_DECLARED_SOURCE_DIRS = None


def _declared_source_practice_dirs():
    """-> the `practices/` directory of each source this repo's own
    precedent.json declares, at the path it declares, in declaration order,
    leaving out this repo itself, its repo-local and individual sources and
    any that is not on disk. Only the repo's declaration: the sets a person
    brings (precedent_resolve.declared_source_paths adds those) would make
    the gate differ by who runs it. Read without load_config(), which can
    clone and self-heal: a check run must not change the disk to decide
    what it checks."""
    global _DECLARED_SOURCE_DIRS
    if _DECLARED_SOURCE_DIRS is None:
        out = []
        try:
            import precedent_resolve as pr
            own = (ROOT / 'practices').resolve()
            for entry in pr.declared_sources(ROOT):
                if pr.declared_level(entry) in ('repo-local', 'individual') \
                        or not entry.get('path') or pr.is_vendored(entry):
                    continue
                d = pr._declared_path(ROOT, entry['path']) / 'practices'
                if d.is_dir() and d.resolve() != own:
                    out.append(d)
        except Exception:                                    # noqa: BLE001
            out = []
        _DECLARED_SOURCE_DIRS = tuple(out)
    return _DECLARED_SOURCE_DIRS


_ENGINE_MANIFEST = None


def _engine_manifest():
    """This repo's vendored-engine manifest, or {} where it has none.

    Absent in BestPractice itself -- the engine's origin vendors nothing
    into itself -- and present in every repo the engine was vendored INTO,
    recording the `kind` it was vendored as and the repo and branch it came
    from."""
    global _ENGINE_MANIFEST
    if _ENGINE_MANIFEST is None:
        try:
            _ENGINE_MANIFEST = json.loads(
                (ROOT / 'tools' / 'ENGINE_MANIFEST.json')
                .read_text(encoding='utf-8'))
        except (OSError, ValueError):
            _ENGINE_MANIFEST = {}
    return _ENGINE_MANIFEST


def _publishes_practices():
    """True where this repo is a practice SOURCE set -- it authors the
    practices/ tree it publishes, and materializes nothing into itself.

    Read from the DECLARED `kind` in tools/ENGINE_MANIFEST.json, which
    precedent_vendor_engine.py writes as 'source' or 'consumer' and reads
    back for its own status and refresh verbs. Never inferred from the
    directory layout: an authored practices/ tree and a materialized one
    look identical on disk, which is the whole reason the kind is declared
    rather than detected -- the same reasoning this module's own
    `declared-base-branch` check enforces for a base branch, one level over."""
    return (_engine_manifest().get('kind') == 'source'
            and (ROOT / 'practices').is_dir())


def _upstream_practice_url(slug):
    """Where this slug's practice text lives upstream, or None.

    Built from the manifest's own record of where this engine was vendored
    from, so it names the branch the vendoring actually tracked instead of
    guessing one."""
    m = _engine_manifest()
    repo, branch = m.get('source_repo'), m.get('source_branch')
    if not repo or not branch:
        return None
    return f"{repo.rstrip('/')}/blob/{branch}/practices/{slug}.md"


# --------------------------------------------------------------------------
# Scope
# --------------------------------------------------------------------------

def _git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=str(cwd or ROOT),
                          capture_output=True, text=True)


def _ls_files_on_disk(*args, root=None):
    """`git ls-files ARGS`, minus any path no longer on disk.

    `ls-files` reads the INDEX, so a file deleted in the working tree and not
    yet staged is still listed -- and a check that then reads it reports a
    file that does not exist as unreadable. Found 2026-09-27 in a consumer
    taking an update: `checkin.py update` deleted two files upstream had
    dropped, the deep check ran before anything was staged, and
    timestamps-carry-offset failed the whole update on "could not be parsed"
    for a file that was simply gone. The tree a check judges is the one on
    disk, which is the one the commit will hold once it is staged. lexists,
    so a symlink that points nowhere is still listed and judged."""
    base = pathlib.Path(root or ROOT)
    return [f for f in _git('ls-files', *args, cwd=base).stdout.split()
            if f and os.path.lexists(base / f)]


def _instructions_file():
    """The file a session's harness actually loads. AGENTS.md is the
    convention here; CLAUDE.md @-includes it."""
    for name in ('AGENTS.md', 'CLAUDE.md'):
        p = ROOT / name
        if p.exists():
            return name, p.read_text(encoding='utf-8', errors='ignore')
    raise NotApplicable('this repo has no AGENTS.md or CLAUDE.md, so it has '
                        'no session instructions to check')


class Ctx:
    """What a check is asked about: the repository, and the change in scope."""

    def __init__(self, paths=None, rng=None, whole_tree=False):
        self.root = ROOT
        self.range = rng
        self.scope_reason = None
        if paths:
            self.changed = list(paths)
            self.added = [p for p in paths if not (ROOT / p).exists()
                          or not _git('cat-file', '-e', f'HEAD:{p}').returncode == 0]
            self.base = 'HEAD'
        elif whole_tree:
            self.changed = _ls_files_on_disk()
            self.added = []
            self.base = 'HEAD'
        elif rng:
            left = rng.split('..')[0]
            self.base = left
            st = _git('diff', '--name-status', rng).stdout.splitlines()
            self.changed = [l.split('\t')[-1] for l in st if l.strip()]
            self.added = [l.split('\t')[-1] for l in st if l.startswith('A')]
        else:
            self.base = 'HEAD'
            st = _git('status', '--porcelain').stdout.splitlines()
            self.changed, self.added = [], []
            for line in st:
                if len(line) < 4:
                    continue
                code, name = line[:2], line[3:].strip()
                if ' -> ' in name:
                    name = name.split(' -> ')[-1]
                self.changed.append(name)
                if 'A' in code or '?' in code:
                    self.added.append(name)
            if not self.changed:
                self._scope_to_branch()

    def _scope_to_branch(self):
        """A clean tree on a branch ahead of its base: judge the branch.

        A bare run on a clean checkout used to say "the working tree is
        clean, so no change is in scope" and pass every change-scope check
        without reading a line -- after the commit, which is exactly when a
        session runs it to see whether the branch is fit to push. Found
        2026-10-08 in a consumer: a branch renamed a page and left a stale
        key in a tool and lines in two ledgers; the push passed and the
        landing's full check failed on them. The work in scope once the tree
        is clean is what this branch carries and its base lacks, so that is
        what is judged. On the base itself, or with no base to compare
        against, nothing is in scope, and the note says which."""
        base = _published_default_branch()
        if base is None:
            self.scope_reason = ('the working tree is clean and there is no '
                                 'published base branch to compare against, '
                                 'so no change is in scope')
            return
        mb = _git('merge-base', base, 'HEAD')
        ahead = _git('rev-list', '--count', f'{base}..HEAD').stdout.strip()
        if mb.returncode != 0 or ahead in ('', '0'):
            self.scope_reason = (f'the working tree is clean and HEAD carries '
                                 f'nothing {base} lacks, so no change is in '
                                 f'scope')
            return
        fork = mb.stdout.strip()
        self.range = f'{fork}..HEAD'
        self.base = fork
        st = _git('diff', '--name-status', self.range).stdout.splitlines()
        self.changed = [l.split('\t')[-1] for l in st if l.strip()]
        self.added = [l.split('\t')[-1] for l in st if l.startswith('A')]
        self.scope_reason = (f'the working tree is clean, so the {ahead} '
                             f'commit(s) this branch carries since {base} are '
                             f'in scope')

    def added_files(self):
        """`git status --porcelain` collapses an untracked DIRECTORY to one
        entry ending in "/". The practice is about naming a file, so expand
        those rather than judging the directory entry -- which is also what
        stopped this check reporting a directory path as a file name."""
        out = []
        for f in self.added:
            p = ROOT / f
            if p.is_dir():
                out.extend(str(q.relative_to(ROOT)) for q in sorted(p.rglob('*'))
                           if q.is_file())
            else:
                out.append(f)
        return out

    def read(self, rel):
        p = ROOT / rel
        try:
            return p.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            return ''

    def read_base(self, rel):
        """The file as it was before this change, or None if it is new."""
        r = _git('show', f'{self.base}:{rel}')
        return r.stdout if r.returncode == 0 else None

    def changed_matching(self, pattern):
        rx = re.compile(pattern)
        return [f for f in self.changed if rx.search(f) and (ROOT / f).exists()]


# --------------------------------------------------------------------------
# Native checks
# --------------------------------------------------------------------------

def _strip_relative_prefix(path):
    """Drop leading `./` and `../` SEGMENTS from a relative path.

    NOT `lstrip('./')`. lstrip takes a character SET, so it eats every
    leading `.` and `/` it finds: `../.claude/hooks/x.sh` comes back as
    `claude/hooks/x.sh`, and the suggested GitHub URL built from it 404s on
    exactly the dotfile paths a harness adapter is made of.

    That bug shipped twice. It was found and fixed inline in the
    declined-adapters reader on 2026-09-21, and the identical expression
    survived in the travel check's suggested-fix line until a session
    vendoring a `.claude/hooks/` push gate was handed the mangled URL and
    reported it. One helper now, so there is no third site to miss."""
    while True:
        if path.startswith('./'):
            path = path[2:]
        elif path.startswith('../'):
            path = path[3:]
        else:
            return path


# Named apart from the link-TARGET pattern further down (2026-12-19). Both
# were called _MD_LINK_RE, so the later one replaced this one at import and
# _rule_prose kept every link's target and dropped its label: a repointed
# link read as new prose.
_RULE_LINK_LABEL_RE = re.compile(r'\[([^\]\n]*)\]\([^)\s]*\)')


# A Rule counts as REWRITTEN when the edit is big enough, in both absolute
# and relative terms, to be an act of authorship rather than an edit.
#
# Both thresholds are needed, and a plain similarity ratio is not enough:
# on a short Rule one swapped word is a large fraction of the text, and on
# a long one a genuine paragraph rewrite can be a small fraction. The
# character floor answers "is this more than a clause?" and the ratio
# answers "is this most of the rule?"; an authorship event clears both,
# and a rename, a typo fix or a repointed link clears neither.
_RULE_REWRITE_MIN_CHARS = 80
_RULE_REWRITE_MIN_SHARE = 0.15


def _rule_prose(sections):
    """A Rule's words, with link TARGETS dropped and the label kept."""
    return _RULE_LINK_LABEL_RE.sub(r'\1', sections.get('rule', '')).strip()


def _rule_was_rewritten(old_sections, new_sections):
    """Did this Rule actually get (re)written, or just edited?

    The check this serves demands a `## Story` from anyone who writes a
    rule, so what it needs to detect is authorship, not any difference at
    all. A plain string comparison detects any difference at all, and that
    was wrong twice in one day: a sweep repointing 67 broken relative
    links demanded a `## Story` from four inherited practices whose prose
    it had not touched a word of, and then a one-word product rename did
    the same. Both times the only ways to clear the demand were to invent
    an incident or to leave the defect unfixed -- and a demand nobody can
    honestly satisfy is worse than no demand, because it teaches people to
    route around the check.

    Link targets are normalized away outright (a target is not prose), and
    what remains is measured by how much actually changed -- see the two
    thresholds above for why both an absolute and a relative one are
    needed. Guessing wrong in the lenient direction costs a missing Story
    on a practice that already had one; guessing wrong in the strict
    direction costs the credibility of the check, which is worse."""
    before, after = _rule_prose(old_sections), _rule_prose(new_sections)
    if before == after:
        return False
    if not before or not after:
        return True          # added or emptied: authorship either way
    # autojunk=False is load-bearing, not a style choice. On sequences of
    # 200 elements or more, SequenceMatcher's default heuristic treats any
    # element appearing in more than 1% of the sequence as "popular junk"
    # and refuses to anchor on it -- which, for a character-level diff of
    # ordinary English, is every common letter. The alignment collapses:
    # swapping one word three times in a 582-character Rule measured as
    # 622 characters changed, a 107% share, where the true answer is 12
    # and 2%. That is the STRICT direction of being wrong, so it would
    # have re-created the false demand this function exists to remove,
    # only on long Rules where it is hardest to notice. Caught by the
    # harness case for exactly that scenario.
    changed = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in
                  difflib.SequenceMatcher(None, before, after,
                                          autojunk=False).get_opcodes()
                  if tag != 'equal')
    return (changed >= _RULE_REWRITE_MIN_CHARS
            and changed / len(before) >= _RULE_REWRITE_MIN_SHARE)


@check('no-duplication', 'tree',
       'a practice set carries no active copy of a practice its declared '
       'universal source also has active: it adds to that rule in a practice '
       'of its own, holding only what it adds',
       'a rule restated under a different slug, or a set copy of another '
       'set\'s rule; a universal source not cloned on this machine is passed '
       'over (could not be read is not a duplicate). A set that says it is '
       'retired is passed over: its copies leave with it.',
       binds_publishers=True, selects_on=('practices/*.md',))
def _no_duplication(ctx):
    """Morgan, 2026-10-06 (strength: decided): "rules should not be repeated,
    but supporting repos can have additions for them". Four practices lived
    as full copies in universal and in the ladder set, the set's copy
    overriding universal's to change a few ladder sentences, and every edit
    had to be made twice; the same day three of them were missed on the
    first pass. universal-change-reaches-overrides only named the copies, in
    universal, after the fact. This refuses the copy where it lives."""
    try:
        src = json.loads((ROOT / 'precedent-source.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('this repo is not a practice source (no precedent-source.json)')
    if not isinstance(src, dict) or _declared_level(src) == 'universal':
        raise NotApplicable('universal is where the one full copy lives')
    if src.get('retired'):
        raise NotApplicable('this set says it is retired; its copies leave with it')
    try:
        import precedent_resolve as _pr
        sources = _pr.load_config(str(ROOT))
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'the declared sources could not be read ({e})')
    uni = [pathlib.Path(s['path']) for s in sources if _declared_level(s) == 'universal']
    uni = [u for u in uni if (u / 'practices').is_dir()]
    if not uni:
        raise NotApplicable('no universal source is cloned here to compare with')

    def active(text):
        m = re.search(r'^status:\s*(\S+)', text or '', re.M)
        return bool(m) and m.group(1).strip('"\'') == 'active'
    out = []
    for f in sorted((ROOT / 'practices').glob('*.md')):
        try:
            mine = f.read_text(encoding='utf-8')
        except OSError:
            continue
        if not active(mine):
            continue
        for u in uni:
            try:
                theirs = (u / 'practices' / f.name).read_text(encoding='utf-8')
            except OSError:
                continue
            if active(theirs):
                out.append(Finding(
                    f'practices/{f.name}',
                    f'universal has its own active {f.stem}; this set repeats it '
                    f'instead of adding to it. Keep only what this set adds, in a '
                    f'practice of its own (e.g. {f.stem}-on-<this set>) that names '
                    f'{f.stem}, and mark this copy deduplicated'))
                break
    return out


@check('universal-change-reaches-overrides', 'change',
       'a change to a universal practice names each shared set that carries its '
       'own active copy of the same slug -- that copy overrides this one for '
       'everyone who declares or brings the set, so the change does not reach '
       'them until it is made there too',
       'whether the change belongs in the copy at all: a copy differs from '
       'universal on purpose, so the finding names it and a person judges. A set '
       'not cloned on this machine is passed over. It fires only in the '
       'universal source itself, and only on a change below the frontmatter.',
       advisory=True, practice_backed=False,
       advisory_term={'term': 'permanent',
                      'why': 'whether a universal change applies to a set\'s '
                             'deliberately different copy is a judgment, and the '
                             'set may be one this session cannot push to'},
       selects_on=('practices/*.md',))
def _universal_change_reaches_overrides(ctx):
    """2026-10-05: the ladder set's copies of the-boildown and
    vendor-update-runbook override universal's for everyone who brings the
    ladder, and fell behind within three days -- four of universal's changes
    never reached them, one of them made by a session that had just edited
    universal's copy itself. Universal's own Story said "edit both"; a
    sentence in a Story is read by nobody at the moment of the edit. This
    says it at the push that makes the change (BestPractice's very deep
    check, 2026-10-05, pass 3)."""
    try:
        src = json.loads((ROOT / 'precedent-source.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    if not isinstance(src, dict) or _declared_level(src) != 'universal':
        return []
    changed = []
    for f in ctx.changed_matching(r'^practices/[^/]+\.md$'):
        old = ctx.read_base(f)
        body = ctx.read(f).split('\n---\n', 1)[-1]
        if old is not None and old.split('\n---\n', 1)[-1] == body:
            continue                    # a frontmatter-only edit
        changed.append(f)
    if not changed:
        return []
    try:
        import precedent_resolve as _pr
        sources = _pr.load_config(str(ROOT))
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'the declared sets could not be read ({e})')
    out = []
    for f in changed:
        slug = pathlib.PurePosixPath(f).stem
        for s in sources:
            if _declared_level(s) in ('universal', 'repo-local'):
                continue
            copy = pathlib.Path(s['path']) / 'practices' / f'{slug}.md'
            try:
                text = copy.read_text(encoding='utf-8')
            except OSError:
                continue
            m = re.search(r'^status:\s*(\S+)', text, re.M)
            if not m or m.group(1).strip('"\'') != 'active':
                continue
            out.append(Finding(
                f, f"{s['name']} carries its own active {slug}, which overrides "
                   f"this one for everyone who {'brings' if s.get('brought') else 'declares'} "
                   f"that set: make the same change there "
                   f"({s['name']}/practices/{slug}.md), or say why it does not apply"))
    return out


@check('cite-the-incident', 'change',
       'a practice file whose Rule is new or changed must carry a non-empty '
       '## Story',
       'a Story that is present but says nothing. It tests that the incident '
       'was recorded, not that it was the right incident.',
       # The subject IS the practice file. A source set is the one place a new
       # practice is actually written, and the only place this can fire at all.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _cite_the_incident(ctx):
    out = []
    for f in ctx.changed_matching(r'^practices/.*\.md$'):
        try:
            _fm, sections = sp._read_practice_file(ROOT / f)
        except sp.PracticeFileError:
            continue
        old = ctx.read_base(f)
        if old is not None:
            try:
                _ofm, old_sections = sp._parse_practice_text(old)
            except Exception:
                old_sections = None
            if old_sections is not None and \
                    not _rule_was_rewritten(old_sections, sections):
                continue        # an edit, not an authorship event
        if not sections.get('story', '').strip():
            out.append(Finding(f, 'a new or rewritten Rule with an empty '
                                  '## Story — the failure it prevents is not '
                                  'recorded anywhere'))
    return out


# The suffix must be TERMINAL. `findings-v2.md` is a version label stuck on
# the end of a name, which is what the practice is about; the label goes stale
# the moment the file is edited without a rename. A name that CONTINUES after
# the token -- `answers-v3-pre-enforcement` -- is a compound identity in which
# the token is part of what the thing is, not a version on an evolving file.
# Origin: the first version of this check fired on
# `evals/routing/answers-v3-pre-enforcement/`, this session's own preserved
# eval baseline, whose name is doing exactly what the practice asks.
VERSION_SUFFIX_RE = re.compile(
    r'(?:^|[-_.])(?:v\d+|version\d*|rev\d+|final|latest|old|new|copy|backup|bak|'
    r'draft|\d{4}[-_]\d{2}[-_]\d{2})$', re.I)
# State words are a different case from version and date tokens. A version
# or date token at the end of a name is a label on an evolving file whatever
# sits beside it; a state word is also ordinary English -- whats-new.md,
# deep_copy.py, a draft.md that IS the draft -- and refusing it anywhere
# refused honest names (a very deep check, 2026-09-28). What the practice is
# about is the FORK: report-final.md added beside report.md. So a state word
# is flagged only when the name with it stripped already exists beside it,
# which is the reverse of the coexistence exception a version token gets.
VERSION_SUFFIX_STATE_WORDS = frozenset(
    {'final', 'latest', 'old', 'new', 'copy', 'backup', 'bak', 'draft'})
# A date at the end of a name is not a version (Morgan, 2026-10-07, strength:
# decided). A dated record -- a sent letter, minutes, a journal entry, one of
# a folder of them -- never changes after it is written, and the date is its
# name; a consuming repository's push was refused over
# note-to-alex-2026-10-07.md in a folder of notes named the same way. The
# writing set's dated-download-names asks for the date on a kept document
# too. v2, rev3 and the state words stay refused, and so does a date beside
# the undated original it copies (the relayed proposal, same day).
DATE_SUFFIX_RE = re.compile(r'^\d{4}[-_]\d{2}[-_]\d{2}$')


_FRONTMATTER_RE = re.compile(r'\A---\n(.*?)\n---\n', re.S)
_FM_STATUS_RE = re.compile(r'^status:\s*(\S+)', re.M)
_STORY_RE = re.compile(r'^## Story\n(.*?)(?=\n## |\Z)', re.S | re.M)


def _practice_status(text):
    """Read `status:` from the FRONTMATTER only.

    Anchored rather than searched: several practices discuss the status
    vocabulary in their own prose (`status: retired` appears inside
    sentences), and a loose search reads one of those and mis-scopes the
    check onto a practice it should have skipped.
    """
    fm = _FRONTMATTER_RE.match(text)
    if not fm:
        return ''
    m = _FM_STATUS_RE.search(fm.group(1))
    return m.group(1).strip() if m else ''


def _manifest_entry(rel):
    """The entry a COMMITTED MANIFEST.json records for this practice, or
    None when there is no manifest, it will not parse, or it does not name
    the practice.

    Attribution never comes from live source resolution: a bare CI checkout
    can reach neither a team sibling clone nor a private user-level config,
    so "did not resolve here" is not "owned here". Same mechanism, and the
    same reasoning, as the materialized-practice guards elsewhere.

    MANIFEST.json lives at the REPO ROOT, not under practices/ --
    precedent_materialize.py's materialize() always writes it to `out_dir`
    (precedent_sync_views.py calls it with the repo root as `out_dir`), so
    a `practices/MANIFEST.json` path here never matched any real consumer
    and the old lookup returned nothing, everywhere.
    """
    manifest = ROOT / 'MANIFEST.json'
    if not manifest.is_file():
        return None
    try:
        entries = json.loads(manifest.read_text(encoding='utf-8')).get('practices', [])
    except (ValueError, OSError):
        return None
    slug = pathlib.Path(rel).stem
    for entry in entries:
        if entry.get('slug') == slug:
            return entry
    return None


def _foreign_practice(rel):
    """True if this repo received `rel` rather than wrote it -- asked of
    _received_owners(), the one answer, which reads the COMMITTED
    MANIFEST.json (a `repo-local` entry is this repository's own, so it is
    not foreign; see _manifest_entry for why the manifest, and not live
    resolution, is what decides)."""
    return _received_owner(rel) is not None


@check('catalogue-carries-stories', 'tree',
       'every status: active practice in this catalogue carries a non-empty '
       '## Story',
       'whether a Story records the RIGHT incident, or any incident at all -- '
       'an honest "no originating incident was recorded" passes, and should. '
       'It tests that the section says something, not that it says something '
       'dramatic.',
       # Binds a publisher: a catalogue is the thing a source set publishes,
       # so this rule is about its output. One shared set proved it wanted to
       # run there the hard way -- it re-declared this practice locally
       # purely to defeat the gate, and that second copy never agreed with
       # universal's for the whole week it existed. Retired 2026-09-13 once
       # this flag reached that set, which is the outcome this comment was
       # arguing for; the history is kept because it is the incident that
       # justifies the flag.
       binds_publishers=True)
def _catalogue_carries_stories(ctx):
    out = []
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        return out
    for path in sorted(pdir.glob('*.md')):
        rel = str(path.relative_to(ROOT))
        if _foreign_practice(rel):
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        if _practice_status(text) != 'active':
            continue
        m = _STORY_RE.search(text)
        if m is None:
            out.append(Finding(rel, 'has no ## Story section at all'))
        elif not m.group(1).strip():
            out.append(Finding(rel, 'is status: active with an empty ## Story '
                                    '-- the failure this rule prevents is '
                                    'recorded nowhere'))
    return out


# ---- retired-branch-name-ships ---------------------------------------------
# The practice text a sync WRITES into other repositories -- the one-line
# fields every generated block and the vocabulary render, and a resident
# practice's whole Rule -- must not name a branch that has been renamed.
_SHIPPED_FIELDS = ('title', 'occasion', 'index_clause', 'command')


@check('retired-branch-name-ships', 'tree',
       'no active practice in this catalogue names a retired branch '
       '(precedent_vendor_engine.RETIRED_BRANCH_NAMES) in the text a sync '
       'writes into other repositories -- its title, occasion, index_clause '
       'or command, or the Rule of a resident practice -- unless the same '
       'text also names the branch it became',
       'a retired name in a Rule or Detail that stays on demand, and every '
       'Why and Story: those are read one practice at a time, and most of '
       'the mentions there are dated history that should keep the name it '
       'had. It also knows only the renames the registry lists.',
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'tools/precedent_vendor_engine.py'))
def _retired_branch_name_ships(ctx):
    """A retired branch name shipped from a catalogue comes back on every
    sync, so the consumer-side report cannot be where it is fixed.

    THE INCIDENT (2026-09-26). precedent-beta-v01 was renamed staging on
    2026-09-25, and refresh started listing each line of a consumer's own
    AGENTS.md, CLAUDE.md and tools/bootstrap.sh that still named it. It
    skips the generated block on purpose -- the next sync rewrites that
    from the catalogue, and a hand edit there is refused. Run against a
    real consumer the day after, the generated block still named the old
    branch: a shared set's name-the-branch practice carried it in its
    index_clause, "name a branch literally (precedent-beta-v01, main)", so
    the sync that was supposed to clear it wrote it straight back. Nothing
    reported it anywhere. The fix belongs where the text is authored, so
    this runs in whichever repo publishes the practice.
    """
    try:
        import precedent_vendor_engine as pve
    except ImportError:
        raise NotApplicable('precedent_vendor_engine.py did not import, so '
                            'the retired branch names cannot be read')
    retired = getattr(pve, 'RETIRED_BRANCH_NAMES', None)
    if not retired:
        raise NotApplicable('this engine predates RETIRED_BRANCH_NAMES')
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        return []

    def named(name, text):
        return re.search(rf'(?<![\w-]){re.escape(name)}(?![\w-])', text)

    out = []
    for path in sorted(pdir.glob('*.md')):
        rel = str(path.relative_to(ROOT))
        if _foreign_practice(rel):
            continue
        try:
            fm, sections = sp._read_practice_file(path)
        except Exception:
            continue
        if _practice_status(path.read_text(encoding='utf-8',
                                           errors='ignore')) != 'active':
            continue
        shipped = [(f, str(fm.get(f) or '')) for f in _SHIPPED_FIELDS]
        if str(fm.get('tier') or '').strip('"') == 'resident':
            shipped.append(('## Rule', sections.get('rule') or ''))
        for where, text in shipped:
            for old, (new, date) in retired.items():
                for line in text.splitlines():
                    if named(old, line) and not named(new, line):
                        out.append(Finding(
                            rel, f'its {where} names {old}, renamed {new} on '
                                 f'{date}, and every sync copies that into the '
                                 f'repos that load this practice -- name {new} '
                                 f'here instead'))
                        break
    return out




# ---- a set's own words stay in that set (spec/LADDER_OPT_IN_PLAN.md D7) ----
def _individual_set_brings(_pr, path):
    """-> why this check stands aside for the set at `path`, when ROOT is an
    individual set whose person brings it; '' otherwise.

    An individual set is read by one person only. When that person brings a
    set, its words in their own set are theirs, the same as in the set that
    owns them -- and refusing them refused that person's own next Update
    Vendors (found rehearsing a Produce, 2026-10-03)."""
    try:
        man = json.loads((ROOT / 'precedent-source.json').read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        return ''
    if not isinstance(man, dict) or _pr.normalize_level(
            man.get('level')) != 'individual':
        return ''
    want = pathlib.Path(path).resolve()
    for b in _pr.brought_sources(ROOT, warn=False):
        if pathlib.Path(b['path']).resolve() == want:
            return (f"this is one person's individual set and it brings "
                    f"{b['name']}, so its words are that person's own")
    return ''


@check('set-words-stay-in-their-set', 'tree',
       "a practice set carries none of another set's own words -- the ones "
       'that set declares in its precedent-source.json owned_words -- in a '
       'practice, a template, a person-facing document, the reply rules or '
       'the word list; and each set\'s declared words match its own examples '
       '(tools/set_words.py, the one matcher)',
       'records: todo/, record/, spec/, gotcha and practice Stories, ledgers, '
       'git history, and the dated approved_by and *_why fields -- they say '
       'what happened in the words of the day. A practice that requires a '
       'capability the owning set provides. Engine OUTPUT is held by '
       'verify_harness instead. An individual set whose person brings the '
       'owning set: one person reads it, and the words are theirs. A set not '
       'cloned on this machine cannot say what its words are.',
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'local/practices/*.md',
                   'templates/**/*.md', 'documentation/*.md', '*.md',
                   'reply_check.json', 'tools/our_language.json',
                   'precedent-source.json', 'tools/set_words.py'))
def _set_words_stay_in_their_set(ctx):
    """A person who does not bring a set reads the universal set and the
    shared sets their repositories declare. Every word of that set in those
    is a word they meet for a method they never chose (2026-10-02: 638 hits
    of the ladder's in this repository before its words moved, 0 after).
    Only the set that owns the words may say them; the engine knows none of
    them -- each set declares its own (part 3 of
    spec/ENFORCEMENT_LIVES_WITH_ITS_PRACTICE_PLAN.md, 2026-10-17)."""
    if not (ROOT / 'precedent-source.json').is_file():
        raise NotApplicable('not a practice set: a repository that consumes '
                            'practices writes its own documents in its own '
                            'words')
    try:
        import precedent_resolve as _pr
        import set_words as _sw
    except ImportError as e:
        raise NotApplicable(f'{e.name}.py did not import')
    out = []
    own = _sw.words_of(ROOT)
    for problem in (own.problems if own else []):
        out.append(Finding('precedent-source.json', problem))
    owners = _sw.sets_with_words(ROOT)
    judged = 0
    for name, path, words, provides in owners:
        if _individual_set_brings(_pr, path):
            continue
        judged += 1
        for path_ in _sw.scoped_files(ROOT):
            rel = str(path_.relative_to(ROOT))
            if _foreign_practice(rel):
                continue
            for n, kind, text in _sw.file_hits(path_, words, provides):
                out.append(Finding(
                    f'{rel}:{n}', f'{kind}, {text!r}: a word of {name}, and a '
                    f'person who does not bring {name} reads this. Say it '
                    f'plainly, or move the rule into {name}'))
    if not out and not judged:
        raise NotApplicable('no other set in force here declares words of its '
                            'own' if not owners else 'every set that declares '
                            'words of its own is brought by this set\'s person')
    return out


@check('bound-set-tool-calls-only-declared-names', 'tree',
       'a set tool the engine hands itself to (precedent_resolve.BOUND_SET_TOOLS: '
       'a key in precedent-source.json naming a module with bind()) reads only '
       'the engine names the engine declares for that key',
       'a name reached any other way than <global>.<name> on what bind() set: '
       'getattr with a string, or a second alias. A set whose engine copy is '
       'too old to declare the names is passed over.',
       practice_backed=False, binds_when=('precedent-source.json',),
       selects_on=('precedent-source.json', 'tools/*.py', 'tools/**/*.py'))
def _bound_set_tool_calls_only_declared_names(ctx):
    """2026-10-19: the ladder set's moves module called 46 engine names with
    no contract, so an engine rename broke Promote and Produce in every
    repository on the ladder, and only the set's own test, once its engine
    copy refreshed, would have said so. The engine now declares what each
    bound tool may call; this holds every set to it, whichever set it is
    (2026-10-20)."""
    try:
        import precedent_resolve as _pr
    except ImportError as e:
        raise NotApplicable(f'{e.name}.py did not import')
    if not getattr(_pr, 'BOUND_SET_TOOLS', None):
        raise NotApplicable('this engine declares no bound set tools')
    try:
        found = _pr.undeclared_bound_calls(ROOT)
    except SyntaxError as e:
        return [Finding(f'{e.filename}:{e.lineno}', f'does not parse: {e.msg}')]
    return [Finding(f'{rel}:{line}', f'{key} calls the engine\'s {name!r}, which '
                    f'the engine does not declare for {key} '
                    f'(precedent_resolve.BOUND_SET_TOOLS). Use a declared name, or '
                    f'declare it in the engine first')
            for key, rel, name, line in found]


# Reply requirements whose answer depends on this machine -- the container,
# git, a plan file, a fast move's record -- and so cannot be pinned by an
# example reply: the same reply passes on one machine and is refused on
# another. Their tests build that state in the harness; the advisory does
# not ask them for examples (2026-10-29). `note_from_tool` is printed by the
# gate and never evaluated against a reply at all.
REPLY_KEYS_READING_THE_MACHINE = (
    'require_container_safe_if_says', 'require_landed_if_says',
    'require_plan_done_if_says',
    'require_first_item_leads_with_unlanded',
    'require_full_check_after_fast_main', 'note_from_tool')


def _reply_example_problems(root):
    """-> [(index, problem)] for reply_check.json's requirements whose own
    `_examples` -- [{"reply": ..., "refused": true|false, "timeline"?: ...,
    "wake"?: ..., "written"?: [paths], "role"?: the declared role}, ...] -- the reply
    check does not answer as declared, and the indexes of requirements that
    carry none. -> None when there is no reply_check.json.

    `_examples`, with the underscore: the reply check skips any key that
    starts with one, so a source can add examples today and an engine
    older than this check, reading that source live, neither evaluates nor
    warns about them."""
    import precedent_reply_check as _prc
    path = pathlib.Path(root) / _prc.CONFIG_NAME
    try:
        reqs = json.loads(path.read_text(encoding='utf-8'))
    except OSError:
        return None
    except ValueError as e:
        return [(None, f'does not parse: {e}')]
    wrong, bare = [], []
    for i, req in enumerate(reqs if isinstance(reqs, list) else []):
        if not isinstance(req, dict):
            continue
        examples = req.get('_examples')
        if not examples:
            if not any(k in req for k in REPLY_KEYS_READING_THE_MACHINE):
                bare.append(i)
            continue
        one = {k: v for k, v in req.items() if k != '_examples'}
        # A requirement that inherits is only whole merged over the one it
        # replaces, as the reply check merges it in a session (2026-10-29).
        if one.get('inherits') is True and isinstance(one.get('id'), str):
            earlier = _prc.inherited_from(root, one['id'])
            if earlier is not None:
                one = _prc.inherit_requirement(earlier, one)
        one['advisory'] = False
        for ex in examples:
            if not isinstance(ex, dict) or 'reply' not in ex or 'refused' not in ex:
                wrong.append((i, f'an example is not {{"reply": ..., "refused": '
                                 f'true|false}}: {str(ex)[:80]}'))
                continue
            # The context a requirement may read besides the reply: the
            # replies before it (`timeline`, [[context tokens, text], ...],
            # oldest first) and what woke the turn (`wake`).
            timeline = ex.get('timeline')
            got = bool(_prc.violations(
                ex['reply'], [one],
                timeline=[tuple(t) for t in timeline] if timeline else None,
                wake=ex.get('wake'), written=ex.get('written'), role=ex.get('role')))
            if got != bool(ex['refused']):
                wrong.append((i, f'{"lets through" if not got else "refuses"} '
                                 f'{ex["reply"][:80]!r}, which its example says it '
                                 f'{"refuses" if ex["refused"] else "lets through"}'))
    return wrong, bare


@check('reply-rules-hold-their-examples', 'tree',
       "each requirement in a repository's own reply_check.json answers its "
       'own examples as declared: an example reply marked refused is refused '
       'by that requirement alone, and one marked not refused passes',
       'a requirement with no examples (the companion advisory check names '
       'those), and anything the examples do not show: they are cases, not a '
       'proof.',
       practice_backed=False, binds_when=('reply_check.json',),
       selects_on=('reply_check.json', 'tools/precedent_reply_check.py'))
def _reply_rules_hold_their_examples(ctx):
    """2026-10-19: the writing set's rule-links requirements moved out of
    BestPractice and were tested nowhere with the real patterns; BestPractice
    tested a planted copy that could drift. A reply rule now carries its own
    example replies, the way a set's owned words carry theirs, and every
    repository that has reply rules runs them with the real checker
    (2026-10-20)."""
    try:
        got = _reply_example_problems(ROOT)
    except ImportError as e:
        raise NotApplicable(f'{e.name}.py did not import')
    if got is None:
        raise NotApplicable('no reply_check.json here')
    if isinstance(got, list):
        return [Finding('reply_check.json', p) for _i, p in got]
    wrong, _bare = got
    return [Finding('reply_check.json', f'requirement {i}: {p}') for i, p in wrong]


def _sets_beside(root):
    """-> [path] of the precedent-* practice sets cloned beside `root` (or
    beside its main checkout, from a worktree), one per tree."""
    root = pathlib.Path(root).resolve()
    parents = {root.parent}
    try:
        import precedent_resolve as _pr
        main = _pr._main_checkout(root)
        if main is not None:
            parents.add(main.parent)
    except Exception:                                        # noqa: BLE001
        pass
    found = {}
    for parent in parents:
        try:
            kids = sorted(parent.iterdir())
        except OSError:
            continue
        for d in kids:
            if (d.name.lower().startswith('precedent-') and (d / 'practices').is_dir()
                    and (d / _psf.set_file('reply_check')).is_file()):
                found.setdefault(d.resolve(), d.resolve())
    return sorted(found.values())


@check('reply-checker-keeps-set-examples', 'tree',
       "a change to universal's reply checker leaves every precedent-* set "
       "cloned beside it answering its own reply examples as before: an "
       "example its own engine copy answers as declared, this checker must "
       "too",
       'a set not cloned beside this repository, and a set whose examples '
       'already fail under its own engine copy (that is the set\'s own '
       'reply-rules-hold-their-examples finding, not this change\'s)',
       practice_backed=False, selects_on=('tools/precedent_reply_check.py',))
def _reply_checker_keeps_set_examples(ctx):
    """2026-10-30: BestPractice 20dabf57e changed the reply checker and broke
    precedent-shared-writing's reply_check.json example; it showed up only at
    that set's next Update Vendors. Universal ships the checker every set's
    examples run under, so it runs them before the change ships."""
    try:
        manifest = json.loads((ROOT / 'precedent-source.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        manifest = {}
    if not (isinstance(manifest, dict) and _declared_level(manifest) == 'universal'):
        raise NotApplicable('only universal ships the reply checker the sets run under')
    sets = _sets_beside(ROOT)
    if not sets:
        raise NotApplicable('no precedent-* set is cloned beside this repository')
    # Each set's examples are judged from inside the set, as its own
    # sessions run them: the reply check reads names against the project
    # folder, so a file the set holds is a real file only from there.
    probe = ('import json, sys; sys.path.insert(0, sys.argv[1]); '
             'import precedent_check as pc; '
             'got = pc._reply_example_problems(sys.argv[2]); '
             'got = got if isinstance(got, list) or got is None else got[0]; '
             'print(json.dumps(got or []))')
    findings = []
    for d in sets:
        r = subprocess.run([sys.executable, '-c', probe, str(ROOT / 'tools'), str(d)],
                           cwd=d, capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, CLAUDE_PROJECT_DIR=str(d)))
        try:
            wrong = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            findings.append(Finding(f'{d.name}/reply_check.json',
                                    f'its examples could not be run under this '
                                    f'reply checker: {(r.stderr or r.stdout).strip()[-200:]}'))
            continue
        if not wrong:
            continue
        # Judge only what THIS checker broke: the set's own engine copy
        # answering its examples as declared is the baseline.
        own = d / 'tools' / 'precedent_check.py'
        if own.is_file():
            r = subprocess.run([sys.executable, str(own), '--only',
                                'reply-rules-hold-their-examples'],
                               cwd=d, capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                continue
        for i, prob in wrong:
            findings.append(Finding(f'{d.name}/reply_check.json',
                                    f'requirement {i}: {prob} -- under this '
                                    f'reply checker, where its own engine copy '
                                    f'answers it as declared'))
    return findings


@check('reply-rules-carry-examples', 'tree',
       "each requirement in a repository's own reply_check.json carries "
       'examples of a reply it refuses and one it lets through',
       'whether the examples are the discriminating ones: that is the '
       'author\'s judgment.',
       advisory=True, practice_backed=False, binds_when=('reply_check.json',),
       advisory_term={'term': 'permanent',
                      'why': 'requirements written before examples existed '
                             'gain them as they are next changed; a missing '
                             'example is a gap in the tests, not a wrong rule'},
       selects_on=('reply_check.json',))
def _reply_rules_carry_examples(ctx):
    """The companion to reply-rules-hold-their-examples: names each
    requirement with no examples, so the gap that left the writing set's
    rule-links untested (2026-10-19) is visible wherever it remains."""
    try:
        got = _reply_example_problems(ROOT)
    except ImportError as e:
        raise NotApplicable(f'{e.name}.py did not import')
    if got is None or isinstance(got, list):
        raise NotApplicable('no readable reply_check.json here')
    _wrong, bare = got
    return [Finding('reply_check.json', f'requirement {i} carries no examples: add '
                    f'"_examples": [{{"reply": ..., "refused": true}}, '
                    f'{{"reply": ..., "refused": false}}]') for i in bare]


@check('ladder-set-is-brought-not-declared', 'tree',
       "no repository's precedent.json declares a set that provides the "
       'five-stage ladder, unless one of its code owners has said, quoted '
       'and dated in a binds_everyone entry, that it binds everyone there: '
       'a declared set is in force for everyone who works there, and the '
       'ladder is otherwise something each person brings for themselves',
       'a declared set whose clone is not on this machine -- what it provides '
       'cannot be read, so it is passed over. It does not look at what a '
       'person brings: that is theirs to choose. It cannot prove a quote is '
       'real, only that it names a code owner and is written down.',
       practice_backed=False,
       selects_on=('precedent.json', 'CODEOWNERS', '.github/CODEOWNERS',
                   'docs/CODEOWNERS'))
def _ladder_set_is_brought_not_declared(ctx):
    """The opt-in works person by person: two people in one repository, one
    bringing the ladder set from their own individual set and one not, each
    get their own. A repository that declares the set takes that choice
    away from everybody at once, and nothing else would say so.

    Narrowed, not dropped (2026-10-19, D18 in spec/LADDER_OPT_IN_PLAN.md):
    one code owner may make it bind everyone, in the repository's own
    precedent.json --
        "binds_everyone": {"sets": ["<set>"],
                           "approved_by": "Name, YYYY-MM-DD: \"their words\""}
    One code owner is enough; the others are not asked. The quote shows
    who did it."""
    try:
        import precedent_resolve as _pr
    except ImportError:
        raise NotApplicable('precedent_resolve.py did not import')
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    bound, why_not = _binds_everyone(ROOT, cfg)
    out = []
    for entry in (cfg.get('sources') if isinstance(cfg, dict) else None) or []:
        if not isinstance(entry, dict) or not entry.get('path'):
            continue
        if _pr.normalize_level(entry.get('level')) in ('repo-local',
                                                        'individual'):
            continue
        path = _pr._declared_path(ROOT.resolve(), entry['path'])
        if _pr.LADDER_CAPABILITY in _pr.source_provides(path):
            name = entry.get('name') or path.name
            if name in bound:
                continue
            if why_not:
                out.append(Finding(
                    'precedent.json',
                    f'declares {name}, which provides the five-stage ladder, '
                    f'and its binds_everyone entry does not make that '
                    f'binding: {why_not}'))
                continue
            out.append(Finding(
                'precedent.json',
                f"declares {entry.get('name') or path.name}, which provides "
                f'the five-stage ladder, so everyone who works here gets it. '
                f'Take it out of this file; each person who wants it lists it '
                f'under "brings" in their own individual set\'s '
                f'precedent-source.json. Or, if one of this repository\'s '
                f'code owners wants it to bind everyone here, record that in '
                f'a "binds_everyone" entry quoting them'))
    return out


def _binds_everyone(root, cfg):
    """-> (set names a code owner has bound everyone to, '' or what is
    wrong with the entry). An absent entry is ({}, ''): the old rule."""
    entry = cfg.get('binds_everyone') if isinstance(cfg, dict) else None
    if entry is None:
        return set(), ''
    if not isinstance(entry, dict) or not isinstance(entry.get('sets'), list):
        return set(), 'it is not an object with a "sets" list and "approved_by"'
    by = str(entry.get('approved_by') or '')
    if not _APPROVAL_DATE.search(by):
        return set(), 'approved_by carries no date (YYYY-MM-DD)'
    if not _APPROVAL_QUOTE.search(by):
        return set(), ('approved_by quotes nobody -- it must carry the code '
                       'owner\'s own words, in double quotes')
    who = by.split(',', 1)[0].strip().lstrip('@').lower()
    logins, where = _code_owner_logins(root, cfg)
    if who not in logins:
        return set(), (f'{who!r} is not one of this repository\'s code owners '
                       f'({where or "none are named"}). A code owner named by '
                       f'name rather than GitHub login is matched through '
                       f'precedent.json\'s "maintainers": add '
                       f'{{"github": "<login>", "name": "{who.title()}"}} there, '
                       f'or start approved_by with the login')
    return {str(n) for n in entry['sets']}, ''


def _code_owner_logins(root, cfg):
    """-> (every way a code owner may be named, lowercased: their login and,
    from precedent.json's maintainers, their name; where they were read).
    The code owners are precedent_audience.owners(): CODEOWNERS, else the
    registry it is generated from, else the repository's GitHub owner."""
    try:
        import precedent_audience as _aud
        found, where = _aud.owners(root)
    except Exception:                                         # noqa: BLE001
        found, where = None, None
    logins = {str(o).lstrip('@').lower() for o in (found or ())}
    names = set(logins)
    for m in (cfg.get('maintainers') or []) if isinstance(cfg, dict) else []:
        if isinstance(m, dict) and str(m.get('github') or '').lstrip(
                '@').lower() in logins and m.get('name'):
            full = str(m['name']).strip().lower()
            names.add(full)
            # An approval names a person the way they sign one: "Morgan,
            # 2026-10-20: ..." for a maintainer named "Morgan F". Any code
            # owner's yes is enough, so a first name that is a code owner's
            # names one (2026-10-28).
            if full.split():
                names.add(full.split()[0])
    return names, where


@check('copied-in-set-fits-visibility', 'tree',
       'a set this repository copies in ("vendored": true in precedent.json) '
       'is private only when the repository is: a private set\'s rules in a '
       'public tree are a leak, and the copy is the leak',
       'a copy that is not on disk yet -- there is no precedent-source.json '
       'to say whether the set is private, and Update Vendors refuses the '
       'copy itself when it would not fit.',
       practice_backed=False,
       selects_on=('precedent.json', 'process/*/precedent-source.json'))
def _copied_in_set_fits_visibility(ctx):
    """Update Vendors refuses to make such a copy (checkin.py); this catches
    one made another way, or a repository turned public after the copy."""
    try:
        import precedent_resolve as _pr
        from leak_gate import declared_visibility, manifest_says_private
    except ImportError:
        raise NotApplicable('the resolver or the leak gate did not import')
    copies = [(pathlib.Path(p), n) for p, _l, n, note in
              _pr.vendored_source_paths(ROOT) if not note]
    # A copy of a source's exports alone is a copy too: its files are as
    # private as the source is.
    copies += [(ROOT / str(e['path']).strip('/'), e.get('name') or e['path'])
               for e in _declared_copies() if e.get('exports_only') is True
               and (ROOT / str(e['path']).strip('/')).is_dir()]
    if not copies:
        raise NotApplicable('this repository copies no set in')
    if declared_visibility(ROOT)[0] == 'private':
        return []
    out = []
    for path, name in copies:
        try:
            text = (path / _pr.SOURCE_MANIFEST).read_text(encoding='utf-8')
        except OSError:
            text = '{}'
        if manifest_says_private(text):
            out.append(Finding(
                'precedent.json',
                f'copies in {name}, a private set (its precedent-source.json '
                f'does not say "visibility": "public"), and this repository '
                f'does not say "visibility": "private". Remove the copy and '
                f'the "vendored" flag, or make the repository private'))
    return out


# ---- copied-in-folder-is-declared -------------------------------------------
# Morgan, 2026-10-30, strength: decided: "I want a strong solution to this so
# it doesn't repeat." On 2026-10-29 a consumer's copy of a voice repository's
# prompts, made by a hand-run sync script, sat behind while Update Vendors
# said DONE: Update Vendors refreshes only what precedent.json declares, and
# nothing asked whether every copy in the tree was declared. A copy between
# repositories is added only as a declared source (vendor-update-runbook).
COPY_MARKER_FILES = ('.source-commit', '.source-blob')
# A banner a sync script writes at the top of what it copies: a line that
# opens, after any comment marker, with one of these words.
COPY_BANNER_RE = re.compile(
    # `<!-{2}`, never the opener spelled out: generated-edit-goes-upstream
    # reads a literal one in this file as the start of an HTML comment.
    r'^\s*(?:#+|//|<!-{2}|/?\*+|>|;|-{2})?\s*(?:AUTO-SYNCED\b|vendored from\b)',
    re.I)
COPY_BANNER_LINES = 5


def _declared_copies():
    """-> every source entry precedent.json declares as copied in."""
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return []
    return [e for e in (cfg.get('sources') if isinstance(cfg, dict) else None) or []
            if isinstance(e, dict) and e.get('vendored') is True and e.get('path')]


def _undeclared_copies():
    """-> {folder: [why]} for every folder holding a sign that it was copied
    in from another repository -- a .source-commit or .source-blob file, or
    an AUTO-SYNCED or "vendored from" banner in a file's first lines -- that
    precedent.json does not declare as a copied-in source."""
    _names, declared = _copied_in_sets()
    try:
        import precedent_resolve as _pr
        declared |= {p.strip('/') for p in (_pr.mirrored_prefixes(ROOT) or ())}
    except Exception:                                         # noqa: BLE001
        pass
    declared = tuple(d + '/' for d in declared if d and d != '.')
    found = {}
    for rel in _ls_files_on_disk('--cached', '--others', '--exclude-standard'):
        if rel.startswith(declared):
            continue
        folder = posixpath.dirname(rel) or '.'
        name = posixpath.basename(rel)
        if name in COPY_MARKER_FILES:
            found.setdefault(folder, []).append(f'it holds {name}')
            continue
        try:
            with open(ROOT / rel, 'rb') as fh:
                head = fh.read(2048)
        except OSError:
            continue
        if b'\0' in head:
            continue
        lines = head.decode('utf-8', 'replace').splitlines()[:COPY_BANNER_LINES]
        if any(COPY_BANNER_RE.match(line) for line in lines):
            found.setdefault(folder, []).append(f'{name} opens with a copy banner')
    return found


@check('copied-in-folder-is-declared', 'tree',
       'every folder holding a sign that it was copied in from another '
       'repository (a .source-commit or .source-blob file, an AUTO-SYNCED or '
       '"vendored from" banner in a file\'s first lines) is a source '
       'precedent.json declares as copied in ("vendored": true), so Update '
       'Vendors refreshes it and says when it is behind',
       'a copy that carries none of those signs, and a banner further down a '
       'file than its first five lines.',
       practice_backed=False,
       selects_on=('precedent.json', '**/.source-commit', '**/.source-blob',
                   '.source-commit', '.source-blob'))
def _copied_in_folder_is_declared(ctx):
    out = []
    for folder, why in sorted(_undeclared_copies().items()):
        out.append(Finding(
            folder if folder != '.' else 'precedent.json',
            f'was copied in from another repository ({"; ".join(why[:3])}), '
            f'and precedent.json declares no copied-in source there, so '
            f'Update Vendors never refreshes it and cannot say it is behind. '
            f'Declare it as a source with "vendored": true (and '
            f'"exports_only": true for files alone) and let Update Vendors '
            f'make the copy; retire the script that made it'))
    return out


# ---- frontmatter-field-order ----------------------------------------------
# spec/PRACTICE_FORMAT.md sets one order for a practice's frontmatter fields;
# frontmatter_yaml.FIELD_ORDER is that order written down once, in code.
_FIX_ORDER_CMD = 'python3 tools/frontmatter_yaml.py --fix-order'
_SPEC_SHAPE_RE = re.compile(r'^## The Shape\n.*?^```\n---\n(.*?)\n---\n', re.S | re.M)


@check('frontmatter-field-order', 'tree',
       'every practice this repo publishes lists its frontmatter fields in '
       'the order spec/PRACTICE_FORMAT.md sets (frontmatter_yaml.FIELD_ORDER), '
       'with no field the spec does not list; where the spec is present, its '
       'own example lists exactly that order',
       'whether a field\'s VALUE is right, and a practice another source owns '
       '(a materialized copy is fixed where it is authored). A warning, '
       'never a refusal: an old practice is tidied, never stopped '
       '(practice: format-rules-grandfather).',
       advisory=True,
       # Never refused: Morgan, 2026-10-05.
       advisory_term={'term': 'permanent',
                      'why': 'field order is a shape rule: a practice out '
                             'of order loads and works exactly the same, so '
                             'it is tidied by the commit hook and Update '
                             'Vendors, never refused'},
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'spec/PRACTICE_FORMAT.md',
                   'tools/frontmatter_yaml.py'))
def _frontmatter_field_order(ctx):
    """Field order drifts because nothing checked it.

    THE INCIDENT (2026-09-26). When `ships:` rolled out, the handoff message
    to precedent-shared-writing said to put it "under applies_to". The spec
    puts it directly after `checked_by:`. The set followed the message and
    later had to undo the move; Morgan ruled that the spec's order stands.
    Counted the same day: 49 of 151 practices here out of order, 11 of 33 in
    precedent-individual, 7 of 44 in precedent-shared-repo-maintenance, 3 of
    9 in precedent-shared-working-style and 3 of 21 in
    precedent-shared-writing. One field here, `source_rule_unlabeled`, was
    in no list at all; split_practices.py reads it, so it joined the spec.

    ADVISORY from 2026-09-26 to 2026-10-05, deliberately: the sets receive
    this check through Update Vendors, and a blocking one would have turned
    each of them red on that update with nothing BestPractice could do about
    it. The plan was to make it blocking once the sets had run the fixer --
    and nothing ever ran it, so it sat advisory with a condition nobody
    owned. On 2026-10-05 the sets were tidied (14, 7, 4 and 1 files, whole
    fields moved and nothing else) and the engine's commit hook now runs
    the fixer on staged practice files in every practice source, so the
    order is kept rather than checked after the fact. It was made a hard
    check that day, and within hours a consuming repository had to stop and
    reorder its own practices before it could push -- an old practice that
    loads and works exactly the same, refused over its shape. Morgan, the
    same evening: be flexible and graceful in grandfathering in old
    practices, updating them as needed but not stopping them from being
    used. So it is a permanent warning: the commit hook and Update Vendors
    keep the order, and nothing is ever refused over it (practice:
    format-rules-grandfather).
    """
    try:
        import frontmatter_yaml as fy
    except ImportError:
        raise NotApplicable('frontmatter_yaml.py did not import, so the field '
                            'order cannot be read')
    order = getattr(fy, 'FIELD_ORDER', None)
    if not order:
        raise NotApplicable('this engine\'s frontmatter_yaml.py predates '
                            'FIELD_ORDER')
    out = []
    spec = ROOT / 'spec' / 'PRACTICE_FORMAT.md'
    if spec.is_file():
        m = _SPEC_SHAPE_RE.search(spec.read_text(encoding='utf-8', errors='ignore'))
        shown = ([k for k, _ in fy._field_blocks(m.group(1))[1]] if m else None)
        if shown is None:
            out.append(Finding('spec/PRACTICE_FORMAT.md',
                               '"The Shape" no longer opens with a fenced '
                               'frontmatter example this check can read'))
        elif tuple(shown) != tuple(order):
            missing = [k for k in order if k not in shown]
            extra = [k for k in shown if k not in order]
            out.append(Finding(
                'spec/PRACTICE_FORMAT.md',
                f'"The Shape" lists its frontmatter fields differently from '
                f'frontmatter_yaml.FIELD_ORDER (missing: {missing or "none"}; '
                f'not in FIELD_ORDER: {extra or "none"}) -- the two are one '
                f'order and must be changed together'))
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        return out
    for path in sorted(pdir.glob('*.md')):
        rel = str(path.relative_to(ROOT))
        if _foreign_practice(rel):
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        problem = fy.field_order_problem(text)
        if problem:
            fixable = fy.reorder_fields(text) != text
            out.append(Finding(
                rel, f'frontmatter out of the spec\'s order: {problem} -- '
                     + (f'run `{_FIX_ORDER_CMD}`, which moves whole fields and '
                        f'changes nothing else' if fixable else
                        'the fixer leaves a repeated key alone; keep the copy '
                        'that is meant and delete the other')))
        own = fy.own_fields(ROOT) if hasattr(fy, 'own_fields') else ()
        for key in (fy.unlisted_fields(text, own) if own else fy.unlisted_fields(text)):
            out.append(Finding(
                rel, f'carries `{key}:`, a field spec/PRACTICE_FORMAT.md does '
                     f'not list; this engine ignores it and the practice '
                     f'works as before -- remove it, or, if this '
                     f'repository\'s own tooling reads it, declare it in '
                     f'precedent.json\'s `own_frontmatter_fields`; a field '
                     f'every repository should have goes in the spec and in '
                     f'FIELD_ORDER upstream in BestPractice'))
    return out

# ---- practice-links-travel -------------------------------------------------
# A practice file is copied into every repository that adopts the catalogue,
# so a relative link in one is only real if the target is copied too.
# practice: practice-links-travel
_MD_LINK_RE = re.compile(r'(?<!\!)\[[^\]]*\]\(([^)\s]+)\)')
_BLOB_URL_RE = re.compile(
    r'^https://github\.com/([^/]+/[^/]+)/blob/([^/]+)/(.+)$')
# What precedent_materialize.py actually copies out of a source's
# tools/checks/, and it is two globs rather than a subtree: `check_*.py`
# beside the practices, and `tests/test_*.sh` under them. Both shapes are
# spelled out, because the tests half was missed the first time -- run
# against a real private set that version reported 12 correct links across
# 6 practice files as violations, and the repair it printed for each was an
# absolute URL into that private repository, i.e. the disclosure this very
# rule exists to prevent (measured 2026-09-11 by the session that
# deduplicated the individual copy). A loose "anything under tools/checks/"
# would clear those 12 too, and would also clear a link to a file
# materialize does not copy -- so the target must exist as well, below.
_CHECK_SCRIPT_RE = re.compile(
    r'\.\./tools/checks/(?:check_[^/]+\.py|tests/test_[^/]+\.sh)')


def _markdown_links(text):
    """[(lineno, target)] for every markdown link OUTSIDE fences and code
    spans. A link written inside backticks is a value being documented, not
    a reference -- same reading doc_lint.py's own link check uses, and the
    reason it is duplicated here rather than imported is that this module
    must keep working in a tree where cmark-gfm is absent and doc_lint
    degrades."""
    out, fence = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(('```', '~~~')):
            fence = not fence
            continue
        if fence:
            continue
        clean = re.sub(r'`[^`]*`', lambda m: ' ' * len(m.group(0)), line)
        for target in _MD_LINK_RE.findall(clean):
            out.append((i, target))
    return out


def _travelling_engine_files():
    """{'tools/<name>'} -- the engine files every consumer receives.

    Asked of precedent_vendor_engine.py, which is the one place that answers
    it, rather than kept as a second list here: the two would drift the first
    time a file was added to the vendored set, and the drift would show up as
    a false violation on a correct link (practice: registry-source-of-truth).
    """
    sys.path.insert(0, str(ROOT / 'tools'))
    import precedent_vendor_engine as _pve
    return {'tools/' + n for n in _pve.CONSUMER_ENGINE_FILES}


def _origin_slug(root=None):
    """'owner/repo' for `root`'s origin (default ROOT), or None. Used to
    decide whether an absolute URL points at a repository this check can
    actually verify -- THIS repository, or (since 2026-09-19) a locally
    resolvable declared source of it, most commonly the universal source
    (usually BestPractice itself). A URL naming any other repository is
    still somebody else's to keep working -- see `_universal_source_root`
    below for why the universal source is no longer in that bucket."""
    r = _git('remote', 'get-url', 'origin', cwd=root)
    if r.returncode != 0:
        return None
    m = re.search(r'github\.com[:/]+([^/]+/[^/\s]+?)(?:\.git)?/*$',
                  r.stdout.strip())
    return m.group(1) if m else None


def _universal_source_root():
    """Local directory of this repo's declared UNIVERSAL source, or None
    when it cannot be resolved (undeclared, unreadable, or not cloned
    locally).

    Found 2026-09-19: a practice file's absolute link into BestPractice
    (almost always the universal source, whether this repo IS BestPractice
    or vendors it) went unchecked in every repo but BestPractice itself,
    because the URL branch below used to treat any non-self repository as
    'somebody else's to keep working' -- including the one repository this
    check is specifically shipped to every consumer to protect links into.
    A real case: `precedent-individual/practices/my-identity-is-not-private.md`
    linked a practice absolutely into BestPractice that had never existed
    there (it lived in a different declared source), and the vendored copy
    of this exact check, run in that exact repo, reported nothing -- the
    self-slug guard skipped the link before ever looking at whether the
    path existed. The universal source is materially different from 'some
    other repository': every repo that declares one has it cloned as a
    sibling before the first turn (the SessionStart credential route), so
    its tree is exactly as checkable as this repo's own."""
    try:
        import precedent_resolve as pr
        sources = pr.load_config(ROOT)
    except Exception:                                # practice: fail-gracefully
        return None
    for s in sources:
        if _declared_level(s) == 'universal':
            try:
                root = (ROOT / s['path']).resolve()
            except Exception:
                return None
            return root if root.is_dir() else None
    return None


def _practice_status_fields(path):
    """-> (in_force, status, in_force_at, slug) for a practice file, or None
    when the file will not parse.

    Fails CLOSED exactly as build_views.is_in_force does -- the test is for
    `active`, never against a list of known withdrawn statuses -- so a status
    this engine does not recognize counts as not in force rather than being
    waved through."""
    try:
        fm, _sections = sp._read_practice_file(path)
    except Exception:
        return None
    try:
        import build_views as _bv
        return (_bv.is_in_force(fm), _bv.practice_status(fm),
                _bv._json_str(fm.get('in_force_at', '')) or '',
                _bv._json_str(fm.get('slug', '')) or path.stem)
    except Exception:                           # practice: fail-gracefully
        # build_views travels in both ENGINE_FILES and CONSUMER_ENGINE_FILES,
        # so this is a broken install rather than a supported layout. Read the
        # two fields by hand rather than going silent, the same fallback the
        # practices-are-reachable check above uses.
        status = (fm.get('status') or 'active').strip('" ')
        return (status == 'active', status,
                (fm.get('in_force_at') or '').strip('" '),
                (fm.get('slug') or path.stem).strip('" '))


# A link to a sibling practice is only as good as that sibling's status, and
# a link to one that is NOT in force is the shape no check in this system
# could see. The target file is sitting right there in practices/, so every
# local check passes; but precedent_resolve.resolve() drops any non-active
# practice before materialize is handed the set, so the consumer receives the
# LINKING file and never the LINKED one. The link therefore dies in the one
# place nobody who could repair it is reading -- and it broke exactly that
# way twice in one practice file, with neither the owning set's own checks
# nor this one seeing either time (see this practice's ## Story).
# practice: practice-links-travel
def _sibling_not_in_force(pdir, base):
    """-> a message naming why a link to this sibling practice does not
    travel, or None when the sibling is in force and the link is sound."""
    fields = _practice_status_fields(pdir / base)
    if fields is None:
        # A sibling that will not parse is the format check's finding, and
        # catalogue-carries-stories' -- naming the LINKING file for a defect
        # in the target would send the repair to the wrong file.
        return None
    in_force, status, target, slug = fields
    if in_force:
        return None
    # THE LINK STILL TRAVELS when `in_force_at` names this practice's OWN
    # slug. That is the deduplication case -- the copy in THIS source is
    # redundant because another source carries the same slug and is active --
    # and precedent_resolve.resolve() walks sources lowest-precedence first,
    # so the surviving copy lands at exactly the same `practices/<slug>.md`
    # the link already points at. Reporting it was a false positive, and the
    # message it printed was degenerate in the bargain: "that rule is in force
    # as `go-update` -- link `go-update.md` instead" of `go-update.md`.
    # Measured 2026-09-14 against the resolver rather than reasoned: a
    # universal `go-update` (active) plus an individual `go-update`
    # (deduplicated, in_force_at itself) resolves to the universal one, so a
    # consumer does receive the file. Found by the session running this
    # check's own first vendor update, which it blocked (practice:
    # mistakes-become-rules).
    if target and target == slug:
        return None
    try:
        import build_views as _bv
        engine, nowhere = _bv.IN_FORCE_AT_ENGINE, _bv.IN_FORCE_AT_NOWHERE
    except Exception:                           # practice: fail-gracefully
        engine, nowhere = 'engine', 'none'
    head = (f'links `{base}`, which is `status: {status}` -- the resolver '
            f'drops it before materialization, so this link is live here and '
            f'dead in every repository that receives the catalogue')
    if target and target not in (engine, nowhere):
        return (f'{head}. That rule is in force as `{target}` -- link '
                f'`{target}.md` instead')
    if target == engine:
        return (f'{head}. That rule was absorbed into the engine, so there is '
                f'no practice file to link -- describe the behaviour instead')
    if target == nowhere:
        return (f'{head}, and it is in force nowhere -- drop the link and say '
                f'in prose what it used to cover')
    return (f'{head}, and it carries no `in_force_at:`, so nothing records '
            f'where that rule went -- settle that before linking it')


@check('shipped-links-travel', 'tree',
       'no file this repo ships in its catalogue copy links relatively to a '
       'file the copy leaves out (tools/checkin.py\'s VENDORING_RULES): '
       'such a link is broken in every consumer, under process/upstream/, '
       'where the consumer may not fix it. A doc of ours a consumer\'s reader '
       'needs is linked on GitHub instead; the commit backstop '
       '(precedent_regenerate.py, by checkin.ship_links) repoints such a link '
       'as the file is committed, so this finds a commit made without it',
       'a link that is not Markdown link syntax (a bare path in backticks, '
       'an HTML anchor), and a relative link that climbs out of the repo; '
       'practice files are judged more closely by practice-links-travel. '
       'Only the repo that ships a catalogue copy is judged',
       practice_backed=False, selects_on=('*.md', '*/*.md', 'tools/checkin.py'))
def _shipped_links_travel(ctx):
    # WHY (2026-10-01, from a consumer's update): seven links to
    # templates/harness/LEDGER.md, a file the copy leaves out, were broken
    # in every consumer, and the full set was 195 links in 65 files.
    # 2026-10-08: judged by checkin.in_shipped_copy, the copy's own rule.
    # 2026-10-19: the commit backstop now repoints these links itself
    # (checkin.ship_links, the one answer, applied by
    # precedent_regenerate.py), so what this finds is a commit made without
    # the backstop -- GitHub's web editor, a machine without the hooks.
    if (ROOT / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        raise NotApplicable('a vendored engine: this repo receives the '
                            'catalogue copy, it does not ship one')
    try:
        import checkin
    except Exception as e:                                    # noqa: BLE001
        raise NotApplicable(f'tools/checkin.py did not import: {e}')
    if not hasattr(checkin, 'ship_links'):
        raise NotApplicable('this checkin.py predates ship_links')
    out = []
    for rel in _git('ls-files', '*.md').stdout.split():
        try:
            text = (ROOT / rel).read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for line, tgt in checkin.ship_links(rel, text, ROOT)[1]:
            kind = 'tree' if (ROOT / tgt).is_dir() else 'blob'
            out.append(Finding(
                f'{rel}:{line}', f'links to {tgt}, which the catalogue '
                f'copy leaves out, so the link is broken in every '
                f'consumer -- the commit backstop repoints it '
                f'(python3 tools/precedent_regenerate.py --staged), or link '
                f'it on GitHub ({checkin.SHIPPED_LINK_REPO}/{kind}/'
                f'{checkin.shipped_link_branch(ROOT)}/{tgt})'))
    return out


@check('practice-links-travel', 'tree',
       'every link in a practice file THIS repo publishes either travels with the '
       "file (a sibling practice, a vendored engine file -- from the "
       'universal source only, since a shared or individual set\'s copy-in '
       'carries just what checkin._files_rules_name names -- this source\'s '
       'own tools/checks/ check script or tests/ test, or a file a practice '
       'here declares in `ships:` -- each of which must exist here) or '
       'is an absolute URL into this repository on '
       'its declared base_branch, naming a path that exists. A sibling link '
       'from an ACTIVE practice must also point at one that is in force: a '
       'withdrawn practice is not materialized, so a link to one resolves '
       'here and nowhere else -- unless its `in_force_at:` names its own '
       'slug, which is the deduplication case and still travels, because '
       'another source carries that slug and resolves to the same filename',
       'whether the target is the RIGHT file -- including the nastiest '
       'shape of this bug, a link like ../.claude/settings.json that '
       'RESOLVES in the consumer, to that consumer\'s own file rather than '
       'the one the sentence is about. It is caught here only because such '
       'a path does not travel; nothing would catch it if it did. Also a '
       'link that travels today '
       'and stops travelling when a file leaves CONSUMER_ENGINE_FILES -- that '
       'shows up as a violation on the next run, not at the moment of '
       'removal. A withdrawn-sibling link BETWEEN two withdrawn practices '
       'is not reported, deliberately: neither file is materialized, so '
       'nothing a consumer receives is broken by it -- but only that finding '
       'is suppressed, and the travel half above still reports a '
       'non-travelling link in a withdrawn practice. '
       'It reads practices/ only, and there only the practices this repo '
       'publishes. A repo-local practice is never published, wherever it '
       'sits: in a practice set local/practices/ is read in place and never '
       'materialized, and in a CONSUMING repo materialization copies it into '
       'practices/ (rewriting its relative links for the move) where the '
       'committed MANIFEST.json marks it `repo-local` and this check skips '
       'it. Its links travel nowhere, so whether they resolve is doc_lint\'s '
       'question, not this one\'s.',
       # Binds a publisher: this is the rule that protects everything a
       # source set publishes, and it skipped in exactly those repos. A team
       # source shipped practices/deep-check.md linking a test driver that
       # materialization does not copy; a consuming repo caught it a sync
       # late. Proven to function in a source set by that set gating it
       # through a workflow calling this same function directly -- a
       # workaround this flag made unnecessary, deleted 2026-09-13 and
       # replaced by one running the whole suite.
       binds_publishers=True)
def _practice_links_travel(ctx):
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        raise NotApplicable('this repo has no practices/ directory')
    # Only a practice this repository PUBLISHES is held to the rule, which
    # is one the committed manifest does not name at all -- a set's own
    # practices/. A manifest entry is materialized output, and there are two
    # kinds: another source's practice (its links are that source's to get
    # right, and a repair here is overwritten by the next sync), and this
    # repository's own `repo-local` one. A repo-local source is never
    # published -- no consumer declares it, nothing vendors it -- so its
    # materialized copy has nowhere to travel to, and a link from it into
    # this repository's own files is simply correct. Until 2026-09-27 the
    # second kind was tested as if it were published: a private consumer's
    # full check reported 20 working links in its repo-local practices as
    # dead, and advised rewriting each as a URL into the private repository
    # itself. doc_lint still checks that those links resolve here.
    # practice: practice-links-travel
    owned, repo_local = [], 0
    for p in sorted(pdir.glob('*.md')):
        entry = _manifest_entry(str(p.relative_to(ROOT)))
        if entry is None:
            owned.append(p)
        elif entry.get('level') == 'repo-local':
            repo_local += 1
    if not owned:
        raise NotApplicable(
            'every practice here is materialized from another source'
            + (f' or from this repository\'s own repo-local source '
               f'({repo_local} of them, never published, so their links '
               f'travel nowhere)' if repo_local else '')
            + ', so practices/ is generated output -- a published '
            'practice\'s links have to be right in the publishing source, '
            'and repairing them here would be overwritten by the next sync')
    try:
        travel = _travelling_engine_files()
    except Exception as e:                      # practice: fail-gracefully
        raise NotApplicable(f'the vendored-engine file list could not be read '
                            f'({e}), so what travels is unknown')
    branch = _declared_base_branch(ROOT)
    slug = _origin_slug()
    shipped = _declared_ships(owned)
    level, copied_in = _copy_in_level_and_files()
    try:
        visibility = json.loads((ROOT / 'precedent.json').read_text(
            encoding='utf-8')).get('visibility')
    except (ValueError, OSError):
        visibility = None
    out = []
    for path in owned:
        rel = str(path.relative_to(ROOT))
        text = path.read_text(encoding='utf-8', errors='ignore')
        # Only an ACTIVE practice's sibling links are worth reporting: a
        # withdrawn practice is not written into a consumer either, so a link
        # from one to another breaks nothing anybody receives.
        _own = _practice_status_fields(path)
        linking_in_force = _own is None or _own[0]
        for lineno, target in _markdown_links(text):
            where = f'{rel}:{lineno}'
            if target.startswith(('mailto:', '#')):
                continue
            if target.startswith(('http://', 'https://')):
                m = _BLOB_URL_RE.match(target)
                if not m:
                    continue
                url_repo = m.group(1)
                # practice: practice-links-travel -- a link into THIS
                # repository is checked against ROOT, as before. A link into
                # any OTHER repository used to be waved through unconditionally
                # ('somebody else's repository to keep working'); since
                # 2026-09-19 a link into the declared UNIVERSAL source (when
                # it is locally resolvable, which it is in every repo that
                # declares one) is checked too -- see _universal_source_root's
                # own docstring for the real case this missed.
                if slug is not None and same_repo(url_repo, slug):
                    check_root, subject, u_branch = ROOT, 'this repository', branch
                else:
                    uroot = _universal_source_root()
                    u_slug = _origin_slug(uroot) if uroot else None
                    if uroot is None or u_slug is None:
                        continue                # cannot tell universal apart
                    if not same_repo(url_repo, u_slug):
                        # A practice file in ANOTHER set, linked by URL -- the
                        # Rule's "never", which this branch used to wave
                        # through as somebody else's repository. That is how a
                        # public shared set still linked a private individual
                        # set on 2026-09-24, after the dead-link advice was
                        # fixed: a URL written directly never passes through
                        # the dead-link case at all. A set's visibility is
                        # not knowable from here, so every other set is
                        # treated as possibly private.
                        # practice: practice-links-travel
                        if m.group(3).startswith('practices/') \
                                and m.group(3).split('#')[0].endswith('.md'):
                            other = m.group(3).split('#')[0][len('practices/'):-3]
                            out.append(Finding(
                                where, f'links `{other}` by URL into '
                                       f'{url_repo}, a practice in another '
                                       f'set. Write `{other}` in backticks '
                                       f'with no link: another set may be '
                                       f'private, and its URL would publish '
                                       f'that repository into every consumer'))
                        continue                # somebody else's repository
                    check_root = uroot
                    subject = 'its declared universal source'
                    u_branch = _declared_base_branch(uroot)
                url_branch, url_path = m.group(2), m.group(3).split('#')[0]
                if u_branch and url_branch != u_branch:
                    out.append(Finding(
                        where, f'links {subject} at `{url_branch}`, but '
                               f'{"precedent.json" if check_root is ROOT else "its precedent.json"} '
                               f'declares `{u_branch}` -- an upstream link '
                               f'goes stale the moment it names a branch '
                               f'nobody is publishing from'))
                elif not (check_root / url_path).exists():
                    out.append(Finding(
                        where, f'links `{url_path}` in {subject}, and no '
                               f'such path exists '
                               f'{"here" if check_root is ROOT else "there"}'))
                continue
            base = target.split('#')[0]
            if not base:
                continue
            if '/' not in base and (pdir / base).exists():
                # It travels only if it is still in force -- see
                # _sibling_not_in_force above.
                withdrawn = (_sibling_not_in_force(pdir, base)
                             if linking_in_force else None)
                if withdrawn:
                    out.append(Finding(where, withdrawn))
                continue                        # a sibling practice file
            if base.startswith('../') and base[3:] in travel \
                    and copied_in is None:
                continue                        # a vendored engine file
            # A shared or individual set travels by copy-in too: the whole
            # set lands at process/<set>/ in the consumer, so `../tools/`
            # resolves inside that copy, which holds only what the set's
            # practices name (checkin._files_rules_name) -- never the
            # engine. Found 2026-10-29: precedent-shared-ladder carried 18
            # such links, all dead in every copy-in consumer, and this
            # check counted each one as travelling.
            # practice: practice-links-travel
            if copied_in is not None and base.startswith('../') \
                    and (ROOT / base[3:]).exists() \
                    and any(base[3:] == c or base[3:].startswith(c + '/')
                            for c in copied_in):
                continue                        # a file the copy-in brings
            if copied_in is not None and base.startswith('../') \
                    and base[3:] in travel:
                uroot = _universal_source_root()
                u_slug = _origin_slug(uroot) if uroot else None
                url = (f'https://github.com/{u_slug}/blob/'
                       f'{_declared_base_branch(uroot) or "<branch>"}/'
                       f'{base[3:]}' if u_slug
                       else 'an absolute URL into the universal source')
                out.append(Finding(
                    where, f'`{target}` is an engine file, and {"an" if level[0] in "aeiou" else "a"} {level} '
                           f'set\'s copy-in (process/<set>/) does not carry '
                           f'the engine, so the link is dead in every '
                           f'consumer that copies this set in. Link it as '
                           f'{url}'))
                continue
            # A file some practice here declares in `ships:` travels too:
            # precedent_materialize.py delivers it to the same path in every
            # consumer. It must exist here, which practice-carries-its-files
            # holds this repository to separately.
            # practice: practice-carries-its-files
            if base.startswith('../') and base[3:] in shipped \
                    and (ROOT / base[3:]).is_file():
                continue                        # a file a practice ships
            # A source's own check scripts travel too: materialize writes
            # every declared source's tools/checks/** into the consuming
            # repo alongside practices/. Missing this was a false violation
            # on the single most common cross-reference a private-set
            # practice makes -- a practice citing the script that enforces
            # it. Found 2026-09-11 by reading the individual set's original,
            # which had named both shapes from the start. It must EXIST in the
            # tree being scanned -- the same test the sibling-practice case
            # above uses -- so one check stays right for a private set, whose
            # scripts sit beside its practices, and for this repository, where
            # tools/checks/ is materialize's output directory and a link into
            # it points at nothing.
            if (_CHECK_SCRIPT_RE.fullmatch(base)
                    and (ROOT / base[3:]).exists()):
                continue                        # this source's own check script
            # A bare `<name>.md` with no such sibling names a practice that
            # lives in ANOTHER set -- the shape a practice moved between sets
            # is left carrying. The URL advice below is wrong for it twice
            # over: it names a path in THIS repository where the file is not,
            # and the session that corrects it points the link at the set the
            # practice actually lives in, which is often private. That is how
            # a shared set came to link an individual set by URL on
            # 2026-09-23, straight past this finding's own advice. Only the
            # universal source is safe to link; any other set gets the slug.
            if '/' not in base and base.endswith('.md'):
                uroot = _universal_source_root()
                u_slug = _origin_slug(uroot) if uroot else None
                if (u_slug and uroot.resolve() != ROOT.resolve()
                        and (uroot / 'practices' / base).is_file()):
                    u_branch = _declared_base_branch(uroot) or '<branch>'
                    advice = (f'It lives in the universal set; link it as '
                              f'https://github.com/{u_slug}/blob/{u_branch}/'
                              f'practices/{base}')
                else:
                    advice = (f'Write `{base[:-3]}` in backticks with no link. '
                              f'Never link it where it lives: another set may '
                              f'be private, and its URL would publish that '
                              f'repository into every consumer')
                out.append(Finding(
                    where, f'`{target}` names a practice that is not in this '
                           f'set, so the link is dead here and in every '
                           f'repository that receives the catalogue. '
                           f'{advice}'))
                continue
            # The repair depends on who may read the URL. The Rule's own
            # words: a PUBLIC source links it absolutely, a PRIVATE one drops
            # the link markup and keeps the backticked path, because a URL
            # would publish the private repository's name into every
            # consumer. Undeclared visibility gets the private advice: a
            # backticked path costs a click, a URL into a private repository
            # cannot be taken back once a consumer has it.
            if visibility == 'public':
                fix = (f'https://github.com/{slug}/blob/'
                       f'{branch or "<branch>"}/'
                       f'{_strip_relative_prefix(base)}' if slug
                       else 'an absolute URL')
                advice = (f'Link it as {fix}, declare it in the practice\'s '
                          f'`ships:` if the practice owns it, or drop the '
                          f'link markup and keep the backticked path')
            else:
                why = ('this repository declares `visibility: private`'
                       if visibility == 'private' else
                       'this repository declares no `visibility`, so it '
                       'may be private')
                advice = (f'Drop the link markup and keep the backticked '
                          f'path, `{_strip_relative_prefix(base)}`, or '
                          f'declare it in the practice\'s `ships:` if the '
                          f'practice owns it. Do not link it by URL: {why}, '
                          f'and a URL would publish its name into every '
                          f'consumer')
            out.append(Finding(
                where, f'`{target}` does not travel with this file -- it is '
                       f'live here and dead in every repository that receives '
                       f'the catalogue. {advice}'))
    return out


def _copy_in_level_and_files():
    """-> (level, [path]) for a shared or individual set: its level and
    what a copy-in brings beside practices/ (checkin._files_rules_name, the
    one answer). (None, None) for the universal source, a consumer, or
    when that cannot be read -- there an engine link travels, because the
    engine is vendored into the consumer's own tools/."""
    try:
        import precedent_resolve as pr
        manifest = pr.read_source_manifest(ROOT) or {}
    except Exception:                              # practice: fail-gracefully
        return None, None
    if pr.declared_level(manifest) not in ('shared', 'individual'):
        return None, None
    level = pr.declared_level(manifest)
    try:
        return level, list(_psf.files_rules_name(ROOT))
    except Exception:                              # practice: fail-gracefully
        # An engine vendored before checkin.py travelled: still a set, so
        # still judged, counting only tools/checks/ -- a `ships:` file and
        # a check script are cleared by their own cases above.
        return level, ['tools/checks']


def _declared_ships(practice_files):
    """{path} every ACTIVE practice among `practice_files` declares in
    `ships:`. A malformed declaration contributes nothing here --
    practice-carries-its-files reports it, once, in its own words."""
    import build_views as _bv
    out = set()
    for path in practice_files:
        fields = _practice_status_fields(path)
        if fields is not None and not fields[0]:
            continue
        try:
            fm, _sections = sp._read_practice_file(path)
            out.update(_bv.ships_paths(fm))
        except Exception:                          # practice: fail-gracefully
            continue
    return out


# A test's own root: `cd "$(dirname "$0")/../../.."` then `ROOT="$(pwd)"`,
# the shape every shipped test in every set used on 2026-09-26, or the
# one-line `ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"`.
_TEST_CD_ROOT_RE = re.compile(
    r'''^\s*cd\s+["']?\$\(dirname\s+["']?\$\{?(?:0|BASH_SOURCE(?:\[0\])?)\}?'''
    r'''["']?\)["']?/\.\./\.\./\.\.["']?\s*(?:$|[;&|#])''')
_TEST_PWD_ASSIGN_RE = re.compile(
    r'''^\s*(?:export\s+|readonly\s+)?([A-Za-z_]\w*)=["']?(?:\$\(pwd\)|\$PWD|\$\{PWD\})["']?\s*$''')
_TEST_ROOT_ASSIGN_RE = re.compile(
    r'''^\s*(?:export\s+|readonly\s+)?([A-Za-z_]\w*)=["']?\$\(\s*cd\s+["']?'''
    r'''\$\(dirname\s+["']?\$\{?(?:0|BASH_SOURCE(?:\[0\])?)\}?["']?\)["']?'''
    r'''/\.\./\.\./\.\.["']?\s*&&\s*pwd\s*\)''')


def _test_root_vars(text):
    """The variables a shipped test binds to its own repository root."""
    names, at_root = set(), False
    for line in text.splitlines():
        m = _TEST_ROOT_ASSIGN_RE.match(line)
        if m:
            names.add(m.group(1))
            continue
        if _TEST_CD_ROOT_RE.match(line):
            at_root = True
            continue
        if re.match(r'^\s*cd\b', line):
            at_root = False
            continue
        m = _TEST_PWD_ASSIGN_RE.match(line)
        if m and at_root:
            names.add(m.group(1))
    return names


def _test_reads_tools(text):
    """-> {tools/<path>: first line number} for every tools/ file outside
    tools/checks/ that a test READS through its root variable without first
    asking whether it is there. A path the test probes (`[ -f "$ROOT/x" ]`,
    `-d`, `-e`, ...) anywhere is taken as handled: the test has an answer
    for its absence, and running it where it is absent is the consumer-shape
    run's job, not this parser's."""
    roots = _test_root_vars(text)
    if not roots:
        return {}
    alt = '|'.join(re.escape(r) for r in sorted(roots))
    ref = re.compile(r'\$\{?(?:' + alt + r')\}?/(tools/[A-Za-z0-9_.\-/]*'
                     r'[A-Za-z0-9_])')
    probe = re.compile(r'(?:-[defrsx]|test\s+-[defrsx])\s+["\']?\$\{?(?:'
                       + alt + r')\}?/(tools/[A-Za-z0-9_.\-/]*[A-Za-z0-9_])')
    probed = set(probe.findall(text))
    out = {}
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        for path in ref.findall(line):
            if path.startswith('tools/checks/') or path in probed:
                continue
            out.setdefault(path, lineno)
    return out


@check('practice-carries-its-files', 'tree',
       "every file a practice this repository PUBLISHES depends on is where "
       "a consumer will find it: each `ships:` entry is a legal path that "
       "exists here; each `hooks:` entry runs one of them, as the format "
       "allows; each concrete (non-glob) `applies_to` path under tools/ "
       "and the `checked_by` script exist here; and every tools/ file outside "
       "tools/checks/ that the practice's shipped test reads through its "
       "root is either a vendored engine file or declared in `ships:` by a "
       "practice here",
       "a file the test reaches any other way -- a relative path after a "
       "`cd`, a variable built up in pieces, a Python script the test runs "
       "that opens the file itself. It reads `$ROOT/tools/...` literals and "
       "nothing cleverer; precedent_consumer_shape.py runs every shipped "
       "test without this source's own tools/ and catches the rest at the "
       "source's push. It also says nothing about a file a practice's RULE "
       "names in prose without shipping it, which is session judgment -- "
       "and nothing about local/practices/, which never travels.",
       # A source set holds its own practices only, so without this the
       # check would skip in exactly the repositories it exists for.
       binds_publishers=True,
       selects_on=('practices/*.md', 'tools/**'))
def _practice_carries_its_files(ctx):
    """practice: practice-carries-its-files

    THE INCIDENT (2026-09-26). precedent-shared-writing's create-word-doc
    practice owns tools/create_word_doc.py; its shipped test copies it
    (`cp "$SET_ROOT/tools/create_word_doc.py" ...`). The materializer never
    delivered tools/ scripts, the practice said consumers "copy it in by
    hand", and in a consumer that had not, the deep check went red on a
    test nobody there could fix. Nothing declared the dependency, so
    nothing could deliver it -- and the same missing declaration meant a
    practice moved to another set could leave its script behind without
    anything noticing. `ships:` is the declaration; this is what holds a
    publishing repository to it, at that repository's own push rather
    than at a consumer's."""
    import build_views as _bv
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        raise NotApplicable('this repo has no practices/ directory')
    if (ROOT / 'MANIFEST.json').is_file():
        raise NotApplicable(
            'practices/ here is materialized from declared sources (a '
            'MANIFEST.json records it) -- each source holds its own practices '
            'to this at its own push, and their files are not expected here')
    engine = _engine_shipped_paths()
    files = sorted(pdir.glob('*.md'))
    active = [p for p in files
              if (_practice_status_fields(p) or (True,))[0]]
    shipped = _declared_ships(active)
    out = []
    for path in active:
        rel = str(path.relative_to(ROOT))
        try:
            fm, _sections = sp._read_practice_file(path)
        except Exception as e:                     # practice: fail-gracefully
            out.append(Finding(rel, f'does not parse as a practice file ({e}), '
                                    f'so what it depends on cannot be read'))
            continue
        try:
            ships = _bv.ships_paths(fm)
        except ValueError as e:
            out.append(Finding(rel, f'{e} -- write it as a JSON list, e.g. '
                                    f'ships: ["tools/my_script.py"]'))
            ships = []
        for entry in ships:
            why = _bv.ship_path_problem(entry)
            if why:
                out.append(Finding(rel, f'`ships:` entry {entry!r} {why}'))
            elif not (ROOT / entry).is_file():
                out.append(Finding(
                    rel, f'ships `{entry}`, which is not in this repository -- '
                         f'every consumer is promised a file this source does '
                         f'not carry. If the practice moved here, the file '
                         f'moves with it, in the same commit'))
        try:
            _bv.practice_hooks(fm)
        except ValueError as e:
            out.append(Finding(rel, f'{e} -- a consumer\'s sync wires none of '
                                    f'it (spec/PRACTICE_FORMAT.md, "hooks")'))
        try:
            applies = json.loads(fm.get('applies_to') or '[]')
        except (TypeError, ValueError):
            applies = []
        # Only a concrete tools/ path: that is a script the practice owns.
        # A concrete root file (`precedent.json`, `AGENTS.md`) is one every
        # repository keeps its own copy of, and firing on it was a false
        # positive on a correct bare source set (the harness caught it on
        # source-naming, whose applies_to names precedent.json).
        for entry in applies if isinstance(applies, list) else []:
            if (not isinstance(entry, str) or not entry.startswith('tools/')
                    or entry.startswith('tools/checks/')
                    or any(c in entry for c in '*?[]{}')):
                continue
            if not (ROOT / entry).exists():
                out.append(Finding(
                    rel, f'applies_to names `{entry}`, which is not in this '
                         f'repository -- a script the practice fires on is one '
                         f'it owns, and it did not come along. Move it here '
                         f'with the practice'))
        cb = str(fm.get('checked_by') or '').strip().strip('"\' ')
        if cb and cb != 'null' and not (ROOT / cb).is_file():
            out.append(Finding(
                rel, f'checked_by names `{cb}`, which is not in this '
                     f'repository -- the check a practice claims moves with '
                     f'it, script and test together'))
            continue
        name = pathlib.PurePosixPath(cb).name if cb else ''
        if not (name.startswith('check_') and name.endswith('.py')
                and '/checks/' in cb):
            continue
        test = (ROOT / 'tools').joinpath('checks', 'tests') / (
            'test_' + name[len('check_'):-3] + '.sh')
        if not test.is_file():
            continue
        text = test.read_text(encoding='utf-8', errors='replace')
        test_rel = str(test.relative_to(ROOT))
        for dep, lineno in sorted(_test_reads_tools(text).items()):
            if dep in engine or dep in shipped:
                continue
            if (ROOT / dep).exists():
                why = (f'`{dep}`, which is in this repository and reaches no '
                       f'consumer: it is not a vendored engine file, and no '
                       f'practice here ships it. Add it to `ships:` in '
                       f'{rel} so every consumer receives it')
            else:
                why = (f'`{dep}`, which is not in this repository at all, and no '
                       f'consumer receives it either. If it stayed behind '
                       f'when the practice moved, move it here and declare '
                       f'it in `ships:` in {rel}')
            out.append(Finding(
                f'{test_rel}:{lineno}',
                f'the shipped test for {path.stem} reads {why}; without it the '
                f'test goes red in every consumer, where nobody can fix it'))
    return out

@check('no-version-suffix', 'change',
       'a file added by this change must not end its name in a version token '
       '(unless it sits beside the unsuffixed predecessor it must coexist '
       'with), nor in a state word -- final, draft, copy, new, old, latest, '
       'backup -- beside the unsuffixed original it forks. A date is not a '
       'version: a dated record keeps its date (2026-10-07)',
       'a versioned name that was already committed, a version token that '
       'is not at the END of the name, and a state-word fork whose original '
       'has a different name. It gates what a change ADDS, one file at a '
       'time.',
       # A practice file added under a versioned name is published under it.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _no_version_suffix(ctx):
    out = []
    config = ctx.root / 'precedent.json'
    archived = json.loads(config.read_text()).get('report_predecessors', {}) if config.is_file() else {}
    for f in ctx.added_files():
        path = pathlib.PurePath(f)
        stem = path.name
        ext = ''
        for suffix in ('.md', '.py', '.json', '.txt', '.sh', '.yml', '.yaml',
                       '.template', '.html'):
            if stem.endswith(suffix):
                ext = suffix
                stem = stem[:-len(suffix)]
                break
        m = VERSION_SUFFIX_RE.search(stem)
        if not m:
            continue
        predecessor = path.with_name(stem[:m.start()] + ext)
        has_predecessor = bool(stem[:m.start()]) and \
            (ctx.root / predecessor).exists()
        token = stem[m.start():].lstrip('-_.').lower()
        if DATE_SUFFIX_RE.match(token):
            # A dated series (letters, minutes) has no undated original; a
            # dated file beside one is a copy of it (2026-10-07).
            if has_predecessor:
                out.append(Finding(f, f'the file name carries a date beside '
                                      f'{predecessor.name} -- a dated copy of '
                                      f'a file the repository already '
                                      f'versions; edit the original'))
            continue
        if token in VERSION_SUFFIX_STATE_WORDS:
            # A state word names a fork only when the original is beside it.
            if has_predecessor:
                out.append(Finding(f, f'the file name carries a state word '
                                      f'({token!r}) beside {predecessor.name} '
                                      f'-- a forked copy the repository '
                                      f'already versions; edit the original'))
            continue
        # The Rule's own coexistence exception: a version suffix earns its
        # place when two versions must coexist and it is the NEW file that is
        # suffixed beside its unsuffixed predecessor. If a sibling with the
        # suffix stripped already exists in the same directory, this added
        # file is that legitimate case, not a redundant-with-VCS label.
        # Historical reports may change title and format between editions.
        prior = archived.get(f) if isinstance(archived, dict) else None
        if isinstance(prior, str) and pathlib.PurePath(prior).parent == path.parent and pathlib.PurePath(prior) != path:
            if (ctx.root / prior).is_file() and not (ctx.root / prior).is_symlink():
                continue
        if has_predecessor:
            continue
        out.append(Finding(f, 'the file name carries its version '
                              '— name it for what it is'))
    return out


# Person-nouns that make a skill-level label legitimate: the label is
# describing somebody, which is the one place it belongs.
# practice: technical-describes-people
_PERSON_NOUNS = ('contributor', 'contributors', 'person', 'people', 'user',
                 'users', 'team', 'teams', 'member', 'members', 'author',
                 'authors', 'reader', 'readers', 'writer', 'writers',
                 'staff', 'colleague', 'colleagues', 'owner', 'owners')

# Nouns "technical" joins to name a kind of writing or a field's own term,
# where it says nothing about who the reader is: technical prose is a
# register with a standard of its own, technical debt is a thing a codebase
# has. Only the bare word, and only directly before one of these; a
# "technical guide" or a "technical setup" is still a document labelled for
# its reader, and "non-technical" anything always is (2026-11-18: a
# consumer's source text `...-technical-prose.txt` was refused, and the
# rename broke the job that had written it). A technical audit, and
# technical SEO, are a trade's own names for its work -- auditing a site's
# crawlability, speed and indexing -- and name no reader either
# (2026-11-20: a consumer's `weekly-technical-audit.md` was refused, which
# held up its staging-to-main promotion).
_SUBJECT_NOUNS = ('prose', 'writing', 'debt', 'term', 'terms', 'vocabulary',
                  'standard', 'standards', 'drawing', 'drawings',
                  'audit', 'audits', 'seo')

_SKILL_LABEL_RE = re.compile(r'(?:^|[/_\-])(non[_\-]?technical|technical)[/_\-]?',
                             re.IGNORECASE)


@check('technical-describes-people', 'tree',
       'no tracked path labels a FILE or DIRECTORY with a skill level; '
       "'technical' and 'non-technical' describe people",
       'the same label inside prose, a path where the label is followed '
       'by a person-noun (a nontechnical-contributor-guide names a person '
       'and is correct), and bare "technical" directly before a noun it '
       'joins to name a kind of writing or a field\'s term (technical-prose, '
       'technical-debt, technical-audit, technical-seo). It reads names only -- it cannot see a per-person '
       'rule written into a shared file, which is the failure the name leads '
       'to.',
       # A practice filename is a published path.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _technical_describes_people(ctx):
    out = []
    # practices/ names files after their SLUG, and a rule about this label
    # must contain it; record/ is settled history nobody renames. The third
    # exclusion is every tree this repo MIRRORS, and it used to be the
    # literal 'process/upstream/' -- INSTALL.md §1's layout, and the wrong
    # one for a §0 install, whose vendored catalogue sits wherever
    # precedent.json's `universal` source points. In a §0 consumer the only
    # path this check ever flagged was Precedent's own
    # technical-describes-people.md, inside a mirror the consumer may not
    # edit and cannot rename. Ask the engine (practice: upstream-fix).
    skip = ('practices/', 'record/') + _mirrored(ROOT)
    # The WHOLE tree, not ctx.changed. This is a tree-scope check, and
    # --full-sweep builds no whole-tree ctx (only --all does), so on a clean
    # checkout ctx.changed is empty and the sweep passed without reading a
    # single path -- found 2026-09-28 by a very deep check. Untracked files
    # are included for the same reason timestamps-carry-offset includes
    # them: the tree being judged is the one the next commit will hold.
    for f in _ls_files_on_disk('--cached', '--others', '--exclude-standard'):
        if f.startswith(skip):
            continue
        for part in pathlib.PurePath(f).parts:
            m = _SKILL_LABEL_RE.search(part)
            if not m:
                continue
            rest = part[m.end():].lower()
            token = re.split(r'[/_\-. ]', rest.lstrip('_-'))[0]
            if token in _PERSON_NOUNS:
                continue
            if m.group(1).lower() == 'technical' and token in _SUBJECT_NOUNS:
                continue
            out.append(Finding(f, "the path labels a file or directory with a "
                                  "skill level ('%s') -- that describes a "
                                  "person, not a thing" % m.group(1)))
            break
    return out


# Trees whose filenames belong to whoever produced them, not to this repo
# (practice: filename-separator -- the rule is about names somebody HERE
# chose). Vendored upstream, materialized output, and instantiable skeletons
# whose names are copied verbatim into an adopter's tree.
_SEPARATOR_FOREIGN_FIXED = ('tools/checks/', 'practices/')


def _separator_foreign():
    # The mirrored trees are asked for, not listed: the literal
    # 'process/upstream/' that used to sit here is INSTALL.md §1's
    # layout, and a §0 install mirrors the catalogue somewhere else
    # entirely. Same root cause as _mirrored()'s own comment.
    return _SEPARATOR_FOREIGN_FIXED + _mirrored(ROOT)


# Filenames fixed by the engine, identical in every Precedent repository,
# and therefore never a repository's own separator choice.
#
# READ FROM THE TOOLS, NOT LISTED HERE (2026-09-29). This was a hand-kept
# set holding only precedent-source.json, so every other name a tool fixes
# -- reply_check.json, very-deep-check-decisions.json -- read as the
# repository's own choice, and a set carrying two of them was refused for a
# clash no one in it could fix. The individual set exempted its root instead,
# which hid the cause. Now a tool that fixes a file name declares it as a
# module-level constant named *_NAME, *_FILENAME or *_MANIFEST, and this
# set is collected from those declarations, so a new fixed name is covered
# the day its tool declares it (practice: upstream-fix).
_FIXED_NAME_RE = re.compile(
    r"""^[A-Z][A-Z0-9_]*(?:NAME|MANIFEST)\s*=\s*['"]([A-Za-z0-9._-]+\.[A-Za-z]+)['"]""",
    re.M)


def _tools_py(tools_dir):
    """-> tools_dir's *.py files, sorted, less the ones a set this repository
    does not track delivered there untracked (build_views.session_shipped):
    they exist in one clone and not in a fresh one or CI, so a check that
    judged them would give a verdict that depends on who ran it (practice:
    checks-read-only-the-work)."""
    tools_dir = pathlib.Path(tools_dir)
    try:
        import build_views as _bv
        received = _bv.session_shipped(tools_dir.parent)
    except Exception:                               # practice: fail-gracefully
        received = set()
    return sorted(p for p in tools_dir.glob('*.py')
                  if f'tools/{p.name}' not in received)


_ENGINE_FIXED = None


def _engine_fixed_filenames():
    """-> every fixed filename the engine's tools name. Read on first use,
    not when this module loads (2026-10-12): it reads every tool's text, so
    loading it made everything that imports this module depend on every
    tool's text, and a change-scoped harness run picked a check for any
    tool change at all. Cached by hand rather than by lru_cache, so its body
    runs on every call and tools/harness_reach_hook.py sees which checks
    use it (its CACHED_READERS)."""
    global _ENGINE_FIXED
    if _ENGINE_FIXED is None:
        names = set()
        for f in _tools_py(pathlib.Path(__file__).resolve().parent):
            try:
                names.update(_FIXED_NAME_RE.findall(f.read_text(encoding='utf-8')))
            except OSError:
                continue
        # And every name in the one registry of files read from a set's own
        # folder (reply_check.json, close_detect.json, our_language.json,
        # precedent-source.json, ...): a set's copy carries them under the
        # names the engine fixes, so neither separator is the repository's
        # choice. Read from the registry itself, not from a *_NAME constant
        # in each reader, since those readers now ask the registry.
        names.update(e['name'] for e in _psf.SET_FILES
                     if '.' in e['name'] and '/' not in e['name'])
        _ENGINE_FIXED = frozenset(names)
    return _ENGINE_FIXED


def __getattr__(name):
    if name == 'ENGINE_FIXED_FILENAMES':
        return _engine_fixed_filenames()
    raise AttributeError(name)


def _engine_shipped_paths(root=None):
    """{repo-relative path} of every file the vendoring engine puts in this
    repository, so a name on it is the engine's, never this repository's.

    Two halves, both read from where the answer already lives rather than
    listed here. What the engine SHIPS is precedent_vendor_engine.py's own
    file lists (build_views._engine_tool_paths asks it) -- the answer in
    BestPractice, which vendors nothing into itself and has no manifest.
    What it WROTE here is tools/ENGINE_MANIFEST.json: the tools/ files, the
    hook stubs, the CI workflows and the template instances it records,
    which in a consumer can name a file an older or newer engine shipped.

    THE INCIDENT (2026-10-08). filename-separator exempted only the names a
    tool declares as a *_NAME constant, so the hook scripts every Update
    Vendors writes into a consumer's tools/ (artifact-publish-gate.sh,
    commit-identity-once.sh, ...) counted as the consumer's own "-" choice,
    and the full check before a stage failed on the consumer's one
    snake_case script, a file nobody there had touched."""
    base = pathlib.Path(root or ROOT)
    paths = {'tools/ENGINE_MANIFEST.json'}
    hook_dir = '.claude/hooks'
    try:
        import build_views as _bv
        import precedent_vendor_engine as _pve
        paths |= _bv._engine_tool_paths()
        hook_dir = getattr(_pve, 'HOOK_DEST_DIR', hook_dir)
    except Exception:                               # practice: fail-gracefully
        pass
    try:
        m = json.loads((base / 'tools' / 'ENGINE_MANIFEST.json')
                       .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        m = {}
    if not isinstance(m, dict):
        m = {}

    def names(key):
        v = m.get(key) or []
        return [n for n in v if isinstance(n, str)]
    paths |= {f'tools/{n}' for n in names('files')}
    paths |= {f'{hook_dir}/{n}' for n in names('hook_files')}
    paths |= set(names('ci_workflow_files'))
    inst = m.get('template_instances_sha256')
    if isinstance(inst, dict):
        paths |= {k for k in inst if isinstance(k, str)}
    return paths


# An ISO date inside a file name (report_2026-09-19.md) carries hyphens
# because ISO 8601 puts them there, not because anyone chose "-" as the
# separator. Counting them made a directory with one consistent convention
# read as mixed (a dated report or audit carries its date in its name).
_ISO_DATE_RE = re.compile(r'\d{4}-\d{2}-\d{2}')

# The date suffix dated-download-names asks a handed-over file to carry
# (`Name-2026-12-31.docx`, or `Name - 2026-12-31.docx`). Its joining hyphen
# belongs to the suffix, not to the name: removing only the date left
# `Some_Name-`, and one consumer's file was counted on both
# sides of its own directory (2026-10-06). Stripped whole, before the ISO
# date anywhere else in the stem.
_DATED_SUFFIX_RE = re.compile(r'(?:-| - )\d{4}-\d{2}-\d{2}$')


@check('filename-separator', 'tree',
       'files of the same kind in one directory use one word separator, '
       'never both - and _',
       'names determined elsewhere -- a language import rule, a platform-'
       'required filename, a slug, or the file this one generates. Those are '
       'exempted by precedent.json\'s filename_separator_exempt, which '
       'requires a stated reason; this check cannot tell an inherited name '
       'from a chosen one on its own, and does not guess.',
       # practices/ is a directory of one kind of file, and its names are
       # published. First run under this flag, 2026-09-22, found a real
       # mixed-separator group in a source set -- recorded in the audit.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _filename_separator(ctx):
    import collections
    exempt = {}
    try:
        cfg = json.loads((ctx.root / 'precedent.json').read_text(encoding='utf-8'))
        for e in cfg.get('filename_separator_exempt') or []:
            if e.get('reason'):
                exempt[(e.get('path', ''), e.get('ext', ''))] = e['reason']
    except (OSError, ValueError):
        pass

    groups = collections.defaultdict(lambda: {'-': [], '_': []})
    # Every file the engine itself put here is named by the engine, the same
    # reason as the fixed names below (_engine_shipped_paths has the
    # incident).
    shipped = _engine_shipped_paths()
    # Copy-in names each copied set's record process/manifest_<set>.json, the
    # set's own hyphens included: a name the engine fixes per set, so no
    # *_NAME constant can carry it (2026-10-28, a consumer's light check
    # counted its two as "-" against its own "_" files).
    shipped |= {f'process/manifest_{n}.json' for n in _copied_in_sets()[0]}
    # Tracked files PLUS untracked-but-not-ignored ones. This is a tree-scope
    # check, so the question is what the repository CONTAINS -- and a file
    # just added and not yet committed is exactly when the answer is most
    # useful, since renaming it later costs a link sweep
    # (rename-updates-links). `--exclude-standard` keeps .gitignore'd noise
    # out. Plain `ls-files` was tried first and could not see an uncommitted
    # file at all, which the harness's own planted case caught.
    for f in _ls_files_on_disk('--cached', '--others', '--exclude-standard'):
        if any(f.startswith(x) for x in _separator_foreign()):
            continue
        path = pathlib.PurePath(f)
        # A name the engine fixes is determined elsewhere by construction --
        # the same reason precedent.json's exemption exists -- so it never
        # sets or breaks a directory's convention (practice: source-naming:
        # the source manifest's name is the same in every repository).
        if path.name in _engine_fixed_filenames() or f in shipped:
            continue
        # The FIRST dot ends the stem: `a_b.md.template` is named after
        # `a_b.md`, so its separator was inherited from that name, not
        # chosen here.
        stem = _ISO_DATE_RE.sub(
            '', _DATED_SUFFIX_RE.sub('', path.name.split('.')[0]))
        key = (str(path.parent), path.suffix)
        if '-' in stem:
            groups[key]['-'].append(path.name)
        if '_' in stem:
            groups[key]['_'].append(path.name)

    out = []
    for (dirname, ext), seen in sorted(groups.items()):
        if not (seen['-'] and seen['_']):
            continue
        if (dirname, ext) in exempt:
            continue
        kebab = ', '.join(sorted(seen['-'])[:3])
        snake = ', '.join(sorted(seen['_'])[:3])
        out.append(Finding(
            f'{dirname}/' if dirname != '.' else '.',
            f'{len(seen["-"])} file(s) use "-" ({kebab}) and '
            f'{len(seen["_"])} use "_" ({snake}) for the same kind '
            f'(*{ext}) in one directory -- first fix the cause: rename the '
            f'newer file to match its directory, or, when a tool fixes the '
            f'name, declare it in that tool as a *_NAME constant so no '
            f'repository counts it again. Exempt the group in precedent.json '
            f'only when neither is possible, with the reason each name was '
            f'determined elsewhere and a root_fix saying why the cause '
            f'cannot be fixed (practice: upstream-fix)'))
    return out


GENERATED_VIEWS = ('MAP.md', 'GLOSSARY.md')
GENERATED_REGISTRY = 'tools/generated_files.json'


def _generated_label(rel, text):
    """-> the generator a file's label names, or None when it carries none:
    a Markdown file's `generated_by:` frontmatter, a JSON file's top-level
    `_generated_by` (its first word), or the old hidden GENERATED-by HTML
    comment at its head, which counts as a label so a file still carrying
    only that is found and listed rather than missed."""
    head = text[:3000]
    if rel.endswith('.md'):
        if head.startswith('---\n'):
            end = head.find('\n---', 4)
            m = re.search(r'^generated_by:\s*"?([^"\n]+?)"?\s*$',
                          head[:end if end > 0 else len(head)], re.M)
            if m:
                return m.group(1).strip()
        m = re.search(r'<' + r'!-- GENERATED by (\S+)', head)
        return m.group(1) if m else None
    if rel.endswith('.json'):
        m = re.search(r'^\s*"_generated_by":\s*"(\S+)', head, re.M)
        return m.group(1) if m else None
    return None


@check('vendoring-decided', 'tree',
       'every file this repo tracks is decided by a rule in tools/checkin.py\'s '
       'VENDORING_RULES: it ships to consumers or it stays here, with the '
       'reason',
       'whether a rule is RIGHT -- a file a SHIPS rule covers may still be '
       'something consumers never use; that is the judgment '
       'vendor-rollout-disclosed\'s fifth question asks at push, with '
       '`checkin.py rules` listing each new file, and the very deep check\'s '
       'VENDORED SURPLUS reads what ships for anything unused or doubled',
       practice_backed=False,
       # A file in a new place is a new root file or a new top folder's
       # first file, so a change adding one touches '*' or '*/*' (every
       # depth-two file, which is most pushes: it is one git ls-files).
       selects_on=('*', '*/*', 'tools/checkin.py'))
def _vendoring_decided(ctx):
    # WHY (Morgan, 2026-09-30): "make sure that *every new file* is
    # evaluated to see if it should be vendored in or not". The ruleset has
    # no catch-all, so a file in a new place is undecided until someone
    # writes the rule, and this is where that shows. Only the repo that
    # ships a catalogue copy has anything to decide: a consumer runs a
    # vendored engine (tools/ENGINE_MANIFEST.json) and publishes nothing.
    if (ROOT / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        raise NotApplicable('a vendored engine: this repo receives the '
                            'catalogue copy, it does not ship one')
    try:
        import checkin
    except Exception as e:                                    # noqa: BLE001
        raise NotApplicable(f'tools/checkin.py did not import: {e}')
    if not hasattr(checkin, 'vendoring_rule'):
        raise NotApplicable('this checkin.py predates VENDORING_RULES')
    r = subprocess.run(['git', '-C', str(ROOT), 'ls-files'],
                       capture_output=True, text=True)
    return [Finding(rel, 'no VENDORING_RULES rule decides whether this ships '
                         'to consumers -- add one to tools/checkin.py, with '
                         'the reason: does a consumer run it, instantiate '
                         'it, or read it to use Precedent?')
            for rel in r.stdout.splitlines()
            if rel and checkin.vendoring_rule(rel) is None]


# ---------------------------------------------------------------------------
# The set-files registry (tools/precedent_set_files.py) and its three checks
# (spec/SET_COPY_CARRIES_WHAT_THE_ENGINE_READS_PLAN.md, 2026-11-01). A copy
# of a shared set carries every file the engine reads from a set's folder;
# these keep that list true at the three places it can go wrong: a new
# reader in the engine, a copy in a consumer, a new file in a set.
# ---------------------------------------------------------------------------

SET_FILE_ALLOW = re.compile(r'#\s*set-file:\s*ok\b')


def set_file_reads(text):
    """-> [(line, path)] for every file or folder `text` (Python source)
    reads from a practice source's own folder: a path joined with a string
    literal, or a module-level string constant, onto an expression that
    names a source's folder -- `X['path']`, `Path(X['path'])`,
    `_declared_path(...)`, `repo / str(e['path'])` -- or onto a name bound
    from one earlier in the same function. Bound names matter: the reply
    check bound `root = pathlib.Path(s['path'])` and joined its file name a
    line later, which a scan for the join alone would miss (plan review, 2).
    A line carrying `# set-file: ok -- <reason>` is left out; a dot-name
    (.git) is a clone's machinery, never a set file."""
    import ast
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    consts[t.id] = node.value.value

    def literal(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.Name):
            return consts.get(n.id)
        return None

    def is_src(n, bound):
        if isinstance(n, ast.Subscript):
            s = n.slice
            return isinstance(s, ast.Constant) and s.value == 'path'
        if isinstance(n, ast.Name):
            return n.id in bound
        if isinstance(n, ast.Call):
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', '')
            if name == '_declared_path':
                return True
            if name == 'resolve' and isinstance(f, ast.Attribute):
                return is_src(f.value, bound)
            if name in ('Path', 'PurePosixPath', 'str') and n.args:
                return is_src(n.args[0], bound)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            return literal(n.right) is None and is_src(n.right, bound)
        return False

    lines = text.splitlines()
    found = set()
    scopes = [tree] + [n for n in ast.walk(tree)
                       if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for scope in scopes:
        if scope is tree:
            nodes = [n for stmt in tree.body
                     if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef,
                                              ast.ClassDef))
                     for n in ast.walk(stmt)]
        else:
            nodes = list(ast.walk(scope))
        bound = set()
        for _ in range(3):          # a chain of bindings settles in a few passes
            for n in nodes:
                if isinstance(n, ast.Assign) and is_src(n.value, bound):
                    bound |= {t.id for t in n.targets if isinstance(t, ast.Name)}
        lefts = {id(n.left) for n in nodes
                 if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)}
        for n in nodes:
            rel = None
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) \
                    and id(n) not in lefts:
                chain, cur = [], n
                while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div) \
                        and literal(cur.right) is not None:
                    chain.append(literal(cur.right))
                    cur = cur.left
                if chain and is_src(cur, bound):
                    rel = '/'.join(reversed(chain))
                elif isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
                    # a non-literal step mid-chain: judge the inner join alone
                    pass
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr == 'joinpath' and n.args \
                    and is_src(n.func.value, bound) and literal(n.args[0]) is not None:
                rel = literal(n.args[0])
            if not rel or rel.startswith('.'):
                continue
            ln = getattr(n, 'lineno', 0)
            if 0 < ln <= len(lines) and SET_FILE_ALLOW.search(lines[ln - 1]):
                continue
            found.add((ln, rel))
    # an inner join inside a chain whose base is not a source is not a read
    return sorted(found)


@check('set-file-registered', 'tree',
       "every file an engine tool in tools/ reads from a practice source's "
       "own folder is listed in tools/precedent_set_files.py's SET_FILES, so "
       "a copy of a set carries it",
       'a read built at run time from a computed name, or through a helper '
       'several calls away; the audit-hook harness case runs the readers '
       'against a fixture set for those',
       practice_backed=False,
       selects_on=('tools/*.py',))
def _set_file_registered(ctx):
    """2026-11-01: the copier's hand-kept list of two names missed a third
    reader (our_language.json) the day it was written, and a voice
    repository's copy of the ladder set never carried the set's words.
    Only the engine's own repository writes readers; a consumer runs a
    vendored engine and has nothing to register."""
    # A vendored engine (tools/ENGINE_MANIFEST.json) is every repository but
    # the engine's own, as vendoring-decided reads it.
    if (ROOT / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        raise NotApplicable('only the engine\'s own repository writes readers')
    out = []
    for f in sorted((ROOT / 'tools').glob('*.py')):
        if f.name.startswith('test_') or f.name == 'precedent_set_files.py':
            continue
        try:
            text = f.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for ln, rel in set_file_reads(text):
            if not _psf.registered(rel):
                out.append(Finding(
                    f'tools/{f.name}:{ln}',
                    f'reads {rel!r} from a source\'s own folder, and '
                    f'tools/precedent_set_files.py\'s SET_FILES does not list '
                    f'it, so a copy of a set never carries it and what it '
                    f'declares silently stops applying where the copy is the '
                    f'source. Register it there (copy: ship, stays, '
                    f'individual or universal, with why), and take the name '
                    f'from set_file(); a join that is not a set file takes '
                    f'`# set-file: ok -- <reason>` on its line'))
    return out


def _set_clone(entry):
    """-> the set's own clone on this machine for a copied-in source
    `entry`, or None: beside the individual set, then wherever sessions
    clone to (the lookup Update Vendors' copy refresh makes)."""
    try:
        import precedent_resolve as pr
        ind = pr.person_individual_path()
        brought = {b['name']: pathlib.Path(b['path'])
                   for b in (pr.brought_sources(ind, warn=False) if ind else [])}
        clone = brought.get(entry.get('name'))
        if clone is None or not (clone / '.git').exists():
            clone = pr.clone_elsewhere(
                entry.get('name'), str(ROOT / str(entry.get('path'))),
                any_clone=True, repo=entry.get('repo'),
                near=[ind.resolve().parent] if ind else ())
    except Exception:                                         # noqa: BLE001
        return None
    if clone is None or not (pathlib.Path(clone) / '.git').exists():
        return None
    return pathlib.Path(clone)


@check('set-copy-complete', 'tree',
       "every whole copy of a shared set this repository keeps holds each "
       "file tools/precedent_set_files.py registers that the set held at the "
       "commit the copy records, byte for byte",
       'a copy made before the registry (an advisory naming what the next '
       'Update Vendors fills, never a finding), a copy taken for its exports '
       'alone (it takes none of these by design), a file precedent.json\'s '
       'kept_template_divergences keeps (named as kept), and a copy whose '
       'recorded commit no clone here holds (checked for presence against '
       'the record only, and said so)',
       practice_backed=False,
       selects_on=('process/manifest_*.json', 'process/*/*.json',
                   'precedent.json'))
def _set_copy_complete(ctx):
    """2026-11-01: a voice repository's copy of the ladder set lacked the
    set's reply rules and its words, and nothing said so. A copy made by an
    older engine, or edited by hand, shows up here between updates."""
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('no precedent.json here')
    entries = [e for e in (cfg.get('sources') or [])
               if isinstance(e, dict) and e.get('vendored') is True
               and e.get('name') and e.get('path')
               and e.get('exports_only') is not True]
    if not entries:
        raise NotApplicable('this repository keeps no whole copy of a set')
    out, notes = [], []
    for e in entries:
        got = _psf.copy_completeness(ROOT, e, _set_clone(e))
        where = f"process/manifest_{e['name']}.json"
        if got['state'] == 'incomplete':
            out.append(Finding(where, got['note']))
        elif got['state'] in ('predates', 'unverified'):
            notes.append(got['note'])
        for rel, why in got['kept']:
            notes.append(f"{e['path']}/{rel} is kept as this repository "
                         f"changed it ({why})")
    if not out and notes:
        raise NotApplicable('; '.join(notes))
    return out


def _set_files_first_run():
    """True until a practice set's Update Vendors with the set-files
    registry has made set-file-decided strict there: before its first one,
    and after a first one that only noted undecided files ("noted <date>"),
    so neither that update nor the push landing it stops on the rule (plan,
    second review, 3)."""
    try:
        m = json.loads((ROOT / 'tools' / 'ENGINE_MANIFEST.json').read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        return True
    held = str(m.get(_psf.DECIDED_MARKER_KEY) or '')
    return not held or held.startswith(_psf.DECIDED_NOTED)


@check('set-file-decided', 'tree',
       "every top-level file of a shared practice set is decided: a file the "
       "engine reads (registered in tools/precedent_set_files.py), its "
       "practices/ or precedent-source.json, a file a rule names or the set "
       "exports, one every set repository keeps for itself, or kept home "
       "under precedent-source.json's `stays` with a reason; and its "
       "precedent.json declares no `adapters`, which a copy never carries",
       'whether a decision is RIGHT; anything below the top level; an '
       'individual set, which is never copied; the set\'s first Update '
       'Vendors with this engine, where an undecided file is a note',
       practice_backed=False,
       selects_on=('*', 'precedent-source.json', 'precedent.json'))
def _set_file_decided(ctx):
    """The set-side twin of vendoring-decided (2026-11-01). A set author who
    adds a new kind of file a copy ought to carry hears about it here,
    before a consumer's copy silently lacks it."""
    try:
        manifest = json.loads((ROOT / _psf.set_file('source_manifest')).read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('not a practice set (no precedent-source.json)')
    level = _declared_level(manifest)
    if level != 'shared':
        raise NotApplicable(f'a {level or "undeclared"} set: only a shared set is '
                            f'copied into other repositories')
    undecided, adapters, loose = _psf.set_file_decisions(ROOT)
    out = [Finding(name, f'{name} is a top-level entry of this set that nothing '
                         f'decides: does a copy of the set need it? Ship it '
                         f'(register it in BestPractice\'s '
                         f'tools/precedent_set_files.py, or name it from a '
                         f'rule) or keep it home: add "{name}": "<why>" under '
                         f'"stays" in precedent-source.json')
           for name in undecided]
    out += [Finding('precedent-source.json', f'"stays" line {line}')
            for line in loose]
    if adapters:
        out.append(Finding('precedent.json',
                           'declares `adapters`, and precedent.json stays home: '
                           'a copy of this set never carries it, so the adapters '
                           'reach nobody who copies the set in. Move the '
                           'declaration to precedent-source.json, or drop it'))
    if out and _set_files_first_run():
        raise NotApplicable(
            'Update Vendors with the set-files registry has not made this strict '
            'here yet (the first one notes, the next one turns it on), so this is a note: ' + '; '.join(
                f'{f.where}: {f.detail}' for f in out))
    return out


def _vendored_trees():
    """-> the path prefixes that hold copies of another repository's files:
    the catalogue mirror and every copied-in source
    (precedent_regenerate.vendored_trees, its one definition)."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_regenerate
        return tuple(precedent_regenerate.vendored_trees(ROOT))
    except Exception:
        return ()
    finally:
        sys.path.pop(0)


@check('generated-files-registered', 'tree',
       'every file a tool here writes wholesale is listed in '
       'tools/generated_files.json, carries its label naming that tool, points '
       'its reader at a source that exists, and -- where it has a check -- is '
       'current with a fresh regeneration',
       'a generated file that carries NO label at all: the reverse half finds '
       'files that say they are generated and are not listed, and cannot see a '
       'tool writing a file that says nothing -- the very deep check looks for '
       'those by reading which tracked paths tools/*.py write. Blocks inside '
       'hand-written documents are doc_sync.py\'s, not this list\'s.',
       practice_backed=False,
       selects_on=('tools/generated_files.json', '*.md', '**/*.md',
                   'record/*.json', 'tools/build_*.py'))
def _generated_files_registered(ctx):
    # WHY ONE LIST (Morgan, 2026-09-29, strength: decided). Four partial
    # lists each knew some generated files -- GENERATED_VIEWS above,
    # doc_sync.py's PAIRS, the `do not hand-edit` header search and
    # derived-file-marker's `DERIVED from` search -- and none knew them all,
    # so todo/TODO.md went out of date with nothing checking it.
    reg = ROOT / GENERATED_REGISTRY
    if not reg.is_file():
        raise NotApplicable(f'no {GENERATED_REGISTRY} here')
    try:
        entries = json.loads(reg.read_text(encoding='utf-8')).get('files') or []
    except (ValueError, AttributeError) as e:
        return [Finding(GENERATED_REGISTRY, f'not valid JSON: {e}')]
    out, listed, ran = [], set(), {}
    for e in entries:
        rel = e.get('path', '')
        listed.add(rel)
        f = ROOT / rel
        if not f.is_file():
            out.append(Finding(GENERATED_REGISTRY,
                               f'lists {rel}, which does not exist'))
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        gen = e.get('generated_by', '')
        if e.get('part'):
            if e['part'] not in text:
                out.append(Finding(rel, f'has no {e["part"]} marker, so the '
                                        f'part {gen} writes cannot be found'))
        elif _generated_label(rel, text) != gen:
            out.append(Finding(rel, f'does not open with the label naming '
                                    f'{gen} (generated_by: frontmatter for '
                                    f'Markdown, _generated_by for JSON) -- '
                                    f'run {e.get("regenerate") or gen}'))
        cmd = e.get('check')
        rc = said = None
        if cmd:
            key = tuple(cmd)
            if key not in ran:
                r = subprocess.run([sys.executable, str(ROOT / cmd[0]), *cmd[1:]],
                                   cwd=str(ROOT), capture_output=True, text=True)
                ran[key] = (r.returncode, r.stdout + r.stderr)
            rc, said = ran[key]
        src = e.get('edit_instead')
        # A glob that matches nothing YET is no wrong pointer: a repository
        # with no gotcha so far has an index of none, which its generator's
        # own check confirms. Listed or not, it failed (2026-10-04, a
        # consumer with no gotchas: "matches nothing" with the entry, "not
        # listed" without it). The glob's directory must still exist.
        if src and not any(ROOT.glob(src)) and not (
                rc == 0 and (ROOT / pathlib.PurePosixPath(src).parent).is_dir()):
            out.append(Finding(GENERATED_REGISTRY,
                               f'{rel}: edit_instead {src!r} matches nothing '
                               f'here, so it sends a reader nowhere'))
        if cmd:
            # One check can cover several files (build_todo_index --check
            # writes both indexes); when it names the files that drifted,
            # only those are reported.
            named = [x.get('path') for x in entries if tuple(x.get('check') or ()) == key
                     and x.get('path') and x['path'] in said]
            if rc != 0 and (rel in named or not named):
                out.append(Finding(rel, f'is out of date with a fresh '
                                        f'regeneration -- run '
                                        f'{e.get("regenerate") or cmd[0]} and '
                                        f'commit what it rewrites'))
    r = _git('ls-files', '-z')
    for rel in (r.stdout.split('\0') if r.returncode == 0 else []):
        if not rel.endswith(('.md', '.json')) or rel in listed:
            continue
        if 'evals' in pathlib.PurePosixPath(rel).parts[:-1]:
            continue
        # A copy of another repository's generated file is that
        # repository's to list (precedent_regenerate.VENDORED_TREES).
        if rel.startswith(_vendored_trees()):
            continue
        try:
            text = (ROOT / rel).read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        gen = _generated_label(rel, text)
        if gen:
            out.append(Finding(rel, f'says it is generated by {gen} and is not '
                                    f'listed in {GENERATED_REGISTRY} -- add it, '
                                    f'with the command that checks it is '
                                    f'current'))
    return out


def _lives_on_in_own_engine(old):
    """-> True when `old` is a mirrored tree's tools/<file> and the same
    file lives on in this repo's own tools/.

    The catalogue copy leaves tools/ out once a consumer's own engine carries
    it (checkin._copy_carries_tools), so an Update Vendors that crosses that
    change deletes process/upstream/tools/*. Nothing went missing: the file
    is at tools/<same name>. The hooks and tools/bootstrap.sh name the
    mirrored path as a guarded fallback, for an install whose own tools/
    lacks the engine, and asking a consumer to repoint that fallback asked it
    to edit template text (2026-09-30, a real consumer). A mirrored tools/
    file with no copy in tools/ is still a disappearance, and still found."""
    try:
        import precedent_resolve as pr
        prefixes = pr.mirrored_prefixes(ROOT) or ()
    except Exception:                                     # noqa: BLE001
        prefixes = ()
    for p in set(prefixes) | {'process/upstream/'}:
        p = p if p.endswith('/') else p + '/'
        if old.startswith(p + 'tools/'):
            return (ROOT / 'tools' / old[len(p) + len('tools/'):]).is_file()
    return False


def is_guarded_fallback(rel, line, old):
    """True when `line` names the mirrored `old` (`<mirror>/tools/X`) only
    as the fallback beside this repo's own tools/X: a `[ -f` (or `-e`, `-x`)
    test, or a line that names tools/X too. Everything else that names it
    -- an instruction in AGENTS.md, an allowlist entry in
    .claude/settings.json -- is a command that now fails "No such file"
    (2026-10-01, from a consumer's Update Vendors: three AGENTS.md lines
    and a settings.json entry, found only by running one)."""
    # Not every line of a shell file: an unguarded `python3
    # process/upstream/tools/checkin.py` in a consumer's tools/bootstrap.sh
    # is a step that stops running, and treating the whole file as fallback
    # hid exactly that (2026-10-01, from a consumer's Update Vendors).
    if re.search(r'\[\s+-[efx]\s|\btest\s+-[efx]\s|\bif\s+\[', line):
        return True
    own = 'tools/' + old.split('/tools/', 1)[-1]
    rest = line.replace(old, ' ')
    # tools/X counts at the start of a path, or after the repo root spelled
    # as a shell variable -- "$ROOT/tools/X", "${CLAUDE_PROJECT_DIR:-.}/tools/X".
    # Refusing every "/" before it refused the guarded loops BestPractice's
    # own hooks shipped, in every consumer, on each update (2026-10-01).
    for m in re.finditer(re.escape(own) + r'(?![\w-])', rest):
        before = rest[:m.start()]
        if not before or not re.search(r'[\w./-]$', before):
            return True
        if before.endswith('/') and re.search(r'(\$[A-Za-z_]\w*|\})/$', before):
            return True
    return False


def _withheld_from_manifest():
    """-> the practice files MANIFEST.json says are withheld from this public
    tree (published in a private source and deliberately kept out), or None
    where there is no readable MANIFEST.json. Read from the committed
    record, never by live resolution (see rename-updates-links for why).
    Which files this repo RECEIVED is a different question, answered once
    by _received_owners()."""
    try:
        m = json.loads((ROOT / 'MANIFEST.json').read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None
    return {f"practices/{slug}.md" for slug in (m.get('withheld') or [])}


# ---- checks-use-generated-blocks --------------------------------------------
# A check that skips generated text matches the markers through
# tools/generated_blocks.py, never by hand (Morgan, 2026-09-29: "we should
# check this also"). Until that day every engine scan matched the markers
# itself and each knew one of the two styles; a shared set's
# no-stale-counts check knew only `gen:`, read the loader block's "1 of 20
# practices" as a stale count and refused a Promote. The engine's own scans
# moved onto the helper the same day. This holds the checks a repo or a
# practice source writes to the same line, since those are the ones nobody
# in this repository reads. Every finding names its file, so at the
# quick check it judges only the check files a change touches, and at
# the full check every one (checks-follow-the-tier).
_CHECK_DIRS = ('tools/checks/', 'local/tools/checks/')
_MARKER_SPELLING = re.compile(r'BEGIN GENERATED|END GENERATED|<!--(?:/\??)?gen\b')


@check('checks-use-generated-blocks', 'tree',
       'no check under tools/checks/ or local/tools/checks/ matches '
       'generated-block markers itself -- it asks tools/generated_blocks.py, '
       'which knows both marker styles and needs the closing marker',
       'a check that finds generated text some other way than spelling a '
       'marker (reading a line count, say), and the engine\'s own tools/*.py, '
       'which write the markers and so must spell them -- the engine\'s '
       'skipping scans were moved onto the helper and verify_harness.py '
       'pins them. Test files under tests/ plant markers on purpose and are '
       'not read, and neither is a check MANIFEST.json says another source '
       'wrote here: that source\'s own run judges it.',
       practice_backed=False,
       selects_on=('tools/checks/**/*.py', 'local/tools/checks/**/*.py'))
def _checks_use_generated_blocks(ctx):
    # A check another source wrote here is that source's to fix; run()
    # drops findings on received files for every check, this one included.
    out = []
    for rel in _ls_files_on_disk(*_CHECK_DIRS):
        parts = pathlib.PurePosixPath(rel).parts
        if not rel.endswith('.py') or 'tests' in parts[:-1] \
                or parts[-1].startswith('test_'):
            continue
        try:
            text = (ROOT / rel).read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if _MARKER_SPELLING.search(line):
                out.append(Finding(
                    f'{rel}:{n}',
                    'matches generated-block markers itself -- use '
                    'tools/generated_blocks.py (mask(), blank() or spans()), '
                    'which knows both the gen: and the BEGIN/END GENERATED '
                    'style and ignores an opener with no closer'))
                break
    return out


@check('generated-artifact-provenance', 'tree',
       'every generated view names the script that builds it and says it is '
       'generated, and regenerating it changes nothing',
       "the practice's own Rule also requires a content-derived build code "
       "and an input-hash manifest for deck/** build artifacts -- this check "
       "verifies neither, because deck/build_deck.py implements no such "
       "mechanism (its own 'manifest' selects INPUT slides, an unrelated "
       "concept). It only covers the views tools/build_views.py owns: "
       "MAP.md and GLOSSARY.md by name here (whole generated files, checked "
       "by their own stamp); AGENTS.md's generated LOADER BLOCK is a "
       "different shape (a hand-authored file with one generated section, "
       "not a wholly generated file) and its byte-identical regeneration is "
       "covered by verify_harness.py's check_generated_views_regenerate "
       "instead, not by this check.",
       # Binds a publisher: a source set generates MAP.md, GLOSSARY.md and
       # its own loader block from the practices/ tree it authors. Measured
       # 2026-09-11 in an individual set, `--only
       # generated-artifact-provenance` reported 1 skipped -- the check that
       # would have caught the stale MAP.md which started TODO.md's
       # loader-comment-names-an-unvendored-check.
       binds_publishers=True)
def _generated_artifact_provenance(ctx):
    out = []
    builder = _tool_path('tools/build_views.py')
    if builder is None:
        raise NotApplicable('tools/build_views.py is absent, so nothing here '
                            'declares which artifacts are generated')
    # Which of the two this repo actually GENERATES, read off the files
    # themselves. Until 2026-10-03 a repository using Precedent hand-wrote
    # MAP.md and GLOSSARY.md, and a file with no stamp was skipped here as
    # that intended design. It no longer is: both are generated in every
    # repository and never hand-edited (spec/GENERATED_FILES_PLAN.md;
    # Morgan, 2026-10-03, strength: decided), a repository's own text living
    # in MAP.source.md / GLOSSARY.source.md. A hand-written view with no
    # source file is named, with the command that migrates it word for word.
    generated_here = []
    for name in GENERATED_VIEWS:
        p = ROOT / name
        head = p.read_text(encoding='utf-8', errors='ignore')[:1200] \
            if p.exists() else ''
        if 'build_views.py' not in head:
            source = ROOT / name.replace('.md', '.source.md')
            if p.exists() and not source.exists() and \
                    not source.with_name(source.name[:-len('.md')]).is_dir() and \
                    _tool_path('tools/precedent_migrate_views.py') is not None:
                out.append(Finding(name, 'is written by hand, and MAP.md and '
                                         'GLOSSARY.md are generated in every '
                                         'repository -- move it into '
                                         f'{source.name} word for word with '
                                         'python3 tools/precedent_migrate_views.py '
                                         '--repo . (Update Vendors runs it)'))
            continue
        generated_here.append(name)
        if not re.search(r'do not (hand-)?edit|never hand-edit|generated',
                         head, re.I):
            out.append(Finding(name, 'names build_views.py but does not say '
                                     'it is generated, so a reader cannot '
                                     'tell whether editing it is safe'))
    # --repo, always: build_views.py derives its own root from its file
    # location, which in the classic vendoring layout is
    # <repo>/process/upstream/, not the consuming repo. Without this it
    # went looking for process/upstream/AGENTS.md and reported the
    # FileNotFoundError as "a generated view is stale or hand-edited".
    argv = [sys.executable, str(builder), '--repo', str(ROOT), '--check']
    if not generated_here:
        # Nothing wholly generated here, so the only thing left to
        # regenerate is AGENTS.md's loader block -- and a repo on the
        # classic INSTALL.md section 1 model has no such block at all
        # (its instructions file is hand-authored end to end). Reporting
        # "a generated view is stale or hand-edited" for a file that
        # declares nothing generated is a finding nobody can act on.
        _n, instructions = _instructions_file()
        if '<!-- BEGIN GENERATED: precedent-loader -->' not in instructions:
            return out
        argv.append('--agents-only')
    r = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True)
    if r.returncode == 0 and 'NOT VERIFIABLE' in r.stdout + r.stderr:
        # build_views.py could not rebuild the block from what it was built
        # from: a declared source, or the person's individual set, is not
        # here. Neither stale nor current -- and until 2026-10-09 the exit 0
        # read as a pass here, while the individual case failed outright.
        said = next((l.split('NOT VERIFIABLE', 1)[1].strip(' -:')
                     for l in (r.stdout + r.stderr).splitlines()
                     if 'NOT VERIFIABLE' in l), '')
        out.append(Unverified('AGENTS.md', 'the generated views were not '
                              'compared with a fresh regeneration: ' + said))
        return out
    if r.returncode != 0:
        # The line that says WHAT drifted. build_views.py prints notices
        # after it (a set deferred, a practice not in force), and quoting the
        # last line instead sent a session after missing sources, when a
        # source had only changed since the last sync (2026-10-03).
        lines = (r.stdout + r.stderr).strip().splitlines()
        said = next((l for l in lines if '--check FAIL' in l or 'drifted' in l),
                    lines[-1] if lines else 'build_views.py --check failed')
        fix = ('most often a practice source this repository declares changed '
               'since its last sync; fix: python3 tools/precedent_sync_views.py '
               '--repo . , review the diff, commit'
               if _tool_path('tools/precedent_sync_views.py') is not None else
               'fix: python3 tools/build_views.py, review the diff, commit')
        out.append(Finding('', f'a generated view is stale or hand-edited: {said} '
                               f'-- {fix}'))
    return out


# ---- practice-change-propagates ---------------------------------------------
# A practice renamed, retired or deduplicated here is only half changed until
# every citation of it follows. The go-merge -> go-update rename (2026-09-26)
# landed clean in this repository and left the private sets pointing at the
# stub, where it surfaced a day later. Every repo that vendors this engine
# runs this check over its OWN files, so the drift is found where it can be
# fixed. The finding is narrow on purpose -- a pointer (a link, a
# precedent_show.py command) or a mention inside a practice's own Rule --
# because a bare name elsewhere is usually lineage no pattern can tell apart
# from a live citation; precedent_practice_refs.py lists those for a session
# to read instead.
# practice: practice-change-propagates
def _repo_local_practice_dirs():
    """Repo-relative `<path>/practices/` for every repo-local source this
    repository declares -- its own practices, wherever they sit."""
    try:
        import precedent_resolve as pr
        sources = pr.load_config(ROOT)
    except Exception:                               # practice: fail-gracefully
        return ['local/practices/']
    out = []
    for s in sources:
        if s.get('level') != 'repo-local':
            continue
        try:
            rel = (ROOT / s['path']).resolve().relative_to(ROOT.resolve())
        except (ValueError, KeyError, OSError):
            continue
        out.append(f'{rel.as_posix()}/practices/')
    return out


def _template_starter_slugs(root):
    """-> the slugs of the starter practices the engine's own set templates
    ship (templates/practice-set-*/practices/*.md). They are files of this
    repository, named by the bootstrap tool, its tests and each template's
    own README, and every set made from a template starts with a copy. A
    person who retires their copy has withdrawn a practice of THEIR set; the
    template's file of the same name is still there and still linked."""
    return {f.stem for f in pathlib.Path(root).glob(
        'templates/practice-set-*/practices/*.md')}


@check('practice-change-propagates', 'tree',
       'no file this repository owns carries a LIVE pointer to a practice in '
       'force nowhere, or one that now only forwards to a different slug -- a '
       'markdown link to its file or a `precedent_show.py SLUG` command, '
       'anywhere outside history, or any mention of it inside an in-force '
       "practice's own `## Rule` -- and no practice file this repository "
       'publishes was deleted or renamed away on this branch (retire it in '
       'place, so its withdrawn name stays readable)',
       'a bare backticked name outside a Rule section (usually lineage, and '
       'listed by precedent_practice_refs.py for a session to judge rather '
       'than refused); a practice whose Rule was REWORDED under the same slug, '
       'which no pattern can judge; any file this repository received rather '
       'than wrote -- another source\'s materialized practice, the vendored '
       'engine, a mirrored upstream tree -- whose citations belong to the '
       'repository that wrote them; a slug deleted outright before this check '
       'existed, which left no stub to recognise it by; and records -- '
       'spec/, todo/, decisions/, gotchas/, record/, Story-style sections -- '
       'which describe what was true when written.',
       binds_publishers=True)
def _practice_change_propagates(ctx):
    try:
        import precedent_practice_refs as ppr
    except Exception as e:                          # practice: fail-gracefully
        raise NotApplicable(f'tools/precedent_practice_refs.py could not be '
                            f'imported ({e}), so no citation can be looked up')
    try:
        res = ppr.resolved(ROOT)
    except Exception as e:                          # practice: fail-gracefully
        raise NotApplicable(f'the declared sources did not resolve ({e}), so '
                            f'which practices are withdrawn is unknown')
    out = []
    if res.get('missing'):
        # A source that did not resolve may be exactly the one still carrying
        # a slug that looks withdrawn from here. Judge what did resolve, and
        # say what did not rather than passing as if the picture were whole.
        # practice: fail-gracefully
        out.append(Unverified(
            '', 'judged without ' + ', '.join(m['name'] for m in res['missing'])
                + ' -- a practice that looks withdrawn here may be in force '
                'there, and its citations were not read'))
    wmap = ppr.withdrawn_map(res)
    successors = {s: v['successor'] for s, v in wmap.items() if v['successor']}
    rows = ppr.scan_root(ROOT, set(wmap), successors,
                         skip=ppr.received_paths(ROOT)) if wmap else []
    starters = _template_starter_slugs(ROOT)
    for row in rows:
        if not ppr.must_fix(row, wmap):
            continue
        rel, ln, slug, form, _kind, section, _line = row
        # A set template citing its own starter file: the slug was withdrawn
        # in some set made from the template, not here.
        if slug in starters and str(rel).startswith('templates/practice-set-'):
            continue
        succ = successors.get(slug)
        what = {'link': 'links', 'show': 'looks up'}.get(form, 'names')
        where = (' in its Rule' if form not in ('link', 'show') else '')
        fix = (f'cite `{succ}`, where that rule is in force now' if succ else
               'it is in force nowhere -- say in prose what it covered, or '
               'drop the reference')
        out.append(Finding(
            f'{rel}:{ln}',
            f'{what} `{slug}`{where}, which is `{wmap[slug]["status"]}` -- '
            f'{fix}. If the line is recording history, say so on it '
            f'("renamed", "retired", or name `{succ or "the successor"}` '
            f'beside it) and it stops being read as a live citation'))

    base = _published_default_branch()
    out.extend(_withdrawn_here_cited_elsewhere(ppr, base, successors, wmap))

    # Deleting a practice file erases the one record that lets this check,
    # and every reader, tell a withdrawn name from an unrelated word.
    if base is not None:
        dirs = _repo_local_practice_dirs()
        # practices/ is this repository's own only where nothing
        # materializes into it. A consuming repo's practices/ is sync output
        # (MANIFEST.json, now or at the base), where a practice withdrawn
        # upstream simply stops being written -- not a deletion anybody here
        # made. Not _publishes_practices(): that reads the engine manifest's
        # `kind`, and BestPractice itself -- the repository that most needs
        # this -- vendors no engine and has no such manifest.
        materializes = (ROOT / 'MANIFEST.json').is_file() or _git(
            'cat-file', '-e', f'{base}:MANIFEST.json').returncode == 0
        if (ROOT / 'practices').is_dir() and not materializes:
            dirs.append('practices/')
        r = _git('diff', '--name-status', '--find-renames', f'{base}...HEAD',
                 '--', *[d + '*.md' for d in dirs]) if dirs else None
        if r is not None and r.returncode == 0:
            for line in r.stdout.splitlines():
                parts = line.split('\t')
                if not parts or parts[0][:1] not in ('D', 'R'):
                    continue
                old = parts[1]
                if _manifest_entry(old) is not None:
                    continue                    # materialized output, not ours
                if parts[0] == 'D' and old in _decommissioned_paths():
                    # A deletion somebody recorded on purpose: the
                    # decommissioning registry says what went and why
                    # (precedent_decommission.py, or precedent_move.py
                    # --withdraw-from-universal, which deletes a rule meant
                    # only for the people who bring another set, 2026-10-02).
                    continue
                if parts[0].startswith('R') and len(parts) > 2 and \
                        pathlib.Path(parts[1]).name == pathlib.Path(parts[2]).name:
                    continue                    # same slug, moved directory
                out.append(Finding(
                    old, f'this branch {"deleted" if parts[0] == "D" else "renamed"} '
                         f'a practice file. Retire it in place instead: keep '
                         f'the file, set `status:` (deduplicated, superseded or '
                         f'retired) and `in_force_at:` to where the rule went, '
                         f'so every citation of `{pathlib.Path(old).stem}` in every '
                         f'source can still be found and repointed'))
    return out


def _withdrawn_here_cited_elsewhere(ppr, base, successors, wmap):
    """-> [Unverified] for each live pointer, in another source this repo
    declares and has on disk, to a practice THIS branch withdrew, deleted or
    renamed. Reported, never edited, and never failing this run: those are
    other repositories, changed by their own commits.

    2026-10-01: a change here deduplicated second-pass-capture into
    capture-gate and passed every check, while the repo-maintenance set's
    todo-gate.md still linked the old slug. That set's own push check then
    failed on a line it had not changed, found only because a later session
    pushed there. rename-updates-links asks for every citation to move in
    the same change; this is how the change gets to see the ones outside
    its own repository."""
    if base is None:
        return []
    try:
        changed = ppr.changed_slugs(ROOT, base)
    except Exception:                               # practice: fail-gracefully
        return []
    gone = {slug for slug, what in changed.items()
            if not what.startswith('Rule reworded')}
    # A consumer's practices/ is a sync's output: a rule the base's
    # committed MANIFEST.json recorded left because its source moved it, not
    # because this branch deleted anything (2026-10-03, a consumer rehearsal:
    # every rule the ladder took out of universal was reported here as
    # "deleted by this branch", though it lives on in the ladder set).
    r = _git('show', f'{base}:MANIFEST.json')
    if r is not None and r.returncode == 0:
        try:
            synced = {e.get('slug') for e in
                      (json.loads(r.stdout).get('practices') or [])
                      if isinstance(e, dict)}
        except ValueError:
            synced = set()
        gone -= synced
    if not gone:
        return []
    out = []
    for name, root in ppr.source_roots(ROOT)[1:]:
        try:
            rows = ppr.scan_root(root, gone, successors,
                                 skip=ppr.received_paths(root))
        except Exception:                           # practice: fail-gracefully
            continue
        for row in rows:
            if not ppr.must_fix(row):
                continue
            rel, ln, slug, _form, _kind, _section, _line = row
            succ = successors.get(slug)
            what = changed[slug]
            what = 'made ' + what[4:] if what.startswith('now ') else what
            out.append(Unverified(
                f'{name}:{rel}:{ln}',
                f'FOLLOW-UP in {name}, another repository: it still points at '
                f'`{slug}`, which this branch {what} -- '
                + (f'repoint it to `{succ}` ' if succ else 'repoint or remove it ')
                + f'in a change to {name} itself, or its own check refuses '
                f'the line on its next push'))
    return out


# ---- generated-edit-goes-upstream ------------------------------------------
# A "do not hand-edit" header tells a session how its edit will be destroyed.
# It does not say where the change belongs instead, and a session that cannot
# find the input edits the output anyway -- which is the failure the practice
# exists to stop. So the header must also name its Source, and the Source must
# resolve.
# practice: generated-edit-goes-upstream
_DONT_EDIT_RE = re.compile(r'<!--(?:(?!-->).)*?do not hand-edit(?:(?!-->).)*?-->',
                           re.I | re.S)
# Where the clause ENDS is the whole difficulty, and the first attempt got it
# wrong in both directions. It read
# `\bSource:\s*([^-]+?)\s*(?:--|—|\.|-->)`, which (a) could not cross a
# hyphen, so a real clause naming `business-modeling/doc-recipes/x.recipe.md`
# did not match AT ALL and the file was reported as carrying no `Source:`
# clause -- sending the reader to look for a clause sitting right there in the
# header -- and (b) terminated on any `.`, so even a hyphen-free
# `Source: docs/plain.md -- fine` captured `docs/plain` and was reported as a
# path that does not exist. Hyphenated paths are the common case in these
# repos, not the edge case, so the rule was close to unsatisfiable: both
# failure messages pointed at the wrong problem, and a session trying to
# COMPLY had no way to. Found 2026-09-11 from a consuming repo while adding a
# clause to a generated header.
#
# What actually ends a clause, and why each terminator is written the way it
# is:
#   `-->`        the end of the HTML comment. Matched with no whitespace
#                requirement, and FIRST, so it wins over the `--` inside it.
#   whitespace + `--`
#                this project's prose dash. The lookbehind is the fix for (a):
#                a hyphen inside a path is never preceded by whitespace, so
#                `doc-recipes/` reads as path and ` -- the recipe` reads as the
#                end of the clause.
#   `—`          an em dash never occurs in a path, so it needs no guard.
#   `.` + whitespace or end
#                a sentence-ending period. The lookahead is the fix for (b):
#                an extension's dot is always followed by its extension, never
#                by a space, so `.md ` no longer truncates. Dropping `.`
#                altogether was the alternative and is worse -- without it a
#                clause written as a sentence swallows the rest of the comment,
#                and every path-shaped token in that prose is then checked as
#                if the header had named it.
#   end of text  a clause with no terminator at all captures to the end rather
#                than failing to match, because "no `Source:` clause" is the
#                one message that must mean what it says.
#
# WHAT THE CLAUSE MAY NAME is the second question, and it was got wrong for
# a different reason (found 2026-09-12, from a consuming repo, on a file
# MIRRORED in from the repo that builds it). The grammar assumed the source
# is a path in the repo the header is sitting in. For a mirrored artifact
# that is never true, and the three wordings tried were wrong three
# different ways: no clause at all (correctly refused); the source's own
# in-repo paths, which do not exist in the mirror, so the check reported
# them as a Source that had MOVED -- by the practice's own reasoning a worse
# state than none; and a URL to the building repo, which reads correctly to
# a human and matches no path, so it was refused as naming nothing.
#
# So the clause takes an optional parenthetical naming the PLACE the source
# lives in, and that is the whole grammar addition:
#
#   Source: practices/                  -- in this repo. Every path must exist.
#   Source (in the Voice pack): voice/  -- somewhere else. Not resolvable here.
#
# The parenthetical is free text on purpose. Demanding a fixed phrase would
# reproduce the exact failure PR #246 fixed -- a near-miss reported as "no
# clause", sending a reader to hunt for something sitting in front of them --
# and the author is the one who knows what to call the place. What the check
# takes from it is one bit: this repository is not where the answer is.
#
# WHY NOT JUST ACCEPT A URL, which is the obvious move. Because the repo that
# builds a mirrored artifact is often PRIVATE, and both private-repo-scrub and
# precedent_materialize.py's _rewrite_links already refuse to mint a URL
# naming a private repo into content that ships -- "a relative link that does
# not resolve is a smaller failure than a disclosure that cannot be taken
# back". A check that made a URL the only way to comply would be pulling
# against that rule from the other side. The parenthetical takes a URL where
# naming it is fine and a plain label where it is not, so the leak gate stays
# the only thing deciding which -- this check never has an opinion about it.
_SOURCE_CLAUSE_RE = re.compile(
    r'\bSource(?:\s*\((?P<place>[^)]*)\))?\s*:\s*(?P<clause>.+?)\s*'
    r'(?:-->|(?<=\s)--|—|\.(?=\s|$)|$)', re.S)
# A URL is an address, never a path in this repo -- told apart so that a bare
# `Source:` naming one gets a message about the form it should have used,
# rather than the "naming no path at all" it drew before 2026-09-12, which is
# true and useless.
_SOURCE_URL_RE = re.compile(r'\b(?:https?|git|ssh)://\S+')
# A path-shaped token inside the Source clause: something with a slash or a
# known extension. Prose around it ("every resolved source's practice files")
# is deliberately not parsed -- naming a directory is a legitimate Source, and
# demanding a single file would make the honest answer unwritable.
_SOURCE_PATH_RE = re.compile(r'(?<![\w/.])([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]*|'
                             r'[A-Za-z0-9_.-]+\.(?:md|py|json|ya?ml|txt))')


def _generated_header_files():
    """[(rel, comment)] for every tracked file carrying a `do not hand-edit`
    HTML comment, excluding any `evals/` directory at any depth.

    evals/ is excluded BY NAME, not by accident: those are recorded prompts
    from past measurement runs, which embed a frozen copy of an old loader
    block. They are inputs to a finished experiment, not live outputs -- 29
    of them as of 2026-09-11, every one carrying a header naming a check that
    has since been replaced. Regenerating them would destroy the record the
    run is evidence for.

    The exclusion is a PATH SEGMENT test, not a `evals/` prefix, and the
    reason is not visible from this file: this engine is vendored into
    consuming repos, where this whole tree -- evals/ included -- sits under a
    mirror prefix. A prefix test matches only when the engine is checking the
    repo it was written in. In a consumer on 2026-09-12 it matched nothing,
    and the check reported 26 violations against these same recorded prompts
    at `<mirror>/evals/...` -- every one a false positive, and not one of them
    fixable there, because a vendored tree has to stay byte-identical to the
    commit it mirrors. A segment test still excludes `evals/x.md` at the root,
    and still reports `my-evals/x.md` and `evals-notes/x.md`, which are
    ordinary directories that merely begin or end with the word."""
    r = _git('ls-files', '-z')
    if r.returncode != 0:
        raise NotApplicable('git ls-files failed, so the tracked set of files '
                            'could not be read')
    out = []
    for rel in r.stdout.split('\0'):
        if not rel or 'evals' in pathlib.PurePosixPath(rel).parts[:-1]:
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        for m in _DONT_EDIT_RE.finditer(text):
            out.append((rel, m.group(0)))
    return out


@check('generated-edit-goes-upstream', 'tree',
       'every `do not hand-edit` header also names a Source -- where the '
       "file's content actually comes from -- and every path an unqualified "
       '`Source:` names exists here. A `Source (in <place>):` names somewhere '
       'this repo is not, so its paths are reported COULD NOT VERIFY rather '
       'than resolved',
       'whether the Source named is the RIGHT one, and whether a request to '
       'change a generated file was actually routed there. No check can read '
       'the conversation a request arrived in, which is why the routing half '
       'of this practice is written as a rule and not as a gate. It is also '
       'blind to whether the file is currently in sync with that source -- '
       'that is generated-artifact-provenance, which asserts a fresh '
       'regeneration changes nothing -- and, for a qualified Source, to '
       'everything except that an address was given: it cannot open the '
       'place named, so it cannot tell a live path there from one that moved '
       'a year ago, and says so per file instead of implying either.')
def _generated_edit_goes_upstream(ctx):
    out = []
    files = _generated_header_files()
    if not files:
        raise NotApplicable('no tracked file here carries a `do not '
                            'hand-edit` header, so there is no generated '
                            'view to route an edit away from')
    for rel, comment in files:
        m = _SOURCE_CLAUSE_RE.search(comment)
        if m is None:
            out.append(Finding(rel, 'carries a `do not hand-edit` header with '
                                    'no `Source:` clause -- it tells a reader '
                                    'their edit will be destroyed without '
                                    'telling them where to put the change '
                                    'instead, which is the header that '
                                    'produces the hand edit. `Source: <path>` '
                                    'for a source in this repo, `Source (in '
                                    '<place>): <path>` for one that is not'))
            continue
        place = m.group('place')
        clause = m.group('clause')
        urls = _SOURCE_URL_RE.findall(clause)
        # A URL's own slashes are path-shaped to _SOURCE_PATH_RE, so they come
        # out of the clause before the paths are read. Without this a single
        # URL reads as several imaginary directories.
        named = _SOURCE_PATH_RE.findall(_SOURCE_URL_RE.sub(' ', clause))
        if place is None:
            if urls:
                out.append(Finding(rel, f'has a `Source:` clause naming a URL '
                                        f'({urls[0]}) -- an unqualified '
                                        f'`Source:` names a path in THIS '
                                        f'repo, which a URL is not. If the '
                                        f'source is built somewhere else and '
                                        f'mirrored here, say where: `Source '
                                        f'(in <place>): <path>`'))
                continue
            if not named:
                out.append(Finding(rel, f'has a `Source:` clause naming no '
                                        f'path at all ({clause.strip()!r}) -- '
                                        f'a reader cannot open a description'))
                continue
            for token in named:
                if not (ROOT / token.rstrip('/')).exists():
                    out.append(Finding(rel, f'names `{token}` as its Source '
                                            f'and that path does not exist -- '
                                            f'a Source that has moved reads '
                                            f'as an answer, which is worse '
                                            f'than none. If it never was in '
                                            f'this repo, name the place it '
                                            f'is in: `Source (in <place>): '
                                            f'{token}`'))
            continue
        # Qualified: the source is in `place`, which this repo is not.
        place = place.strip()
        if not place:
            out.append(Finding(rel, 'has a `Source ():` clause with nothing '
                                    'in the parentheses -- the parenthetical '
                                    'is there to name the place the source '
                                    'lives in, and an empty one names nothing'))
            continue
        if not named and not urls:
            out.append(Finding(rel, f'names the place its source lives in '
                                    f'({place!r}) and then no address within '
                                    f'it ({clause.strip()!r}) -- a reader who '
                                    f'gets to that repo still has nothing to '
                                    f'open. Name the path there, or the URL'))
            continue
        # EVERY token, including one that happens to resolve here. Resolving
        # the ones that do was the first cut and it is wrong: `examples/` is a
        # directory in half these repos, so a mirror carrying
        # `Source (in the Voice pack): voice/, examples/, prompt/` had two
        # paths reported and the third silently verified against a local
        # directory that is not the one the header means. A coincidence
        # rendering identically to a verification is the one thing
        # fail-gracefully does not let a check do, and the cost of the strict
        # rule is small and paid in the right place: the repo that BUILDS the
        # file, if its generator writes the qualified form into its own tree
        # as well as into the mirrors, gets one could-not-verify line at
        # home. Emitting the unqualified `Source:` locally is that
        # generator's to do, and it is the accurate header there anyway.
        for token in named + urls:
            out.append(Unverified(rel, f'names `{token}` under `Source '
                                       f'({place}):` -- a place this '
                                       f'repository is not, so the routing is '
                                       f'there for a reader and nothing here '
                                       f'can confirm the path is still live'))
    return out


@check('source-naming', 'tree',
       "every precedent.json in the tree names each source by a name its "
       "level allows -- `precedent` and `local` for universal and repo-local, "
       "a slug for a shared or individual set -- and every declared source "
       "on disk that carries a precedent-source.json answers to the name and "
       "level declared for it",
       'the GitHub repository names themselves, which may be anything. It '
       'sees declared names in tracked configuration and the manifests of '
       'sources it can reach, which is the layer a check can reach; the rest '
       'of the practice is disclosure, carried by the occasion index.',
       # Its entire subject is BEING a declared source set. The gate was
       # backwards for this one from the day it was written: the only repos it
       # can meaningfully check are exactly the repos it was skipping.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _source_naming(ctx):
    out = []
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import precedent_resolve as pr
    except Exception as e:
        # Same reason as title_case above: precedent_resolve.py is in
        # CONSUMER_ENGINE_FILES but not ENGINE_FILES, because a source set
        # resolves no catalogue. The reachability check further down already
        # gave this import the same treatment; this one was still bare.
        raise NotApplicable(f'precedent_resolve.py did not import ({e}), so '
                            f'no declared source can be read here')
    for cfg in sorted(ROOT.rglob('precedent.json')):
        if '.git' in cfg.parts:
            continue
        rel = cfg.relative_to(ROOT).as_posix()
        try:
            data = json.loads(cfg.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e:
            out.append(Finding(rel, f'is not valid JSON ({e})'))
            continue
        for entry in data.get('sources', []):
            level, name = entry.get('level'), entry.get('name')
            # The one rule per level lives in the resolver, so the gate and
            # the engine cannot disagree about the convention.
            try:
                pr.check_source_name(level, name, rel)
            except pr.ResolveError as e:
                out.append(Finding(rel, str(e).split(': ', 1)[-1]))
                continue
            # Identity is read off the source, never inferred from its name:
            # a clone at the declared path that calls itself something else
            # is the wrong repository there (practice: source-naming).
            raw = entry.get('path')
            if not isinstance(raw, str) or not raw:
                continue
            src_path = (cfg.parent / raw).resolve()
            if not (src_path / pr.SOURCE_MANIFEST).is_file():
                continue
            try:
                pr.check_source_manifest({'name': name, 'level': level,
                                          'path': str(src_path)})
            except pr.ResolveError as e:
                out.append(Finding(rel, str(e)))
    return out


@check('orientation-map', 'tree',
       'MAP.md exists at the repository root, is not empty, and the session '
       'instructions point at it',
       'whether the map is any good. It checks that a session that reads the '
       'instructions is sent to a map that exists.')
def _orientation_map(ctx):
    out = []
    p = ROOT / 'MAP.md'
    if not p.exists():
        return [Finding('MAP.md', 'no top-level map: a session has nowhere to '
                                  'orient from')]
    body = p.read_text(encoding='utf-8', errors='ignore')
    if len(body.split()) < 50:
        out.append(Finding('MAP.md', 'is effectively empty'))
    name, text = _instructions_file()
    if 'MAP.md' not in text:
        out.append(Finding(name, 'never mentions MAP.md, so the map is not '
                                 'reached from what a session actually reads'))
    return out


# An index this many rows long, still growing by a change, is the file the
# practice is about. Twenty is where a table stops being a list one person
# keeps and starts being one every thread appends to; it is advisory, so a
# wrong guess costs a line of output and nothing else.
SHARED_INDEX_ROWS = 20
_GENERATED_SPANS = re.compile(
    r'<!--\s*gen:([\w.-]+)\s*-->.*?<!--\s*/gen:\1\s*-->'
    r'|<!--\s*BEGIN GENERATED.*?END GENERATED[^>]*-->', re.S)


# record-not-instruction: the two shapes a piece of the record takes when it
# leaks into an instruction. A capitalised name (optionally "A. B", or
# "X, relayed by Y") and then a date; and a history opener and then a date.
_RECORD_STAMP_RE = re.compile(
    r"\b[A-Z][a-z]+(?: [A-Z]\.)?(?: [A-Z][a-z]+)?(?:, relayed by [A-Z][a-z]+)?"
    r", 20\d\d-\d\d-\d\d\b"
    r"|\(strength: (?:decided|assented)\)"
    r"|\b(?:Until|Since|Before|As of|Rewritten|Retired|Added|Changed|Moved|"
    r"Found|Fixed|Split|Renamed) 20\d\d-\d\d-\d\d\b"
    # The same openers mid-sentence. Two are left out in lower case because
    # there they are mostly content: "as of <date>" is how a fact about the
    # outside world carries its date (practice: volatile-rules-carry-dates),
    # and "before <date>" is usually a cutoff a check applies.
    r"|\b(?:until|since|rewritten|retired|added|changed|moved|found|fixed|"
    r"split|renamed) 20\d\d-\d\d-\d\d\b")
_INSTRUCTIONS_FILES = ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md')
_TEMPLATE_TEXT = ('.md', '.template', '.sh', '.txt', '.json', '.yml', '.yaml', '.py')


def _record_stamps(root):
    """-> [(rel, line number, the stamp)] for every piece of the record
    found in an instruction under `root`: the hand-written part of an
    instructions file, an active practice's `## Rule` and `## Detail`, any
    text file
    under templates/, and a message a tool can print
    (_record_stamps_printed). Generated blocks are blanked, never matched
    by hand (generated_blocks.blank)."""
    found = []

    def scan(rel, text):
        for n, line in enumerate(text.split('\n'), 1):
            for m in _RECORD_STAMP_RE.finditer(line):
                found.append((rel, n, m.group(0)))

    for name in _INSTRUCTIONS_FILES:
        f = root / name
        if f.is_file():
            scan(name, generated_blocks.blank(
                f.read_text(encoding='utf-8', errors='ignore')))
    for d in ('practices', 'local/practices'):
        for f in sorted((root / d).glob('*.md')) if (root / d).is_dir() else ():
            text = f.read_text(encoding='utf-8', errors='ignore')
            if not re.search(r'^status:\s*"?active', text, re.M):
                continue
            lines = text.split('\n')
            inrule = False
            for n, line in enumerate(lines, 1):
                if line.startswith('## '):
                    inrule = line.strip() in ('## Rule', '## Detail')
                    continue
                if inrule:
                    for m in _RECORD_STAMP_RE.finditer(line):
                        found.append((f'{d}/{f.name}', n, m.group(0)))
    tdir = root / 'templates'
    if tdir.is_dir():
        for f in sorted(tdir.rglob('*')):
            if f.is_file() and f.name.endswith(_TEMPLATE_TEXT):
                text = f.read_text(encoding='utf-8', errors='ignore')
                if f.suffix == '.md' and '<!--record-doc-->' in text[:2048]:
                    # A dated record by its own declaration, the marker
                    # doc_lint.is_record_doc reads: a ledger's dates are its
                    # content, so it is the record, wherever it sits.
                    continue
                if f.suffix == '.md' and re.search(r'^## Rule\s*$', text, re.M):
                    # A starter practice a new set is created with: its
                    # Story and approval line are the record there as in
                    # any practice, so only its Rule is read.
                    m = re.search(r'^## Rule\s*$(.*?)(?=^## |\Z)', text, re.S | re.M)
                    head = text[:m.start(1)].count('\n')
                    text = '\n' * head + m.group(1)
                scan(f.relative_to(root).as_posix(), text)
    found.extend(_record_stamps_printed(root))
    found.extend(_record_stamps_documents(root))
    found.extend(_record_bare_dates(root))
    return found


# A date standing on its own in an instruction is nearly always the record:
# "(2026-10-20)" after a sentence, "first run, 2026-09-21: ...", "measured
# 2026-09-26". The date that IS content says what kind it is, and those
# forms pass: a fact about the outside world carries "as of" or "verified"
# (practice: volatile-rules-carry-dates), a cutoff carries "before", "after"
# or "from", an example of a format sits in a code span or a fence, and a
# file name or a link target may hold any date.
_BARE_DATE_RE = re.compile(
    r'(?<![\w/-])20\d\d-\d\d-\d\d(?![\w-]*\.(?:md|json|docx|py))')
_BARE_DATE_HINT = (' on its own (an outside fact carries its date as "as of" '
                   'or "verified", a cutoff as "before", "after" or "from", '
                   'an example sits in a code span)')


def _without_dated_content(text):
    """`text` with every place a date is content blanked, line count kept."""
    text = re.sub(r'```.*?```', lambda m: '\n' * m.group(0).count('\n'),
                  text, flags=re.S)
    text = re.sub(r'\]\([^)\n]*\)', '](L)', text)
    text = re.sub(r'`[^`\n]*`', '`C`', text)
    text = re.sub(r'[\w./-]*20\d\d-\d\d-\d\d-[\w./-]+', 'F', text)
    return re.sub(r'(?i)\b(?:as of|verified|before|after|from)\s+'
                  r'20\d\d-\d\d-\d\d', 'K', text)


def _record_bare_dates(root):
    """-> [(rel, line number, the date and a hint)] for every date standing
    on its own in an active practice's `## Rule` or `## Detail`, or in a
    Markdown document at the root or under documentation/. The documents
    passed over are the ones _record_stamps_documents passes over; a
    document's front matter is not read."""
    found = []
    for d in ('practices', 'local/practices'):
        for f in sorted((root / d).glob('*.md')) if (root / d).is_dir() else ():
            text = f.read_text(encoding='utf-8', errors='ignore')
            if not re.search(r'^status:\s*"?active', text, re.M):
                continue
            for name in ('Rule', 'Detail'):
                m = re.search(r'^## %s\s*$(.*?)(?=^## |\Z)' % name, text,
                              re.S | re.M)
                if not m:
                    continue
                first = text[:m.start(1)].count('\n') + 1
                for n, line in enumerate(
                        _without_dated_content(m.group(1)).split('\n'), first):
                    for hit in _BARE_DATE_RE.finditer(line):
                        found.append((f'{d}/{f.name}', n,
                                      hit.group(0) + _BARE_DATE_HINT))
    docs = sorted(root.glob('*.md'))
    if (root / 'documentation').is_dir():
        docs += sorted((root / 'documentation').rglob('*.md'))
    for f in docs:
        # The What's New log is a dated log by its own practice (whats-new):
        # every entry opens with its day.
        if not f.is_file() or f.name == 'WHATS_NEW.md':
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        head = text[:2048]
        if '<!--record-doc-->' in head or re.search(
                r'\A---\n(?:.*\n)*?generated_by:', head):
            continue
        fm = re.match(r'\A---\n.*?\n---\n', text, re.S)
        if fm:
            text = '\n' * fm.group(0).count('\n') + text[fm.end():]
        rel = f.relative_to(root).as_posix()
        for n, line in enumerate(_without_dated_content(
                generated_blocks.blank(text)).split('\n'), 1):
            for hit in _BARE_DATE_RE.finditer(line):
                found.append((rel, n, hit.group(0) + _BARE_DATE_HINT))
    return found


def _record_stamps_documents(root):
    """-> [(rel, line number, the stamp)] for every piece of the record in
    a document a person or a session is sent to in order to install, set up
    or use the repository: the Markdown files at its root and under
    documentation/. An instructions file is read by _record_stamps itself.
    Passed over: a file a tool generates whole (its front matter names
    generated_by), a file that declares itself a dated record with the
    record-doc marker, and generated blocks inside a hand-written file."""
    found = []
    docs = sorted(root.glob('*.md'))
    if (root / 'documentation').is_dir():
        docs += sorted((root / 'documentation').rglob('*.md'))
    for f in docs:
        if f.name in _INSTRUCTIONS_FILES or not f.is_file():
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        head = text[:2048]
        if '<!--record-doc-->' in head or re.search(
                r'\A---\n(?:.*\n)*?generated_by:', head):
            continue
        rel = f.relative_to(root).as_posix()
        for n, line in enumerate(generated_blocks.blank(text).split('\n'), 1):
            for m in _RECORD_STAMP_RE.finditer(line):
                found.append((rel, n, m.group(0)))
    return found


# What marks a string in a tool as the record on purpose: an approval line a
# tool writes into `approved_by:`, a Story it writes into an open item, a
# table of who approved what. The comment sits on the statement holding the
# string, or in the three lines above it.
RECORD_MARKER = 'record-not-instruction: the record'
_RECORD_MARKER_ABOVE = 3
_PRINTED_RULES_FILE = 'reply_check.json'


def _record_stamps_printed(root):
    """-> [(rel, line number, the stamp)] for every piece of the record in
    a message a tool can print: a string in a script directly under tools/
    (a .py file's string literals other than docstrings; a .sh file's lines
    that are not comments), and every value in reply_check.json outside a
    key that opens with an underscore.

    A string is passed over when the line of it holding the stamp is itself
    a comment in code the tool emits (it opens with // or #), and when its
    statement carries RECORD_MARKER. Tests are not read: their fixtures
    plant stamps on purpose."""
    found = []
    tdir = root / 'tools'
    for f in sorted(tdir.glob('*')) if tdir.is_dir() else ():
        if not f.is_file() or f.name in ('verify_harness.py',) \
                or f.name.startswith('test_'):
            continue
        rel = f.relative_to(root).as_posix()
        if f.suffix == '.sh':
            for n, line in enumerate(f.read_text(
                    encoding='utf-8', errors='ignore').split('\n'), 1):
                if not line.lstrip().startswith('#'):
                    for m in _RECORD_STAMP_RE.finditer(line):
                        found.append((rel, n, m.group(0)))
            continue
        if f.suffix != '.py':
            continue
        src = f.read_text(encoding='utf-8', errors='ignore')
        if not _RECORD_STAMP_RE.search(src):
            continue                       # nothing to find: skip the parse
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        lines = src.split('\n')
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef,
                                 ast.AsyncFunctionDef)):
                b = node.body
                if b and isinstance(b[0], ast.Expr) \
                        and isinstance(b[0].value, ast.Constant) \
                        and isinstance(b[0].value.value, str):
                    docstrings.add(id(b[0].value))

        def visit(node, stmt):
            if isinstance(node, ast.stmt):
                stmt = node
            if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                    and id(node) not in docstrings:
                marked = None
                for vline in node.value.split('\n'):
                    if vline.lstrip().startswith(('//', '#')):
                        continue
                    for m in _RECORD_STAMP_RE.finditer(vline):
                        if marked is None:
                            lo = max(0, (stmt.lineno if stmt else node.lineno)
                                     - 1 - _RECORD_MARKER_ABOVE)
                            hi = (stmt.end_lineno if stmt else node.end_lineno)
                            marked = any(RECORD_MARKER in l for l in lines[lo:hi])
                        if not marked:
                            found.append((rel, node.lineno, m.group(0)))
            for child in ast.iter_child_nodes(node):
                visit(child, stmt)
        visit(tree, None)
    f = root / _PRINTED_RULES_FILE
    if f.is_file():
        try:
            rules = json.loads(f.read_text(encoding='utf-8'))
        except ValueError:
            rules = None

        def walk(o, n):
            if isinstance(o, dict):
                for k, v in o.items():
                    if not str(k).startswith('_'):
                        walk(v, n)
            elif isinstance(o, list):
                for v in o:
                    walk(v, n)
            elif isinstance(o, str):
                for m in _RECORD_STAMP_RE.finditer(o):
                    found.append((_PRINTED_RULES_FILE, n, m.group(0)))
        for n, rule in enumerate(rules if isinstance(rules, list) else (), 1):
            walk(rule, n)
    return found


RECORD_BASELINE_KEY = 'record_in_instructions_before_the_rule'


@check('record-not-instruction', 'tree',
       'no instruction gains a piece of the record: the hand-written part '
       'of an instructions file, an active practice\'s Rule and Detail, every text '
       'file under templates/, every Markdown document at the root and '
       'under documentation/, every string a script directly under tools/ '
       'can print and every reason in reply_check.json carry no "Name, '
       'date" stamp, no "(strength: ...)" marker and no dated history '
       'opener beyond the count precedent.json records for that file from '
       'before the rule; and a practice\'s Rule and Detail and those '
       'documents carry no date standing on its own',
       'a name with no date beside it, history told without a date, a '
       'lower-case "as of <date>" (how an outside-world fact carries its '
       'date) or "before <date>" (usually a cutoff), a template that '
       'declares itself a dated record with the record-doc marker, a '
       'document with that marker or generated whole by a tool, a document '
       'under spec/ or todo/, a practice\'s Why, Story and Install, a tool\'s comments '
       'and docstrings, a string a tool marks as the record it writes (an '
       'approval line, a Story), a message a test or a script in a '
       'subdirectory of tools/ prints, a registry other than '
       'reply_check.json, and a stamp that replaces another in a file whose '
       'count does not rise',
       selects_on=('AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'practices/**/*.md',
                   'local/practices/**/*.md', 'templates/**', 'precedent.json',
                   'tools/*.py', 'tools/*.sh', 'reply_check.json',
                   '*.md', 'documentation/**/*.md'))
def _record_not_instruction(ctx):
    # WHY (Alex, 2026-11-25): the instructions file here opened by naming
    # whose sign-off a merge did not need, relayed by whom and on what date.
    # Checks required the citations and nothing kept them out of what a
    # session is told to follow or what ships to other repositories.
    #
    # A COUNT PER FILE, NEVER A WARNING. On the day it landed there were 3
    # stamps in AGENTS.md, 9 in 7 Rules and 56 in 35 template files. A
    # check that only warned would have let more in while those were
    # cleaned, and the harness holds an unplanted tree to no findings at
    # all. So precedent.json records each file's count from before the
    # rule; a file may fall below its count and never rise above it, and a
    # file not listed may carry none. Cleaning a file means lowering or
    # removing its entry in the same commit.
    #
    # A repository that declares no such list is skipped, with the remedy:
    # a practice set receives this check with the engine, and its own
    # stamps are its own to count before the check can hold it to them.
    try:
        declared = json.loads((ROOT / 'precedent.json').read_text(
            encoding='utf-8')).get(RECORD_BASELINE_KEY)
    except (OSError, ValueError):
        declared = None
    if not isinstance(declared, dict):
        raise NotApplicable(
            f'precedent.json declares no {RECORD_BASELINE_KEY!r}. Add it as '
            f'{{}} to hold this repository to none, or with each file\'s '
            f'present count to hold it to no more')
    vendored = _vendored_trees()
    by_file = {}
    for rel, n, stamp in _record_stamps(ROOT):
        if not rel.startswith(vendored):
            by_file.setdefault(rel, []).append((n, stamp))
    out = []
    for rel, hits in sorted(by_file.items()):
        allowed = declared.get(rel, 0) if isinstance(declared.get(rel, 0), int) else 0
        if len(hits) > allowed:
            n, stamp = hits[-1]
            out.append(Finding(
                f'{rel}:{n}',
                f'{len(hits)} piece(s) of the record in this instruction, '
                f'and {allowed} recorded from before the rule -- the last is '
                f'{stamp!r}. Say the rule by role, and leave who and when to '
                f'the approval line, the Story or the commit', path=rel))
    for rel, allowed in sorted(declared.items()):
        if rel.startswith('_') or not isinstance(allowed, int):
            continue
        have = len(by_file.get(rel, ()))
        if have < allowed:
            out.append(Finding(
                'precedent.json',
                f'{RECORD_BASELINE_KEY} allows {rel} {allowed} and it now '
                f'has {have}: lower the entry to {have}'
                + (', or remove it' if not have else '')
                + ', so the count cannot drift back up', path='precedent.json'))
    return out


@check('shared-index-is-a-directory', 'change',
       'a change that adds rows to a hand-written Markdown table already '
       f'{SHARED_INDEX_ROWS} rows long is told the file can be kept as a '
       'directory, one file per row, so concurrent threads stop conflicting '
       'on it, and is given the command that splits it',
       'whether the table really grows by many hands -- a long frozen table '
       'gets the same note the first time a change adds to it -- and any '
       'index that is not a Markdown pipe table (a JSON registry, a list). '
       'It reads only the files this change touches, never their history.',
       advisory=True,
       advisory_term={'term': 'permanent',
                      'why': 'whether a long table is one many threads append '
                             'to is a judgment about how the repository is '
                             'worked, which only its people can make'})
def _shared_index_is_a_directory(ctx):
    # WHY (Alex, 2026-10-12: "yes do the directory split"): a downstream
    # branch failed to land twice on conflicts in two hand-edited tables
    # every thread adds a row to, while the split that would have prevented
    # it covered only MAP and GLOSSARY. Change scope, so it says so at the
    # moment a row is added -- the moment a person can still choose.
    try:
        import precedent_migrate_views as mv
    except Exception as e:                                    # noqa: BLE001
        raise NotApplicable(f'tools/precedent_migrate_views.py did not import ({e})')
    out = []
    for rel in ctx.changed_matching(r'\.md$'):
        if rel.startswith(_vendored_trees()) or rel.startswith(('templates/', 'evals/')):
            continue
        now = ctx.read(rel)
        if now.startswith('---\n') and re.search(
                r'^generated_by:', now[4:].split('\n---\n', 1)[0], re.M):
            continue
        was = ctx.read_base(rel)
        if was is None:
            continue

        def rows(text):
            # A table a script writes between markers is generated, not
            # typed: doc_sync's <!--gen:NAME--> blocks, a BEGIN GENERATED part.
            text = _GENERATED_SPANS.sub('', text)
            t = mv._largest_table(text.split('\n'))
            return 0 if t is None else t[2] - t[1]
        before, after = rows(was), rows(now)
        if before >= SHARED_INDEX_ROWS and after > before:
            out.append(Finding(rel, f'this change adds {after - before} row(s) to a '
                                    f'{before}-row table typed by hand. If many '
                                    f'threads add rows here, keep it as a directory '
                                    f'so they stop conflicting: python3 '
                                    f'tools/precedent_migrate_views.py --repo . '
                                    f'--split-file {rel} (practice: '
                                    f'shared-index-is-a-directory)'))
    return out


QUICK_INDEX_HEADER_RE = re.compile(
    r'^\|[^|\n]*\b(looking for|want to find|where things are|need)\b[^|\n]*\|',
    re.I | re.M)


def _self_only_route(fm):
    """True when a practice's applies_to names only exact paths to tool
    files: a route that fires only while someone maintains the practice's
    own tooling, never during the work the practice is about. Measured
    2026-10-05: the routing audit was the only practice routed this way,
    and nothing had prompted a session to run it since 2026-09-04
    (practice: layered-practice-packs)."""
    raw = (fm.get('applies_to') or '').strip()
    globs = re.findall(r'"([^"]+)"', raw) or re.findall(r"'([^']+)'", raw)
    return bool(globs) and all(
        g.startswith('tools/') and not any(c in g for c in '*?[')
        for g in globs)


def _session_start_commands(root):
    """-> the SessionStart commands `root`'s .claude/settings.json declares,
    as written; [] when it has none or cannot be read."""
    try:
        data = json.loads((root / '.claude' / 'settings.json')
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [h.get('command') or ''
            for group in ((data.get('hooks') or {}).get('SessionStart') or [])
            for h in (group.get('hooks') or []) if h.get('command')]


@check('layered-practice-packs', 'tree',
       'every practice in force in this repo is reachable by at least one '
       'loading channel here -- resident, occasion index, a path trigger, a '
       'gate, or a running check',
       'whether a reachable practice is actually FOLLOWED, and whether a '
       'practice that is unreachable here SHOULD bind this repo at all. It '
       'reports the gap; closing it is either wiring the practice in or '
       'saying out loud that it does not apply, and only a person can pick.',
       advisory=True,
       advisory_term={'term': 'permanent',
                      'why': 'closing a gap is wiring the practice in or '
                             'declaring it does not apply here, and only a '
                             'person can pick which'})
def _practice_is_reachable(ctx):
    """A rule nothing can load is not in force; it is filed.

    `precedent.json` declaring a source is a claim that its practices bind
    work here. Four channels can make good on that claim -- the resident
    block, the occasion index, a path trigger, and an enforced check (plus
    gates, which fire at a moment). A practice that none of them reaches is
    a rule nobody will ever be shown, in a repo that says it is in force:
    the config and the loader disagree, and the config is the one that
    reads as authoritative.

    Measured here on 2026-09-06: 30 of 114 practices in force in Precedent's
    own repo were reachable by nothing at all -- 27 from the shared source and
    3 from the individual one. Both are genuinely declared in
    `precedent.json` and in the user-level config; neither reaches
    `AGENTS.md`'s generated block, because `build_views.py` deliberately
    stays single-source here, and neither reaches the enforced channel,
    because `register_materialized_checks()` can only see scripts that were
    materialized -- and Precedent cannot materialize into itself.

    ADVISORY, deliberately, to the bar this module sets for that (see
    parallel-artifact-ledger's own note): the remedy is an architectural
    decision -- wire the sources into this repo's generated views, or state
    per practice that it does not bind here -- and running the same 15
    source checks against this tree showed the answer is not simply "turn
    them all on": five pass, four report real findings, and six report
    things this repo cannot act on because the practice is about a
    different kind of repository. Failing the gate would leave it red until
    somebody makes that call, and a permanently red gate is a gate nobody
    runs, which is this repo's own documented lesson.

    A source that does not RESOLVE in this environment is skipped, never
    reported -- a shared source is a sibling clone and an individual source
    resolves through a private user-level config, so neither exists in a
    bare CI checkout, and their absence there is not evidence of anything.
    """
    try:
        import precedent_resolve as pr
    except Exception as e:
        raise NotApplicable(f'precedent_resolve.py did not import ({e}), so '
                            f'the set of practices in force cannot be read')
    try:
        sources = pr.load_config(ROOT)
    except Exception as e:
        raise NotApplicable(f'this repo declares no readable source set ({e})')

    name, instructions = _instructions_file()
    if not instructions:
        raise NotApplicable('this repo has no instructions file, so it has no '
                            'resident block or occasion index to be reachable '
                            'through')

    reachable_names = set()
    for d in ((ROOT / 'tools').joinpath('checks'),
              (ROOT / 'local').joinpath('tools', 'checks')):
        if d.is_dir():
            reachable_names |= {f.name for f in d.glob('check_*.py')}

    try:
        not_binding = pr.load_not_binding(ROOT)
    except Exception as e:
        # A malformed exemption list must be loud, never silently empty:
        # an exemption mechanism that ignores its own bad entries is a way
        # to opt out of a rule by typo.
        return [Finding(str(ROOT / 'precedent.json'),
                        f'`not_binding` is malformed and no exemption could be '
                        f'read from it: {e}')]

    in_force, unreachable, unresolved = {}, [], []
    for s in sources:
        d = pathlib.Path(s['path']) / 'practices'
        if not d.is_dir():
            unresolved.append(f"{s['level']}/{s['name']}")
            continue
        for f in sorted(d.glob('*.md')):
            try:
                fm, _sections = sp._read_practice_file(f)
            except Exception:
                continue
            # Not in force -- any non-active status, not the literal
            # 'active' test this used to do by hand. Routed through the one
            # shared predicate so `deduplicated` counts too (practice:
            # layered-practice-packs).
            try:
                import build_views as _bv
                if not _bv.is_in_force(fm):
                    continue
            except Exception:
                if (fm.get('status') or 'active').strip('" ') != 'active':
                    continue
            in_force.setdefault(fm.get('slug', f.stem), (fm, s))

    # Word-boundary, not substring: a slug like `install` or `doc-recipe`
    # matches ordinary prose everywhere as a substring, and every one of those
    # would have counted as "reachable" -- the check would then under-report
    # exactly the practices whose names are common words.
    # Slugs the loader ACTUALLY indexes, read from the two shapes the
    # generated block uses -- an occasion-index line ("  slug — clause") and
    # a resident entry ("**slug.** ..."). Matching bare words in prose
    # instead was wrong both ways: it required a hyphen, so a single-word
    # slug like `install` could never be found and was reported unreachable
    # forever; and loosening the pattern to allow single words would have
    # matched the ordinary English word "install" anywhere in the file and
    # called the practice reachable when nothing indexed it.
    named = set(re.findall(r'^\s+([a-z0-9][a-z0-9-]*) \u2014 ', instructions, re.M))
    # A spoken command's line leads with its words: `  "Drop it": park-it
    # \u2014 ...` (build_views.SPOKEN_INDEX_HEAD, 2026-11-25). Without this
    # a command reachable only through the index read as reachable nowhere.
    named |= set(re.findall(r'^\s+"[^\n]*?": ([a-z0-9][a-z0-9-]*) \u2014 ',
                            instructions, re.M))
    named |= set(re.findall(r'^\*\*([a-z0-9][a-z0-9-]*)\.\*\*', instructions, re.M))

    # THE FIFTH CHANNEL, and why it is judged structurally rather than by
    # looking for the file. In a repo declaring `visibility: public`, the
    # tracked loader block deliberately omits the shared and individual
    # levels -- their text may not be committed -- and
    # tools/precedent_session_practices.py renders exactly that complement
    # into .precedent/SESSION_PRACTICES.md at session start, which
    # AGENTS.md's standing instruction points at.
    #
    # Those practices ARE reachable, and this check said they were not,
    # because _instructions_file() reads AGENTS.md and nothing else. Found
    # 2026-09-06 by testing the claim rather than assuming it: a second
    # session was weighing publishing private practice text against leaving
    # 34 team rules unloaded, on the belief that the already-built untracked
    # channel would not satisfy this check.
    #
    # Keyed off the MECHANISM being wired, not off the file existing: the
    # file is untracked and regenerated per session, so it is absent in
    # continuous integration and in every fresh clone. Testing for it would
    # make this check report those practices unreachable in CI forever --
    # the permanently-red-gate failure this module already refuses
    # elsewhere. What is asserted is that the channel exists: the tool is
    # present, the session-start hook invokes it, and the repo is public, so
    # the tool carries exactly these levels.
    session_channel_levels = ()
    session_channel_names = set()
    wired = False
    try:
        import build_views as _bv
        hook = ROOT / '.claude' / 'hooks' / 'session-start.sh'
        # The hook may run the tool itself, or run tools/bootstrap.sh, which
        # runs it -- the shipped consumer hook does the second and nothing
        # else, so reading only the hook called every fresh install's
        # session channel unwired (very deep check, 2026-10-05).
        hook_text = (hook.read_text(encoding='utf-8', errors='ignore')
                     if hook.is_file() else '')
        boot = ROOT / 'tools' / 'bootstrap.sh'
        runs_it = 'precedent_session_practices' in hook_text or (
            'bootstrap.sh' in hook_text and boot.is_file()
            and 'precedent_session_practices' in boot.read_text(
                encoding='utf-8', errors='ignore'))
        # A practice set runs it from another session-start hook, the
        # universal-catalogue one, wired from .claude/hooks/ or bootstrap/
        # as a shim that hands off to tools/ (2026-10-30: read only as
        # session-start.sh, every universal practice in a set read as
        # reachable by nothing once a set's checks saw them). So read what
        # settings.json actually starts, and the tools/ script of that name.
        #
        # That tools/ script may in turn hand off to tools/bootstrap.sh, as
        # the consumer's does once .claude/hooks/session-start.sh became a
        # shim (2026-10-31, very deep check pass 1: every fresh install
        # reported its four code-owner practices as reachable by nothing,
        # while its first session start had just written them into
        # .precedent/SESSION_PRACTICES.md).
        boot_runs_it = boot.is_file() and 'precedent_session_practices' in \
            boot.read_text(encoding='utf-8', errors='ignore')
        if not runs_it:
            for cmd in _session_start_commands(ROOT):
                name = pathlib.Path(cmd.split()[0]).name
                for f in (ROOT / 'tools' / name,
                          ROOT / cmd.split()[0].replace('$CLAUDE_PROJECT_DIR/', '')):
                    text = (f.read_text(encoding='utf-8', errors='ignore')
                            if f.is_file() else '')
                    if 'precedent_session_practices' in text or (
                            boot_runs_it and f.name != 'bootstrap.sh'
                            and 'tools/bootstrap.sh' in text):
                        runs_it = True
        wired = ((ROOT / 'tools' / 'precedent_session_practices.py').is_file()
                 and runs_it)
        if wired and _bv.repo_is_public(ROOT):
            session_channel_levels = _bv.PRIVATE_LEVELS
        if wired:
            # What the session file carries is what the tracked block
            # defers, decided in one place: in a set that is every source
            # but its own, universal included.
            _t, _deferred, _n = _bv.sources_for_tracked_block(ROOT, sources)
            session_channel_names = {d.get('name') for d in _deferred}
    except Exception:                                        # noqa: BLE001
        session_channel_levels = ()

    exempted, blocked_exemptions, via_session = [], [], []
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import build_views as _bv_index
    except Exception:                                     # noqa: BLE001
        _bv_index = None     # path channel unknown here; fall through as before
    for slug, (fm, s) in sorted(in_force.items()):
        if slug in not_binding:
            # `severity: blocking` may not be exempted -- the same rule the
            # resolver already applies to precedence, for the same reason: a
            # blocking practice is exactly the one no downstream declaration
            # is allowed to switch off.
            if (fm.get('severity') or 'default').strip('" ') == 'blocking':
                blocked_exemptions.append((slug, s['level'], s['name']))
            else:
                exempted.append(slug)
            continue
        if slug in named:
            continue                       # resident block or occasion index
        # A practice for code owners only is never in a tracked view, by
        # design: the session file carries it to them wherever that channel
        # is wired (precedent_session_practices.py; 2026-10-05).
        if wired and str(fm.get('visible_to') or '').strip('" \'') == 'code-owners':
            via_session.append(slug)
            continue
        if (_declared_level(s) in session_channel_levels
                or s.get('name') in session_channel_names
                or (wired and s.get('brought'))):
            # A set the person brings is never in a tracked view, public
            # repository or private (build_views.sources_for_tracked_block),
            # so wherever the channel is wired it reaches them through it.
            via_session.append(slug)       # .precedent/SESSION_PRACTICES.md
            continue
        if (fm.get('gates') or '[]').strip('" ') not in ('[]', ''):
            continue                       # fires at a named moment
        # THE PATH CHANNEL IS A CHANNEL. precedent_paths.py prints a practice's
        # Rule when an edited file matches its applies_to, so a real glob
        # reaches a session exactly as a gate does.
        #
        # Added 2026-09-14, when build_views began OMITTING a routed practice
        # from the occasion index. Before that every on-demand practice was
        # named in the block, so this model never had to know about the third
        # channel and was right by accident; the moment the index stopped
        # naming them, four correctly routed practices read as reachable by
        # nothing. The check found a hole in its own model, not in the tree
        # (practice: cite-the-incident).
        #
        # A bare ["**"] is NOT a route -- it matches every file and so
        # distinguishes nothing. Same reading build_views takes.
        if (_bv_index is not None and _bv_index._routes_by_path(fm)
                and not _self_only_route(fm)):
            continue                       # fires when a matching file is edited
        cb = (fm.get('checked_by') or 'null').strip('" ')
        if cb and cb != 'null' and not CHECKS.get(slug, {}).get('existence_only'):
            # A check only counts if something here can RUN it -- and if it
            # can fail when the practice goes unfollowed, not merely when its
            # tool goes missing (existence_only, see check()).
            if pathlib.Path(cb).name in reachable_names or (ROOT / cb).is_file():
                continue
        unreachable.append((slug, s['level'], s['name']))

    # AN ADDITION LOADS WITH ITS BASE. A practice carrying `adds_to: BASE` is
    # printed under BASE's Rule by precedent_show.py ("Addition in force
    # here"), and build_views leaves it out of the occasion index for that
    # reason. So it is reachable exactly when its base is: in force here and
    # not itself unreachable. Missing from this model, five testing practices
    # folded under prediction-before-the-run read as reachable by nothing and
    # turned main's test red (2026-11-20, issue #1586).
    _adds_to = getattr(_bv_index, 'adds_to', None) if _bv_index else None
    if _adds_to is not None:
        dark = {u[0] for u in unreachable}
        unreachable = [u for u in unreachable
                       if not ((base := _adds_to(in_force[u[0]][0]))
                               and base in in_force and base not in dark)]

    if not in_force:
        raise NotApplicable('no practice resolved from any declared source, '
                            'so there is nothing to judge reachability for')

    # A repo that declares `visibility: public` deliberately keeps
    # individual-level practices OUT of its tracked loader block, because
    # publishing that block would publish somebody's private set (see
    # build_views.loader_practices). Those are excluded BY DESIGN, so
    # reporting them as gaps every run is how an advisory becomes wallpaper:
    # nine permanent findings nobody can act on would bury the real ones.
    # Counted and named, never listed as findings.
    public = False
    try:
        public = json.loads((ROOT / 'precedent.json').read_text(
            encoding='utf-8')).get('visibility') == 'public'
    except (ValueError, OSError):
        pass
    by_design = [u for u in unreachable if public and u[1] == 'individual']
    unreachable = [u for u in unreachable if u not in by_design]
    if by_design:
        print(f'  ({len(by_design)} individual-level practice(s) are '
              f'deliberately absent from this public repo\'s tracked block, '
              f'so the block cannot publish them -- they still apply to the '
              f'person, and reach a session through their own private repos)')

    out = []
    # A stale exemption is a real defect, not advisory noise: it names a
    # rule nothing puts in force, so it is either a typo (and the rule it
    # meant to exempt is still unreachable and unexplained) or a leftover
    # from a practice that has since gone. Only reported when every source
    # resolved -- otherwise "not in force" may just mean "not fetched".
    if not unresolved:
        for slug, reason in sorted(not_binding.items()):
            if slug not in in_force:
                out.append(Finding(
                    'precedent.json',
                    f'`not_binding` exempts {slug!r}, but no declared source '
                    f'puts that slug in force. Either it is a typo, or the '
                    f'practice is gone and the exemption outlived it. '
                    f'(Recorded reason: {reason})'))
    for slug, level, src in blocked_exemptions:
        out.append(Finding(
            f'{level}/{src}',
            f'`not_binding` exempts {slug!r}, but it is `severity: blocking` '
            f'-- a blocking practice is exactly the one a downstream repo may '
            f'not switch off. Remove the exemption, or take the matter up '
            f'with the source that set the severity.'))
    if via_session:
        print(f'  ({len(via_session)} practice(s) reach this session through '
              f'.precedent/SESSION_PRACTICES.md, which carries the levels a '
              f'public repo\'s tracked loader block may not: '
              f'{", ".join(sorted(via_session))})')
    if exempted:
        print(f'  ({len(exempted)} practice(s) declared not-binding here, with '
              f'reasons, in precedent.json: {", ".join(sorted(exempted))})')
    for slug, level, src in unreachable:
        out.append(Finding(
            f'{level}/{src}',
            f'{slug} is in force here but reachable by no channel: not in '
            f'{name}, no gate, and no check this repo can run. Either wire '
            f'it in, or say in the source that it does not bind this repo'))
    if out:
        print(f'  ({len(unreachable)} of {len(in_force)} practices in force '
              f'are reachable by nothing here'
              + (f'; {", ".join(unresolved)} did not resolve and were not '
                 f'judged)' if unresolved else ')'))
    return out


@check('quick-index', 'tree',
       'the session instructions carry a "looking for X → go to Y" table '
       'with at least five rows',
       'whether the rows are the right rows, or still resolve. It checks the '
       'table is there and populated.',
       skips_in_sets=("a set's AGENTS.md is the loader block build_views writes from its practices, and the hand-kept sections this looks for belong to a project's instructions, not a catalogue's"))
def _quick_index(ctx):
    name, text = _instructions_file()
    m = QUICK_INDEX_HEADER_RE.search(text)
    if not m:
        return [Finding(name, 'carries no "looking for X -> go to Y" table, so '
                              'every session searches the repo from scratch')]
    # Count from the line AFTER the header line, not from the end of the
    # regex match -- the match ends mid-line, and counting from there saw the
    # header's own remaining cells as "not a table row" and stopped at zero.
    lines = text.splitlines()
    header_line = text[:m.start()].count('\n')
    rows = 0
    for line in lines[header_line + 1:]:
        if line.startswith('|'):
            if not re.match(r'^\|[\s:|-]+\|?\s*$', line):
                rows += 1
        elif line.strip():
            break
    if rows < 5:
        return [Finding(name, f'the quick index has {rows} row(s) — too few to '
                              f'be worth checking before searching')]
    return []


GOTCHA_HEADING_RE = re.compile(
    r'^#{2,4}\s*.*(do NOT rediscover|environment gotchas).*$', re.I | re.M)
# What separates "the fix" from "the fix with its story" is checked
# STRUCTURALLY, not by vocabulary. The first version of this check looked for
# failure words (failed, broke, silently, cost, ...) and fired on a genuine
# story that happened to be told in other words -- "a smoke test believed it
# was exercising a shallow clone for an hour and was not". A check that fires
# on correct work is a check that gets switched off, and then it is absent
# when an entry really is a bare command. So: an entry that is one short
# sentence is a bare fix; an entry that runs to two sentences and some
# substance took the trouble to say what happened.
STORY_MIN_WORDS = 25
STORY_MIN_SENTENCES = 2


# A split section is an INDEX: one line per trap, each linking into a record
# that holds the entry in full (practice: environment-gotchas). The story test
# below then has to follow the link, or a repo could pass this check by moving
# every story somewhere and leaving bare symptoms behind -- which is the exact
# failure the rule exists to stop, wearing the shape of a reduction.
GOTCHA_INDEX_LINK_RE = re.compile(r'\]\(([^)#]*GOTCHAS[^)#]*\.md)#([A-Za-z0-9_-]+)\)')


def _gotcha_record_entries(rel):
    """-> {anchor: entry text} for a split record, or None if unreadable.

    Entries are `## N. <a id="gN"></a>Title` headings; the entry is everything
    up to the next such heading. Anchors are read from the file rather than
    computed, so a record that numbers its entries differently still resolves.
    """
    f = ROOT / rel
    if not f.is_file():
        return None
    try:
        text = f.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    heads = list(re.finditer(r'(?m)^#{2,3}\s+.*?<a id="([A-Za-z0-9_-]+)">', text))
    if not heads:
        return None
    out = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        out[h.group(1)] = text[h.end():end]
    return out


# The 2026-09-16 shape (spec/OPEN_ITEM_AND_GOTCHA_PLAN.md Part 2): one file
# per trap under gotchas/gotcha-<date>-<slug>.md, frontmatter plus
# `## Symptom` / `## Story` / `## Fix`. The instructions file carries only a
# pointer -- no entries to parse there at all -- so the story test moves to
# reading these files directly, in place of following AGENTS.md's index into
# a linked record. A repo that has not migrated (no gotchas/ directory, or
# an empty one) falls through to the pre-migration logic below unchanged,
# so this universal check does not start failing every not-yet-migrated
# consumer the day it is vendored.
_GOTCHA_FM_FIELD_RE = re.compile(r'^([a-z_]+):\s*(.*)$')
# A line of an INDEX of the catalogue, as opposed to a citation of one trap
# in running prose: a list item or table row whose link goes to one gotcha
# file (or into an old GOTCHAS record's anchor). The Rule says none of the
# catalogue loads into the instructions file, "not even a one-line-per-trap
# index", and until 2026-09-28 the migrated branch of this check never looked
# at the instructions file at all, so an index could regrow there unseen.
# Prose that cites the trap it is talking about -- this repo's AGENTS.md
# does, twice -- is a pointer at one story, not a catalogue, and passes.
_GOTCHA_INDEX_LINE_RE = re.compile(
    r'^[ \t]*(?:[-*+]|\d+[.)]|\|)[ \t].*\]\([^)]*'
    r'(?:gotchas/gotcha-[^)]*\.md|GOTCHAS[^)#]*\.md#[A-Za-z0-9_-]+)[^)]*\)',
    re.M)
GOTCHA_INDEX_MAX_LINES = 1
# Printed, never returned as a Finding, by the pre-migration fallback below:
# advice to move, which must not fail a run that is otherwise clean.
GOTCHA_MIGRATE_ADVISORY = (
    '  (environment-gotchas: ADVISORY, not a violation -- {name} still '
    'carries the gotcha catalogue, or an index of it; migrate to gotchas/ '
    '(spec/OPEN_ITEM_AND_GOTCHA_PLAN.md Part 2), one file per trap, with '
    'tools/todo_migrate.py, and leave {name} one pointer)')


def _gotcha_index_findings():
    """Findings for an instructions file that carries an index of the
    gotcha catalogue -- two or more list or table lines each linking one
    trap -- where the catalogue has migrated to gotchas/."""
    out = []
    for name in ('AGENTS.md', 'CLAUDE.md'):
        f = ROOT / name
        if not f.is_file():
            continue
        try:
            text = f.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        lines = [m for m in _GOTCHA_INDEX_LINE_RE.finditer(text)]
        if len(lines) > GOTCHA_INDEX_MAX_LINES:
            first = text.count('\n', 0, lines[0].start()) + 1
            out.append(Finding(f'{name}:{first}',
                               f'carries an index of the gotcha catalogue '
                               f'({len(lines)} list or table lines each '
                               f'linking one trap) -- none of the catalogue '
                               f'loads into the instructions file, not even '
                               f'a one-line index; keep one pointer to '
                               f'gotchas/ and its generated overview'))
    return out


def _read_gotcha_files(root):
    """-> [(path, status, symptom_ok, story_words, story_sentences)] for every
    gotchas/gotcha-*.md file, or None if the directory does not exist or has
    no such files (caller falls back to the pre-migration shape).
    """
    d = pathlib.Path(root) / 'gotchas'
    if not d.is_dir():
        return None
    files = sorted(d.glob('gotcha-*.md'))
    if not files:
        return None
    out = []
    for f in files:
        try:
            text = f.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if not text.startswith('---\n'):
            out.append((f, None, False, 0, 0))
            continue
        end = text.find('\n---', 4)
        fields = {}
        if end != -1:
            for line in text[4:end].splitlines():
                mm = _GOTCHA_FM_FIELD_RE.match(line)
                if mm:
                    fields[mm.group(1)] = mm.group(2).strip()
        status = fields.get('status')
        body = text[end:] if end != -1 else text
        sm = re.search(r'^##\s*Symptom\s*\n+(.+?)(?:\n\n|\n##|\Z)', body,
                       re.M | re.S)
        symptom_ok = bool(sm and sm.group(1).strip())
        # The story test reads Story AND Fix together: several migrated
        # entries could not be split cleanly and carry a placeholder Fix
        # ("read ## Story"), which must not itself read as a bare fix.
        story_m = re.search(r'^##\s*Story\s*\n+(.*?)(?:\n##\s*Fix|\Z)', body,
                            re.M | re.S)
        story = story_m.group(1) if story_m else ''
        words = len(story.split())
        sentences = len([s for s in re.split(r'(?<=[.!?])\s', story)
                         if s.strip()])
        out.append((f, status, symptom_ok, words, sentences))
    return out


@check('environment-gotchas', 'tree',
       'the session instructions point at a gotcha catalogue and every live '
       'entry in it carries what failed, not only the fix — reading '
       'gotchas/*.md directly where a repo has migrated to that shape (and '
       'then refusing an index of it -- two or more list or table lines '
       'each linking one trap -- in AGENTS.md or CLAUDE.md), or following '
       'the link into the record on the pre-migration shape',
       'whether the story is a good story, whether it is true, or whether the '
       'catalogue is complete. It tells a one-line command from an entry that '
       'took the trouble to say what happened, and no more — padding defeats '
       'it, and it says so rather than implying otherwise. It cannot tell '
       'whether a gotcha file\'s Symptom names what a session would '
       'recognise, which is the half that makes the catalogue searchable '
       'and the half only a person can read.',
       skips_in_sets=("a set's AGENTS.md is the loader block build_views writes from its practices, and the hand-kept sections this looks for belong to a project's instructions, not a catalogue's"))
def _environment_gotchas(ctx):
    name, text = _instructions_file()
    m = GOTCHA_HEADING_RE.search(text)
    if not m:
        return [Finding(name, 'has no "do NOT rediscover these" section, so '
                              'every expensive environment discovery is paid '
                              'for again by the next session')]

    gotcha_files = _read_gotcha_files(ROOT)
    if gotcha_files is not None:
        out = []
        live = [g for g in gotcha_files if g[1] == 'live']
        out.extend(_gotcha_index_findings())
        if not live:
            return out + [Finding(name, 'gotchas/ exists but has no status: '
                                        'live entries')]
        for f, status, symptom_ok, words, sentences in live:
            rel = f.relative_to(ROOT)
            if not symptom_ok:
                out.append(Finding(str(rel), 'has no ## Symptom section (or '
                                             'an empty one) -- unfindable by '
                                             'grep on the failure text'))
            if words < STORY_MIN_WORDS or sentences < STORY_MIN_SENTENCES:
                out.append(Finding(str(rel), f'gotcha entry is a bare fix '
                                             f'({words} words, {sentences} '
                                             f'{"sentence" if sentences == 1 else "sentences"}) '
                                             f'with no account of what failed'))
        return out

    # THE PRE-MIGRATION SHAPE, still validated -- and now also told to move.
    # Until 2026-09-28 this fallback judged an inline index in AGENTS.md and
    # said nothing else, so a consumer that never migrated passed green
    # forever while carrying the very catalogue the Rule says must not load
    # into the instructions file. The validation stays, so an unmigrated
    # consumer does not turn red the day this is vendored; the advisory is
    # printed on every run, and never fails it.
    print(GOTCHA_MIGRATE_ADVISORY.format(name=name))

    rest = text[m.end():]
    end = re.search(r'^#{1,4}\s', rest, re.M)
    section = rest[:end.start()] if end else rest
    # Strip HTML comments before splitting into entries. The old code
    # dropped only an entry that STARTED with `<!--`, which is not the
    # same thing: a multi-line comment holding a bulleted list -- exactly
    # what templates/AGENTS.md.loader.template uses to park the
    # placeholders an adopter fills in as they hit them -- had each of its
    # bullets parsed as a real gotcha entry and failed for having no
    # story. A comment is guidance to the person editing the file, not
    # content the file asserts.
    section = re.sub(r'<!--.*?-->', '', section, flags=re.S)
    entries, cur = [], []
    for line in section.splitlines():
        if re.match(r'^\s*[-*]\s+', line):
            if cur:
                entries.append('\n'.join(cur))
            cur = [line]
        elif cur and line.strip():
            cur.append(line)
        elif cur:
            entries.append('\n'.join(cur))
            cur = []
    if cur:
        entries.append('\n'.join(cur))
    entries = [e for e in entries if not e.strip().startswith('<!--')]
    if not entries:
        return [Finding(name, 'the gotchas section has no entries')]

    # Split or not? A majority of entries pointing into one GOTCHAS record
    # means this section is an index and the stories live there. Majority,
    # not all: a section mid-split, or one keeping a couple of entries
    # inline, is still an index and is still checkable.
    linked = [(e, GOTCHA_INDEX_LINK_RE.search(e)) for e in entries]
    targets = [mm.group(1) for _e, mm in linked if mm]
    record = collections.Counter(targets).most_common(1)[0][0] \
        if len(targets) * 2 > len(entries) else None

    out = []
    if record:
        by_anchor = _gotcha_record_entries(record)
        if by_anchor is None:
            return [Finding(name, f'the gotchas section is an index into '
                                  f'{record!r}, which is missing or holds no '
                                  f'anchored entries — every line in it leads '
                                  f'nowhere')]
        for e, mm in linked:
            first = re.sub(r'^\s*[-*]\s+', '', e.strip()).splitlines()[0]
            if not mm:
                out.append(Finding(name, f'gotcha index line links to no entry '
                                         f'in {record}, so its story is '
                                         f'unreachable: {first[:70]!r}'))
                continue
            entry = by_anchor.get(mm.group(2))
            if entry is None:
                out.append(Finding(name, f'gotcha index line points at '
                                         f'{record}#{mm.group(2)}, which does '
                                         f'not exist: {first[:70]!r}'))
                continue
            words = len(entry.split())
            sentences = len([s for s in re.split(r'(?<=[.!?])\s', entry)
                             if s.strip()])
            if words < STORY_MIN_WORDS or sentences < STORY_MIN_SENTENCES:
                out.append(Finding(record, f'gotcha entry is a bare fix '
                                           f'({words} words, {sentences} '
                                           f'{"sentence" if sentences == 1 else "sentences"}) '
                                           f'with no account of what failed: '
                                           f'{first[:70]!r}'))
        return out

    for e in entries:
        first = re.sub(r'^\s*[-*]\s+', '', e.strip()).splitlines()[0]
        words = len(e.split())
        sentences = len([s for s in re.split(r'(?<=[.!?])\s', e) if s.strip()])
        if words < STORY_MIN_WORDS or sentences < STORY_MIN_SENTENCES:
            out.append(Finding(name, f'gotcha entry is a bare fix '
                                     f'({words} words, {sentences} '
                                     f'{"sentence" if sentences == 1 else "sentences"}) '
                                     f'with no account of what failed: '
                                     f'{first[:70]!r}'))
    return out


SETUP_CMD_RE = re.compile(r'\b(pip3?|apt-get|apt|npm|brew|uv)\s+install\b')


@check('session-bootstrap', 'tree',
       'if the session instructions name a setup command, a session-start '
       'hook must run it',
       'whether the hook actually installs the right thing. It catches setup '
       'that lives only in prose a session has to remember to obey.')
def _session_bootstrap(ctx):
    name, text = _instructions_file()
    prose = re.sub(r'```.*?```', '', text, flags=re.S)
    # Quote the COMMAND and its line, not sixty characters of the line -- the
    # first version cut a markdown link in half and the message read as
    # gibberish to the session receiving it.
    hits = [(i, m.group(0)) for i, l in enumerate(prose.splitlines(), 1)
            for m in [SETUP_CMD_RE.search(l)] if m]
    if not hits:
        raise NotApplicable('the session instructions name no setup command, '
                            'so there is nothing a hook would have to run')
    hooks = list(ROOT.glob('.claude/hooks/session-start*')) + \
        list(ROOT.glob('.*/hooks/session-start*')) + \
        list(ROOT.glob('templates/harness/*/hooks/session-start*'))
    settings = ROOT / '.claude' / 'settings.json'
    declared = False
    if settings.exists():
        declared = 'SessionStart' in settings.read_text(errors='ignore')
    own_hook = [h for h in hooks if 'templates/' not in str(h.relative_to(ROOT))]
    if not own_hook or not declared:
        line, cmd = hits[0]
        return [Finding(f'{name}:{line}',
                        f'names a setup command (`{cmd}`) but this repo has '
                        + ('no session-start hook' if not own_hook else
                           'no SessionStart entry in .claude/settings.json')
                        + ' — setup that lives in memory is setup that '
                          'gets skipped')]
    return []


# A hook path that does not resolve is the single most expensive silent
# failure this project has measured, which is why this is an engine-property
# check rather than a catalogue practice — it holds in any repo the engine is
# vendored into, whether or not that repo resolves session-bootstrap.
_HOOK_TOKEN_RE = re.compile(r'\$\{?CLAUDE_PROJECT_DIR\}?/\S+')


def _declared_hook_targets(settings_path):
    """[(abs_path, raw_token, is_argv0)] for every hook command in a
    settings.json that names a file under $CLAUDE_PROJECT_DIR.

    `is_argv0` is tracked because it decides whether the file has to be
    executable: `$CLAUDE_PROJECT_DIR/.claude/hooks/x.sh` is exec'd directly
    and a missing +x makes it silently never run, while the same path as an
    argument to `python3` is read, not executed, and demanding +x there
    would be a finding nobody should act on."""
    try:
        payload = json.loads(settings_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        # A settings.json this file cannot parse is the harness's problem to
        # report, not this check's to guess at.
        return []
    hooks = payload.get('hooks')
    if not isinstance(hooks, dict):
        return []
    out = []
    for entries in hooks.values():
        for entry in entries if isinstance(entries, list) else []:
            for h in (entry.get('hooks') or []) if isinstance(entry, dict) else []:
                cmd = h.get('command') if isinstance(h, dict) else None
                if not isinstance(cmd, str):
                    continue
                for m in _HOOK_TOKEN_RE.finditer(cmd):
                    raw = m.group(0)
                    rel = raw.split('/', 1)[1] if '/' in raw else ''
                    if not rel:
                        continue
                    out.append((ROOT / rel, raw, cmd.strip().startswith(raw)))
    return out


@check('access-probe-is-wired', 'tree',
       'a tree that vendors tools/precedent_access_check.py also INVOKES it '
       'from its session-start wiring -- this repo\'s .claude/hooks/'
       'session-start.sh, or the harness-neutral tools/bootstrap.sh an '
       'adopter installs',
       'whether the hook the wiring lives in actually RUNS (that is '
       'declared-hooks-exist, and the session-rooted-one-directory-up case '
       'it names defeats both); whether the probe returns the right verdict '
       '(verify_harness\'s '
       'check_access_probe_separates_refusal_from_silence owns that); and a '
       'repo that deliberately wants no access probe, which has no way to '
       'say so yet and would have to drop the tool itself',
       practice_backed=False)
def _access_probe_is_wired(ctx):
    """A mechanism nobody invokes is a file, not a guarantee.

    WHY THIS EXISTS (practice: cite-the-incident). The probe itself was
    written to close a measured four-day, ~$100 block: a session built a
    seven-commit patch for a repo it could not push to, because
    session-text's "settle who merges before the work starts" is a sentence
    a busy session does not stop to read. Moving the question to session
    start is the whole fix -- so the ONE thing that must not rot quietly is
    the line that runs it. Delete that line and every symptom returns with
    nothing red anywhere.

    Deliberately tolerant about WHERE. This repo runs it from its own
    session-start hook; an adopter runs it from tools/bootstrap.sh, which is
    harness-neutral so codex and gemini-cli reach it too. Either satisfies
    this. A tree with the tool and no invocation anywhere does not.
    """
    tool = ctx.root / 'tools' / 'precedent_access_check.py'
    if not tool.exists():
        # A tree predating the tool is not in violation -- the engine is
        # vendored into older trees on purpose (practice: fail-gracefully).
        return []
    wirings = [
        pathlib.Path('.claude') / 'hooks' / 'session-start.sh',
        pathlib.Path('tools') / 'bootstrap.sh',
        pathlib.Path('templates') / 'bootstrap.sh',
    ]
    present, invoking = [], []
    for rel in wirings:
        f = ctx.root / rel
        if not f.exists():
            continue
        present.append(str(rel))
        try:
            text = f.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        # AN INVOCATION, NOT A MENTION, and the difference was measured
        # rather than reasoned about. The first version of this check tested
        # `'precedent_access_check.py' in text` and PASSED a tree whose
        # invocation had been replaced with a different script -- because the
        # surrounding `[ -f tools/precedent_access_check.py ]` guard still
        # named the file. A check that a broken tree passes is worse than no
        # check (practice: control-asserts-which-failure).
        if re.search(r'python3?\s+\S*precedent_access_check\.py', text):
            invoking.append(str(rel))
    if not present:
        # Nothing to wire it into. Not this check's business to invent one.
        return []
    if invoking:
        return []
    return [(str(tool.relative_to(ctx.root)), 0,
             'tools/precedent_access_check.py is vendored here but no '
             'session-start wiring invokes it, so no session is told which '
             'repos in force it can actually push to. Candidates present: '
             + ', '.join(present)
             + '. Add: python3 tools/precedent_access_check.py .')]


@check('declared-hooks-exist', 'tree',
       'every hook file a .claude/settings.json declares exists on disk, and '
       'is executable where the harness execs it directly',
       'a hook declared by an absolute or bare relative path (only '
       '$CLAUDE_PROJECT_DIR tokens are resolvable from here); a hook that '
       'exists, runs, and does the wrong thing; and a repo with working '
       'hooks that declares none at all, which is a different question and '
       'belongs to session-bootstrap. It does NOT read '
       'templates/harness/*/settings.json: those declare paths for the repo '
       'they are installed INTO, so resolving them against this tree would '
       'report a template as broken for being a template.',
       practice_backed=False,
       # Its whole subject is this repo's hook wiring and the hook
       # files themselves; nothing outside .claude/ changes its verdict.
       selects_on=('.claude/**',))
def _declared_hooks_exist(ctx):
    """A hook whose path does not exist is not an error anybody sees.

    WHY THIS EXISTS (practice: cite-the-incident). Twice, measurably. On
    2026-09-08 this repo's own hooks all pointed at
    $CLAUDE_PROJECT_DIR/.claude/hooks/... while the harness had rooted the
    session one directory above the repo, so every path resolved to nothing
    and the commit identity, the freshness guard, the path-trigger channel
    and .precedent/SESSION_PRACTICES.md were silently absent for a whole
    session. On 2026-09-09 the same class turned up from the other end: the
    individual practice source has a .claude/settings.json and no
    .claude/hooks/ directory at all, because it was bootstrapped before
    precedent_bootstrap_source.py installed hooks and nothing since has
    repaired it. Both cost real sessions, and in both the harness said
    nothing -- it treats an unresolvable hook command as a no-op.

    The check is deliberately narrow: it answers "does the file the config
    names actually exist here", which is the half a machine can settle."""
    settings = [p for p in (ROOT / '.claude').glob('settings*.json')
                if p.is_file()]
    if not settings:
        raise NotApplicable('this repo has no .claude/settings*.json, so it '
                            'declares no hooks that could fail to resolve')
    found = []
    for sp_ in settings:
        rel_settings = sp_.relative_to(ROOT)
        targets = _declared_hook_targets(sp_)
        for path, raw, is_argv0 in targets:
            if not path.exists():
                found.append(Finding(
                    str(rel_settings),
                    f'declares the hook `{raw}` but {path.relative_to(ROOT)} '
                    f'does not exist — the harness treats an unresolvable '
                    f'hook command as a no-op, so this guard is off and '
                    f'nothing says so'))
            elif is_argv0 and not os.access(path, os.X_OK):
                found.append(Finding(
                    str(rel_settings),
                    f'declares the hook `{raw}` and '
                    f'{path.relative_to(ROOT)} is not executable — it will '
                    f'silently never run'))
    return found


@check('fresh-before-write', 'tree',
       'the freshness guard is wired in this repo\'s .claude/settings.json: a '
       'SessionStart entry and a PreToolUse entry whose matcher takes Bash, '
       'each passing its mode and an explicit base branch, the SessionStart '
       'one not async',
       'what the guard DOES (verify_harness.py tests that at its source, '
       'tools/freshness-guard.sh, in every case the practice names); a repo '
       'with no .claude/settings.json, or one that declines the guard in '
       'precedent.json\'s declined_adapters; and whether the base branch it '
       'names is the right one',
       selects_on=('.claude/**', 'precedent.json'))
def _fresh_before_write(ctx):
    """Both halves of the freshness guard, wired the way the Rule says.

    WHY HERE (2026-10-13, Morgan: "Let's do #1"). The individual set kept
    its own check for this after the rule moved to universal, so the rule
    in force was checked nowhere -- and that copy predated the hook stubs,
    could not find the guard any more, and failed every repository it was
    pointed at. How the guard behaves is tested once, at its source, by
    verify_harness.py; what can still go wrong in one repository is its
    wiring, and that is all this reads. A refresh wires a missing entry on
    its own (precedent_vendor_engine.py's HOOK_WIRING), so a finding here is
    an entry somebody edited, between refreshes."""
    settings = ROOT / '.claude' / 'settings.json'
    if not settings.is_file():
        raise NotApplicable('no .claude/settings.json here, so nothing to wire')
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        cfg = {}
    if any(isinstance(e, dict) and pathlib.PurePosixPath(
            str(e.get('path', ''))).name == 'freshness-guard.sh'
           for e in (cfg.get('declined_adapters') or [])):
        raise NotApplicable('precedent.json declines freshness-guard.sh')
    try:
        hooks = json.loads(settings.read_text(encoding='utf-8')).get('hooks') or {}
    except (OSError, ValueError) as e:
        return [Finding('.claude/settings.json', f'does not parse: {e}')]

    def entries(event):
        for entry in hooks.get(event) or []:
            for hook in (entry.get('hooks') or []):
                cmd = hook.get('command', '')
                if 'freshness-guard.sh' in cmd:
                    yield entry, hook, cmd.split()

    found = []
    for event, mode in (('SessionStart', 'session-start'),
                        ('PreToolUse', 'pre-write')):
        got = [(e, h, argv) for e, h, argv in entries(event)
               if mode in argv]
        if not got:
            found.append(Finding(
                '.claude/settings.json',
                f'no {event} entry runs freshness-guard.sh {mode} -- that '
                f'half of the guard is off. The next Update Vendors wires it; '
                f'to keep it off, decline it in precedent.json\'s '
                f'declined_adapters with the reason'))
            continue
        for entry, hook, argv in got:
            after = argv[argv.index(mode) + 1:]
            if not after:
                found.append(Finding(
                    '.claude/settings.json',
                    f'the {event} entry passes no base branch after `{mode}` '
                    f'-- the Rule says it is explicit, never detected'))
            if event == 'SessionStart' and hook.get('async') is True:
                found.append(Finding(
                    '.claude/settings.json',
                    'the SessionStart entry is async, so the session can '
                    'read the checkout before the guard has fetched'))
            if event == 'PreToolUse' and 'Bash' not in (entry.get('matcher') or ''):
                found.append(Finding(
                    '.claude/settings.json',
                    f'the PreToolUse matcher {entry.get("matcher")!r} leaves '
                    f'out Bash -- a session editing through cat or sed in '
                    f'Bash would never meet the guard'))
    return found


# This repo dogfoods its own Claude Code template: these hooks under
# .claude/hooks/ carry no BestPractice-specific content, so the installed
# copy is meant to BE templates/harness/claude-code/hooks/<name>, verbatim.
# session-start.sh, stop-git-check.sh, stop-reply-check.sh and reply-gate.sh
# are deliberately NOT here -- each carries real repo-specific content
# (session-start.sh's own package list, stop-git-check.sh's and
# stop-reply-check.sh's own tool-path story) and is correctly expected to
# differ from its generic template counterpart.
@check('shipped-hook-carries-its-script', 'tree',
       "every tools/ script a shipped hook actually RUNS is in the engine "
       "file list for each kind that hook reaches -- so a repo receiving "
       "the hook also receives the thing it executes",
       "a script the hook reaches by a path this parser does not recognise "
       "(a variable, a computed path). It reads `tools/NAME.py` literals "
       "out of shell assignments and command positions and nothing "
       "cleverer, so a finding here is real and a clean run is not proof "
       "of completeness. It also says nothing about whether the script "
       "WORKS once delivered -- only that it is delivered.",
       practice_backed=False)
def _shipped_hook_carries_its_script(ctx):
    """A hook that lands without the tool it runs fails open, silently.

    THE INCIDENT (2026-09-21, the same day and the same mistake twice).
    The Markdown lint was removed from GitHub Actions because
    doc-lint-gate.sh replaced it. The first bug was that the hook lived
    outside the mirrored directory and could reach nobody;
    `wired-hooks-can-reach-a-consumer` now catches that.

    The SECOND bug survived that fix. doc_lint.py was in
    CONSUMER_ENGINE_FILES and not ENGINE_FILES, so a practice SET received
    the hook and not the linter. The hook's own
    `[[ -f "$script" ]] || exit 0` then fired on every commit -- failing
    open exactly as designed, gating nothing, saying nothing. Four sets had
    neither the CI check nor its replacement.

    Both bugs are the same shape: a mechanism that cannot do its job where
    it lands. The first check asks whether the hook can travel. This one
    asks whether what it RUNS can, which is the question that was still
    unasked after the first fix.

    WHY IT RUNS WHERE THE ENGINE IS AUTHORED. It reads HOOK_SOURCE_DIR
    against ENGINE_FILES and CONSUMER_ENGINE_FILES, all three of which
    exist only here.
    """
    import re as _re
    try:
        import precedent_vendor_engine as pve
    except ImportError:
        raise NotApplicable('precedent_vendor_engine.py did not import, so '
                            'the engine file lists cannot be read')
    hook_dir_rel = getattr(pve, 'HOOK_SOURCE_DIR', None)
    engine = getattr(pve, 'ENGINE_FILES', None)
    consumer = getattr(pve, 'CONSUMER_ENGINE_FILES', None)
    if not (hook_dir_rel and engine and consumer):
        raise NotApplicable('this engine predates the HOOK_SOURCE_DIR / '
                            'engine-file registries this check reads')
    hook_dir = ctx.root / hook_dir_rel
    if not hook_dir.is_dir():
        raise NotApplicable(
            f'{hook_dir_rel}/ does not exist here, so this repo does not '
            f'author the harness adapter and ships no hooks')
    engine, consumer = set(engine), set(consumer)

    # `script="$project_dir/tools/doc_lint.py"` and `python3 tools/x.py`
    # both count; a bare mention in a comment does not.
    ref = _re.compile(r'tools/([A-Za-z0-9_]+\.py)')
    findings = []
    hooks = sorted(hook_dir.glob('*.sh')) + sorted(hook_dir.glob('*.sh.template'))
    for hook in hooks:
        body = hook.read_text(encoding='utf-8', errors='replace')
        live = [l for l in body.splitlines() if not l.lstrip().startswith('#')]
        for script in sorted({m for l in live for m in ref.findall(l)}):
            missing = sorted(k for k, names in (('source', engine),
                                                ('consumer', consumer))
                             if script not in names)
            if missing:
                findings.append(Finding(
                    f'{hook_dir_rel}/{hook.name}',
                    f'runs tools/{script}, which is not in the engine file '
                    f'list for kind(s) {", ".join(missing)} -- a repo of '
                    f'that kind receives this hook and not the script it '
                    f'executes. The hook then fails open and gates '
                    f'nothing, which is the failure that looks exactly '
                    f'like success. Add it to ENGINE_FILES (both kinds) or '
                    f'CONSUMER_ENGINE_FILES (consumers only)'))
    return findings


@check('wired-hooks-can-reach-a-consumer', 'tree',
       "every hook this repo's own .claude/settings.json wires is present "
       "in the directory the vendoring engine mirrors "
       "(precedent_vendor_engine.HOOK_SOURCE_DIR), so a repo that installs "
       "the engine actually receives it",
       "whether the hook WORKS once delivered, and whether a consumer's "
       "own settings.json wires it -- only that the file can reach one at "
       "all. It also says nothing about hooks a consumer wires itself.",
       practice_backed=False)
def _wired_hooks_can_reach_a_consumer(ctx):
    """A hook wired here but absent from HOOK_SOURCE_DIR reaches nobody.

    THE INCIDENT (2026-09-21, and it is the worst shape this failure
    takes). The Markdown lint was removed from GitHub Actions that day on
    the argument that .claude/hooks/doc-lint-gate.sh replaced it -- a
    commit gate that refuses unlinted Markdown, strictly better than the
    CI check because it fires before the commit rather than after the
    push.

    The hook was written into this repo's own .claude/hooks/ and wired in
    this repo's own settings.json, and it was put in NEITHER the directory
    the engine mirrors NOR the shipped settings template. So a consuming
    repo taking the update lost the workflow and gained nothing. The
    replacement could not reach a single one of them.

    Found by a consuming repo's session that went looking for the hook
    after the vendor update, rather than by anything here. Every check in
    this suite passed the day it shipped, because every one of them looks
    at whether a file is correct and none asked whether it can travel.

    WHY IT RUNS WHERE THE ENGINE IS AUTHORED. It compares this repo's
    settings.json against HOOK_SOURCE_DIR, both of which exist only here.
    A consuming repo has the delivered result, not the source directory,
    so its own copy declines rather than passing vacuously.
    """
    import json as _json
    settings = ctx.root / '.claude' / 'settings.json'
    if not settings.is_file():
        raise NotApplicable(
            'no .claude/settings.json here, so nothing wires a hook whose '
            'shippability this could check')
    try:
        import precedent_vendor_engine as pve
    except ImportError:
        raise NotApplicable('precedent_vendor_engine.py did not import, so '
                            'HOOK_SOURCE_DIR cannot be read')
    hook_dir_rel = getattr(pve, 'HOOK_SOURCE_DIR', None)
    if not hook_dir_rel:
        raise NotApplicable('this engine declares no HOOK_SOURCE_DIR -- it '
                            'predates the registry this check reads')
    hook_dir = ctx.root / hook_dir_rel
    if not hook_dir.is_dir():
        raise NotApplicable(
            f'{hook_dir_rel}/ does not exist here, so this repo does not '
            f'author the harness adapter and has no hooks to ship')

    try:
        doc = _json.loads(settings.read_text(encoding='utf-8'))
    except Exception as e:
        return [Finding('.claude/settings.json',
                        f'does not parse as JSON ({e}), so which hooks it '
                        f'wires cannot be read')]

    # Every command string under every event, reduced to a basename. A
    # command carries arguments ("freshness-guard.sh pre-write main"), so
    # the script name is the first whitespace-delimited token's basename.
    wired = set()
    for _event, blocks in (doc.get('hooks') or {}).items():
        for block in blocks or ():
            for h in block.get('hooks') or ():
                cmd = (h.get('command') or '').strip()
                if not cmd:
                    continue
                first = cmd.split()[0]
                name = first.rsplit('/', 1)[-1]
                if name.endswith('.sh'):
                    wired.add(name)

    shipped = {p.name for p in hook_dir.glob('*.sh')}
    # A .sh.template instantiates to a .sh of the same stem -- shipped as a
    # template on purpose, so it counts as reachable.
    shipped |= {p.name[:-len('.template')]
                for p in hook_dir.glob('*.sh.template')}

    findings = []
    for name in sorted(wired - shipped):
        findings.append(Finding(
            '.claude/settings.json',
            f'wires {name}, which is not in {hook_dir_rel}/ -- the '
            f'directory the vendoring engine mirrors. This repo runs it; '
            f'no repo that installs the engine can receive it. Copy it '
            f'there (and add it to DOGFOODED_HOOKS_MATCH_TEMPLATE so the '
            f'two copies cannot drift), or, if it is deliberately local '
            f'to this repo, say so in its own header'))
    return findings


DOGFOODED_HOOKS_MATCH_TEMPLATE = (
    'commit-identity.sh',
    'doc-lint-gate.sh',
    'freshness-guard.sh',
    'precedent-paths.sh',
    'push-check-gate.sh',
    'reply-gate.sh',
    'seeded-prompt-gate.sh',
    'stop-git-check.sh',
    'stop-reply-check.sh',
    'wait-loop-gate.sh',
)


@check('dogfooded-hooks-match-template', 'tree',
       'each hook in DOGFOODED_HOOKS_MATCH_TEMPLATE is byte-identical '
       'between .claude/hooks/ and templates/harness/claude-code/hooks/',
       'a hook this repo deliberately customizes (session-start.sh, '
       'which carries real repo-specific content and is correctly not in '
       'the list; reply-gate.sh and the two stop hooks were listed here '
       'once, but they were drifted hand copies of the '
       'engine scripts, not customizations, and are stubs now); an engine '
       'hook stub left off the list; whether either copy is actually '
       'correct, only that the two agree',
       practice_backed=False,
       # Both sides of every pair it compares. Touch either copy of a
       # dogfooded hook and this runs, instead of waiting for its rotation
       # turn -- which is how the 2026-09-22 template drift got through.
       selects_on=('.claude/hooks/**', 'templates/harness/claude-code/hooks/**'))
def _dogfooded_hooks_match_template(ctx):
    """A fix landed in only one copy on 2026-09-15 (freshness-guard.sh's
    auto-reconcile feature, added to .claude/hooks/ alone) and nothing
    caught it: parallel-artifact-ledger watches the three SHIPPED adapters
    (claude-code/, codex/, gemini-cli/) against each other, and has no idea
    this repo's own installed .claude/hooks/ copy exists at all -- that
    relationship was simply unchecked. Four days later a real local commit
    was discarded mid-session by exactly the half of the drifted file the
    fix never reached
    (gotchas/gotcha-2026-09-20-freshness-guard-s-user-prompt-mode-hard-resets-a-mid-sess.md).

    Deliberately narrow and mechanical: byte equality, nothing editorial.
    Unlike parallel-artifact-ledger (which asks whether a change SHOULD
    transfer across three peer templates, a judgment call worth a dated
    row), the three files named here have no legitimate reason to differ
    at all, so equality is the whole check."""
    tmpl_dir = ROOT / 'templates' / 'harness' / 'claude-code' / 'hooks'
    live_dir = ROOT / '.claude' / 'hooks'
    if not tmpl_dir.is_dir() or not live_dir.is_dir():
        raise NotApplicable(f'this repo has no {live_dir.relative_to(ROOT)} '
                            f'or no {tmpl_dir.relative_to(ROOT)} -- nothing '
                            f'to compare')
    found = []
    for name in DOGFOODED_HOOKS_MATCH_TEMPLATE:
        live = live_dir / name
        tmpl = tmpl_dir / name
        live_there, tmpl_there = live.exists(), tmpl.exists()
        if not (live_there and tmpl_there):
            found.append(Finding(
                f'.claude/hooks/{name}',
                f'one side is missing (installed: {live_there}, template: '
                f'{tmpl_there}) -- either install the hook or drop it from '
                f'DOGFOODED_HOOKS_MATCH_TEMPLATE'))
            continue
        if live.read_bytes() != tmpl.read_bytes():
            found.append(Finding(
                f'.claude/hooks/{name}',
                f'differs from templates/harness/claude-code/hooks/{name} '
                f'-- a fix landed in only one copy. Diff them, work out '
                f'which side is current, and bring the other up to date'))
    return found


_PARALLEL_COLUMNS = ('codex', 'gemini-cli', 'grok-build')


def _claude_surface(root):
    """-> {mechanism name} every Claude-only mechanism this repo runs.

    Two sources, unioned on purpose. The hooks DIRECTORY catches a script
    that exists but nothing wires yet; the settings WIRING catches a hook
    wired out of somewhere else entirely. Either alone leaves a real hole:
    doc-lint-gate.sh spent a day in .claude/hooks/ reaching no consumer
    because only one of those two questions was ever asked of it.
    """
    names = set()
    hook_dir = root / '.claude' / 'hooks'
    if hook_dir.is_dir():
        names |= {p.name for p in hook_dir.glob('*.sh')}
    for sp in sorted((root / '.claude').glob('settings*.json')
                     if (root / '.claude').is_dir() else ()):
        try:
            doc = _json.loads(sp.read_text(encoding='utf-8'))
        except Exception:                                     # noqa: BLE001
            continue          # declared-hooks-exist owns the parse finding
        for _event, blocks in (doc.get('hooks') or {}).items():
            for block in blocks or ():
                for h in block.get('hooks') or ():
                    cmd = (h.get('command') or '').strip()
                    if cmd and cmd.split()[0].rsplit('/', 1)[-1].endswith('.sh'):
                        names.add(cmd.split()[0].rsplit('/', 1)[-1])
    return names


def _parallels_rows(text):
    """-> [(first_cell, [other_cells])] for every data row of the one table
    in PARALLELS.md. Header and separator rows are dropped by shape, not by
    position: a row whose cells are all dashes is a separator, and the row
    naming the columns is the one whose first cell is `Mechanism`."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith('|') or not line.endswith('|'):
            continue
        cells = [c.strip() for c in line[1:-1].split('|')]
        if len(cells) < 2:
            continue
        if all(set(c) <= set('-: ') for c in cells):
            continue
        if cells[0].lower().startswith('mechanism'):
            continue
        rows.append((cells[0], cells[1:]))
    return rows


@check('claude-only-surface-has-a-parallel', 'tree',
       'every hook in .claude/hooks/, every hook .claude/settings*.json '
       'wires, and every hook templates/harness/claude-code/hooks/ ships, is '
       'named in a row of templates/harness/PARALLELS.md, and '
       'every row of that table carries a non-empty verdict for each of '
       + ', '.join(_PARALLEL_COLUMNS),
       'whether a recorded verdict is still TRUE -- a `none because the '
       'harness has no such hook` written before that harness shipped one '
       'reads exactly like a current answer. Re-reading each cell against '
       'what the harness can do today is very-deep-check pass 1, and is '
       'the reason this check is deliberately shallow',
       practice_backed=False)
def _claude_only_surface_has_a_parallel(ctx):
    """Claude Code is the harness this repo is developed in, so a mechanism
    is built as a .claude/ hook and the other three adapters find out later
    or never. templates/harness/LEDGER.md does not close that: it is keyed
    by CHANGE, so a mechanism nobody has touched since it was written
    carries no statement about whether a parallel exists, and a hook that
    lives only in .claude/ has no ledger row at all.

    Asked for by Morgan, 2026-09-21 (strength: decided) -- "everything in
    .claude should have its parallel for the others" -- after three
    adapters were found at once with no Markdown gate and no replacement
    for the CI check it had retired. The first run of this check found the
    bigger one underneath that: templates/harness/README.md named
    tools/bootstrap.sh as the parallel of .claude/hooks/session-start.sh,
    and the script ran three of the hook's seven steps, so no non-Claude
    session had ever been shown .precedent/SESSION_PRACTICES.md."""
    claude_dir = ctx.root / '.claude'
    family = ctx.root / 'templates' / 'harness'
    if not claude_dir.is_dir() or not family.is_dir():
        raise NotApplicable(
            'this repo has no .claude/ or no templates/harness/ -- it does '
            'not author the harness-adapter family, so there is no '
            'Claude-only surface here for the other adapters to parallel. '
            'A repo with its own such surface still needs the answer; '
            'finding that surface is not something this check can do')
    # A hook the claude-code adapter SHIPS is a mechanism too, run here or
    # not: artifact-publish-gate.sh reaches every consumer and BestPractice
    # runs none of it, so it had no row, and this check refused adding one
    # as naming a hook that does not exist (2026-10-17, very deep check;
    # decision the session's, under Morgan's delegation of that day).
    surface = _claude_surface(ctx.root) | {
        p.name for p in (family / 'claude-code' / 'hooks').glob('*.sh')}
    if not surface:
        raise NotApplicable('.claude/ here wires and ships no hooks at all')
    path = family / 'PARALLELS.md'
    rel = 'templates/harness/PARALLELS.md'
    if not path.exists():
        return [Finding(rel,
                        'does not exist -- nothing records whether '
                        + ', '.join(_PARALLEL_COLUMNS) + ' have a parallel '
                        'for each of: ' + ', '.join(sorted(surface)))]
    text = path.read_text(encoding='utf-8', errors='ignore')
    rows = _parallels_rows(text)
    findings = []
    for name in sorted(surface):
        if not any(name in first for first, _rest in rows):
            findings.append(Finding(
                rel,
                f'has no row for {name}, which this repo runs as a '
                f'Claude-only mechanism. Add one, with a verdict for each '
                f'of {", ".join(_PARALLEL_COLUMNS)} -- a real parallel, or '
                f'`none` and what the person on that harness gets instead'))
    for first, rest in rows:
        if len(rest) < 1 + len(_PARALLEL_COLUMNS):
            findings.append(Finding(
                rel,
                f'the row for {first!r} has {len(rest) + 1} cells where the '
                f'table needs {2 + len(_PARALLEL_COLUMNS)} (mechanism, what '
                f'it does, then one per adapter) -- a missing cell renders '
                f'as a silent blank, which reads like "no gap here"'))
            continue
        blank = [col for col, cell in zip(_PARALLEL_COLUMNS, rest[1:])
                 if not cell or set(cell) <= set('-— ')]
        if blank:
            findings.append(Finding(
                rel,
                f'the row for {first!r} leaves {", ".join(blank)} empty. An '
                f'empty cell is not an answer: write the parallel, or '
                f'`none` and the reason'))
        # A row naming a hook this repo no longer has is bookkeeping left
        # behind by a deletion -- and it is worse than a missing row,
        # because it reads as coverage.
        import re as _re
        for tok in _re.findall(r'`([\w.-]+\.sh)`', first):
            if tok not in surface:
                findings.append(Finding(
                    rel,
                    f'names {tok}, which is neither in .claude/hooks/, '
                    f'wired by any .claude/settings*.json, nor shipped from '
                    f'templates/harness/claude-code/hooks/ -- a row left '
                    f'behind by a deleted hook reads as coverage. Drop it'))
    return findings


def _settings_hook_dirs():
    """-> [Path] every directory a .claude/settings*.json actually wires a
    hook out of, resolved against this repo.

    Only `$CLAUDE_PROJECT_DIR`-rooted commands are resolvable from here --
    the same limit declared-hooks-exist states for itself. A hook declared
    by an absolute or bare relative path names a directory this tree cannot
    resolve, so it simply is not swept: the cost of missing one is a hook
    that goes unchecked, where the cost of guessing wrong would be calling a
    working hook dead.
    """
    out = []
    claude = ROOT / '.claude'
    if not claude.is_dir():
        return out
    for sp in sorted(claude.glob('settings*.json')):
        try:
            raw = sp.read_text(encoding='utf-8')
        except OSError:                          # practice: fail-gracefully
            continue
        for m in re.finditer(
                r'\$\{?CLAUDE_PROJECT_DIR\}?/([\w./-]+\.sh)', raw):
            d = (ROOT / m.group(1)).parent
            if d not in out:
                out.append(d)
    return out


def _invocation_text(path, text):
    """-> the part of a caller file that could actually run a hook.

    A comment is prose, and so is a docstring: engine code that EXPLAINS
    `.claude/hooks/freshness-guard.sh` does not run it. Reading the whole
    file made every such mention a call, so a repo that declined the hook
    was told its decline was stale ("something does call it") by the
    engine's own commentary. Measured 2026-09-25 in a consuming repo on the
    engine at 077069e: freshness-guard.sh and stop-git-check.sh, both
    declined and wired nowhere, both reported, the "callers" being comments
    in precedent_materialize.py, precedent_vendor_engine.py and this file.

    So a Python caller contributes its string literals only, docstrings
    excluded, and not a `$CLAUDE_PROJECT_DIR`-rooted one either: in Python
    that is settings text being written for some settings.json
    (precedent_bootstrap_source.py writes a NEW set's), and a settings file
    that really wires a hook is read directly as its own caller. A shell
    caller loses its whole-line comments. Anything that does not parse is
    read whole, which is the old behaviour: over-counting a caller costs a
    missed orphan, never a working hook called dead."""
    if path.suffix == '.py':
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):        # practice: fail-gracefully
            return text
        docs = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if (isinstance(first, ast.Expr)
                        and isinstance(first.value, ast.Constant)
                        and isinstance(first.value.value, str)):
                    docs.add(id(first.value))
        return '\n'.join(
            n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docs
            and not re.match(r'\s*\$\{?CLAUDE_PROJECT_DIR\b', n.value))
    if path.suffix == '.json':
        return text
    return '\n'.join(line for line in text.splitlines()
                     if not line.lstrip().startswith('#'))


@check('hooks-on-disk-are-reachable', 'tree',
       'every hook file in .claude/hooks/ is reachable from something that '
       'could run it — a settings*.json entry, another hook, or an engine '
       'tool that invokes it by path',
       'a hook that IS named somewhere but by a caller that never fires, and '
       'a hook named only in prose: a document mentioning a filename is not '
       'an invocation, so documents are deliberately not searched. It says '
       'nothing about a repo with no .claude/hooks/ at all, which is '
       "session-bootstrap's question, nor about what a hook does once it "
       'runs. A hook the repo DECLINED on purpose is satisfied by its '
       "declared reason in precedent.json's declined_adapters, never by "
       'wiring it.',
       practice_backed=False,
       # Its whole subject is this repo's hook wiring and the hook
       # files themselves; nothing outside .claude/ changes its verdict.
       selects_on=('.claude/**',))
def _hooks_on_disk_are_reachable(ctx):
    """A hook nothing names is off, and from inside a session that looks
    exactly like a hook that is working.

    WHY THIS EXISTS (practice: cite-the-incident). The forward direction — a
    settings entry naming a file that is not there — is
    declared-hooks-exist above. This is the other end, and it was found in a
    real consuming repo: on 2026-09-14 an `Update Vendors` pass there found
    two hooks sitting in .claude/hooks/ with nothing naming them --
    freshness-guard.sh and commit-identity.sh, both written minutes earlier
    by precedent_refresh_sources.py --apply, which drops hook files in and
    deliberately will not edit a settings.json. Nothing failed, which is the
    whole problem: the session found them by listing the directory and
    reading settings.json against it, not because anything said so.

    TWO THINGS THIS INCIDENT IS NOT, corrected 2026-09-14 against the
    repo's own history after the first version of this docstring got both
    wrong (practice: no-invented-specifics -- a cited incident is a claim,
    and a rule argued from a false one cannot be judged). Neither orphan was
    the reply gate: that repo had never carried reply-gate.sh at all, tracked
    or untracked, so its replies were ungated by absence and this check would
    have reported nothing. And the exposure was minutes inside one session,
    not "as long as the files had been present" -- the same session wired
    both before it merged. The real cost is the one still worth citing: a
    tool that installs hook files but cannot wire them leaves orphans by
    design, and until this check nothing but a person reading the directory
    would ever say so.

    Reachability deliberately includes engine tools, not only settings.
    tools/precedent_resolve.py invokes
    .claude/hooks/precedent-individual-bootstrap.sh by path rather than
    through any settings entry, so a check that read settings alone would
    report this repo's own working bootstrap hook as dead — measured here
    before this check shipped, which is why the clause exists.

    DECLINING A HOOK IS A DECISION, and until 2026-09-14 there was no way
    to record one. A source declares its harness adapters and every
    consuming repo's sync writes them into .claude/hooks/; the sync will
    not edit that repo's settings.json, deliberately, so a repo that does
    not want a particular adapter has no way to end up wired. This check
    then reported a correct decision as an orphan, permanently, and the
    only way to clear it was to wire a hook the repo had decided against.
    Measured in a real consuming repo the same day: its AGENTS.md recorded
    declining freshness-guard.sh because its own bootstrap already fetches
    and fast-forwards, and prose is deliberately not searched here, so
    nothing could read it.

    So a repo may declare `declined_adapters` in its precedent.json, each
    entry a `path` and a `reason` — the same shape, and the same
    requirement, as `filename_separator_exempt` above. THE REASON IS WHAT
    SATISFIES IT. A decline with no reason is not a decision, it is a
    silenced check, and it is reported as one. Two further states are
    reported rather than silently accepted, because both mean the
    declaration has come loose from what is on disk: a decline naming a
    file that is not there (the adapter went, and the note outlived it),
    and a decline for a hook that something DOES call (the repo changed its
    mind and wired it, and the stale note now misdescribes the repo to the
    next reader)."""
    hooks_dir = ROOT / '.claude' / 'hooks'
    # A practice set created by precedent_bootstrap_source.py wires its hooks
    # out of a tracked `bootstrap/` instead, on purpose, so one copy exists
    # and nothing can drift from it -- and such a set has no .claude/hooks/
    # at all. Sweeping only the conventional directory declined as
    # NotApplicable there while five real hooks sat unchecked, which is the
    # blind spot this reads settings for. Measured 2026-09-14 against a real
    # individual set.
    hook_dirs = []
    if hooks_dir.is_dir():
        hook_dirs.append(hooks_dir)
    for d in _settings_hook_dirs():
        if d.is_dir() and d not in hook_dirs:
            hook_dirs.append(d)
    if not hook_dirs:
        raise NotApplicable('this repo has no .claude/hooks/ directory and no '
                            'settings*.json naming a hook anywhere else, so '
                            'no hook file here could be orphaned')
    hooks = []
    for d in hook_dirs:
        for p in sorted(d.iterdir()):
            # `.sh` only outside the conventional directory: a bootstrap/
            # holds settings and freshness snippets beside its hooks, and
            # calling those abandoned hooks would be noise.
            if not p.is_file() or p.name.startswith('.'):
                continue
            if d != hooks_dir and p.suffix != '.sh':
                continue
            hooks.append(p)
    if not hooks:
        raise NotApplicable('no hook files in ' +
                            ', '.join(str(d.relative_to(ROOT))
                                      for d in hook_dirs))
    # Everything that could plausibly RUN a hook. Prose is excluded on
    # purpose: naming a file in a document does not invoke it.
    callers = []
    caller_dirs = [(ROOT / '.claude', 'settings*.json'),
                   (ROOT / 'tools', '*.py')]
    caller_dirs.extend((d, '*') for d in hook_dirs)
    for d, pat in caller_dirs:
        if d.is_dir():
            callers.extend(p for p in d.glob(pat) if p.is_file())
    texts = []
    for c in callers:
        try:
            raw = c.read_text(encoding='utf-8', errors='ignore')
        except OSError:                          # practice: fail-gracefully
            continue
        texts.append((c, _invocation_text(c, raw)))
    # practice: code-cites-practice -- checkable-gets-checked. The declared
    # declines, read the same way filename_separator_exempt is: an entry
    # without a reason buys nothing.
    declined, reasonless = {}, []
    try:
        cfg = json.loads((ctx.root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):                # practice: fail-gracefully
        cfg = {}
    for e in cfg.get('declined_adapters') or []:
        if not isinstance(e, dict) or not e.get('path'):
            continue
        path = _strip_relative_prefix(str(e['path']))
        if str(e.get('reason') or '').strip():
            declined[path] = e['reason']
        else:
            reasonless.append(path)

    found = []
    for path in sorted(reasonless):
        found.append(Finding(
            'precedent.json',
            f'declines {path} with no reason. A decline carries the reason '
            'it was declined for, because the reason is the whole thing '
            'that separates a decision from a silenced check -- the next '
            'reader has to be able to disagree with it'))

    for hook in hooks:
        # A PATH reference, not a bare mention. Every real caller names a
        # hook the only way it can be run -- `hooks/<name>`, whether that is
        # `$CLAUDE_PROJECT_DIR/.claude/hooks/reply-gate.sh` in a settings
        # entry or `.claude/hooks/precedent-individual-bootstrap.sh` in
        # precedent_resolve.py. Matching the bare filename instead made this
        # check unfalsifiable: its own harness plant, which necessarily
        # writes the planted name into the test source, read as a caller and
        # the planted violation passed. Measured 2026-09-14, before it
        # shipped.
        # `hooks/<name>` for the conventional directory; `<dir>/<name>` for
        # a set wiring them out of bootstrap/ -- still a PATH reference, the
        # only form that can actually run one, never a bare filename.
        ref = (f'hooks/{hook.name}' if hook.parent == hooks_dir
               else f'{hook.parent.name}/{hook.name}')
        rel = str(hook.relative_to(ROOT))
        reachable = any(ref in t for c, t in texts if c != hook)
        if reachable:
            # A decline that no longer describes the repo. Reported, not
            # ignored: the note is what the next reader trusts, and one
            # saying "we deliberately do not run this" beside a hook that
            # runs is worse than no note at all.
            if rel in declined:
                found.append(Finding(
                    'precedent.json',
                    f'declines {rel}, and something does call it. The '
                    'decline is stale -- drop the entry, or unwire the '
                    'hook; leaving both says the opposite of what the repo '
                    'does'))
            continue
        if rel in declined:
            continue
        found.append(Finding(
            rel,
            f'sits in {hook.parent.relative_to(ROOT)}/ and nothing that '
            'could run it names it — '
            'no settings*.json entry, no other hook, no engine tool. An '
            'orphaned hook is off, and from inside a session that is '
            'indistinguishable from one that works. If that is deliberate, '
            "declare it in precedent.json's declined_adapters with the "
            'reason'))

    # A decline naming nothing on disk. The adapter went and the note
    # outlived it, which quietly exempts a path that may come back later.
    on_disk = {str(h.relative_to(ROOT)) for h in hooks}
    # A hook a repo kind gets from the engine's list is NOT vendored once it
    # is declined -- declining it is how a repo keeps a refresh from wiring
    # it (precedent_vendor_engine.py's HOOK_WIRING) -- so its absence is the
    # decline working, not the note outliving the file.
    try:
        import precedent_vendor_engine as _pve
        shipped_by_list = {f'.claude/hooks/{n}'
                           for entries in _pve.HOOK_WIRING.values()
                           for _e, _m, n, _a in entries}
    except Exception:                            # practice: fail-gracefully
        shipped_by_list = set()
    for path in sorted(set(declined) - on_disk - shipped_by_list):
        found.append(Finding(
            'precedent.json',
            f'declines {path}, and no such file is here. Either the adapter '
            'went and this note outlived it, or the path is wrong -- both '
            'leave a standing exemption for something nobody can see'))
    return found


_SOURCE_CLONE_RE = re.compile(
    r'precedent_source_bootstrap\.py\b[^\n]*--(?:sources|teams)-from\b')
_SCRIPT_PATH_RE = re.compile(r'((?:[\w.-]+/)*[\w.-]+\.sh)\b')
# `$CLAUDE_PROJECT_DIR/`, `${CLAUDE_PROJECT_DIR:-.}/`, `$P/`: the repo root,
# however a caller spells it. Dropped before matching, or the variable's own
# name reads as the first path segment.
_ROOT_VAR_RE = re.compile(r'\$\{[^}]*\}/|\$\w+/')


def _script_paths(text):
    return _SCRIPT_PATH_RE.findall(_ROOT_VAR_RE.sub('', text))


_HOOK_STUB_MARKER = "PRECEDENT HOOK STUB"


def _session_start_scripts():
    """-> [Path] every script in this repo that runs at session start: each
    one a settings*.json SessionStart entry names, and each script those name
    by path, followed through (session-start.sh execs tools/bootstrap.sh).

    With no SessionStart entry anywhere, the harness-neutral
    tools/bootstrap.sh stands in: on a harness with no session hook the
    instructions file is what tells the agent to run it."""
    roots = []
    claude = ROOT / '.claude'
    for sp in sorted(claude.glob('settings*.json')) if claude.is_dir() else []:
        try:
            hooks = json.loads(sp.read_text(encoding='utf-8')).get('hooks')
        except (OSError, ValueError):            # practice: fail-gracefully
            continue
        entries = hooks.get('SessionStart') if isinstance(hooks, dict) else None
        for entry in entries if isinstance(entries, list) else []:
            for h in (entry.get('hooks') or []) if isinstance(entry, dict) else []:
                cmd = h.get('command') if isinstance(h, dict) else None
                if isinstance(cmd, str):
                    roots.extend(_script_paths(cmd))
    # joinpath, not the plain slash spelling: a practice set has no
    # bootstrap.sh, and vendored-engine-file-refs-resolve reads that spelling
    # as a companion the engine must ship.
    if not roots and (ROOT / 'tools').joinpath('bootstrap.sh').is_file():
        roots = ['tools/bootstrap.sh']
    seen, queue = [], list(roots)
    while queue:
        rel = _strip_relative_prefix(queue.pop(0))
        p = ROOT / rel
        if p in seen or not p.is_file():
            continue
        seen.append(p)
        try:
            raw = p.read_text(encoding='utf-8', errors='ignore')
            text = _invocation_text(p, raw)
        except OSError:                          # practice: fail-gracefully
            continue
        queue.extend(_script_paths(text))
        # Since 2026-10-07 every .claude/hooks/ script is the permanent
        # pointer stub, which runs tools/<its own name>. It names that script
        # only through $0, so follow it here the way the stub does when it
        # runs -- else every step that moved into tools/ (the session-start
        # clone of declared sources, found that day) reads as missing.
        if _HOOK_STUB_MARKER in raw:
            queue.append(f'tools/{p.name}')
    return seen


@check('declared-sources-are-cloned', 'tree',
       'a repo that declares a shared (or universal) practice source at a '
       'path outside itself wires a session-start step that clones it -- '
       'tools/precedent_source_bootstrap.py --sources-from, reached from a '
       'SessionStart hook or tools/bootstrap.sh',
       'whether that step succeeds: no credential in the environment, or a '
       'set the credential cannot read, still leaves the set missing, and '
       'the tool itself says so at session start. It reads comment-stripped '
       'script text, so a step behind a condition that never holds still '
       'counts. A source declared inside the repo (a vendored copy) needs no '
       'clone and is not asked about.',
       practice_backed=False,
       selects_on=('.claude/**', 'bootstrap/**', 'tools/bootstrap.sh',
                   'precedent.json'))
def _declared_sources_are_cloned(ctx):
    """A declared set that nothing clones is missing from every fresh
    container, and nothing says so.

    WHY THIS EXISTS (practice: cite-the-incident). Until 2026-09-26 the only
    session-start code that cloned declared sources was
    precedent-universal-catalogue.sh, the hook for practice SETS, and
    spec/MIGRATING_EXISTING_INSTALLS.md tells every consumer to decline it.
    templates/bootstrap.sh, which every consumer does run, never had the
    step. A consumer that declared a shared set on purpose found it missing
    from every fresh container, and precedent_sync_views.py --check reported
    36 differences in its loader block that were really one absent
    directory. Every check here passed throughout."""
    try:
        cfg = json.loads((ctx.root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('no readable precedent.json, so no declared sources')
    here = ctx.root.resolve()
    outside = []
    for src in cfg.get('sources') or []:
        if not isinstance(src, dict):
            continue
        if _declared_level(src) not in ('shared', 'universal'):
            continue
        rel = str(src.get('path') or '').strip()
        if not rel:
            continue
        p = (ctx.root / rel).resolve()
        # Same test as precedent_source_bootstrap._declared_inside: the repo
        # itself, or a vendored copy inside it, is never cloned.
        vendored = (p == here or (here in p.parents and p.exists()
                                  and not (p / '.git').exists()))
        if not vendored:
            outside.append(str(src.get('name') or rel))
    if not outside:
        raise NotApplicable('precedent.json declares no shared or universal '
                            'source that is not this repo or vendored inside '
                            'it, so nothing needs cloning at session start')
    scripts = _session_start_scripts()
    wired = None
    for s in scripts:
        try:
            text = _invocation_text(s, s.read_text(encoding='utf-8',
                                                   errors='ignore'))
        except OSError:                          # practice: fail-gracefully
            continue
        if _SOURCE_CLONE_RE.search(text):
            wired = s
            break
    # practice: checks-carry-a-declared-decline. A repo that puts its sets
    # on disk some other way says so, with the reason, in
    # precedent.json's `source_clone_elsewhere`.
    declined = cfg.get('source_clone_elsewhere')
    if declined is not None:
        if not str(declined).strip():
            return [Finding('precedent.json', 'source_clone_elsewhere is set '
                            'with no reason. The reason is what makes it a '
                            'decision rather than a silenced check')]
        if wired is not None:
            return [Finding('precedent.json', 'source_clone_elsewhere says '
                            'declared sources are cloned some other way, but '
                            f'{wired.relative_to(ROOT)} clones them at session '
                            'start. Drop the stale declaration')]
        return []
    if wired is not None:
        return []
    looked = (', '.join(str(s.relative_to(ROOT)) for s in scripts)
              or 'no session-start script at all')
    return [Finding(
        'precedent.json',
        f'declares {", ".join(outside)} outside this repo, and no '
        f'session-start step clones them (looked in: {looked}). A fresh '
        f'container will not have them, so their practices are not in force '
        f'and the loader block reads as drifted. The clone step is in '
        f'templates/bootstrap.sh: take Update Vendors, or '
        f'add its "Clone every shared practice set" block to tools/bootstrap.sh')]



@check('new-hook-joins-the-registry', 'tree',
       'every hook script this repo ships (templates/harness/claude-code/'
       'hooks/*.sh) is on a repo kind\'s list in precedent_vendor_engine.py\'s '
       'HOOK_WIRING, or in HOOKS_NO_KIND with the reason no kind gets it; '
       'nothing is listed that is not shipped; each shipped stub\'s script is '
       'in tools/ and HOOK_SCRIPT_FILES; every tools/hook_wiring.json entry '
       'names a script in HOOK_SCRIPT_FILES at an event the fixed '
       'precedent-hooks.sh entry covers; and each kind\'s template -- '
       'the consumer settings.json and the set payload '
       'precedent_bootstrap_source.py writes -- wires exactly its list',
       'whether a hook is on the RIGHT kind\'s list: that is a judgment this '
       'cannot make, only one it forces somebody to write down. Blind to '
       'every harness but Claude Code, and to a repo that ships no hook '
       'templates at all, which is every repo except the engine\'s own.')
def _new_hook_joins_the_registry(ctx):
    """A hook nobody put on a list reaches nobody -- the gap
    todo-2026-09-21-a-new-hook-cannot-reach-an-installed-consumer.md filed.

    A refresh now wires, into every installed repo, the hooks its kind's
    list names (HOOK_WIRING). That only helps a hook that IS on a list, so
    the list is the single place this can go wrong again: a new script
    dropped into the hooks directory and wired into one template by hand
    reaches fresh installs and no existing repo, which is the original bug
    with one more step in it. The 2026-09-25 sweep that built the list
    found exactly that twice over -- commit-identity-once.sh, wired here
    since 2026-09-22 and in no template, and seeded-prompt-gate.sh, in the
    consumer template and never in a set's."""
    root = ctx.root
    hooks_dir = root / 'templates' / 'harness' / 'claude-code' / 'hooks'
    if not hooks_dir.is_dir():
        raise NotApplicable('this repo ships no Claude Code hook templates, '
                            'so it has no hook list to keep')
    try:
        import precedent_vendor_engine as pve
        import precedent_bootstrap_source as pbs
    except Exception as e:                       # practice: fail-gracefully
        raise NotApplicable(f'could not load the hook lists: {e}')
    rel_dir = str(hooks_dir.relative_to(root))
    shipped = {p.name for p in hooks_dir.glob('*.sh')}
    listed = {n for entries in pve.HOOK_WIRING.values()
              for _e, _m, n, _a in entries}
    no_kind = dict(pve.HOOKS_NO_KIND)
    found = []
    for n in sorted(shipped - listed - set(no_kind)):
        found.append(Finding(
            f'{rel_dir}/{n}',
            'ships and is on no repo kind\'s list. Add it to HOOK_WIRING for '
            'each kind that should run it (and to that kind\'s template), or '
            'to HOOKS_NO_KIND with the reason -- otherwise no installed repo '
            'ever receives it'))
    for n in sorted((listed | set(no_kind)) - shipped):
        found.append(Finding(
            'tools/precedent_vendor_engine.py',
            f'lists {n}, which {rel_dir}/ does not ship'))
    for n in sorted(listed & set(no_kind)):
        found.append(Finding(
            'tools/precedent_vendor_engine.py',
            f'{n} is on a kind\'s list AND in HOOKS_NO_KIND -- say which'))
    for n, why in sorted(no_kind.items()):
        if not str(why or '').strip():
            found.append(Finding(
                'tools/precedent_vendor_engine.py',
                f'HOOKS_NO_KIND names {n} with no reason'))

    # Since 2026-10-07 a new hook is listed in tools/hook_wiring.json and run
    # through the fixed precedent-hooks.sh entries; its script sits in
    # tools/ and ships through HOOK_SCRIPT_FILES, like every stub's script.
    scripts = set(getattr(pve, 'HOOK_SCRIPT_FILES', ()))
    for n in sorted(scripts):
        if not (root / 'tools' / n).is_file():
            found.append(Finding('tools/precedent_vendor_engine.py',
                                 f'HOOK_SCRIPT_FILES names {n}, which tools/ '
                                 f'does not have'))
    for n in sorted(shipped - scripts) if scripts else []:
        found.append(Finding(f'{rel_dir}/{n}',
                             f'is a stub whose script tools/{n} is not in '
                             f'HOOK_SCRIPT_FILES, so no repo receives it'))
    wiring_file = root / 'tools' / 'hook_wiring.json'
    if wiring_file.is_file():
        try:
            later = json.loads(wiring_file.read_text(encoding='utf-8'))
        except ValueError as e:
            later = {}
            found.append(Finding('tools/hook_wiring.json', f'does not parse: {e}'))
        events = set(getattr(pve, 'DISPATCH_EVENTS', ()))
        for kind, rows in (later or {}).items():
            if kind.startswith('_'):
                continue
            if kind not in pve.HOOK_WIRING:
                found.append(Finding('tools/hook_wiring.json',
                                     f'lists a kind {kind!r} the engine does not know'))
                continue
            for r in rows or []:
                sc = str((r or {}).get('script') or '')
                if sc not in scripts:
                    found.append(Finding('tools/hook_wiring.json',
                                         f'{kind}: {sc or "an entry"} is not in '
                                         f'HOOK_SCRIPT_FILES, so it never ships'))
                if events and (r or {}).get('event') not in events:
                    found.append(Finding('tools/hook_wiring.json',
                                         f'{kind}: {sc} runs at '
                                         f'{(r or {}).get("event")!r}, which no '
                                         f'fixed precedent-hooks.sh entry covers'))

    def _wiring(settings_path):
        data = json.loads(settings_path.read_text(encoding='utf-8'))
        out = set()
        for event, groups in (data.get('hooks') or {}).items():
            for g in groups:
                for h in g.get('hooks', []):
                    parts = str(h.get('command') or '').split()
                    if not parts:
                        continue
                    name = parts[0].rsplit('/', 1)[-1]
                    out.add((event, g.get('matcher'), name,
                             parts[1] if len(parts) > 1 else None))
        return out

    def _declared(kind):
        return {(e, m, n, a.split()[0] if a else None)
                for e, m, n, a in pve.HOOK_WIRING[kind]}

    def _compare(kind, where, actual):
        want = _declared(kind)
        for e, m, n, mode in sorted(want - actual, key=str):
            found.append(Finding(where, (
                f'does not wire {n}{" " + mode if mode else ""} at {e}'
                f'{" (" + m + ")" if m else ""}, which HOOK_WIRING gives '
                f'the {kind} kind -- a fresh {kind} would start without '
                f'it')))
        for e, m, n, mode in sorted(actual - want, key=str):
            found.append(Finding(where, (
                f'wires {n}{" " + mode if mode else ""} at {e}'
                f'{" (" + m + ")" if m else ""}, which is not on '
                f'HOOK_WIRING\'s {kind} list -- an installed {kind} would '
                f'never receive it')))

    consumer_tpl = root / 'templates' / 'harness' / 'claude-code' / 'settings.json'
    if consumer_tpl.is_file():
        _compare('consumer', str(consumer_tpl.relative_to(root)),
                 _wiring(consumer_tpl))
    import shutil, tempfile
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='precedent-hook-registry-'))
    try:
        pbs._install_session_hooks(tmp, 'main')
        actual = {w for w in _wiring(tmp / '.claude' / 'settings.json')
                  if w[2] != pbs.INDIVIDUAL_SOURCE_HOOK}
        _compare('source', 'tools/precedent_bootstrap_source.py '
                 '(_install_session_hooks)', actual)
    except Exception as e:                       # practice: fail-gracefully
        found.append(Unverified('tools/precedent_bootstrap_source.py',
                                f'could not build a set\'s settings to '
                                f'compare: {e}'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return found

@check('repo-name-compare-via-helper', 'tree',
       'no Python file in tools/ compares, looks up or case-folds a '
       'repository name, URL or origin by itself -- with ==, !=, in, or '
       '.lower() -- instead of through tools/precedent_repo_id.py, where '
       'capitalization never decides whether two names are one repository',
       'a variable whose name does not say it holds a repository (`u`, '
       '`url`, `a`): the check reads names, not values. A comparison it '
       'flags wrongly takes `# repo-name-compare: ok -- <why>` on its line.',
       practice_backed=False, selects_on=('tools/*.py',))
def _repo_name_compare_via_helper(ctx):
    """Morgan, 2026-10-31 (strength: decided): "in any way the repo names
    are used, the capitalization should never matter". Four earlier fixes
    each mended one tool's letter-for-letter comparison (a56ef8cb,
    561a37f0, a78d30dc, 8e938154), and the next tool brought the shape
    back: the freshness check's `origin == repo_url` read a lowercase
    add_repo clone of a capitalized source as NOT VERIFIED. This check is
    what stops the next one (practice: upstream-fix; practice:
    engine-plus-host-shims)."""
    import precedent_repo_id as rid
    out = []
    for f in _tools_py(ROOT / 'tools'):
        if f.name in ('precedent_repo_id.py', 'verify_harness.py') \
                or f.name.startswith('test_'):
            continue
        for line, src in rid.raw_comparisons(f):
            out.append(Finding(
                f'tools/{f.name}:{line}',
                f'compares or case-folds a repository name by itself: {src}. '
                f'Use precedent_repo_id.same_repo / repo_key / find_repo, so '
                f'two spellings of one repository are one repository'))
    return out


@check('declared-repo-spelling', 'tree',
       'every copy manifest (process/manifest_<name>.json) records its '
       'source\'s repository in the spelling precedent.json declares for '
       'it, not a second spelling of the same repository',
       'whether the declaration itself is GitHub\'s spelling: no network is '
       'asked. A declaration typed wrong is fixed in precedent.json, and '
       'flows out from there.',
       practice_backed=False,
       selects_on=('precedent.json', 'process/manifest_*.json'))
def _declared_repo_spelling(ctx):
    """Morgan, 2026-10-31 (strength: decided): wherever a repository is
    named internally, use "the same capitalization as is used in the
    official name of the repo". checkin.py record used to copy a clone's
    origin into the manifest, and add_repo hands out lowercase clone URLs,
    so a consumer's manifests spelled two declared sources in lowercase
    while precedent.json spelled them as GitHub does. Update Vendors now
    writes the declared spelling back on its next run; this check says so
    until it has (practice: upstream-fix)."""
    import precedent_repo_id as rid
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('this repo has no readable precedent.json')
    out = []
    for e in cfg.get('sources') or [] if isinstance(cfg, dict) else []:
        if not isinstance(e, dict) or not e.get('repo') or not e.get('name'):
            continue
        mp = ROOT / 'process' / f'manifest_{e["name"]}.json'
        try:
            rec = (json.loads(mp.read_text(encoding='utf-8')).get('upstream')
                   or {}).get('repo')
        except (OSError, ValueError, AttributeError):
            continue
        # A name-only declaration ("repo": "some-set") is a spelling, never
        # an address: the manifest's full URL is right, and telling a session
        # to replace it with the bare name broke the freshness check for
        # that set (2026-11-15 to 2026-11-28, in a consumer).
        want = rid.declared_spelling(rec, declared=[str(e['repo']).strip()]) \
            if rec else ''
        if rec and rid.same_repo(rec, want) and rec != want:  # repo-name-compare: ok -- the spelling itself is the question
            out.append(Finding(
                f'process/manifest_{e["name"]}.json',
                f'records {rec}, and precedent.json declares the same '
                f'repository as {want}. Update Vendors writes the declared '
                f'spelling back on its next run'))
    return out


@check('no-hardcoded-git-identity', 'tree',
       'a tracked .claude/settings.json never names a person\'s '
       'GIT_AUTHOR_NAME or GIT_AUTHOR_EMAIL in its env block -- '
       'commit-identity.sh is installed to resolve that per session, per '
       'person, without ever writing a name or an address into a tracked '
       'file, and a literal value there overrides its resolution for every '
       'session and every collaborator who ever loads this file, not only '
       'the one who wrote it',
       'a repo that really is somebody\'s OWN individual practice source, '
       'where self-declaring is correct by design (commit-identity.sh rung '
       '2: a root identity.json means this repo IS that source) -- '
       'detected here by the presence of a root identity.json, not by '
       'checking that its values agree with it, which is a heavier, '
       'more specific job than an engine property check should take on. '
       'Also blind to .claude/settings.local.json, which is untracked and '
       'per-machine by design and is exactly where a personal override '
       'belongs.',
       practice_backed=False)
def _no_hardcoded_git_identity(ctx):
    """GIT_AUTHOR_NAME/GIT_AUTHOR_EMAIL outrank `git config user.*`, so a
    literal value in a TRACKED settings.json silently overrides
    commit-identity.sh's per-person resolution for everyone who ever loads
    this file -- a misattribution bug, not a privacy leak, and one that
    fires whether the repo is public or private.

    Written 2026-09-17 after a report claimed BestPractice's own shipped
    Claude Code adapter template had exactly this pattern. Checked, not
    assumed: this repo's templates/harness/claude-code/settings.json has
    never carried GIT_AUTHOR_NAME or GIT_AUTHOR_EMAIL, in its full git
    history, on any branch. This check exists for the repo that introduces
    the pattern anyway -- by hand, or by copying it from an individual
    practice source's own settings.json without reading why that one is
    self-declared on purpose -- since nothing else here would say so, and
    it reaches an already-installed repo through the ordinary vendoring of
    tools/, unlike a fix to settings.json itself (vendor-update-runbook.md
    step 3: settings.json is never touched by an update).

    Deliberately narrow: it does not verify the hardcoded value against
    identity.json's own value. That drift check is a heavier, more
    specific job -- the engine's tools/check_commit_author.py already does
    it for the one repo where self-declaring is correct -- and
    promoting it into this shared engine is a bigger step than this check
    takes on."""
    settings = ROOT / '.claude' / 'settings.json'
    if not settings.is_file():
        raise NotApplicable('this repo has no tracked .claude/settings.json')
    try:
        payload = json.loads(settings.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        # Used to return clean, on the theory that the harness reports it.
        # Nothing did: a broken settings.json passed this check silently,
        # and it is the one state in which this check cannot say whether
        # an identity is hardcoded at all (very deep check, 2026-09-28).
        return [Finding(str(settings.relative_to(ROOT)),
                        f'could not be read as JSON ({e}) -- so whether it '
                        f'hardcodes GIT_AUTHOR_NAME or GIT_AUTHOR_EMAIL '
                        f'cannot be checked, and a harness that cannot parse '
                        f'it runs none of the hooks it wires either')]
    if not isinstance(payload, dict):
        return [Finding(str(settings.relative_to(ROOT)),
                        f'is JSON but not an object (it is a '
                        f'{type(payload).__name__}), so it has no env block '
                        f'or hooks a harness could read')]
    env = payload.get('env')
    if not isinstance(env, dict):
        return []
    named = [k for k in ('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL') if env.get(k)]
    if not named:
        return []
    if (ROOT / 'identity.json').is_file():
        # This repo declares itself as somebody's individual practice
        # source (commit-identity.sh rung 2) -- self-declaring here is the
        # documented, correct case, not the bug this check is for.
        return []
    return [Finding(
        str(settings.relative_to(ROOT)),
        f'hardcodes {" and ".join(named)} in its tracked env block. '
        'commit-identity.sh is installed here to resolve that per person, '
        'per session, without ever writing a name or an address into a '
        'tracked file -- a literal value here overrides that resolution '
        'for every session and every collaborator who ever loads this '
        'file, silently, because GIT_AUTHOR_* outranks `git config '
        'user.*`. Move it to .claude/settings.local.json (untracked, '
        'per-machine) if it is a personal override, drop it and let '
        'commit-identity.sh resolve it if not, or add a root identity.json '
        'if this repo really is somebody\'s individual practice source.')]


@check('workflow-yaml-github-can-parse', 'tree',
       'no GitHub Actions workflow file, and no workflow template this repo '
       'ships, uses a YAML merge key (`<<: *name`) -- GitHub\'s own '
       'workflow parser rejects it, and a workflow it refuses to parse '
       'does not fail, it never runs. Plain anchors and aliases are fine: '
       'GitHub supports them (as of 2025-09-18)',
       'everything else GitHub\'s parser is stricter about than PyYAML is. '
       'This tests the one divergence known to cost a workflow; it is not a '
       'reimplementation of GitHub\'s schema, and a file that clears it can '
       'still be rejected for another reason. Also blind to a workflow '
       'PyYAML itself cannot parse -- that is parse_check.py\'s finding, '
       'not this one\'s.',
       practice_backed=False)
def _workflow_yaml_github_can_parse(ctx):
    """A YAML merge key (`<<: *name`, extending a mapping with an aliased
    one) is YAML 1.1, and PyYAML resolves it without complaint. GitHub
    Actions does not support it in workflow files.

    THE HISTORY. This check was written on 2026-09-21 to refuse every anchor
    and alias (gotcha-2026-09-21-github-actions-rejects-yaml-anchors-python-
    accepts), on the belief that GitHub rejects them. It had supported plain
    anchors and aliases since 2025-09-18 (GitHub changelog, "Actions: YAML
    anchors and non-public workflow templates"); the session that met the
    anchor expanded it before pushing, so the rejection was assumed, never
    observed. A very deep check found that on 2026-09-28 and narrowed this
    to the merge key, which that same changelog says is still unsupported.

    WHAT MAKES IT WORTH A CHECK RATHER THAN A NOTE. The failure is not a red
    run. GitHub refuses the file, so the workflow does not appear at all,
    and the branch reads as having no CI rather than broken CI. Every local
    verification this project teaches passes it.

    Detected through PyYAML's token stream -- a plain `<<` scalar in key
    position -- rather than by matching `<<` in the text: a workflow's run
    steps are full of heredocs (`cat <<EOF`), and a detector that cried wolf
    on those is one nobody would run twice."""
    import re as _re
    try:
        import yaml
    except ImportError:
        yaml = None
    targets = []
    wf = ctx.root / '.github' / 'workflows'
    if wf.is_dir():
        targets += sorted(x for x in wf.iterdir()
                          if x.suffix in ('.yml', '.yaml'))
    tmpl = ctx.root / 'templates' / 'github-actions'
    if tmpl.is_dir():
        # The templates ship INTO other repos' .github/workflows/, so a
        # merge key here is the same defect with a blast radius.
        targets += sorted(x for x in tmpl.iterdir() if x.is_file())
    if not targets:
        raise NotApplicable('no .github/workflows/ and no '
                            'templates/github-actions/ here -- this repo '
                            'neither runs nor ships a workflow file')
    # THE FALLBACK IS NOT A CONVENIENCE, IT IS THE POINT. CI does not
    # install PyYAML, and the first version of this check skipped there and
    # failed its own planted case on its first run (practice: upstream-fix).
    # So: the token stream where PyYAML exists, and where it does not, a
    # STRUCTURAL match that only accepts `<<:` where YAML would read it as a
    # key. `cat <<EOF` in a run step matches neither.
    structural = _re.compile(r'^\s*(?:-\s+)?<<\s*:')
    findings = []
    for path in targets:
        try:
            text = path.read_text(encoding='utf-8')
        except OSError:
            continue
        how = 'PyYAML token stream'
        if yaml is not None:
            try:
                hits, prev = set(), None
                for tok in yaml.scan(text):
                    if (isinstance(prev, yaml.KeyToken)
                            and isinstance(tok, yaml.ScalarToken)
                            and tok.plain and tok.value == '<<'):
                        hits.add(tok.start_mark.line + 1)
                    prev = tok
            except yaml.YAMLError:
                # Unparseable is parse_check.py's finding. A template
                # carrying substitution placeholders may land here too.
                continue
            hits = sorted(hits)
        else:
            how = 'structural match (no PyYAML here)'
            hits = sorted(i for i, line in enumerate(text.splitlines(), 1)
                          if structural.match(line))
        if hits:
            findings.append(Finding(
                str(path.relative_to(ctx.root)),
                f'uses a YAML merge key (`<<:`) at line'
                f'{"s" if len(hits) > 1 else ""} '
                f'{", ".join(str(h) for h in hits)} ({how}). PyYAML '
                f'resolves it; GitHub Actions rejects the file outright, and '
                f'a workflow GitHub refuses to parse does not show up as a '
                f'failing run -- it does not run at all, so the branch looks '
                f'like it has no CI rather than broken CI. Write the merged '
                f'keys out literally; a plain `*alias` is fine.'))
    return findings


@check('engine-plus-host-shims', 'tree',
       'no file outside the vendored tree duplicates a run of lines from '
       'inside it — that is a fork, not a shim',
       'a fork that was reworded as it was copied. It catches the verbatim '
       'copy, which is the one that silently drifts -- except where '
       'tools/ENGINE_MANIFEST.json records the copy, in which case it '
       'cannot drift silently and is not this check\'s business.')
def _engine_plus_host_shims(ctx):
    vendored = ROOT / 'process' / 'upstream'
    if not vendored.is_dir():
        raise NotApplicable('this repo vendors no upstream tree at '
                            'process/upstream/, so there is no engine/shim '
                            'boundary to hold. This is the expected state in '
                            'Precedent itself and in any project installed '
                            'onto the loader (INSTALL.md section 0)')
    # A copy the ENGINE MANIFEST records is not a fork. This check's whole
    # concern is a duplicate that drifts unnoticed, and
    # precedent_vendor_engine.py exists to make exactly these copies
    # impossible to drift unnoticed: ENGINE_MANIFEST.json pins the source
    # commit and a sha256 per file, and `precedent_vendor_engine.py status`
    # reports the moment one differs. Prohibiting the copy outright made
    # the check permanently red in every correctly-installed consumer --
    # the engine's own tools resolve ROOT from their own location, so they
    # HAVE to sit at <repo>/tools/ to see the consuming repo at all, and
    # the sanctioned mechanism for putting them there is a vendored copy.
    #
    # Verified against the two real consumers, 2026-09-06: it keeps firing
    # on that repository's hand-copied root tools (three of which had drifted
    # to OLDER content than that repo's own vendored tree, which is the
    # failure this rule is about), and stops firing on a manifest-recorded
    # engine.
    vendored_engine = _vendored_engine_files()
    # A check script the SYNC wrote is recorded the same way, in the
    # materialized tree's MANIFEST.json, and `precedent_sync_views.py
    # --check` reports the moment one differs -- so the argument above
    # holds for it too. Found 2026-09-23, the first sync in a consumer after
    # the universal tree began carrying tools/checks/: the individual set's
    # materialized commit checks were reported as forks of the universal
    # tree's scrubbed copies of the very same checks.
    try:
        _mf = json.loads((ROOT / 'MANIFEST.json').read_text(encoding='utf-8'))
        vendored_engine = vendored_engine | frozenset(
            c['path'] for c in _mf.get('checks') or [] if isinstance(c, dict) and c.get('path'))
        # A file a practice ships is recorded the same way, under `ships`,
        # and drift-checked the same way (practice: practice-carries-its-files).
        vendored_engine = vendored_engine | frozenset(
            f['path'] for f in _mf.get('ships') or [] if isinstance(f, dict) and f.get('path'))
    except (OSError, ValueError, TypeError):
        pass

    RUN = 8

    def runs(path):
        lines = [l.strip() for l in
                 path.read_text(encoding='utf-8', errors='ignore').splitlines()]
        lines = [l for l in lines if len(l) > 12 and not l.startswith('#')]
        return {tuple(lines[i:i + RUN]) for i in range(len(lines) - RUN + 1)}

    # templates/ is excluded from the corpus, not exempted from the finding:
    # a file under it is SUPPOSED to be copied into the host repo -- that is
    # what a template is, and INSTALL.md instructs it. Matching a template
    # therefore proves the host followed the install, and reporting it as a
    # fork tells a correctly-installed repo to undo its own installation.
    # 2026-09-06: a consuming repo's `.claude/hooks/stop-git-check.sh` was
    # flagged for matching `templates/harness/claude-code/hooks/stop-git-check.sh`,
    # which is the file it is required to be a copy of.
    # `.claude/` is excluded for the same reason one step removed: the
    # upstream repo's own harness config is its own INSTANTIATION of those
    # same templates -- it dogfoods them -- so a host that installed the
    # template correctly matches that copy too, and excluding only
    # templates/ just moves the false finding rather than removing it.
    # Neither directory holds engine mechanism a host could shim.
    #
    # tools/bootstrap.sh is the same case as a single file: it is the
    # upstream repo's own instantiation of templates/bootstrap.sh, so a host
    # whose tools/bootstrap.sh came from that template matches it line for
    # line by construction. Found 2026-09-23, migrating a classic install
    # onto the loader: the first precedent_check run there reported the
    # host's bootstrap as a fork of the upstream's, for having been
    # installed exactly as INSTALL.md says.
    not_engine = (vendored / 'templates', vendored / '.claude')
    not_engine_files = {vendored / 'tools' / 'bootstrap.sh'}
    upstream = {}
    for p in sorted(vendored.rglob('*')):
        if any(d in p.parents for d in not_engine) or p in not_engine_files:
            continue
        if p.is_file() and p.suffix in ('.py', '.sh'):
            for r in runs(p):
                upstream.setdefault(r, str(p.relative_to(ROOT)))
    out = []
    for rel in _git('ls-files').stdout.split():
        if rel.startswith('process/'):
            continue
        if rel in vendored_engine:
            continue
        p = ROOT / rel
        if not p.is_file() or p.suffix not in ('.py', '.sh'):
            continue
        for r in runs(p):
            if r in upstream:
                out.append(Finding(rel, f'duplicates {RUN}+ consecutive lines '
                                        f'of {upstream[r]} — one vendored '
                                        f'engine, thin host shims, never a fork'))
                break
    return out


# The captured group is restricted to filename-shaped characters
# ([\w.-]+, no "<", ">", or spaces) deliberately, not just to keep the regex
# tight: this check's OWN registration below documents the two path shapes
# it looks for using a `'<name>'` placeholder, in a plain string literal --
# an unrestricted capture matched that placeholder text against itself,
# reporting a false violation for a file named literally "<name>" on every
# run, planted or not. Restricting the capture to real-filename characters
# fixed it structurally (the placeholder can never match) rather than by
# excluding this file by path, which would leave the same trap for the next
# docstring that quotes the pattern it implements.
_ENGINE_REF_RE = re.compile(
    r"""_ENGINE_DIR\s*/\s*['"]([\w.-]+)['"]|ROOT\s*/\s*['"]tools['"]\s*/\s*['"]([\w.-]+)['"]"""
)

# Companions whose ABSENCE is a normal state, not a vendoring gap. Each
# entry carries the reason, because an exemption whose justification lives
# somewhere else is how a real gap gets waved through later. Keep this
# short: the default answer to "this file isn't here" is to vendor it.
_ENGINE_REF_ABSENT_OK = {
    # A PRESENCE PROBE, like precedent_session_practices.py below. The
    # layered-practice-packs check follows a session hook that runs
    # tools/bootstrap.sh into it, to see whether it renders the session
    # file (2026-10-05). A consuming repo has the script; a practice SET
    # does not, and the reference is `.is_file()`-guarded, so its absence
    # means only "this hook does not reach the tool that way". Found the
    # same night, when a Debut's harness ran the check in a bare source set.
    'bootstrap.sh',
    # A repo's OWN declared ceilings for what a session loads
    # (session-load-budget). Engine-read, never engine-owned: an adopter's
    # ceilings are theirs, so vendoring this repo's copy into their tools/
    # would hand them our numbers and then overwrite whatever they set on the
    # next update. Both readers are guarded and say so where they are --
    # build_views.py falls back to the literal the registry was created with,
    # and this file's own session-load-budget check raises NotApplicable with
    # a named reason. Absent means "this repo has declared no ceilings yet",
    # which is the correct state of a fresh install.
    'session_load_budgets.json',
    # split_practices.py's `split` subcommand, and nothing else, reads it:
    # the one-time conversion of BestPractice's own PRACTICES.md into
    # per-practice files. No consuming repo ever runs that, and
    # load_metadata() is called on demand with a graceful failure, never at
    # import — see its own docstring, which exists because a missing copy
    # used to take precedent_show.py down at import time.
    'practice_metadata.json',
    # routing_audit.py WRITES this on its first run. Absent means "no
    # routing audit has been run in this repo yet", which is the correct
    # state of a fresh install, not a file somebody forgot to copy.
    'routing_audit_state.json',
    # precedent_vendor_engine.py WRITES this into a repo it vendors INTO.
    # BestPractice is the origin, never a vendoree, so its absence here is
    # the correct state and its presence would be the anomaly -- the exact
    # inverse of every other entry's reasoning, which is why it needs
    # saying. code-cites-practice reads it to tell a stale citation from
    # version skew in vendored code.
    'ENGINE_MANIFEST.json',
    # A PRESENCE PROBE, not a dependency. _practice_is_reachable() asks
    # whether the session-practices channel is wired here, and the answer
    # for a SOURCE set is correctly "no": precedent_session_practices.py is
    # in CONSUMER_ENGINE_FILES only, since rendering other sources'
    # practices into a session file is a consuming repo's job. The reference
    # is already `.is_file()`-guarded and `wired` simply becomes False.
    # Found the moment precedent_check.py entered ENGINE_FILES (2026-09-07)
    # and started running in source sets, where it was a false violation on
    # every one of them -- the first real finding that vendoring produced.
    'precedent_session_practices.py',
}


# cite-the-incident, 2026-09-06: the project's own prior notes repository followed
# spec/MIGRATING_EXISTING_INSTALLS.md step 7 exactly as written and ended up
# with a hard-crashing precedent_gate.py -- FileNotFoundError on
# routing_scope.json, which precedent_gate.py itself names via
# `_ENGINE_DIR / 'routing_scope.json'` -- discovered only when someone
# actually tried to run a gate, not before. This check statically scans every
# tools/*.py file for exactly that shape of hardcoded reference and flags any
# target that isn't actually there, so the same class of gap (a vendored
# engine file naming a companion that never got copied) surfaces mechanically
# on the next `precedent_check.py` run instead of via a downstream crash.
# cite-the-incident, 2026-09-07: promoting two practices to the universal
# catalogue did every part of the job except the job. `git commit -a` does
# not stage an untracked file, so `practices/fail-gracefully.md` and
# `practices/bold-key-phrases.md` were written, regenerated into every view,
# given routing entries, deleted from both shared sets -- and never added.
#
# For one pushed commit the two rules were in force NOWHERE: gone from both
# shared sets, absent from the repository they had been promoted into. EVERY
# GATE PASSED, in both directions, and neither is a bug: locally the files
# were on disk, so the loader and every check read them and were right; in
# the pushed tree they did not exist, and a practice that does not exist
# violates nothing. The catalogue can lose a rule without anything saying so.
#
# The cheap, decidable half of that is this check. It does not attempt the
# general problem (did the catalogue silently shrink -- that needs a baseline
# to compare against, and is filed as `consumers-need-refresh-after-promotion`
# for the consumer-side version of the same shape). It asserts only that what
# a session can SEE is what the repository actually HAS.
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


ADVISORY_TERM_KEYS = {'permanent': ('why',),
                      'temporary': ('waiting_for', 'owner', 'revisit')}


def _advisory_term_findings(checks, today):
    """-> Findings for CHECKS' advisory declarations as of TODAY (YYYY-MM-DD).

    Pure, so the harness can hand it a planted registry and a fixed date
    (practice: fixture-owns-its-state)."""
    out = []
    for slug in sorted(checks):
        entry = checks[slug]
        term = entry.get('advisory_term')
        where = f'tools/precedent_check.py:{slug}'
        if not entry.get('advisory'):
            if term:
                out.append(Finding(where, 'declares an advisory_term but is not '
                                          'advisory -- a leftover from when it '
                                          'was; drop the term'))
            continue
        kind = (term or {}).get('term')
        if kind not in ADVISORY_TERM_KEYS:
            out.append(Finding(where, 'warns only, but does not say whether '
                                      'that is permanent or temporary -- give '
                                      'it an advisory_term (see check()\'s own '
                                      'docstring)'))
            continue
        missing = [k for k in ADVISORY_TERM_KEYS[kind]
                   if not str(term.get(k) or '').strip()]
        if missing:
            out.append(Finding(where, f'its {kind} advisory_term is missing '
                                      f'{", ".join(missing)}'))
            continue
        if kind == 'temporary':
            revisit = str(term['revisit']).strip()
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', revisit):
                out.append(Finding(where, f'revisit {revisit!r} is not '
                                          f'YYYY-MM-DD'))
            elif revisit <= today:
                out.append(Finding(where, (
                    f'was to be looked at again by {revisit} and is still '
                    f'warning-only. Waiting on: {term["waiting_for"]}. Owner: '
                    f'{term["owner"]}. Switch it to a hard check, move the '
                    f'date with a reason, or make it permanent -- it never '
                    f'switches itself')))
    return out


@check('advisory-checks-declare-their-term', 'tree',
       'every warning-only check says whether that is permanent or temporary, '
       'and a temporary one is reported once its revisit date has passed',
       'whether a declared term is RIGHT -- a check marked permanent that '
       'should one day stop work reads exactly like a correct one; that is '
       'the judgment of whoever adds or reviews the check',
       practice_backed=False, selects_on=('tools/precedent_check.py',))
def _advisory_checks_declare_their_term(ctx):
    # practice: upstream-fix -- frontmatter-field-order sat warning-only for
    # nine days on a condition nobody owned (see check()'s docstring).
    return _advisory_term_findings(CHECKS, precedent_time.today(ROOT))


@check('expires-is-honoured', 'tree',
       'no practice is past the date in its optional `expires:` field while '
       'still active -- an expiry forces a decision, it never withdraws a '
       'rule on its own',
       'a CONDITION expiry ("when X happens"), which is deliberately never '
       'auto-evaluated: no general predicate can read an arbitrary English '
       'sentence, and a check that guessed would either withdraw a live rule '
       'or lie about an expired one. Those are listed by very_deep_check.py '
       'every run so a person judges them instead.',
       practice_backed=False)
def _expires_is_honoured(ctx):
    """Enforce the optional `expires:` frontmatter field.

    THE DESIGN CONSTRAINT, and it is the whole reason this is a check rather
    than a status: **an expired practice must never silently stop binding.**
    A rule that quietly switches itself off is worse than a stale one -- the
    stale rule is at least still being followed. So `expires:` makes NOISE
    and changes nothing: the practice stays `active`, keeps binding, and the
    gate goes red until a person decides.
    """
    import datetime
    today = precedent_time.today()
    out = []
    for f in sorted((ctx.root / 'practices').glob('*.md')) + \
            sorted((ctx.root / 'local' / 'practices').glob('*.md')):
        # sp.parse_frontmatter_fields is THE reader (one copy, deliberately
        # -- see its own docstring). The first draft of this check called a
        # function that does not exist and wrapped it in `except Exception:
        # continue`, so it reported every practice as having no expiry and
        # PASSED. A swallowed error is how a check reports a confident wrong
        # answer, which is the failure this whole field exists to avoid.
        text = f.read_text(encoding='utf-8')
        if not text.startswith('---'):
            continue
        fm = sp.parse_frontmatter_fields(text.split('---', 2)[1], decode=True)
        raw = fm.get('expires')
        expires = raw.strip() if isinstance(raw, str) else ''
        if not expires or expires.lower() in ('null', 'none'):
            continue
        if not _DATE_RE.match(expires):
            continue  # a condition -- very_deep_check lists these, see above
        if expires > today:
            continue
        status = (fm.get('status') or 'active').strip()
        if status != 'active':
            continue  # already withdrawn; the expiry did its job
        rel = f.relative_to(ctx.root).as_posix()
        out.append(Finding(rel, f'expires: {expires} has passed and the '
                                f'practice is still `active` -- decide: '
                                f'retire it, deduplicate it into whatever '
                                f'replaced it, or move the date and say why. '
                                f'It is STILL BINDING until you do; an expiry '
                                f'never withdraws a rule on its own'))
    return out


@check('tracked-practice-files', 'tree',
       'every practice file, check script and routing record in the working '
       'tree is tracked by git -- what a session reads locally is what the '
       'repository actually carries',
       'the opposite direction: a practice that is tracked but should not be, '
       'and a practice DELETED from the tree, which leaves nothing behind to '
       'notice. It compares the working tree against the index, so it cannot '
       'see a rule that was never written or one removed in the same commit; '
       'catching a silently shrinking catalogue needs a baseline this check '
       'does not have.',
       practice_backed=False)
def _tracked_practice_files(ctx):
    watched = []
    for pat in ('practices/*.md', 'local/practices/*.md',
                'tools/checks/*.py', 'tools/routing_scope.json'):
        watched.extend(sorted(ROOT.glob(pat)))
    if not watched:
        raise NotApplicable('no practice files, check scripts or routing '
                            'record in this tree')
    rels = [str(f.relative_to(ROOT)) for f in watched]
    r = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '--error-unmatch',
                        '-z', '--'] + rels,
                       capture_output=True, text=True)
    tracked = {x for x in r.stdout.split('\0') if x}
    # NOTHING TRACKED AT ALL is a repository that has not committed yet, not
    # a lost rule -- a freshly bootstrapped source set, or a scratch fixture.
    # The first version of this check flagged every file in exactly that
    # state, and the harness caught it as "a check that fires on a correct
    # fresh install", which is the failure this whole registry exists to
    # avoid. The state worth reporting is MIXED: this kind of file is tracked
    # here, and one of them is not, which is the shape a forgotten `git add`
    # actually leaves.
    if not tracked:
        raise NotApplicable(
            'nothing of this kind is tracked yet -- an uncommitted or freshly '
            'bootstrapped repository, not a file left out of one')
    out = []
    for rel in rels:
        if rel not in tracked:
            out.append(Finding(rel,
                               'is in the working tree but NOT tracked by '
                               'git -- every local check reads it and passes, '
                               'and the pushed repository does not have it '
                               '(`git add` it, or delete it)'))
    return out


# code-cites-practice: session-load-budget -- build_views.index_is_redundant
# drops a routed practice's occasion line; this is the guard on the one case
# where dropping it would un-route the rule instead of de-duplicating it.
SPOKEN_TRIGGER_RE = re.compile(r"""(?ix)
    \b(?:person|member|user|someone|he|she|they|morgan|i)\b[^,;]{0,40}?
        \b(?:says?|asks?|hands?|tells?)\b
  | \bmessage\b[^,;]{0,40}?\b(?:says|starts|ends|is\s+only)\b
  | \b(?:asks?|asked)\s+(?:me\s+)?(?:for|to)\b
  | \bby\s+name\b
  | \bexplicitly\s+asks\b
  | \bstanding\s+\w+\s+phrase\b
""")


@check('index-required-is-declared', 'tree',
       'a practice with BOTH an occasion and a gates: entry either carries '
       'index_required, or has been reviewed and says so with '
       'index_required: false',
       'whether the judgment recorded is CORRECT: whether the occasion\'s '
       'own moment genuinely cannot arrive before any of its declared gates '
       'fire. That is a timing question about the practice, answerable only '
       'by a person reading it, and this check insists only that somebody '
       'did.',
       practice_backed=False)
def _index_required_is_declared(ctx):
    """WHY: a real applies_to glob or a gates: entry routes a practice without
    an index line, so build_views drops it from the occasion index -- the
    index is loaded in full by every session before it does any work, and a
    line that duplicates a working channel is paid for every turn.

    THE BUG THIS REPLACES, 2026-09-22 (cite-the-incident). This check used to
    gate on SPOKEN_TRIGGER_RE -- occasion text shaped like "a person says" or
    "the message asks" -- on the theory that only a SPOKEN trigger can arrive
    before a gate fires. That is true of `Go merge` and false in general: a
    gates: ["reply"] practice whose occasion is a MOMENT ("creating a
    session, at creation") is exactly as mistimed as a spoken one, because
    the reply gate still only fires at the end of the turn, after the moment
    the occasion describes has already passed. `session-title-abbreviates-repo`
    (precedent-individual) and this repo's own `session-title-names-the-
    difference` both had this exact shape -- gates: ["reply"], no
    index_required -- and both were silently dropped from the occasion index
    for two days before anyone noticed session titles had stopped getting
    named correctly. Neither occasion is phrased as a spoken trigger, so the
    old regex never flagged either one.

    No regex generalizes past today's known phrasings -- the check's own
    prior version already said so about its blind spot, correctly, and then
    still shipped narrow. So the gate is now the actual risk condition
    itself: ANY practice with an `occasion:` and a non-empty `gates:` is
    exactly the shape build_views.index_is_redundant() can silently drop,
    whatever the occasion's words look like. `index_required: true` keeps
    the line; `false` is a person's recorded judgment that the gate really
    does arrive no later than the occasion does."""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import build_views as bv
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'build_views is not importable here ({e})')
    practices_dir = ROOT / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable('no practices/ tree in this repo')
    out = []
    for fm, _sections, f in bv.load_practices(practices_dir):
        occasion = bv._json_str(fm.get('occasion', ''))
        gates = bv._json_list(fm.get('gates', '')) or []
        if not occasion or not gates:
            continue
        if fm.get('command') not in (None, '', 'null'):
            continue                      # a command is a spoken trigger by construction
        if getattr(bv, 'adds_to', lambda _fm: '')(fm):
            continue                      # loads with its base, never by an index line
        declared = str(fm.get(bv.INDEX_REQUIRED_FIELD, '')).strip().strip('"').lower()
        if declared in ('true', 'false'):
            continue
        rel = f.relative_to(ROOT) if hasattr(f, 'relative_to') else f
        routed = bv.index_is_redundant(fm)
        spoken = bool(SPOKEN_TRIGGER_RE.search(occasion))
        out.append(Finding(
            str(rel),
            f'has an occasion ("{occasion[:60]}...") and gates: {gates!r}, '
            f'and declares no {bv.INDEX_REQUIRED_FIELD}. '
            + ('Its occasion reads as a spoken trigger, which cannot fire on '
               'any of the closed gate vocabulary by construction. '
               if spoken else
               'Ask whether the occasion\'s moment could ever arrive before '
               'the gate(s) listed actually fire. ')
            + ('It is currently DROPPED from the occasion index because the '
               'gate routes it -- if the gate genuinely arrives too late, '
               'that drop silently un-routes the rule. '
               if routed else
               'It is currently kept in the index. ')
            + f'Set {bv.INDEX_REQUIRED_FIELD}: true to keep its index line, or '
              f'false to record that the gate really does arrive in time'))
    return out


CODE_OWNERS_IN_INDEX_KEY = 'code_owners_in_index'


@check('code-owner-practice-stays-out-of-the-index', 'tree',
       'a practice marked visible_to: code-owners never costs a line of the '
       "always-loaded session file: it is on-demand and reaches a session "
       'by a real applies_to, a gates: moment or a command: phrase, unless '
       'tools/session_load_budgets.json lists it under code_owners_in_index '
       'with a reason; an entry there that no longer needs to be is a '
       'finding too',
       'whether the route given is a GOOD one: an applies_to that names files '
       'the occasion is never about passes as readily as one that fits. It '
       'also judges only the practices this repository publishes -- a '
       "received one is judged by its own source's run.",
       practice_backed=False,
       selects_on=('practices/*.md', 'local/practices/*.md',
                   'tools/session_load_budgets.json'))
def _code_owner_practice_stays_out_of_the_index(ctx):
    """WHY (2026-10-08). A practice marked `visible_to: code-owners` is left
    out of the tracked block and carried instead by the session file a code
    owner's session writes (.precedent/SESSION_PRACTICES.md), and that file
    is charged against the consuming repository's own session-load ceiling.
    A consuming repository's Debut failed that day on it: about 27 such
    practices, most with no route but the occasion index, each cost an index
    line in a project where the people working are code owners. The fix of
    the day gave most of them a real route; this keeps a new one, or one
    newly marked for code owners, from bringing the cost back. Morgan
    decided not to move the charge onto the person instead.

    THE TEST is build_views.lands_in_occasion_index(), with commands
    omitted as the session file renders them, plus a resident tier: the
    question the renderer answers, never a second reading of it. An
    exception is a person's call and lives in the registry with its reason,
    and an exception that has stopped being needed is reported, so the list
    only shrinks."""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import build_views as bv
        import precedent_audience as pa
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'build_views is not importable here ({e})')
    dirs = [d for d in (ROOT / 'practices', ROOT / 'local' / 'practices')
            if d.is_dir()]
    if not dirs:
        raise NotApplicable('no practices/ tree in this repo')
    reg = _session_load_budgets() or {}
    allowed = reg.get(CODE_OWNERS_IN_INDEX_KEY) or {}
    out, landing = [], set()
    registry = 'tools/session_load_budgets.json'
    if not isinstance(allowed, dict):
        out.append(Finding(registry, f'{CODE_OWNERS_IN_INDEX_KEY} must be an '
                                     f'object of slug -> one-line reason'))
        allowed = {}
    for d in dirs:
        for fm, _sections, f in bv.load_practices(d):
            if not pa.for_code_owners(fm):
                continue
            resident = fm.get('tier') == 'resident'
            if not resident and not bv.lands_in_occasion_index(
                    fm, omit_commands=True):
                continue
            slug = fm['slug']
            landing.add(slug)
            if slug in allowed:
                continue
            rel = f.relative_to(ROOT) if hasattr(f, 'relative_to') else f
            where = ('is resident, so every code owner\'s session file carries '
                     'its whole Rule' if resident else
                     'has no route but the occasion index, so every code '
                     'owner\'s session file carries a line for it')
            out.append(Finding(
                str(rel),
                f'is marked visible_to: code-owners and {where}, charged to '
                f'every consuming repository\'s session-load ceiling. Give it '
                f'a route instead'
                + (' (and make it tier: on-demand)' if resident else '')
                + ': applies_to naming the files its occasion is about (not '
                  '"**"), a gates: moment (merge, review, push or reply), or '
                  'a command: phrase a person says. If none fits, ask the '
                  'person: an exception is theirs to record, with its reason, '
                  f'under {CODE_OWNERS_IN_INDEX_KEY} in {registry}'))
    for slug, why in sorted(allowed.items()):
        if not isinstance(why, str) or not why.strip():
            out.append(Finding(registry, f'{CODE_OWNERS_IN_INDEX_KEY} lists '
                                         f'{slug} with no reason'))
        elif slug not in landing:
            out.append(Finding(registry, f'{CODE_OWNERS_IN_INDEX_KEY} lists '
                                         f'{slug}, which no longer lands in '
                                         f'the occasion index (or is gone, or '
                                         f'is no longer for code owners) -- '
                                         f'remove the entry'))
    return out



@check('own-deduplication-points-somewhere', 'tree',
       "a practice set's own deduplicated practice names, in in_force_at:, a "
       'rule in force among the sources the set itself takes (its declared '
       'sources, the sets it brings, and its own practices)',
       'a target that is late only in some consumer, whose vendored catalogue '
       'is older (the resolver keeps the copy in force there, and says so); '
       'and a source that did not resolve this session, reported as '
       'could-not-verify',
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'precedent-source.json', 'precedent.json',
                   'tools/precedent_resolve.py'))
def _own_deduplication_points_somewhere(ctx):
    """WHY (2026-10-20). A consumer's resolver keeps a set's deduplicated
    copy in force while its target is missing, because there it only means
    the vendored universal catalogue is older than the set
    (precedent_resolve.resolve, "KEPT IN FORCE UNTIL ITS TARGET ARRIVES").
    In the set's OWN checkout that reading never holds, and it is the one
    place the cause can be fixed. On 2026-10-19 an individual set stopped
    bringing the set that held its stub's target; every consumer then
    printed KEPT IN FORCE and put the old copy back in force, the opposite
    of the deduplication, and four repositories failed their test on main.
    This refuses the stub where it lives, in the change that strands it."""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import build_views as bv
        import precedent_resolve as pr
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'build_views is not importable here ({e})')
    if not (ROOT / getattr(pr, 'SOURCE_MANIFEST', 'precedent-source.json')).is_file():
        raise NotApplicable('not a practice set (no precedent-source.json)')
    if not (ROOT / 'practices').is_dir():
        raise NotApplicable('no practices/ tree in this repo')
    try:
        manifest = json.loads((ROOT / pr.SOURCE_MANIFEST).read_text(
            encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        manifest = {}
    if pr.declared_level(manifest) == 'universal':
        # A universal stub is never kept in force downstream: one pointing
        # at a set a consumer does not declare is that consumer's call
        # (precedent_resolve.resolve, "A SET'S copy only").
        raise NotApplicable('universal copies are never kept in force downstream')
    own = bv.load_practices(ROOT / 'practices', in_force_only=False, announce=False)
    stubs = [(fm, f) for fm, _s, f in own
             if bv.practice_status(fm) == bv.DEDUPLICATED_STATUS]
    if not stubs:
        return []
    brought = pr.brought_sources(str(ROOT), warn=False)
    try:
        res = pr.resolve(pr.load_config(str(ROOT)), context=brought)
    except Exception as e:                                   # noqa: BLE001
        res = {'practices': {}, 'retired': [],
               'missing': [{'level': '?', 'name': 'declared sources',
                            'reason': str(e)}]}
    resolved = dict(res.get('practices') or {})
    retired = list(res.get('retired') or [])
    missed = [f"{m.get('level')}/{m.get('name')} ({m.get('reason')})"
              for m in res.get('missing') or []]
    for s in brought:
        loaded, why = pr.load_source(s)
        if why:
            missed.append(f"brought/{s['name']}")
            continue
        for slug, p in (loaded or {}).items():
            if bv.is_in_force(p['fm']):
                resolved.setdefault(slug, p)
            else:
                retired.append(p)
    for fm, _s, f in own:
        slug = fm.get('slug', pathlib.Path(f).stem)
        if bv.is_in_force(fm):
            resolved.setdefault(slug, {'slug': slug, 'fm': fm})
        else:
            retired.append({'slug': slug, 'fm': fm})
    out = []
    for fm, f in stubs:
        rel = str(f.relative_to(ROOT)) if hasattr(f, 'relative_to') else str(f)
        target = bv._json_str(fm.get('in_force_at', '')) or ''
        if not target or target in (bv.IN_FORCE_AT_ENGINE, bv.IN_FORCE_AT_NOWHERE):
            continue
        if pr.follow_in_force_at(target, resolved, retired) is not None:
            continue
        if missed:
            out.append(Unverified(rel, f'in_force_at: {target} names no rule in '
                                       f'force among the sources that resolved, '
                                       f'and {", ".join(missed)} did not resolve '
                                       f'this session -- it may be there'))
            continue
        out.append(Finding(rel, f'is deduplicated to in_force_at: {target}, '
                                f'and no source this set takes holds that rule '
                                f'in force -- not its declared sources, not a '
                                f'set it brings, not its own practices. Every '
                                f'consumer would keep this copy in force as '
                                f'"KEPT IN FORCE, ITS TARGET NOT HERE YET", the '
                                f'opposite of the deduplication. Retire it '
                                f'(status: retired), point it at the rule\'s '
                                f'new slug, or bring the set that holds it '
                                f'again'))
    return out


@check('boildown-moments-named', 'tree',
       'no practice in force other than the-boildown restates one of its two '
       'named moments -- quoting "You can archive this session", or "answers '
       '\'Archive\' or \'Archive?\'" -- in its title, occasion, index_clause, '
       'gates_why, applies_to_why, reply_check.json note, a tool it ships '
       'or runs for a note, or a sentence of its Rule or Detail that does not '
       'also name the moment; it names "the archive-line reply" or "the '
       'closing reply" instead',
       'a restatement in other words than the patterns '
       'tools/precedent_moments.py knows, and the Why and Story sections, '
       'which are history. It reads this tree only; the tool, run bare, '
       'reads every sibling checkout too.',
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'reply_check.json', 'tools/**/*.py'))
def _boildown_moments_named(ctx):
    """WHY (2026-10-20). the-boildown changed both moments on 2026-10-18,
    and two practices that had copied the old wording broke silently, one a
    day (tools/precedent_moments.py says how). A dependent that names the
    moment follows a change to it for free; one that restates it is the next
    round. practice: the-boildown"""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import precedent_moments as pm
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'precedent_moments is not importable here ({e})')
    if not (ROOT / 'practices').is_dir():
        raise NotApplicable('no practices/ tree in this repo')
    _deps, rest = pm.scan([ROOT], skip=_foreign_practice)
    return [Finding(rel, f'{where} restates the {name} ("...{ex}...") instead '
                         f'of naming it. Write "the {name} (the-boildown)", '
                         f'which the-boildown defines; a change to the moment '
                         f'then reaches this practice without an edit here')
            for _root, rel, _slug, name, where, ex in rest]


@check('adds-to-names-a-rule-in-force', 'tree',
       'a practice carrying adds_to: names a rule some source in force here '
       'carries (followed through deduplications), never itself, and is not '
       'tier: resident',
       'whether the addition really belongs with the rule it names, or says '
       'anything that rule does not. A base in a source that did not resolve '
       'this session is reported as could-not-verify, not as a violation.',
       practice_backed=False, binds_publishers=True,
       selects_on=('practices/*.md', 'local/practices/*.md',
                   'tools/build_views.py', 'tools/precedent_resolve.py'))
def _adds_to_names_a_rule_in_force(ctx):
    """WHY (2026-10-09). An addition loads only with the rule it adds to: it
    has no occasion-index line and is never resident (build_views.
    ADDS_TO_FIELD; Morgan, "Option 1"). So an `adds_to:` naming a slug
    nothing carries -- a typo, a rule renamed without a deduplicated stub,
    a base in a set this repository does not declare -- leaves the addition
    reaching no session at all, silently. Naming itself is the same loss by
    a shorter road, and a resident addition would be loaded twice over or
    not with its base, so it is refused too.

    THE TEST is precedent_resolve.follow_in_force_at() over this
    repository's resolution, plus this repository's own practice files:
    a practice set's own practices are not one of its declared sources, and
    an addition may name a rule of the same set."""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import build_views as bv
        import precedent_resolve as pr
    except Exception as e:                                   # noqa: BLE001
        raise NotApplicable(f'build_views is not importable here ({e})')
    if not hasattr(bv, 'adds_to'):
        raise NotApplicable("this engine's build_views.py predates adds_to")
    dirs = [d for d in (ROOT / 'practices', ROOT / 'local' / 'practices')
            if d.is_dir()]
    if not dirs:
        raise NotApplicable('no practices/ tree in this repo')
    own = []
    for d in dirs:
        own.extend(bv.load_practices(d, in_force_only=False, announce=False))
    additions = [(fm, f) for fm, _s, f in own
                 if bv.adds_to(fm) and bv.is_in_force(fm)]
    if not additions:
        return []
    try:
        res = pr.resolve(pr.load_config(str(ROOT)))
    except Exception as e:                                   # noqa: BLE001
        res = {'practices': {}, 'retired': [],
               'missing': [{'level': '?', 'name': 'declared sources',
                            'reason': str(e)}]}
    resolved = dict(res.get('practices') or {})
    retired = list(res.get('retired') or [])
    for fm, _s, f in own:
        slug = fm.get('slug', pathlib.Path(f).stem)
        if bv.is_in_force(fm):
            resolved.setdefault(slug, {'slug': slug, 'fm': fm})
        else:
            retired.append({'slug': slug, 'fm': fm})
    missed = [f"{m.get('level')}/{m.get('name')}"
              for m in res.get('missing') or []]
    out = []
    for fm, f in additions:
        rel = str(f.relative_to(ROOT)) if hasattr(f, 'relative_to') else str(f)
        if _foreign_practice(rel):
            continue
        slug, base = fm.get('slug', pathlib.Path(f).stem), bv.adds_to(fm)
        if fm.get('tier') == 'resident':
            out.append(Finding(rel, f'carries adds_to: {base} and is tier: '
                                    f'resident. An addition loads with the '
                                    f'rule it adds to; make it tier: '
                                    f'on-demand'))
        if base == slug:
            out.append(Finding(rel, f'adds_to: names its own slug, {slug}, so '
                                    f'no rule carries it and no session is '
                                    f'shown it. Name the rule it adds to'))
            continue
        if pr.follow_in_force_at(base, resolved, retired) is not None:
            continue
        if missed:
            out.append(Unverified(rel, f'adds_to: {base} names no rule in '
                                       f'force among the sources that '
                                       f'resolved, and {", ".join(missed)} did '
                                       f'not resolve this session -- it may '
                                       f'be there'))
            continue
        out.append(Finding(rel, f'adds_to: {base} names no rule any source in '
                                f'force here carries, so this addition '
                                f'reaches no session: it has no index line '
                                f'of its own. Name the slug of the rule it '
                                f'adds to (`precedent_show.py SLUG` finds '
                                f'one), or declare the source that carries '
                                f'it'))
    return out


@check('one-python', 'tree',
       'the repository runs on ONE Python: no tracked Python file starts '
       'another with `python3` or `python` named in a subprocess call\'s '
       'argument list (it uses sys.executable, the Python it is running in), '
       'and the version precedent.json declares (`"python": {"version"}`, '
       'default tools/precedent_python.py DEFAULT_VERSION) is the one every '
       'GitHub workflow here sets with `python-version`',
       'a command built in a string and run through a shell, a hook or '
       'script that says `python3` (session start makes that name mean the '
       'declared Python, so it is right), an argument list assembled in a '
       'variable before the call, and whether the session\'s python3 really '
       'is the declared one -- that is a fact about the machine, which '
       '`tools/precedent_python.py check` reports at session start')
def _one_python(ctx):
    """Two halves of one property. AST, not grep: a fixture that writes
    `subprocess.run(['python3', ...])` into a string is prose, not a call."""
    import ast
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import precedent_python as pp
        version = pp.declared(ctx.root)[0]
    except Exception:
        version = None
    out = []
    calls = {'run', 'Popen', 'call', 'check_call', 'check_output'}
    files = _ls_files_on_disk('--cached', '--others', '--exclude-standard',
                              '--', '*.py', root=ctx.root)
    if not files:
        raise NotApplicable('no tracked Python files in this repository')
    for rel in files:
        try:
            tree = ast.parse((ctx.root / rel).read_text(encoding='utf-8'))
        except (OSError, SyntaxError):
            continue        # timestamps-carry-offset already names such a file
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and node.args):
                continue
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, 'id', '')
            base = fn.value.id if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) else ''
            if name not in calls or base not in ('subprocess', 'sp', ''):
                continue
            first = node.args[0]
            if isinstance(first, (ast.List, ast.Tuple)) and first.elts and \
                    isinstance(first.elts[0], ast.Constant) and \
                    first.elts[0].value in ('python3', 'python'):
                out.append(Finding(f'{rel}:{node.lineno}',
                                   f'starts `{first.elts[0].value}` by name, which is '
                                   'whatever Python PATH finds; use sys.executable'))
    if version:
        import re
        for wf in sorted((ctx.root / '.github' / 'workflows').glob('*.y*ml')):
            for m in re.finditer(r'python-version:\s*["\']?([0-9.]+)', wf.read_text(encoding='utf-8')):
                if m.group(1) != version:
                    out.append(Finding(f'{wf.relative_to(ctx.root)}',
                                       f'sets python-version {m.group(1)}; this repository '
                                       f'declares {version} (precedent.json "python")'))
    return out


@check('timestamps-carry-offset', 'tree',
       'no tracked Python file stamps a moment with a bare `date.today()`, '
       '`utcnow()`, `utcfromtimestamp()` or a zero-argument `datetime.now()` '
       '-- every one of those resolves to whatever zone the machine is on, '
       'which in a container is UTC and in a record is unrecoverable. And '
       'the ENGINE\'s fallback zone is the SAME string in both engine files '
       'that hold it: the time engine and the commit hook\'s script in '
       'tools/ (the hook files themselves are stubs)',
       'a stamp that carries an offset but the WRONG one -- a zone declared '
       'incorrectly in somebody\'s identity.json is a true statement about a '
       'false fact, and nothing mechanical can tell where a person actually '
       'is. It is also blind, deliberately, to whether a repo\'s own '
       '`fallback_timezone` in precedent.json matches the engine constant: '
       'that field exists to differ from it. It is also blind to `datetime.now(tz)` with an explicit zone '
       'argument: that IS offset-carrying and orderable, so flagging it '
       'would fire on correct code, and routing it through the one module '
       'is a one-formatter-per-quantity matter this check leaves to review. '
       'Non-Python emitters (a shell `date` call, a template) are out of '
       'scope for the same reason: `date +%Y-%m-%d` is correct once the '
       'session zone is set, which is the hook\'s job, not this one\'s.')
def _timestamps_carry_offset(ctx):
    """Two properties, one practice: nothing writes a naive moment, and the
    ENGINE's fallback zone cannot drift between the two engine files that
    name it (three until 2026-10-07, when both hook copies became stubs;
    NOT precedent.json, which is the rung that overrides them --
    see the comment at the second half).

    AST, NOT GREP. The first draft grepped, and matched its own explanatory
    comments in all twelve files it had just migrated -- a check reporting
    the sentence that describes the rule as a violation of it. Parsing means
    a comment, a docstring or a string literal mentioning `date.today()`
    reads as prose, which is what it is.
    """
    import ast

    # (attribute name, requires zero args) -- the calls that produce a moment
    # with no zone attached. `now` is listed with args_must_be_empty because
    # `datetime.now(tz)` is aware and fine; `now()` is naive.
    NAIVE = {'today': True, 'utcnow': False, 'utcfromtimestamp': False,
             'now': True}
    ENGINE = 'tools/precedent_time.py'

    out = []
    files = [f for f in _ls_files_on_disk('--cached', '--others',
                                          '--exclude-standard', '--', '*.py',
                                          root=ctx.root)
             if f != ENGINE]
    if not files:
        raise NotApplicable('no tracked Python files in this repository')

    for rel in files:
        path = ctx.root / rel
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
        except (OSError, SyntaxError):
            # A file that will not parse is somebody else's finding, not
            # this check's to invent -- and never a silent pass: say it.
            out.append(Finding(rel, 'could not be parsed, so it was NOT '
                                    'checked for naive timestamps'))
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if not isinstance(fn, ast.Attribute) or fn.attr not in NAIVE:
                continue
            # Only the datetime family. `pathlib.Path.cwd()` has no `today`,
            # but a domain object with a `.now()` of its own would otherwise
            # be flagged for having a common method name.
            root_name = fn.value
            while isinstance(root_name, ast.Attribute):
                root_name = root_name.value
            if not (isinstance(root_name, ast.Name)
                    and root_name.id in ('datetime', 'date')):
                continue
            if NAIVE[fn.attr] and (node.args or node.keywords):
                continue        # datetime.now(tz) -- aware, and orderable
            out.append(Finding(
                f'{rel}:{node.lineno}',
                f'`{fn.attr}()` writes a moment with no offset -- it resolves '
                f'in whatever zone this machine is on, which in a container '
                f'is UTC. Use tools/precedent_time.py '
                f'({"today()" if fn.attr == "today" else "stamp(), utc_iso() or from_unix()"}), '
                f'which resolves the person\'s zone and always carries the offset'))

    # ---- the ENGINE's fallback zone, in the engine files that hold it
    #
    # precedent.json IS NOT IN THIS SET, and putting it here was a real bug
    # (found 2026-09-14 by the first real §0 install into a project with
    # subject matter of its own). The comment this replaces said "the three
    # files that hold it" while the code compared FOUR holders, and the
    # fourth is not a copy of the other three -- it is a different RUNG of
    # the ladder in tools/precedent_time.py. precedent.json's
    # `fallback_timezone` is rung 5, the repository's own choice, and it
    # EXISTS to override rung 6, the engine constant below: precedent_time's
    # own header says "rung 5 lets any repo say otherwise", declared where
    # "an adopting repo can set its own without editing vendored code".
    # Both consumers honour that at runtime -- precedent_time._repo_fallback_zone
    # and commit-identity.sh's _repo_fallback_tz, which falls back to
    # DEFAULT_TZ only when precedent.json names nothing.
    #
    # So an adopter declaring America/Argentina/Buenos_Aires in precedent.json,
    # with the engine files untouched at America/New_York, behaves correctly
    # and used to fail this check. Reproduced in a private consumer before
    # this was changed.
    #
    # What IS a lockstep, and stays one: the three ENGINE holders, so the
    # engine never reports a zone it is not applying.
    declared = {}
    cfg = ctx.root / 'precedent.json'
    if cfg.exists():
        # Read for its own sake: an unparseable precedent.json means the
        # repo's declared override cannot be applied at all, which is worth
        # saying even though the value is not compared against anything.
        try:
            json.loads(cfg.read_text(encoding='utf-8'))
        except ValueError:
            out.append(Finding('precedent.json', 'is not valid JSON, so this '
                                                 'repo\'s own declared fallback '
                                                 'zone (`fallback_timezone`, the '
                                                 'rung that overrides the '
                                                 'engine\'s) could NOT be read'))
    # The hook's script lives in tools/ since 2026-10-07; both .claude/hooks/
    # and the template hold only the stub that runs it.
    for rel, pat in ((ENGINE, r"^FALLBACK_TZ\s*=\s*'([^']+)'"),
                     ('tools/commit-identity.sh', r'^DEFAULT_TZ="([^"]+)"')):
        f = ctx.root / rel
        if not f.exists():
            continue
        m = re.search(pat, f.read_text(encoding='utf-8'), re.M)
        if m:
            declared[rel] = m.group(1)
        else:
            out.append(Finding(rel, 'holds the declared fallback zone and no '
                                    'longer states it in the form this check '
                                    'reads -- it could NOT be compared'))
    if len(set(declared.values())) > 1:
        detail = '; '.join(f'{k} says {v}' for k, v in sorted(declared.items()))
        out.append(Finding('', f'the ENGINE\'s fallback zone disagrees across '
                               f'the engine files that hold it -- '
                               f'{detail}. One of them silently stamps a '
                               f'different offset than the others. (A repo\'s '
                               f'own `fallback_timezone` in precedent.json is '
                               f'NOT one of these: it is the rung above, and '
                               f'it is meant to differ.)'))
    return out


@check('document-status-header', 'tree',
       "every document under spec/ and record/ that CARRIES a lifecycle "
       "frontmatter header declares a legal kind/status pair, a title "
       "matching its own first heading, a `closed:` date exactly when it is "
       "closed, a `superseded_by:` that resolves exactly when it is "
       "superseded, and no competing hand-maintained `Last updated:` comment",
       "whether a declared status is TRUE. That a brief marked `open` really "
       "is open, or that a reference marked `current` still describes the "
       "system, is a judgment no field can carry and no check can make -- "
       "this verifies the claim is well-formed and internally consistent, "
       "not that it is honest. It is also blind to a document OUTSIDE spec/ "
       "and record/: the standard is scoped to those two trees, so a status "
       "declared in prose at the repository root is not reached. A repo "
       "part-way through its own backfill wants "
       "`python3 tools/doc_lifecycle.py --warn-only`, which reports "
       "unstamped files without failing; that was this check's own mode "
       "until the 2026-09-07 backfill stamped all 24 documents.")
def _document_status_header(ctx):
    try:
        import doc_lifecycle as dl
    except Exception as e:
        raise NotApplicable(f'tools/doc_lifecycle.py did not import: {e}')
    if not any((ROOT / d).is_dir() for d in dl.SCAN_DIRS):
        raise NotApplicable('this repo has no spec/ or record/ tree to stamp')
    findings, unstamped, stamped = dl.scan(root=ROOT)
    # A stamped file whose name the engine fixes (the very deep check's run
    # record) was written by a tool, not stamped by this repository, so it
    # is not the repository adopting the header. 2026-10-31: written into a
    # consumer that had stamped nothing, it alone turned this skip into a
    # violation on every one of that repository's own documents.
    engine_stamped = sum(
        1 for d in dl.SCAN_DIRS if (ROOT / d).is_dir()
        for p in (ROOT / d).rglob('*.md')
        if p.name in _engine_fixed_filenames()
        and dl.parse_frontmatter(p.read_text(encoding='utf-8',
                                             errors='replace'))[0] is not None)
    if stamped - engine_stamped <= 0 and unstamped:
        # NOTHING stamped is a repo that has not started the backfill, not a
        # repo doing it wrong -- the same distinction tracked-practice-files
        # had to learn. The MIXED state is what this check is for.
        raise NotApplicable(
            f'{len(unstamped)} document(s) and none stamped -- this tree has '
            f'not adopted the lifecycle header at all')
    out = []
    for f in findings:
        rel, _, msg = f.partition(': ')
        out.append(Finding(rel, msg))
    # Blocking since the phase-2 backfill: a document with no header at all
    # is the failure this standard exists to prevent, not a lesser state.
    # Before the backfill this was deliberately silent -- see blind_to.
    for rel in unstamped:
        out.append(Finding(
            rel, 'carries no lifecycle frontmatter -- a reader cannot tell '
                 'from the file whether it is a live reference or the record '
                 'of something finished (see spec/DOCUMENT_LIFECYCLE.md)'))
    return out


_SPEC_WORD_RE = re.compile(r'\b(speculative|speculation|brainstorm(?:ed|s)?)\b', re.I)
# The opening paragraph is held to a narrower reading: there "brainstorm"
# counts only where the document calls ITSELF one ("This is a brainstorm").
# Anywhere else it names where an idea came from, and an executed plan that
# says it began "after a brainstorm" was flagged as speculative on
# 2026-10-30 (precedent-individual's VENDORED_SHARED_SETS_PLAN.md).
_SPEC_LEDE_RE = re.compile(
    r'\b(?:speculative|speculation)\b'
    r'|\b(?:this|it)(?:\s+(?:document|page|file|note))?\s+(?:is|was)\s+'
    r'(?:(?:still|only|just|merely)\s+)?(?:a|an)\s+brainstorm\b', re.I)
_SPEC_PREFIX = 'SPECULATIVE_'
_SPEC_STATUSES = ('drafted', 'abandoned')


def _spec_heading_and_lede(text):
    """Return (heading text, the first non-blank block under it). A document
    with no `# ` heading yields (None, '')."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith('# '):
            rest = lines[i + 1:]
            j = 0
            while j < len(rest) and not rest[j].strip():
                j += 1
            block = []
            while j < len(rest) and rest[j].strip():
                block.append(rest[j])
                j += 1
            return ln[2:].strip(), '\n'.join(block)
    return None, ''


@check('speculation-is-marked', 'tree',
       "a speculative document under spec/ or record/ carries all four of "
       "its markers or none of them: the SPECULATIVE_ filename prefix "
       "requires a matching title, `kind: proposal`, a drafted/abandoned "
       "status and a warning block directly under the heading -- and, in the "
       "other direction, a document whose title or opening paragraph calls "
       "itself speculative must carry the prefix",
       "the PULL REQUEST, which is the fourth marker the practice asks for "
       "and the one no tree-scoped check can see: a gate runs against files, "
       "and a pull-request body lives on a hosting platform it cannot read "
       "offline or in continuous integration. That marker is prose, loaded "
       "at the `merge` gate instead. It is equally blind to a speculative "
       "document that says so NOWHERE -- no mechanism can read the "
       "conversation an idea came from and tell an intention from a "
       "brainstorm, so this catches DRIFT between the markers, never a "
       "document that never made the claim. And it does not judge the "
       "register: prose written in the voice of a plan ('ships in March', "
       "an owner named) passes as long as the four markers are consistent.")
def _speculation_is_marked(ctx):
    try:
        import doc_lifecycle as dl
    except Exception as e:
        raise NotApplicable(f'tools/doc_lifecycle.py did not import: {e}')
    scan_dirs = [d for d in dl.SCAN_DIRS if (ROOT / d).is_dir()]
    if not scan_dirs:
        raise NotApplicable('this repo has no spec/ or record/ tree')

    findings = []
    for d in scan_dirs:
        for p in sorted((ROOT / d).rglob('*.md')):
            rel = p.relative_to(ROOT).as_posix()
            text = p.read_text(encoding='utf-8', errors='ignore')
            fm, _body = dl.parse_frontmatter(text)
            if not fm:
                continue                      # unstamped: document-status-header's finding, not this one
            title = (fm.get('title') or '').strip().strip('"\'')
            heading, lede = _spec_heading_and_lede(text)
            prefixed = p.name.startswith(_SPEC_PREFIX)
            claims = bool(_SPEC_WORD_RE.search(title)
                          or _SPEC_LEDE_RE.search(lede))

            if prefixed:
                if not title.lower().startswith('speculative'):
                    findings.append(Finding(rel, (
                        'the filename says SPECULATIVE_ and the title does not '
                        'open with "Speculative" -- a search hit shows the title '
                        'and never the path')))
                if heading is not None and not heading.lower().startswith('speculative'):
                    findings.append(Finding(rel, (
                        'the `#` heading does not open with "Speculative", so the '
                        'rendered document does not say what the filename says')))
                kind = (fm.get('kind') or '').strip()
                status = (fm.get('status') or '').strip()
                if kind != 'proposal':
                    findings.append(Finding(rel, (
                        f'kind is `{kind or "unset"}`; a speculative document is '
                        f'`proposal` (see spec/DOCUMENT_LIFECYCLE.md)')))
                elif status not in _SPEC_STATUSES:
                    findings.append(Finding(rel, (
                        f'status is `{status or "unset"}`; a speculative document '
                        f'is `drafted` or `abandoned`. `{status}` means somebody '
                        f'decided to do it, at which point it is not speculative '
                        f'any more and the markers come off (a rename -- see '
                        f'practices/rename-updates-links.md)')))
                if not lede.lstrip().startswith('>'):
                    findings.append(Finding(rel, (
                        'no warning block directly under the heading -- a reader '
                        'who opens the file must be told before the content that '
                        'nobody has decided this')))
            elif claims:
                findings.append(Finding(rel, (
                    'calls itself speculative in its title or opening paragraph '
                    'but the filename does not -- rename it to '
                    f'{_SPEC_PREFIX}<name>.md, so a file listing says it too')))
    return findings


# The run's full account, owed once the four hand-worked passes are in the
# ledger (Morgan, 2026-10-11, after that day's run left it out until asked).
# Runs dated before the rule are not judged: a consumer with an older run and
# no account would otherwise be refused for a debt nobody owed at the time.
_VDC_LEDGER = 'record/very-deep-check-ledger.json'
_VDC_WRITE_UP = 'spec/VERY_DEEP_CHECK_LATEST_RUN.md'
_VDC_PASSES = {'1', '2', '3', '4'}
_VDC_RULE_DATE = '2026-10-11'
# From 2026-10-17 the account also lists what runs before and after each
# move (Morgan: "It should list this ... the push to staging, the push to
# main ... and the same for debut"), written by the CHECKS BY STAGE section.
_VDC_STAGES_HEADING = re.compile(r'^## Checks by stage\s*$', re.M)
_VDC_STAGES_DATE = '2026-10-17'
# From 2026-10-18 it also carries the test review (Morgan, 2026-10-17:
# "review all TESTS to see if all tests are relevant and important ...
# Write all this in the result doc"), written by the TEST WORTH section. A
# day later than the rule, so the run already finished on 2026-10-17 is not
# refused for a section nobody owed it.
_VDC_TESTS_HEADING = re.compile(r'^## Test review\s*$', re.M)
_VDC_TESTS_DATE = '2026-10-18'
# From 2026-11-01 it also carries the long Rules the run reviewed (Morgan,
# 2026-10-31, strength: assented: "maybe we add to very deep check to always
# review like the 25% of all the rules that are the longest in that repo and
# shorten them like you did?"), listed by the LONGEST RULES section, each
# with the session's verdict. The day after the rule, as for the test review.
_VDC_LONG_RULES_HEADING = re.compile(r'^## Long Rules\s*$', re.M)
_VDC_LONG_RULES_DATE = '2026-11-01'
# From 2026-11-01 the account is held to what the run did, not only to its
# headings (Morgan, 2026-10-31, strength: decided: "why didnt this run do
# it? How do we make sure future runs do it?" and "Update the very deep
# instructions so to fix this in the future"). The 2026-10-30 run recorded
# question 27 as "Not judged this run", lost 62 incident verdicts with a
# scratch file, copied the quiet-sections answer from the run before, and
# left blocks measured before its own fixes; each is refused here now.
_VDC_GUARDS_DATE = '2026-11-01'
_VDC_SKIP_LINE = re.compile(
    r"^\W*Skipped with the person['\u2019]s words:\**\s*\S", re.M)
_VDC_INCIDENTS_HEADING = re.compile(r'^## Incidents\s*$', re.M)
_VDC_QUIET_HEADING = re.compile(r'^#{2,3} Quiet sections\b.*$', re.M)
_VDC_PASS2_HEADING = re.compile(r'^## Pass 2\b.*$', re.M)
_VDC_QUESTION_ROW = re.compile(
    r'^\s*(?:[-*]|\|)\s*\**(?:Q(?:uestion)?\s*)?(\d+[a-z]?)\b\**[^\n]*?'
    r'\b(answered|partly|not attempted)\b', re.M | re.I)
_VDC_SCHEDULES = 'record/automated_actions.md'
# The blocks that showed fixed bugs on 2026-10-30; each is stamped when the
# tool measures it (very_deep_check.RUN_BLOCK_STAMP).
_VDC_STAMPED_BLOCKS = ('warnings', 'checks-by-stage', 'set-independence',
                       'test-review')
_VDC_STAMP = re.compile(r'<!--vdc-measured:\s*(\S+)\s*-->')
_VDC_STEP2 = ("python3 tools/verify_harness.py --all --record-times "
              "--because 'very deep check, step 2'")


def _vdc_section(text, heading):
    """-> the text under the first line `heading` matches, to the next `## `
    heading (a `### ` inside it stays in), or None."""
    m = heading.search(text)
    if not m:
        return None
    nxt = re.compile(r'^## ', re.M).search(text, m.end())
    return text[m.end():nxt.start() if nxt else len(text)]


def _vdc_when(value):
    """-> an aware datetime from an ISO stamp or a bare date, else None."""
    import datetime
    try:
        d = datetime.datetime.fromisoformat(str(value or '').strip())
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def _vdc_git_dates(*paths):
    """-> [author date] of the commits here touching `paths`, newest first;
    [] when git cannot say (not a repository, a shallow edge)."""
    try:
        out = subprocess.run(['git', '-C', str(ROOT), 'log', '--format=%aI',
                              '-n', '400', '--', *paths],
                             capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode != 0:
        return []
    return [d for d in (_vdc_when(l) for l in out.stdout.split()) if d]


def _vdc_pass2_questions():
    """-> the Pass 2 question numbers ('1', '8a', ...) the practice in force
    here lists, or [] when its file cannot be found."""
    cands = [ROOT / 'practices' / 'very-deep-check.md']
    try:
        import precedent_resolve as _pr
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
        cands += [ROOT / s['path'] / 'practices' / 'very-deep-check.md'
                  for s in cfg.get('sources') or []
                  if _pr.declared_level(s) == 'universal' and s.get('path')]
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    for f in cands:
        if f.is_file():
            text = f.read_text(encoding='utf-8', errors='ignore')
            sec = _vdc_section(text, re.compile(r'^### Pass 2\b.*$', re.M)) or ''
            sec = re.split(r'^### ', sec, maxsplit=1, flags=re.M)[0]
            return re.findall(r'^(\d+[a-z]?)\. \*\*', sec, re.M)
    return []


def _vdc_account_holds(run, runs, text):
    """-> [problem]: what the account of `run` (dated _VDC_GUARDS_DATE or
    later) leaves undone, each with its remedy."""
    date = str(run.get('date') or '')
    where = f"the run of {run.get('run_id') or date}"
    start = _vdc_when(run.get('run_id')) or _vdc_when(date)
    rows = {c.get('name'): c for c in run.get('components') or []}
    out = []

    # Question 27: every test TEST WORTH listed carries a verdict, on times
    # from this run -- or the person's words agreeing to skip it.
    sec = _vdc_section(text, _VDC_TESTS_HEADING) or ''
    if not _VDC_SKIP_LINE.search(sec):
        why = []
        for label, body in re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |\Z)', sec,
                                      re.M | re.S):
            m = re.search(r'Never judged: (\d+)\. To judge again: (\d+)\. '
                          r'Cheapen or retire owed: (\d+)\.', body)
            if m and any(int(n) for n in m.groups()):
                why.append(f'{label.strip()} still has {m.group(1)} never '
                           f'judged, {m.group(2)} to judge again and '
                           f'{m.group(3)} cheapen or retire owed')
            if label.strip() == 'this checkout':
                tm = re.search(r'Times measured ([^\n]*)', body)
                timed = re.search(r'(\d+) timed', body)
                dates = re.findall(r'\d{4}-\d{2}-\d{2}', tm.group(1)) if tm else []
                if timed and int(timed.group(1)) and (not dates or max(dates) < date):
                    why.append(f'this checkout\'s test times were measured '
                               f'{max(dates) if dates else "on no recorded date"}, '
                               f'before this run')
        n_here = ((rows.get('TEST WORTH') or {}).get('to_judge') or {}).get(
            'this checkout') or 0
        if n_here:
            try:
                # Built a segment at a time: the verdicts are this repo's
                # own file, never vendored, and the literal spelling is what
                # vendored-engine-file-refs-resolve scans for.
                verdicts = json.loads((ROOT / 'tools').joinpath('test_verdicts.json')
                                      .read_text(encoding='utf-8')).get('verdicts') or {}
            except (OSError, ValueError, AttributeError):
                verdicts = {}
            if not any(isinstance(v, dict) and str(v.get('date') or '') >= date
                       for v in verdicts.values()):
                why.append(f'TEST WORTH listed {n_here} test(s) here to judge '
                           f'and tools/test_verdicts.json holds no verdict '
                           f'dated {date} or later')
        if not sec.strip():
            why.append('the account has no `## Test review` section')
        if why:
            out.append(
                f'{where}: question 27 is not done -- {"; ".join(why)}. Judge '
                f'every test TEST WORTH listed (keep with its importance, '
                f'cheapen, or retire) in tools/test_verdicts.json, re-time '
                f'with `{_VDC_STEP2}` if the times predate the run, then '
                f'`python3 tools/very_deep_check.py --refresh-tests`; or, if '
                f'the person agreed to skip it, quote them in that section on '
                f'a line opening `Skipped with the person\'s words:` '
                f'(practices/very-deep-check.md, Pass 2 question 27)')

    # Question 20: a verdict line for every incident INCIDENT COVERAGE listed.
    ic = rows.get('INCIDENT COVERAGE') or {}
    listed = ic.get('listed')
    sec = _vdc_section(text, _VDC_INCIDENTS_HEADING)
    if (listed or listed is None) and not (sec and _VDC_SKIP_LINE.search(sec)):
        lines = (sec or '').splitlines()
        bare = [s for s in (listed or [])
                if not any(s in l and len(re.sub(r'[\W_]+', '',
                                                 l.replace(s, ''))) >= 3
                           for l in lines)]
        if sec is None or bare:
            out.append(
                f'{where}: question 20 is not done -- '
                + ('the account has no `## Incidents` section'
                   if sec is None else
                   f'{len(bare)} of the {len(listed)} incident(s) INCIDENT '
                   f'COVERAGE listed have no verdict line: '
                   f'{", ".join(bare[:6])}{" ..." if len(bare) > 6 else ""}')
                + '. Write `## Incidents` with one line per incident, its '
                f'slug and what now prevents a recurrence (a check with a '
                f'planted case, a check with none yet, or nothing, '
                f'deliberately, and why), or quote the person agreeing to skip '
                f'it on a line opening `Skipped with the person\'s words:` '
                f'(practices/very-deep-check.md, Pass 2 question 20)')

    # The component ledger, read for this run: its quiet and unmeasured
    # sections answered under a heading that names this run's date.
    try:
        import very_deep_check as vdc
        upto = runs[:runs.index(run) + 1]
        owed = ([q[0] for q in vdc.quiet_sections(upto)]
                + vdc.unmeasured_sections(run))
    except (ImportError, ValueError, AttributeError):
        owed = []
    sec = _vdc_section(text, _VDC_QUIET_HEADING)
    if sec is None:
        rec = ROOT / 'spec' / 'VERY_DEEP_CHECK.md'
        if rec.is_file():
            sec = _vdc_section(rec.read_text(encoding='utf-8', errors='ignore'),
                               _VDC_QUIET_HEADING)
    short = lambda n: n.split(' -- ')[0].strip()
    missing = [short(n) for n in owed
               if short(n).lower() not in (sec or '').lower()]
    if sec is None or date not in sec or missing:
        why = ('no `### Quiet sections, answered` heading in the account or '
               'the run record' if sec is None else
               f'it does not name this run\'s date, {date}' if date not in sec
               else f'it does not answer {", ".join(missing)}')
        out.append(
            f'{where}: the component ledger was not read for this run -- '
            f'{why}. Read the COMPONENT LEDGER the tool printed for this run '
            f'and answer each section it names as quiet (keep, cheapen or '
            f'retire, and why) and each it could not measure, under '
            f'`### Quiet sections, answered`, naming {date}'
            + (f'; this run owes: {", ".join(short(n) for n in owed)}'
               if owed else '')
            + ' (practices/very-deep-check.md, "The component ledger")')

    # Pass 2's questions, every one with its answer.
    want = _vdc_pass2_questions()
    sec = _vdc_section(text, _VDC_PASS2_HEADING) or ''
    have = {m.group(1).lower() for m in _VDC_QUESTION_ROW.finditer(sec)}
    gap = [q for q in want if q.lower() not in have]
    if gap:
        out.append(
            f'{where}: Pass 2 does not list every question -- missing '
            f'{", ".join(gap)}. Under `## Pass 2`, one row or bullet per '
            f'question, its number first, saying answered, partly or not '
            f'attempted (practices/very-deep-check.md, Pass 2)')

    # Pass 4's schedules inventory, rewritten or confirmed in this run.
    sched = ROOT / _VDC_SCHEDULES
    stext = sched.read_text(encoding='utf-8', errors='ignore') if sched.is_file() else ''
    touched = _vdc_git_dates(_VDC_SCHEDULES)
    confirmed = any(max(re.findall(r'\d{4}-\d{2}-\d{2}', l) or ['']) >= date
                    for l in stext.splitlines() if 'unchanged' in l.lower())
    if not (confirmed or (touched and start and touched[0] >= start)):
        out.append(
            f'{where}: {_VDC_SCHEDULES} was not '
            + ('written' if not sched.is_file() else 'rewritten or confirmed')
            + f' in this run. Pass 4 rewrites it, or, when nothing changed, '
            f'adds a line saying so: `Confirmed unchanged on {date}.` '
            f'(practices/very-deep-check.md, Pass 4)')

    # The generated blocks, measured after the run's last fix.
    recorded = [d for d in (_vdc_when(p.get('recorded'))
                            for p in run.get('passes') or []) if d]
    if start and recorded:
        fixes = [d for d in _vdc_git_dates('tools', 'practices')
                 if start <= d <= max(recorded)]
        if fixes:
            stale = []
            for name in _VDC_STAMPED_BLOCKS:
                m = re.search(r'<!--vdc-embed:' + re.escape(name) + r'\b[^>]*-->'
                              r'(.*?)<!--/vdc-embed:' + re.escape(name) + '-->',
                              text, re.S)
                st = _VDC_STAMP.search(m.group(1)) if m else None
                when = _vdc_when(st.group(1)) if st else None
                if m and (when is None or when < fixes[0]):
                    stale.append(f'{name} ({st.group(1) if st else "no stamp"})')
            if stale:
                out.append(
                    f'{where}: the account\'s generated blocks predate the '
                    f'run\'s last fix ({fixes[0].isoformat()}): '
                    f'{", ".join(stale)}. Run `python3 tools/very_deep_check.py '
                    f'--refresh-blocks` after the last fix and commit the '
                    f'account (practices/very-deep-check.md, "The run\'s full '
                    f'account")')
    return out


@check('very-deep-check', 'tree',
       "once the last completed very deep check in "
       "record/very-deep-check-ledger.json has all four passes recorded, "
       "spec/VERY_DEEP_CHECK_LATEST_RUN.md exists and its `opened:` date is "
       "that run's date or later -- the run's full account was written, not "
       "left for the person to ask for -- and, for a run from 2026-10-17 on, "
       "it carries a `## Checks by stage` section, from 2026-10-18 on a "
       "`## Test review` section, and from 2026-11-01 on a `## Long Rules` "
       "section; and, from 2026-11-01, that the account shows the work done: "
       "every test TEST WORTH listed judged on this run's times, a verdict "
       "line per incident INCIDENT COVERAGE listed (or, for either, a line "
       "quoting the person agreeing to skip it), the component ledger's "
       "quiet and unmeasured sections answered under this run's date, every "
       "Pass 2 question listed with its answer, record/automated_actions.md "
       "rewritten or confirmed in the run, and the stamped blocks measured "
       "after the run's last commit to tools/ or practices/",
       "whether the account is any GOOD: a file with the right date and "
       "nothing in it passes. It also cannot see a run whose passes were "
       "never recorded with --record-pass, which is the other half of the "
       "same practice, and it does not judge runs dated before "
       "2026-10-11, when the account became mandatory.")
def _very_deep_check_write_up(ctx):
    ledger = ROOT / _VDC_LEDGER
    if not ledger.is_file():
        raise NotApplicable(f'no {_VDC_LEDGER}: no very deep check has run here')
    try:
        runs = json.loads(ledger.read_text(encoding='utf-8')).get('runs') or []
    except ValueError as e:
        return [Finding(_VDC_LEDGER, f'does not parse ({e})')]
    done = [r for r in runs if r.get('completed', True)]
    if not done:
        return []
    run = done[-1]
    date = str(run.get('date') or '')
    recorded = {str(p.get('pass')) for p in run.get('passes') or []}
    if date < _VDC_RULE_DATE or not _VDC_PASSES <= recorded:
        return []                             # run predates the rule, or still in progress
    where = f"the run of {run.get('run_id') or date}"
    path = ROOT / _VDC_WRITE_UP
    if not path.is_file():
        return [Finding(_VDC_WRITE_UP, (
            f'{where} has all four passes recorded and no account was written '
            f'-- write this file for it before the run is called done '
            f'(practices/very-deep-check.md)'))]
    m = re.search(r'^opened:\s*(\S+)', path.read_text(encoding='utf-8',
                                                      errors='ignore'), re.M)
    opened = m.group(1).strip('"\'') if m else ''
    if opened < date:
        return [Finding(_VDC_WRITE_UP, (
            f'{where} has all four passes recorded, but this account is '
            f'still for the run opened {opened or "(no opened: date)"} -- '
            f'rewrite it for this run, with `opened: {date}`, before the run '
            f'is called done (practices/very-deep-check.md)'))]
    if date >= _VDC_STAGES_DATE and not _VDC_STAGES_HEADING.search(
            path.read_text(encoding='utf-8', errors='ignore')):
        return [Finding(_VDC_WRITE_UP, (
            f'{where} has no `## Checks by stage` section -- what runs before '
            f'and after Booked, Produce and the Debut. Its CHECKS BY STAGE '
            f'section writes it; re-run python3 tools/very_deep_check.py, or '
            f'restore the block if the rewrite dropped it '
            f'(practices/very-deep-check.md, Pass 2 question 25)'))]
    if date >= _VDC_TESTS_DATE and not _VDC_TESTS_HEADING.search(
            path.read_text(encoding='utf-8', errors='ignore')):
        return [Finding(_VDC_WRITE_UP, (
            f'{where} has no `## Test review` section -- whether every test '
            f'still tests something in use, and is worth its time for how '
            f'much it matters. Its TEST WORTH section writes it; re-run '
            f'python3 tools/very_deep_check.py --refresh-tests, or restore '
            f'the block if the rewrite dropped it '
            f'(practices/very-deep-check.md, Pass 2 question 27)'))]
    if date >= _VDC_LONG_RULES_DATE and not _VDC_LONG_RULES_HEADING.search(
            path.read_text(encoding='utf-8', errors='ignore')):
        return [Finding(_VDC_WRITE_UP, (
            f'{where} has no `## Long Rules` section -- the longest quarter '
            f'of each repo\'s active Rules, each with the session\'s verdict, '
            f'kept or cut. Its LONGEST RULES section writes the list; re-run '
            f'python3 tools/very_deep_check.py, or restore the block if the '
            f'rewrite dropped it (practices/very-deep-check.md, Pass 3)'))]
    if date >= _VDC_GUARDS_DATE:
        return [Finding(_VDC_WRITE_UP, msg) for msg in _vdc_account_holds(
            run, runs, path.read_text(encoding='utf-8', errors='ignore'))]
    return []


@check('vendored-engine-file-refs-resolve', 'tree',
       "every hardcoded `_ENGINE_DIR / '<name>'` or `ROOT / 'tools' / '<name>'` "
       "path inside a tools/*.py file names a file that actually exists under "
       "this repo's own tools/",
       "whether the referenced file's CONTENT is current or correct, and "
       "whether a file with no hardcoded reference to it at all (nothing in "
       "tools/*.py names its path this way) was itself supposed to be here -- "
       "only that a path this code already commits to finding is actually "
       "there. It scans the `_ENGINE_DIR / '<name>'` and "
       "`ROOT / 'tools' / '<name>'` spellings only, not an equivalent path "
       "built any other way (an f-string, a joined variable).",
       practice_backed=False,
       # Its subject IS a received file: a consumer's vendored engine file
       # naming a companion that never arrived there. BestPractice holds
       # every companion, so only the consumer's run can see it, and the
       # remedy (refresh the engine) is the consumer's.
       judges_received=True)
def _vendored_engine_file_refs_resolve(ctx):
    tools_dir = ROOT / 'tools'
    findings = []
    for p in _tools_py(tools_dir):
        # THE HARNESS IS NEVER VENDORED, AND NAMES ABSENT FILES ON PURPOSE
        # (2026-10-17). A case asserting that a retired script is gone has to
        # spell its path, and this check refused it as a missing companion;
        # the case was rewritten to hide the name. verify_harness.py ships to
        # no repository, so no repository can be stranded by what it names.
        if p.name == 'verify_harness.py':
            continue
        text = p.read_text(encoding='utf-8', errors='ignore')
        for m in _ENGINE_REF_RE.finditer(text):
            name = m.group(1) or m.group(2)
            if name in _ENGINE_REF_ABSENT_OK:
                continue
            if not (tools_dir / name).exists():
                findings.append(Finding(
                    f'tools/{p.name}',
                    f"references tools/{name}, which does not exist locally "
                    f"-- a vendored engine file naming a companion that was "
                    f"never copied over is exactly how the project's own prior notes repository "
                    f"ended up with a hard-crashing precedent_gate.py "
                    f"(2026-09-06, missing routing_scope.json)"))
    return findings


@check('vendored-import-refs-resolve', 'tree',
       "every module-level `import X` / `from X import ...` inside a "
       "tools/*.py file that is itself vendored (in "
       "precedent_vendor_engine.py's ENGINE_FILES or CONSUMER_ENGINE_FILES) "
       "names a local tools/ module that travels in that SAME list -- a "
       "vendored file importing a companion the receiving repo never gets "
       "crashes with ModuleNotFoundError on its first real run",
       "an import inside a function or method body (this repo's own "
       "established convention for a deliberately lazy or optional "
       "dependency, used throughout this very file) -- module-level only, "
       "on purpose, so that convention is never flagged; a relative import "
       "(`from . import x`); a dynamic import (`importlib`, `__import__`); "
       "and any import whose target is not a same-directory tools/*.py "
       "file at all (stdlib, a third-party package, a materialized "
       "tools/checks/ script)",
       practice_backed=False)
def _vendored_import_refs_resolve(ctx):
    import precedent_vendor_engine as pve

    tools_dir = ROOT / 'tools'
    local_modules = {p.stem for p in _tools_py(tools_dir)}
    findings = []
    for kind, file_list in sorted(pve.KINDS.items()):
        vendored = {n[:-3] for n in file_list if n.endswith('.py')}
        list_name = 'ENGINE_FILES' if kind == 'source' else 'CONSUMER_ENGINE_FILES'
        for name in sorted(vendored):
            path = tools_dir / f'{name}.py'
            if not path.is_file():
                continue  # vendored-engine-file-refs-resolve's own territory
            try:
                tree = ast.parse(path.read_text(encoding='utf-8', errors='ignore'),
                                 filename=str(path))
            except SyntaxError:
                continue
            imported = set()
            for node in tree.body:  # MODULE LEVEL ONLY -- see blind_to above
                if isinstance(node, ast.Import):
                    imported.update(a.name.split('.')[0] for a in node.names)
                elif (isinstance(node, ast.ImportFrom) and node.level == 0
                      and node.module):
                    imported.add(node.module.split('.')[0])
            for mod in sorted(imported & local_modules - vendored):
                findings.append(Finding(
                    f'tools/{name}.py',
                    f"({kind} kind) imports tools/{mod}.py at module level, "
                    f"which is not in precedent_vendor_engine.py's {list_name} "
                    f"-- a {kind} set that receives {name}.py will not receive "
                    f"{mod}.py, and crashes with ModuleNotFoundError importing "
                    f"it on its first real run (caught directly, 2026-09-19: "
                    f"precedent_check.py imported tools/parse_check.py this way "
                    f"and broke check_installer_produces_a_clean_install)"))
    return findings


# Keys that name a DECLARED branch. Three distinct questions get answered by
# a declaration rather than by inference, and a file answering ANY of them is
# not the failure this check is about:
#   base_branch     -- what lineage THIS repo's own work belongs to
#   branch          -- which branch a VENDORED copy tracks (checkin.py reads
#                      it from process/manifest.json's `upstream`)
#   SOURCE_BRANCH   -- which branch the engine is seeded from
_DECLARED_BRANCH_KEYS = ('base_branch', 'branch')

# Exemptions, each with the reason it is not an inference. Kept as a table
# rather than a bare name list because an unexplained exemption is how a
# check quietly stops covering the thing it was written for.
_BASE_BRANCH_INFERENCE_OK = {
    'verify_harness.py':
        "does not INFER a base branch -- it CONSTRUCTS throwaway fixture "
        "repositories and sets refs/remotes/origin/HEAD on them on purpose, "
        "including the negative controls for this very family of bugs",
    'precedent_check.py':
        "this file, whose own scan for the pattern necessarily contains it",
}


def _unguarded_branch_inferences(text):
    """-> sorted names of the FUNCTIONS that infer a base branch from
    `refs/remotes/origin/HEAD` without a declared branch being read first.

    Function-level, not file-level, and that took three attempts to get
    right -- each earlier version passed its own negative control, which is
    the only reason the weakness showed at all.

    v1 asked whether the FILE contained the literal `get('base_branch')`.
    Deleting the helper from doc_lint.py and renaming it left that literal
    in the dead body, and the control came back green: a check a file
    passes by containing the right *words*.

    v2 asked whether the file made a real declared-branch CALL anywhere,
    via AST. Same control, same green -- the dead helper's call was still a
    call.

    v3, here, asks the actual question: the function doing the inferring
    must itself read a declaration, or be called by a function that does.
    The one-hop allowance is not slack; it is checkin.py's real shape,
    where `_tracked_branch()` reads the manifest's `upstream.branch` and
    delegates to `_default_branch(clone)` only as the fallback. Requiring
    the read inside the leaf would have flagged the one resolver in this
    tree that was already correct.
    """
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    docstrings = set()
    for node in ast.walk(tree):
        body = getattr(node, 'body', None) if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                   ast.AsyncFunctionDef)) else None
        if body and isinstance(body[0], ast.Expr) and \
                isinstance(body[0].value, ast.Constant) and \
                isinstance(body[0].value.value, str):
            docstrings.add(id(body[0].value))

    def infers(fn):
        # A mention in a comment or docstring is prose, not an inference.
        # precedent_vendor_engine.py's only occurrence is a docstring
        # explaining checkin.py's old behaviour; flagging a file for
        # DESCRIBING the bug it already fixed trains people to ignore the
        # check.
        return any(isinstance(n, ast.Constant) and isinstance(n.value, str)
                   and id(n) not in docstrings
                   and 'refs/remotes/origin/HEAD' in n.value
                   for n in ast.walk(fn))

    def reads_declaration(fn):
        for n in ast.walk(fn):
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Name) and f.id in (
                        '_declared_base_branch', 'declared_base_branch'):
                    return True
                if isinstance(f, ast.Attribute) and f.attr == 'get' and n.args \
                        and isinstance(n.args[0], ast.Constant) \
                        and n.args[0].value in _DECLARED_BRANCH_KEYS:
                    return True
            if isinstance(n, ast.Name) and n.id == 'SOURCE_BRANCH' \
                    and isinstance(n.ctx, ast.Load):
                return True
        return False

    def calls(fn):
        return {n.func.id for n in ast.walk(fn)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}

    fns = [n for n in ast.walk(tree)
           if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    guarded_callers = {name for fn in fns if reads_declaration(fn)
                       for name in calls(fn)}
    return sorted(fn.name for fn in fns if infers(fn)
                  and not reads_declaration(fn)
                  and fn.name not in guarded_callers)


@check('workflow-file-outside-vendoring', 'tree',
       "every .github/workflows/*.yml or *.yaml file that changed is either "
       "the one file this repo's kind vendors through "
       "precedent_vendor_engine.py, or already a known "
       "RETIRED_CI_WORKFLOW_FILES entry -- anything else is named, once, as "
       "worth a second look",
       "whether a flagged file is actually a leftover or a legitimate "
       "hand-authored check -- this function cannot tell, on purpose (see "
       "precedent_vendor_engine._untracked_ci_workflow_files's own "
       "docstring), so it never guesses. Fires only when this repo has a "
       "tools/ENGINE_MANIFEST.json to compare against (never in "
       "BestPractice itself, the engine's own origin) and only for the "
       "'tree'-scope tiers this repo's own rotation/applies_to logic "
       "selects, same as every other tree-scope check here.",
       advisory=True,
       advisory_term={'term': 'permanent',
                      'why': 'it cannot tell a leftover workflow from a '
                             'legitimate hand-authored one, on purpose, so '
                             'it names the file and a person decides'})
def _workflow_file_outside_vendoring(ctx):
    import precedent_vendor_engine as pve

    manifest = _engine_manifest()
    if not manifest:
        raise NotApplicable('no tools/ENGINE_MANIFEST.json -- this repo has '
                            'never vendored the engine, or is the engine\'s '
                            'own origin, so there is nothing to compare '
                            'against')
    untracked = pve._untracked_ci_workflow_files(ctx.root, manifest)

    # DECLARED DECLINE (practice: checks-carry-a-declared-decline). A
    # correct repo can legitimately carry an untracked workflow file on
    # purpose -- a real dependent repo's own light-check.yml is the real
    # incident this exists for -- so there has to be a clean way to say so
    # once, with a reason, rather than being flagged on every touch forever.
    # Same shape as filename_separator_exempt: mandatory reason, and an
    # entry naming a path this run does NOT find untracked is reported
    # rather than silently accepted -- an exemption that has outlived what
    # it exempted is a hole nobody can see otherwise.
    exempt = {}
    try:
        cfg = json.loads((ctx.root / 'precedent.json').read_text(encoding='utf-8'))
        for e in cfg.get('ci_workflow_outside_vendoring_exempt') or []:
            if e.get('reason') and e.get('path'):
                exempt[e['path']] = e['reason']
    except (OSError, ValueError):
        pass

    findings = []
    for rel in untracked:
        if rel in exempt or pve._person_approved_workflow(ctx.root, rel, _approval_problem):
            continue
        findings.append(Finding(
            rel,
            'not in this repo\'s tracked ci_workflow_files, and not a known '
            'retired entry -- verify by content, never by name (practice: '
            'workflow-file-outside-vendoring): if this is a deliberate, '
            'hand-authored check, declare it in precedent.json\'s '
            'ci_workflow_outside_vendoring_exempt with a reason; if it '
            'turns out to be a leftover copy of something the vendored '
            'engine already provides, retire it upstream rather than '
            'deleting it here on a guess'))
    stale_exempt = sorted(set(exempt) - set(untracked))
    for rel in stale_exempt:
        findings.append(Finding(
            rel,
            f'declared in ci_workflow_outside_vendoring_exempt '
            f'("{exempt[rel]}"), but this run does not find it untracked -- '
            f'either it is gone, or it is now tracked, or it is now a known '
            f'retired entry. A stale exemption is a hole nobody sees '
            f'otherwise; remove the entry once you have confirmed which.'))
    return findings


# The approval record a workflow file needs (practice: ci-workflow-approved).
GITHUB_CI_APPROVED_KEY = 'github_ci_approved'
_APPROVAL_DATE = re.compile(r'\b20\d\d-\d\d-\d\d\b')
_APPROVAL_QUOTE = re.compile(r'"[^"]{3,}"|“[^”]{3,}”')


# What a workflow can be made to run more of: a new event, a branch or type
# or path it now fires on, a schedule, a job (EXPAND, a new one is growth);
# and the filters that keep it from firing (NARROW, losing one is growth).
_WF_LIST_KEYS = ('branches', 'types', 'paths', 'tags')
_WF_NARROW_KEYS = ('branches-ignore', 'paths-ignore', 'tags-ignore')


def _workflow_reach(text):
    """-> (expand, narrow): two sets of atoms describing what a workflow (or
    a workflow template) runs and when, read from its text without a YAML
    library (the engine needs none). Indentation decides the nesting, the
    way every workflow this repo ships is written."""
    expand, narrow = set(), set()
    lines = [l.split(' #', 1)[0].rstrip() for l in text.splitlines()
             if l.strip() and not l.lstrip().startswith('#')]
    section, event, key, job = None, None, None, None
    for line in lines:
        ind = len(line) - len(line.lstrip(' '))
        body = line.strip()
        if ind == 0:
            section, event, key = None, None, None
            m = re.match(r'["\']?(on|jobs)["\']?:\s*(.*)$', body)
            if m:
                section = m.group(1)
                inline = m.group(2).strip()
                if section == 'on' and inline:
                    for ev in re.findall(r'[\w-]+', inline):
                        expand.add(f'event:{ev}')
            continue
        if section == 'jobs' and ind == 2 and body.endswith(':'):
            job = body[:-1].strip()
            expand.add(f'job:{job}')
        elif section == 'jobs' and ind == 4 and body.startswith('strategy:'):
            # A matrix multiplies a job: as much growth as a new one.
            expand.add(f'matrix:{job}')
        elif section == 'on' and ind == 2:
            m = re.match(r'([\w-]+):\s*(.*)$', body)
            if m:
                event, key = m.group(1), None
                expand.add(f'event:{event}')
        elif section == 'on' and event and ind == 4:
            m = re.match(r'([\w-]+):\s*(.*)$', body)
            key = m.group(1) if m else None
            if key in _WF_LIST_KEYS:
                narrow.add(f'{event}:has-{key}')
            items = re.findall(r'[^\[\],\s"\']+', m.group(2)) if m and m.group(2) else []
            for it in items:
                if key in _WF_LIST_KEYS:
                    expand.add(f'{event}:{key}:{it}')
                elif key in _WF_NARROW_KEYS:
                    narrow.add(f'{event}:{key}:{it}')
        elif section == 'on' and event and ind >= 6 and key:
            it = body.lstrip('- ').strip().strip('"\'')
            if body.startswith('- cron:') or 'cron:' in body:
                expand.add(f'cron:{body.split("cron:", 1)[1].strip()}')
            elif key in _WF_LIST_KEYS and body.startswith('-'):
                expand.add(f'{event}:{key}:{it}')
            elif key in _WF_NARROW_KEYS and body.startswith('-'):
                narrow.add(f'{event}:{key}:{it}')
    return expand, narrow


def _workflow_growth(before, after):
    """-> what `after` runs that `before` did not: new expand atoms, and
    narrowing filters `before` had that `after` dropped for an event it
    still has. None for `before` means a new file, all of it growth."""
    exp_a, nar_a = _workflow_reach(after)
    if before is None:
        return sorted(exp_a)
    exp_b, nar_b = _workflow_reach(before)
    events = {a.split(':', 1)[1] for a in exp_a if a.startswith('event:')}
    lost = {n for n in nar_b - nar_a if n.split(':', 1)[0] in events}
    grown = exp_a - exp_b

    # A LIST WHERE THERE WAS NONE NARROWS (2026-10-10). An event with no
    # `branches:` list fires on every branch, so giving it one -- `push:
    # branches: [main]` in place of `branches-ignore: [old-name]` -- is less
    # CI, and it was refused as "more". A listed item is growth only where
    # the event already had a list of that kind, or where the item is one
    # the old filter excluded; a dropped `-ignore` filter is not growth when
    # a list of the same kind now stands in its place and does not bring
    # back what it ignored.
    def _parts(atom):
        bits = atom.split(':', 2)
        return bits if len(bits) == 3 else (None, None, None)

    def _listed_growth(atom):
        ev, key, it = _parts(atom)
        if key not in _WF_LIST_KEYS:
            return True
        return (f'{ev}:has-{key}' in nar_b
                or f'{ev}:{key}-ignore:{it}' in nar_b)

    def _ignore_lost(atom):
        ev, key, it = _parts(atom)
        if not key or not key.endswith('-ignore'):
            return True
        listed = key[:-len('-ignore')]
        if f'{ev}:has-{listed}' in nar_a:
            return f'{ev}:{listed}:{it}' in exp_a
        return True

    grown = {a for a in grown if _listed_growth(a)}
    lost = {n for n in lost if _ignore_lost(n)}
    # Jobs are counted, not named: GitHub bills per job, so three jobs
    # folded into one new one is less CI, not a new job. Until 2026-10-07 a
    # new name was growth whatever it replaced, and the change that put
    # BestPractice's three deep-check jobs into one was refused as "more".
    # The same for matrices.
    for kind in ('job:', 'matrix:'):
        if (sum(a.startswith(kind) for a in exp_a)
                <= sum(b.startswith(kind) for b in exp_b)):
            grown = {a for a in grown if not a.startswith(kind)}
    return sorted(grown | {f'no longer {n}' for n in lost})


# Where a workflow lives, or the template a workflow is written from.
_WORKFLOW_PATHS = re.compile(r'^(?:\.github/workflows/[^/]+\.ya?ml|'
                             r'templates/(?:.+/)?[^/]+\.ya?ml(?:\.template)?)$')


def _workflow_growth_findings(ctx, approved):
    """Findings for each workflow or workflow template this change makes
    run more -- a new event, branch, type, path, schedule or job, or a
    narrowing filter dropped -- that carries no approval of its current
    content in github_ci_approved. A fix that adds no CI work is not one
    (practice: ci-workflow-approved, 2026-09-30)."""
    import hashlib
    if ctx.range:
        base = ctx.range.split('...')[0].split('..')[0]
    else:
        base = _published_default_branch()
    if not base:
        return []
    mb = _git('merge-base', base, 'HEAD')
    if mb.returncode != 0:
        return []
    mb = mb.stdout.strip()
    r = _git('diff', '--name-only', '--diff-filter=AM', mb)
    # The engine's own copy of a shipped workflow, untouched since the
    # manifest recorded it, is upstream's to grow: its template was judged
    # where it was written. So is any file this repo received.
    tracked = (_engine_manifest() or {}).get('ci_workflows_sha256') or {}
    out = []
    for rel in sorted(set(r.stdout.split()) if r.returncode == 0 else ()):
        if not _WORKFLOW_PATHS.match(rel) or not (ctx.root / rel).is_file():
            continue
        if _received_owner(rel) is not None:
            continue
        if tracked.get(rel) == hashlib.sha256((ctx.root / rel).read_bytes()).hexdigest():
            continue
        after = (ctx.root / rel).read_text(encoding='utf-8', errors='replace')
        old = _git('show', f'{mb}:{rel}')
        grew = _workflow_growth(old.stdout if old.returncode == 0 else None, after)
        if not grew:
            continue
        entry = approved.get(rel)
        sha = hashlib.sha256((ctx.root / rel).read_bytes()).hexdigest()
        if isinstance(entry, dict) and _approval_problem(entry) is None \
                and entry.get('sha256') == sha:
            continue
        out.append(Finding(rel, f'this change makes it run more ({", ".join(grew[:6])}'
                                f'{", ..." if len(grew) > 6 else ""}) without the '
                                f'person\'s approval of this content in precedent.json\'s '
                                f'{GITHUB_CI_APPROVED_KEY}: say when it will run and what '
                                f'it costs, and record their own words, pinned by sha256'))
    return out


def _approval_problem(entry):
    """-> None when `entry` is a usable approval, else what is wrong with it.
    Usable means a sha256, and an approved_by carrying a date and the
    person's own words in quotes -- or, for a file precedent_install.py
    wrote straight from a shipped template, the template's name instead of
    the quote. Nothing here can prove the quote is real; what it can do is
    make a session that invents one write the invention down, where a
    reader will see it."""
    if not isinstance(entry, dict):
        return 'is not an object with sha256 and approved_by'
    if not re.fullmatch(r'[0-9a-f]{64}', str(entry.get('sha256') or '')):
        return 'has no sha256 of the approved content'
    by = str(entry.get('approved_by') or '')
    if not _APPROVAL_DATE.search(by):
        return 'approved_by carries no date (YYYY-MM-DD)'
    if not (_APPROVAL_QUOTE.search(by) or entry.get('template')):
        return ('approved_by quotes nobody -- it must carry the person\'s '
                'own words, in double quotes')
    return None


def _workflow_triggers_plain(text):
    """_workflow_triggers without PyYAML: the top-level `on:` block read by
    line -- an inline value (`on: push`, `on: [push, pull_request]`), or
    each event key under it with the branches or cron it names. The same
    one-line shape the parsed version gives. '' when there is no `on:`."""
    import re as _re
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines)
                  if _re.match(r"""^['"]?on['"]?\s*:""", l)), None)
    if start is None:
        return ''
    inline = lines[start].split(':', 1)[1].split('#', 1)[0].strip()
    if inline:
        return inline.strip('[]').replace(' ', '').replace(',', ', ')
    parts, event, indent, detail = [], None, None, []

    def flush():
        if event is not None:
            parts.append(f'{event} {detail}' if detail else event)

    for line in lines[start + 1:]:
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if not line[0].isspace():
            break
        depth = len(line) - len(line.lstrip())
        key = _re.match(r'^\s*([A-Za-z_][\w-]*)\s*:\s*(.*)$', line)
        if indent is None:
            indent = depth
        if depth == indent and key:
            flush()
            event, detail = key.group(1), []
            continue
        body = line.split('#', 1)[0].strip()
        branches = _re.match(r'^branches\s*:\s*\[(.*)\]', body)
        if branches:
            detail += [b.strip().strip("'\"") for b in branches.group(1).split(',')
                       if b.strip()]
        cron = _re.match(r"""^-\s*cron\s*:\s*['"]?([^'"]+)""", body)
        if cron:
            detail.append(cron.group(1).strip())
    flush()
    return ', '.join(parts)


def _workflow_triggers(path):
    """-> a one-line summary of a workflow's `on:` keys, for the finding --
    the person approving needs to see WHEN it runs, since that is what
    costs. '' when it cannot be read."""
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return ''
    return workflow_triggers_text(text)


def workflow_triggers_text(text):
    """_workflow_triggers for text already in hand -- tools/ci_fleet_audit.py
    reads workflow files through GitHub's API, not from disk."""
    try:
        import yaml
    except ImportError:
        # GitHub's runner has no PyYAML, and the finding lost its "It runs
        # on" there while passing everywhere a session runs (2026-09-25,
        # the pull request of staging into main). A workflow's `on:` block
        # is plain enough to read by line, so it is read that way.
        return _workflow_triggers_plain(text)
    try:
        doc = yaml.safe_load(text)
    except Exception:                                          # noqa: BLE001
        return ''
    if not isinstance(doc, dict):
        return ''
    on = doc.get('on', doc.get(True))
    if isinstance(on, str):
        return on
    if isinstance(on, list):
        return ', '.join(map(str, on))
    if not isinstance(on, dict):
        return ''
    parts = []
    for event, spec in on.items():
        branches = spec.get('branches') if isinstance(spec, dict) else None
        cron = ([c.get('cron') for c in spec if isinstance(c, dict)]
                if isinstance(spec, list) else None)
        parts.append(f'{event} {branches}' if branches else
                     f'{event} {cron}' if cron else str(event))
    return ', '.join(parts)


@check('ci-workflow-approved', 'tree',
       "every .github/workflows/*.yml or *.yaml file is either the "
       "engine's own copy, untouched since the manifest recorded it, or "
       "carries the person's approval in precedent.json's "
       "github_ci_approved, pinned to its exact content by sha256 -- so "
       "adding a workflow, or editing one (a new trigger, a new job), fails "
       "until the person approves the new content in their own words. In a "
       "consuming repo the finding sends the session to Update Vendors, "
       "which writes the shipped workflows from their templates and removes "
       "any other nobody approved, rather than to the person",
       "whether the quoted approval is genuine: it can require the quote "
       "and a date, and cannot tell a real one from an invented one. "
       "An engine-tracked file re-baselined with `record-ci` reads as "
       "untouched. A workflow file added through the GitHub API or web "
       "editor never passes through a session's push gate, so only this "
       "check running in CI, or the next local run, sees it. In "
       "BestPractice itself, which has no manifest, it judges only growth: "
       "a change that makes a workflow or a workflow template run more (a "
       "new event, branch, type, path, schedule or job, or a narrowing "
       "filter dropped). That reading is of the file's text, indentation "
       "and all, the way every workflow here is written; a matrix that "
       "widens, or a job made longer, is not counted.",
       binds_when=('.github/workflows', 'templates/github-actions'))
def _ci_workflow_approved(ctx):
    import hashlib

    try:
        cfg = json.loads((ctx.root / 'precedent.json').read_text(
            encoding='utf-8'))
        approved = cfg.get(GITHUB_CI_APPROVED_KEY) or {}
    except (OSError, ValueError, AttributeError):
        approved = {}
    if not isinstance(approved, dict):
        approved = {}
    # Every repo, this one included: a change that makes a workflow or a
    # workflow template run more needs the person's words. A manifest pins
    # a consumer's files below; nothing pinned this repo's own templates.
    growth = _workflow_growth_findings(ctx, approved)
    manifest = _engine_manifest()
    if not manifest:
        return growth
    wf_dir = ctx.root / '.github' / 'workflows'
    if not wf_dir.is_dir():
        return growth
    tracked = manifest.get('ci_workflows_sha256') or {}

    # In a consumer the refresh settles every workflow itself, so the
    # finding sends the session there instead of to the person
    # (precedent_vendor_engine.CI_CONVERGES_KINDS, 2026-09-27).
    try:
        import precedent_vendor_engine as _pve
        converges = manifest.get('kind') in _pve.CI_CONVERGES_KINDS
        shipped = {rel for _t, rel in
                   _pve.ci_workflow_templates(manifest.get('kind'), ctx.root)}
    except Exception:                          # practice: fail-gracefully
        converges, shipped = False, set()

    findings = list(growth)
    for path in sorted(wf_dir.iterdir()):
        if not (path.is_file() and path.suffix in ('.yml', '.yaml')):
            continue
        rel = f'.github/workflows/{path.name}'
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if tracked.get(rel) == sha:
            continue
        entry = approved.get(rel)
        problem = _approval_problem(entry) if entry is not None else None
        if entry is not None and problem is None and entry['sha256'] == sha:
            continue
        runs = _workflow_triggers(path)
        runs = f' It runs on: {runs}.' if runs else ''
        if entry is None:
            what = ('has no approval -- nobody has said this workflow should '
                    'exist')
        elif problem:
            what = f'has an approval that {problem}'
        else:
            what = ('was EDITED after it was approved -- its content no '
                    'longer matches the approved sha256')
        if converges:
            fix = ('Run Update Vendors: it writes this file from upstream\'s '
                   'template, unmodified' if rel in shipped else
                   'Run Update Vendors: it removes a workflow upstream does '
                   'not ship that nobody approved')
            findings.append(Finding(
                rel,
                f'{what}.{runs} {fix}, and nothing about it is the person\'s '
                f'to decide -- the checks run locally before every push. If '
                f'the refresh leaves it under "Left for you", commit or '
                f'discard its edits and run it again. Keep a workflow only '
                f'if the person asked for it in their own words, recorded '
                f'in precedent.json\'s "{GITHUB_CI_APPROVED_KEY}" with its '
                f'sha256 {sha} (practice: ci-workflow-approved).'))
            continue
        findings.append(Finding(
            rel,
            f'{what}.{runs} Every run bills at least a minute in a private '
            f'repository. Show the person the file and when it runs, and '
            f'ask. If they want it, record their words in precedent.json: '
            f'"{GITHUB_CI_APPROVED_KEY}": {{"{rel}": {{"sha256": "{sha}", '
            f'"approved_by": "<Name>, <YYYY-MM-DD>: \\"<their words>\\""}}}}. '
            f'If not, delete the file. Never write an approval the person '
            f'did not give (practice: ci-workflow-approved).'))
    # An approval that outlived its file is a hole nobody sees: bring the
    # file back byte for byte and it would pass unasked
    # (practice: checks-carry-a-declared-decline).
    for rel in sorted(approved):
        if not (ctx.root / rel).is_file():
            findings.append(Finding(
                rel, f'is approved in {GITHUB_CI_APPROVED_KEY} but no longer '
                     f'exists -- remove the entry'))
    return findings


@check('vocabulary-reaches-the-consumer', 'tree',
       "every practice that declares a standing COMMAND is actually "
       "reachable where the engine is vendored -- not withheld from a "
       "consuming repo's tree by scope, and every tools/ script its own "
       "text names is in the engine file list that repo receives",
       "whether the command WORKS once delivered -- only that the practice "
       "and its named scripts arrive. It reads `tools/NAME.py` literals out "
       "of the practice's own text, so a tool reached by a path this parser "
       "does not see is invisible to it, and a script named only as "
       "background reading counts the same as one the command runs. A "
       "finding here is real; a clean run is not proof of completeness.",
       practice_backed=False)
def _vocabulary_reaches_the_consumer(ctx):
    """A standing command a session cannot carry out is worse than one that
    does not exist.

    THE INCIDENT (2026-09-21). `very-deep-check` and `full-practice-audit`
    each declare a `command:` -- "Very deep check", "Practice check" -- and
    each carried `scope: engine-dev`, which precedent_materialize withholds
    from a consuming repo's materialized practices/. So a person said the
    words in their own project, the session had no such practice, and
    nothing happened for a reason nobody in that room could see. The tools
    had been vendored the day before; the practices had not followed.

    Three more commands named scripts that were in neither engine list:
    "Practice check" needs full_practice_audit.py, "Reduction pass" needs
    session_load_trend.py, "Three Things" needs todo_progress.py.

    NOBODY WAS GOING TO NOTICE. Every check in the suite passes in a repo
    where a command is silently inert: the practice file is well-formed,
    the vocabulary listing prints it, and the tool's absence only shows
    when a person says the word. This is the mechanism.

    WHY IT RUNS WHERE THE ENGINE IS AUTHORED. It compares practices/
    against ENGINE_FILES/CONSUMER_ENGINE_FILES, which exist only here. A
    consuming repo has the delivered result, not the lists, so its own copy
    declines rather than passing vacuously.
    """
    import re as _re
    import build_views as _bv
    practices_dir = ctx.root / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable(
            'no practices/ in this repo root -- nothing here declares the '
            'commands this check is about')
    try:
        import precedent_vendor_engine as pve
    except ImportError:
        raise NotApplicable('precedent_vendor_engine.py did not import, so '
                            'the engine file lists cannot be read')
    consumer = getattr(pve, 'CONSUMER_ENGINE_FILES', None)
    if not consumer:
        raise NotApplicable('this engine carries no CONSUMER_ENGINE_FILES '
                            'to compare -- it predates that registry')
    consumer = set(consumer)

    # A practice's own text may name a tool as background reading rather
    # than as the thing the command runs, and this check deliberately does
    # not try to tell those apart: over-reporting a tool that ought to ship
    # anyway is cheap, and the alternative is the parser guessing at intent.
    # What it DOES exclude is the harness, which is this repo's own and has
    # nothing to verify in a consumer (precedent_vendor_engine's own list
    # says so), and this check's own file.
    #
    # UPSTREAM-ONLY TOOLS ARE DECLARED, WITH A REASON, not inferred. The
    # first version inferred: it took only tools named in COMMAND position
    # (`python3 tools/x.py`), on the theory that a prose mention is
    # background reading. Measured against this catalogue, that theory
    # dropped two of the three real gaps it was written to catch --
    # full_practice_audit.py and todo_progress.py are each named as a link,
    # not as a command line, and each was genuinely missing from both
    # engine lists. A parser that guesses at intent gets intent wrong.
    #
    # So: strict by default, and an exception is a line here that somebody
    # has to write and a reviewer can see. Same discipline as
    # leak_structural_exempt and ci_workflow_outside_vendoring_exempt, for
    # the same reason -- an exemption nobody can see is a hole.
    UPSTREAM_ONLY = {
        'verify_harness.py':
            'this repo\'s own harness for this repo\'s own engine; a '
            'consumer has nothing for it to verify',
        'precedent_install.py':
            'installs Precedent INTO a project; the project that already '
            'has it does not run it',
        'precedent_simulate.py':
            'authoring aid for writing practices here; named in '
            'very-deep-check as the subject of a pass, not as a step a '
            'consumer runs',
        'precedent_move.py':
            'moves a practice between SOURCE sets, which is an authoring '
            'operation on the catalogue rather than anything a consuming '
            'repo does',
        'light_check.py':
            'very-deep-check names it as "that repo\'s own light check" -- '
            'each repo declares its own under two-check-levels, and it is '
            'deliberately not one file shipped from here',
        'precedent_update.py':
            'Update Vendors runs the BestPractice clone\'s own copy against '
            'the consumer, by design (spec/ONE_COMMAND_UPDATE_PLAN.md): a '
            'vendored copy would be the stale one, sitting in the tree it '
            'is updating',
        'precedent_local_edits.py':
            'runs from the BestPractice clone against the consumer, as '
            'precedent_update.py does and for the same reason, and '
            'precedent_update.py imports it from there '
            '(spec/LOCAL_EDITS_TO_RECEIVED_FILES_PLAN.md)',
        'precedent_update_all.py':
            'Update All Vendors runs the BestPractice clone\'s copy, which '
            'runs that clone\'s precedent_update.py against each repository '
            'on the list, for the same reason precedent_update.py is here '
            '(spec/UPDATE_ALL_VENDORS_PLAN.md)',
        'precedent_update_driver.py':
            'precedent_update.py\'s bootstrap, imported from the BestPractice '
            'clone alongside it: it picks which commit\'s copy of the update '
            'runs, which only means anything in a clone of the source '
            '(todo-2026-10-11-update-vendors-runs-stale-driver-code); '
            'precedent_local_edits.py imports it only when present',
    }
    NEVER_VENDORED = set(UPSTREAM_ONLY)

    # A REPO WITH NO COMMAND PRACTICE MUST DECLINE, NOT PASS. Found the day
    # this check shipped, by a sibling session that scanned a practice
    # SET's own practices/ for `command:` entries and got zero -- not a
    # clean result, a vacuous one. A set's practices/ holds only ITS OWN
    # practices; the universal catalogue it resolves reaches a session
    # through the untracked .precedent/SESSION_PRACTICES.md, never as
    # tracked files here. So this check found nothing to inspect and
    # reported `1 passed`, which is indistinguishable from a repo it had
    # actually cleared.
    #
    # That is the failure this whole check exists to prevent, committed by
    # the check itself four hours after it was written. A green that
    # inspected nothing is worse than a red.
    command_practices = []
    for path in sorted(practices_dir.glob('*.md')):
        text = path.read_text(encoding='utf-8', errors='replace')
        cmd = _re.search(r'^command:\s*(.+)$', text, _re.M)
        if cmd and cmd.group(1).strip() not in ('null', '~', ''):
            command_practices.append((path, text))
    if not command_practices:
        raise NotApplicable(
            f'none of the {len(list(practices_dir.glob("*.md")))} practice '
            f'file(s) in practices/ declares a `command:`, so there is no '
            f'standing vocabulary HERE whose reachability this could check. '
            f'Expected in a practice SET, whose practices/ holds only its '
            f'own: the universal catalogue it resolves reaches a session '
            f'through the untracked .precedent/SESSION_PRACTICES.md, not as '
            f'tracked files. Declining rather than passing, because a pass '
            f'that inspected nothing reads exactly like one that cleared '
            f'the repo')

    # A REPO-LOCAL PRACTICE NEVER TRAVELS (2026-10-10, a consumer). Its
    # `command:` named tools/notes_file.py, a script of that repo's own, and
    # this refused it as missing from the engine lists -- a failure that
    # cannot happen to a practice authored, with its script, in the one repo
    # that reads it. The session dropped the `command:` to get past, and the
    # word left the repo's Vocabulary. So the repo's MANIFEST.json says each
    # practice's level; a repo-local one must name scripts the repo has,
    # and every other level is judged against the engine lists as before.
    # No MANIFEST.json, or a practice it does not list: today's rule.
    levels = _manifest_levels(ctx.root)

    # WHAT ANOTHER PRACTICE HERE SHIPS REACHES THE CONSUMER TOO. Every
    # practice in this directory that travels takes its `ships:` paths with
    # it, so a command practice naming a script a sibling ships points at a
    # file that is there. Until this was read, administrator-requests was
    # refused for naming the script coordinator-setup ships, and the two
    # ways past were both wrong: the engine list (practice-carries-its-files
    # refuses a file that is both shipped and an engine file) or a second
    # `ships:` of the same path. A sibling that does not travel -- withheld
    # by scope, or no longer in force -- ships nothing anywhere.
    sibling_ships = set()
    for other in sorted(practices_dir.glob('*.md')):
        otext = other.read_text(encoding='utf-8', errors='replace')
        oscope = _re.search(r'^scope:\s*(\S+)', otext, _re.M)
        if oscope and oscope.group(1).strip().strip('"') == _bv.ENGINE_DEV_SCOPE:
            continue
        ostatus = _re.search(r'^status:\s*"?([\w-]+)', otext, _re.M)
        if ostatus and ostatus.group(1) != 'active':
            continue
        oships = _re.search(r'^ships:\s*(\[.*\])\s*$', otext, _re.M)
        try:
            sibling_ships |= {pathlib.PurePosixPath(q).name
                              for q in json.loads(oships.group(1))} if oships else set()
        except (ValueError, TypeError):
            pass

    findings = []
    for path, text in command_practices:
        slug = path.stem
        # ONLY `engine-dev` withholds. This read `not in ('null', '~')`
        # until 2026-09-22, so it fired on any non-empty value -- including
        # `any-adopter`, the legal default, which withholds nothing --
        # with a message stating the opposite of what that value does. It
        # surfaced the moment two practices wrote the default out in full
        # rather than leaving it blank, which spec/PRACTICE_FORMAT.md's
        # `scope` section now asks for where the default is a decision.
        # A gate that refuses correct work teaches the next session to
        # ignore it (practice: checkable-gets-checked).
        scope = _re.search(r'^scope:\s*(\S+)', text, _re.M)
        if scope and scope.group(1).strip().strip('"') == _bv.ENGINE_DEV_SCOPE:
            findings.append(Finding(
                f'practices/{slug}.md',
                f'declares a standing command but carries '
                f'scope: {scope.group(1).strip()}, which withholds it from '
                f'a consuming repo\'s materialized practices/. The person '
                f'can say the word there and the session will not have the '
                f'practice. Drop the scope, or drop the command.'))
        named = sorted({m for m in _re.findall(r'tools/([A-Za-z0-9_]+\.py)',
                                               text)})
        # A script the practice ships itself reaches every consumer with it
        # (precedent_materialize copies each `ships:` path), so it needs no
        # engine list -- and a set's own enforcement belongs with the set,
        # not in the engine (practice: enforcement-lives-with-its-practice;
        # 2026-10-16, act shipping its branch-name guard was refused here).
        _ships = _re.search(r'^ships:\s*(\[.*\])\s*$', text, _re.M)
        try:
            shipped = {pathlib.PurePosixPath(p).name
                       for p in json.loads(_ships.group(1))} if _ships else set()
        except (ValueError, TypeError):
            shipped = set()
        for script in named:
            if script in shipped:
                continue
            if levels.get(slug) == 'repo-local':
                if not (ctx.root / 'tools' / script).is_file():
                    findings.append(Finding(
                        f'practices/{slug}.md',
                        f'is this repository\'s own practice, declares a '
                        f'standing command, and names tools/{script}, which '
                        f'is not in this repository: the person can say the '
                        f'word and the script it points at is not there'))
                continue
            if script in NEVER_VENDORED or script in consumer:
                continue
            if script in sibling_ships:
                continue
            findings.append(Finding(
                f'practices/{slug}.md',
                f'declares a standing command and names tools/{script}, '
                f'which is in neither ENGINE_FILES nor '
                f'CONSUMER_ENGINE_FILES -- a repo that vendors the engine '
                f'gets the practice and not the script it points at. Add '
                f'it to the engine file list, or to the `ships:` of the '
                f'practice it belongs to; or, if it genuinely only '
                f'runs upstream, add it to this check\'s UPSTREAM_ONLY '
                f'with the reason, so the exception is visible.'))
    return findings


@check('enforcement-lives-with-its-practice', 'tree',
       "every shared and individual practice set on disk keeps its own "
       "enforcement and its own tests: no practice's checked_by or ships "
       "resolves to an engine file, no string in BestPractice's code or tests "
       "(docstrings aside) names a set or one of its practice slugs, no "
       "universal practice's rule names one, and each set check "
       "tools/checks/check_<x>.py has its tests/test_<x>.sh in the set",
       "a set not on disk here (it is not read), code that encodes a set's "
       "rule without naming it, and comments: only string literals in "
       "tools/ .py files, test scripts' non-comment lines and universal "
       "practices' Rule and Detail are read, so logic keyed on a value no "
       "slug matches is invisible to it",
       selects_on=('practices/*.md', 'tools/*.py', 'tools/*.sh',
                   'tools/checks/*.py', 'tools/checks/tests/*.sh',
                   'tools/precedent_vendor_engine.py'))
def _enforcement_lives_with_its_practice(ctx):
    """The inventory behind spec/ENFORCEMENT_LIVES_WITH_ITS_PRACTICE_PLAN.md.

    THE INCIDENT (2026-10-16). The ladder set's act was enforced by engine
    code that switched on only when the ladder loaded, and the private
    individual set declared its commit checks as engine files. So a set
    that failed to load switched its own rule off, and a private set's
    rules sat in the public engine. Advisory until the moves land, so the
    first run is the list of what to move rather than a wall of refusals.

    RUNS WHERE THE ENGINE IS AUTHORED: it needs the engine file lists,
    which exist only in BestPractice; elsewhere it declines."""
    import io as _io
    import tokenize as _tok
    try:
        import precedent_vendor_engine as pve
        import precedent_resolve as _pr
        import build_views as _bv
    except ImportError as e:
        raise NotApplicable(f'the engine modules did not import ({e})')
    if (ctx.root / 'tools' / 'ENGINE_MANIFEST.json').is_file():
        raise NotApplicable('a vendored engine: the engine file lists are '
                            'authored in BestPractice, so this runs there')
    engine = set(getattr(pve, 'ENGINE_FILES', [])) | set(
        getattr(pve, 'CONSUMER_ENGINE_FILES', []))
    if not engine:
        raise NotApplicable('this engine carries no ENGINE_FILES list')
    sets = [(pathlib.Path(p), level, name) for p, level, name, _n in
            _pr.declared_source_paths(ctx.root)
            if _pr.normalize_level(level) in _pr.PRIVATE_LEVELS and p
            and (pathlib.Path(p) / 'practices').is_dir()]
    if not sets:
        raise NotApplicable('no shared or individual set is on disk here to '
                            'read')
    universal = {f.stem for f in (ctx.root / 'practices').glob('*.md')}
    findings, names, slugs = [], set(), {}
    for root, level, name in sets:
        names.add(name)
        try:
            vendored = set(json.loads((root / 'tools' / 'ENGINE_MANIFEST.json')
                                      .read_text(encoding='utf-8')).get('files') or [])
        except (OSError, ValueError):
            vendored = set()
        for f in sorted((root / 'practices').glob('*.md')):
            try:
                fm = sp._read_practice_file(f)[0]
            except Exception:                                # noqa: BLE001
                continue
            if f.stem not in universal:
                slugs.setdefault(f.stem, name)
            paths = []
            cb = str(fm.get('checked_by') or '').strip().strip('"')
            if cb and cb not in ('null', '~'):
                paths.append(('checked_by', cb))
            try:
                paths += [('ships', s) for s in _bv.ships_paths(fm)]
            except ValueError:
                pass
            for field, rel in paths:
                base = pathlib.PurePosixPath(rel).name
                # The engine's generic checks a set's practice may name: they
                # judge against what the person declares and name no one
                # (Morgan, 2026-10-16, strength: decided: "keep it in best
                # practice"). The engine finds the practice by its
                # checked_by (precedent_identity.practice_checked_by).
                if rel in ('tools/check_commit_author.py',
                           'tools/check_commit_dates.py'):
                    continue
                # A set's addition to a universal practice is checked by the
                # universal practice's own check, which is the engine's.
                if f.stem in universal and rel == 'tools/precedent_check.py':
                    continue
                if rel.startswith('tools/') and rel.count('/') == 1 and (
                        base in vendored or (base in engine and base not in
                                             _set_own_files(root))):
                    findings.append(Finding(
                        f'{name}/practices/{f.name}',
                        f'{field} {rel} is an engine file: {name}\'s own '
                        f'rule is enforced by Precedent\'s engine. Move it '
                        f'into {name} (shipped by this practice) and out of '
                        f'the engine\'s file lists'))
    # The default individual set name is a convention every person shares,
    # not one set's rule (Morgan, 2026-10-16: "keep the default name").
    names = names - {_pr.DEFAULT_INDIVIDUAL_NAME}
    wanted = (names | set(slugs)) - {_pr.DEFAULT_INDIVIDUAL_NAME} - set(_SET_NAMES_KEPT)
    # The starter file the engine's own set templates ship is the engine's
    # name: every set bootstrapped from a template carries it, so a set that
    # still holds its starter does not make it that set's rule (2026-11-19:
    # the bootstrap test, which checks the starter was written, read as
    # naming one person's practice wherever their set was on disk).
    starters = _template_starter_slugs(ctx.root)
    wanted -= starters
    set_only = {s: n for s, n in slugs.items()
                if s not in universal and s not in _SET_NAMES_KEPT
                and s not in starters}
    # EVERY .py under tools/, not only the engine's file lists (2026-10-17):
    # the harness and BestPractice's own checks are never vendored, so the
    # lists missed the tests that held a set's rules -- the problem fixed the
    # night before (Morgan: "we had lots of tests for them and rules
    # regarding them in best practice. And it should never be like that").
    # A docstring or bare string statement is a comment, and comments may
    # name a set (Morgan, 2026-10-16).
    # A file git ignores here is a copy some set ships, delivered by the
    # sync (tools/ladder/ and the like): that set's own code, in the place
    # it is meant to run, never this repository's (2026-10-17: the ladder
    # set's others_did.py, shipped into BestPractice, read as engine code).
    every = [p for p in sorted((ctx.root / 'tools').rglob('*.py'))
             if '__pycache__' not in p.parts]
    shipped_here = set()
    try:
        r = subprocess.run(['git', '-C', str(ctx.root), 'check-ignore', '--stdin'],
                           input='\n'.join(p.relative_to(ctx.root).as_posix()
                                           for p in every),
                           capture_output=True, text=True, timeout=60)
        shipped_here = set(r.stdout.split())
    except (OSError, subprocess.SubprocessError):
        pass
    for path in every:
        rel = path.relative_to(ctx.root).as_posix()
        if rel in shipped_here:
            continue
        hits = _set_names_in_strings(path, wanted, set_only, names)
        test = _is_harness_file(rel) or '/tests/' in rel \
            or pathlib.PurePosixPath(rel).name.startswith('test_')
        for h in sorted(hits):
            what = (f'the set {h}' if h in names else
                    f'{slugs[h]}\'s practice {h}')
            if path.name in engine and rel.count('/') == 1:
                why = ('in code: the engine knows how to run a set\'s checks, '
                       'never what one set\'s rule is')
            elif test:
                why = ('in a test: a set\'s practices are tested in the set, '
                       'beside the check; an engine test uses a planted name')
            else:
                why = ('in code BestPractice keeps for itself: a set\'s rule '
                       'lives in the set')
            findings.append(Finding(rel, f'names {what} {why}'))
    for path in sorted((ctx.root / 'tools').rglob('*.sh')):
        if '__pycache__' in path.parts or '/tests/' not in path.as_posix():
            continue
        text = '\n'.join(l for l in path.read_text(encoding='utf-8', errors='ignore')
                         .splitlines() if not l.lstrip().startswith('#'))
        for h in sorted(_set_names_in_text(text, set_only, names)):
            what = f'the set {h}' if h in names else f'{slugs[h]}\'s practice {h}'
            findings.append(Finding(path.relative_to(ctx.root).as_posix(),
                                    f'names {what} in a test: a set\'s practices '
                                    f'are tested in the set, beside the check'))
    # A RULE ABOUT ONE SET in a universal practice, where its Rule or Detail
    # points at a set's practice, or names the set. Its Story and approval
    # history are the record, and may.
    for f in sorted((ctx.root / 'practices').glob('*.md')):
        text = f.read_text(encoding='utf-8', errors='ignore')
        text = re.split(r'^## Story\b|^### Approval history\b', text, 1, flags=re.M)[0]
        text = re.sub(r'^---\n.*?\n---\n', '', text, 1, flags=re.S)
        for h in sorted(_set_names_in_text(text, set_only, names)):
            what = f'the set {h}' if h in names else f'{slugs[h]}\'s practice {h}'
            findings.append(Finding(f'practices/{f.name}', (
                f'its rule names {what}: a universal practice carries no rule '
                f'about one set -- the set adds to it in a practice of its own')))
    # EACH SET TESTS ITS OWN CHECKS: tools/checks/check_<x>.py ships with
    # tools/checks/tests/test_<x>.sh in the same set.
    for root, level, name in sets:
        own = _set_own_files(root)
        for check_py in sorted((root / 'tools' / 'checks').glob('check_*.py')):
            stem = check_py.stem[len('check_'):]
            if check_py.name in own or not (ctx.root / 'tools' / 'checks' /
                                            check_py.name).is_file():
                if not (root / 'tools' / 'checks' / 'tests' /
                        f'test_{stem}.sh').is_file():
                    up = ctx.root / 'tools' / 'checks' / 'tests' / f'test_{stem}.sh'
                    findings.append(Finding(
                        f'{name}/tools/checks/{check_py.name}',
                        f'has no test in {name} (tools/checks/tests/test_{stem}.sh)'
                        + (f'; BestPractice carries one, which belongs in {name}'
                           if up.is_file() else '')
                        + ': a set\'s checks are tested in the set'))
    return findings


def _docstring_nodes(tree):
    """-> the ids of every string constant that is a docstring or a bare
    string statement: a comment, not code."""
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            ids.add(id(node.value))
    return ids


def _set_names_in_text(text, set_only, names):
    """-> the set names and set-only practice slugs `text` names: a link or
    path to the practice's file, or the set's name as a whole word."""
    hits = {m for m in re.findall(r'(?:practices/|\]\()([\w-]+)\.md', text)
            if m in set_only}
    hits |= {n for n in names if re.search(
        r'(?<![\w-])' + re.escape(n) + r'(?![\w-])', text)}
    return hits


def _set_names_in_strings(path, wanted, set_only, names):
    """-> what the string literals in Python file `path` name, docstrings
    left out: a value that IS a set or slug, or text naming one."""
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'))
    except (SyntaxError, UnicodeDecodeError, ValueError, OSError):
        return set()
    skip = _docstring_nodes(tree)
    hits = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in skip:
            v = node.value
            if v in wanted:
                hits.add(v)
            elif len(v) > len(min(wanted, key=len, default='')):
                hits |= _set_names_in_text(v, set_only, names)
    return hits


# Names the engine keeps on purpose though a set also uses them, each with
# the words that kept it (spec/ENFORCEMENT_LIVES_WITH_ITS_PRACTICE_PLAN.md,
# part 4). A new entry needs the person's words, as these have.
# record-not-instruction: the record -- the approval beside each kept name.
_SET_NAMES_KEPT = {
    'go-merge': 'Morgan, 2026-10-16: a name BestPractice itself retired, '
                'used by the tests of retirement',
    'go-update': 'Morgan, 2026-10-16: go-merge\'s successor, the other half '
                 'of the same retirement tests',
}


def _set_own_files(root):
    """-> the tools/ files a set tracks that its engine manifest does not
    list: its own code."""
    try:
        listed = set(json.loads((root / 'tools' / 'ENGINE_MANIFEST.json')
                                .read_text(encoding='utf-8')).get('files') or [])
    except (OSError, ValueError):
        listed = set()
    return {p.name for p in (root / 'tools').glob('*') if p.name not in listed}


@check('shipped-template-carries-its-script', 'tree',
       "every script a vendored CI workflow template actually RUNS is in "
       "the engine file list for each kind that template ships to -- so a "
       "repo installing the workflow receives the thing it executes",
       "a script the workflow reaches by a path this parser does not "
       "recognise (a variable, a multi-line shell pipeline, a composite "
       "action). It reads `tools/NAME` literals out of `run:` steps and "
       "nothing cleverer, so a finding here is real and a clean run is not "
       "proof of completeness. It also says nothing about whether the "
       "script WORKS once delivered -- only that it is delivered.",
       practice_backed=False)
def _shipped_template_carries_its_script(ctx):
    """A vendored CI workflow template must not reference a tools/ script
    that the kinds it ships to do not receive.

    THE INCIDENT (2026-09-21). CI_WORKFLOW_TEMPLATES listed
    leak-gate.yml.template for BOTH 'consumer' and 'source' from 2026-09-20.
    That workflow's only substantive step is
    `python3 tools/leak_gate.py --structural-only`. Neither leak_gate.py nor
    its leak-blocklist.default.txt was in ENGINE_FILES (25 names) or
    CONSUMER_ENGINE_FILES (34), and no step in the workflow fetched them.

    The workflow shipped without the thing it runs. Any repo installing it
    got a guaranteed red check and a billed runner-minute per trigger -- on
    the public repositories that gate exists to protect, where the scan
    failing open is exactly the case it was written for.

    Nothing caught it. It was found by a session TOLD to install the
    workflow, which read both engine lists first, found neither name, and
    refused on a broken premise rather than proceeding. That is a person
    (or an agent) being careful, which is not a mechanism. This is the
    mechanism.

    WHY THIS RUNS IN THE ENGINE'S OWN REPO AND NOWHERE ELSE. The subject is
    templates/github-actions/*.template against KINDS -- both of which exist
    only where the engine is authored. A consuming repo has the installed
    workflow, not the template, and its own copy of this check has nothing
    to look at, so it declines rather than passing vacuously.
    """
    import re as _re
    tmpl_dir = ctx.root / 'templates' / 'github-actions'
    if not tmpl_dir.is_dir():
        raise NotApplicable(
            'no templates/github-actions/ -- this repo does not author the '
            'CI workflow templates, so there is nothing here to compare '
            'against the engine file lists')
    try:
        import precedent_vendor_engine as pve
    except ImportError:
        raise NotApplicable('precedent_vendor_engine.py did not import, so '
                            'the engine file lists cannot be read')
    ship = getattr(pve, 'CI_WORKFLOW_TEMPLATES', None)
    kinds = getattr(pve, 'KINDS', None)
    if not ship or not kinds:
        raise NotApplicable('this engine carries no CI_WORKFLOW_TEMPLATES/'
                            'KINDS to compare -- it predates the registries '
                            'this check reads')

    # Which kinds each template ships to, from the registry itself rather
    # than from a second list that could drift away from it.
    ships_to = {}
    for kind, pairs in ship.items():
        for tmpl_name, _installed_as in pairs:
            ships_to.setdefault(tmpl_name, set()).add(kind)

    findings = []
    for tmpl_name, kind_set in sorted(ships_to.items()):
        tmpl = tmpl_dir / tmpl_name
        if not tmpl.is_file():
            findings.append(Finding(
                f'templates/github-actions/{tmpl_name}',
                'named in CI_WORKFLOW_TEMPLATES but not present in '
                'templates/github-actions/ -- the registry ships a file '
                'that does not exist here'))
            continue
        body = tmpl.read_text(encoding='utf-8', errors='replace')
        # COMMAND POSITION, NOT MERE MENTION -- and this precision was not
        # designed in, it was forced. The first version of this check
        # matched any `tools/NAME.py` in a non-comment line and fired on its
        # own first run against the practice-set workflow template (retired
        # 2026-10-01), which named
        # `'python3 tools/precedent_sync_views.py --repo . --check'` INSIDE
        # an echo, as advice to a human reading a failure message. Nothing
        # executes it; that template is correct.
        #
        # A detector that cries wolf on its first real run is one nobody
        # runs twice (gotcha-2026-09-21-github-actions-rejects-yaml-anchors-
        # python-accepts, whose own recipe was corrected for exactly this).
        # So: the interpreter must sit in COMMAND position -- line start, or
        # after a pipe/semicolon/&&/subshell -- and must not be preceded by
        # a quote, which is what puts the advisory mention inside a string.
        lines = [l for l in body.splitlines() if not l.lstrip().startswith('#')]
        # `run: python3 tools/x.py` is the common single-line form and was
        # MISSED by the first command-position attempt, which only accepted
        # line-start and shell separators -- so the check came back clean
        # against a fixture reproducing the actual leak_gate.py incident.
        # Caught by testing the dirty direction; it had already passed the
        # clean one.
        invoked = _re.compile(
            r'''(?:^|[|;&(]|\$\(|\brun:)\s*(?<!['"])python3?\s+tools/'''
            r'''([A-Za-z0-9_.-]+\.py)\b''')
        wanted = sorted({m for l in lines for m in invoked.findall(l)})
        for script in wanted:
            missing = sorted(k for k in kind_set
                             if script not in set(kinds.get(k, ())))
            if missing:
                findings.append(Finding(
                    f'templates/github-actions/{tmpl_name}',
                    f'runs `tools/{script}`, and ships to '
                    f'{", ".join(sorted(kind_set))} -- but {script} is not '
                    f'in the engine file list for '
                    f'{", ".join(missing)}. A repo of that kind installing '
                    f'this workflow receives it WITHOUT the script it '
                    f'executes: a guaranteed red check and a billed '
                    f'runner-minute per trigger. Add {script} to the '
                    f'matching list in precedent_vendor_engine.py, or stop '
                    f'shipping this template to that kind.'))
    return findings


@check('default-branch', 'tree',
       "the repository's default branch on its remote -- what the host's HEAD "
       "points at -- is this repository's trunk, whatever it is called: the "
       "`trunk` precedent.json declares, else its `base_branch`",
       'a repository with no `origin` remote, or one this run cannot reach: '
       'both are reported as skipped, never as a pass. It reads the remote, '
       'so a default changed on the host shows here on the next run, not '
       'before. Where nothing declared settles which branch is the trunk, it '
       'reports COULD NOT VERIFY and asks the person, never a violation.',
       selects_on=('precedent.json',))
def _default_branch(ctx):
    # Ported 2026-10-05 from the repo-maintenance set's
    # check_default_branch.py, when the practice moved into universal.
    # `git ls-remote --symref` asks the host which branch HEAD names
    # without cloning anything: the "host API where the session's tools
    # reach that far" the practice's own Install names.
    #
    # The same day it stopped insisting on the NAME `main` (S. Alexander
    # Jacobson: "They are both the same idea. Different repos will have
    # different names for whatever branch serves this function"). A repo
    # whose trunk is `master` by decision failed this check, and the
    # failure undid its whole Update Vendors run. What matters is that the
    # host's default IS the trunk, and the trunk is the repo's to name.
    url = _git('remote', 'get-url', 'origin', cwd=ctx.root).stdout.strip()
    if not url:
        raise NotApplicable("no 'origin' remote configured")
    try:
        r = subprocess.run(['git', 'ls-remote', '--symref', url, 'HEAD'],
                           capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        raise NotApplicable(f'could not reach {url} within 30 seconds')
    if r.returncode != 0:
        raise NotApplicable(f'could not reach {url}: {r.stderr.strip()[:200]}')
    m = re.search(r'^ref:\s+refs/heads/(\S+)\s+HEAD$', r.stdout, re.M)
    if not m:
        raise NotApplicable(f'{url} did not say which branch HEAD names')
    host = m.group(1)
    trunk = _declared_trunk(ctx.root)
    if trunk:
        if host != trunk:
            return [Finding('origin', f"the remote's default branch is "
                            f"'{host}', and this repository's trunk is "
                            f"'{trunk}' (precedent.json `trunk`) -- set the "
                            f"host's default to '{trunk}' once, as the "
                            f"practice's Install says; or, if '{host}' is the "
                            f"trunk, correct `trunk`")]
        return []
    base = _declared_base_branch(ctx.root)
    if base is None or host == base:
        # Nothing says otherwise: the branch the host shows first is the
        # trunk, whatever it is called.
        return []
    return [Unverified('precedent.json', f"the host shows '{host}' first and "
                       f"this repository's work lands on '{base}' "
                       f"(`base_branch`), and nothing declares which of them "
                       f"is the trunk. Ask the person once, then record the "
                       f"answer as `trunk` in precedent.json")]


def _declared_trunk(root):
    """precedent.json's `trunk`: the branch everything ends up on, whatever
    the repository calls it. None when undeclared or unreadable."""
    try:
        v = json.loads((pathlib.Path(root) / "precedent.json").read_text(
            encoding='utf-8')).get('trunk')
        return v if isinstance(v, str) and v.strip() else None
    except (OSError, ValueError, AttributeError):
        return None


def _declares_itself(root):
    """Does `root`'s precedent.json name `root` itself as a source? True in
    exactly one kind of repository, the engine's own origin (`path: "."`):
    no practice set or consumer declares itself."""
    try:
        sources = json.loads((root / 'precedent.json').read_text(
            encoding='utf-8')).get('sources') or []
    except (OSError, ValueError, AttributeError):
        return False
    here = root.resolve()
    for entry in sources:
        if not isinstance(entry, dict) or entry.get('path') is None:
            continue
        p = pathlib.Path(os.path.expandvars(str(entry['path']))).expanduser()
        if (p if p.is_absolute() else root / p).resolve() == here:
            return True
    return False


@check('deep-check', 'tree',
       "the deep check's mechanical half really is every audit script run "
       'together: tools/checks/tests/run_all.sh exists and globs test_*.sh, '
       'every check_*.py has a test_*.sh that invokes it by name and no test '
       'outlives its check, and every check script resolves its own rule text '
       'against SOURCE_ROOT and honors PRECEDENT_CHECK_ROOT',
       "the review half -- reading the repo's rules against each other -- "
       'which the practice names a judgment call, run only when a person asks '
       'for a deep check by name. Whether a test is any GOOD is not checked, '
       'only that it exists and names its script. Skipped in the engine\'s own '
       'origin, which has no materialized check family to run together, and in '
       'a repository with no tools/checks/check_*.py at all (a practice set '
       'whose audits live elsewhere), where there is nothing to run together.')
def _deep_check(ctx):
    # Ported 2026-10-05 from the repo-maintenance set's check_deep_check.py,
    # when the practice moved into universal. A check script added without a
    # test is never picked up by run_all.sh's test_*.sh glob, so it silently
    # never runs; a test left behind after its check is deleted names a file
    # that is gone. Either way "every audit script, run together" is false.
    checks_dir = ctx.root / 'tools' / 'checks'
    tests_dir = checks_dir / 'tests'
    run_all = tests_dir / 'run_all.sh'
    if not run_all.is_file():
        if _declares_itself(ctx.root):
            raise NotApplicable(
                'tools/checks/tests/run_all.sh is missing, and this repo '
                'declares itself as a practice source: the engine\'s origin '
                'runs its tests through its own harness')
        # A repository with no check scripts has nothing for "every audit
        # script, run together" to run, so a missing run_all.sh there is not
        # drift. Found 2026-11-01 in a shared set whose one audit lives in
        # tools/, after deep-check moved to universal and began resolving in
        # every repository. A repo WITH check scripts and no run_all.sh is
        # still reported: those scripts really do never run together.
        if not any(checks_dir.glob('check_*.py')):
            raise NotApplicable(
                'there are no check scripts here (no tools/checks/check_*.py), '
                'so there is nothing to run together')
        return [Finding('tools/checks/tests/run_all.sh', 'is missing -- there '
                        "is no 'every audit script, run together' entry point")]
    out = []
    if 'test_*.sh' not in run_all.read_text(encoding='utf-8', errors='ignore'):
        out.append(Finding('tools/checks/tests/run_all.sh', 'no longer globs '
                           'test_*.sh, so it may have stopped running every '
                           'audit script together'))
    scripts = sorted(p.stem for p in checks_dir.glob('check_*.py'))
    for stem in scripts:
        name = stem[len('check_'):]
        test = tests_dir / f'test_{name}.sh'
        if not test.is_file():
            out.append(Finding(f'tools/checks/{stem}.py', f'has no '
                               f'tests/test_{name}.sh, so run_all.sh never '
                               f'exercises it -- add one that invokes {stem}.py '
                               f'by name'))
        elif f'{stem}.py' not in test.read_text(encoding='utf-8', errors='ignore'):
            out.append(Finding(f'tools/checks/tests/test_{name}.sh', f'never '
                               f'invokes {stem}.py by name, so it is not '
                               f'testing the check it is named for'))
    # A test with no check of its name is stale when it was a check's test
    # -- it names check_<name>.py, which is gone -- or when nothing it names
    # is here any more. A test of a set's own TOOL (the ladder set's
    # tools/ladder/others_did.py, beside its check tests) names that tool
    # and no check, and is live: six of them read as stale on 2026-10-30,
    # the day this check first ran in a set, all six passing.
    tools_here = {f.name for f in (ctx.root / 'tools').rglob('*.py')} \
        if (ctx.root / 'tools').is_dir() else set()
    for test in sorted(tests_dir.glob('test_*.sh')):
        name = test.stem[len('test_'):]
        if (checks_dir / f'check_{name}.py').is_file():
            continue
        body = test.read_text(encoding='utf-8', errors='ignore')
        named = {pathlib.PurePath(m).name
                 for m in re.findall(r'[\w./-]+\.py\b', body)}
        if f'check_{name}.py' in body or not (named & tools_here):
            out.append(Finding(f'tools/checks/tests/{test.name}', f'tests '
                               f'check_{name}.py, which no longer exists -- '
                               f'a stale test left behind'))
    # Every script in this family is written by copying the last one, so a
    # property nothing checks propagates by copy: on 2026-09-06 fourteen of
    # them resolved their own rule text against the AUDITED repo and raised
    # from inside their violation printers. Matched as assignments at column
    # 0, never as substrings, or this would report its own pattern.
    for stem in scripts:
        text = (checks_dir / f'{stem}.py').read_text(encoding='utf-8',
                                                      errors='ignore')
        where = f'tools/checks/{stem}.py'
        if not re.search(r'^SOURCE_ROOT\s*=', text, re.M):
            out.append(Finding(where, 'does not define SOURCE_ROOT, so it '
                               'cannot tell the repo it audits from the set its '
                               'rule text lives in'))
            continue
        if re.search(r'^PRACTICE_FILE\s*=\s*ROOT\b', text, re.M):
            out.append(Finding(where, 'resolves PRACTICE_FILE against ROOT, '
                               'the audited repo, not SOURCE_ROOT'))
        if not re.search(r'PRECEDENT_CHECK_ROOT["\']', text):
            out.append(Finding(where, 'ignores PRECEDENT_CHECK_ROOT, so a repo '
                               'that declares its source without materializing '
                               'it cannot point the check at itself'))
    return out


_LIGHT_CONFLICT_RE = re.compile(r'^(<{7}|={7}|>{7})(\s|$)')
_LIGHT_SECRET_PATTERNS = (
    ('AWS-style access key ID', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('PEM private key header',
     re.compile(r'-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----')),
    ('GitHub personal access token', re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36}\b')),
    ('Slack token', re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}\b')),
)
_LIGHT_FRONTMATTER_RE = re.compile(r'\A---\n(.*?)\n---\n', re.S)
_LIGHT_MD_LINK_RE = re.compile(r'(?<!!)\[[^\]]*\]\(([^)]+)\)')
# An inline code span or a fenced block SHOWS markdown; a link inside one is
# example text no reader can click (2026-09-23 and 2026-09-27, in the set
# this check came from: a materialized practice quoting `[x](GLOSSARY.md)`
# as an example failed every consumer).
_LIGHT_CODE_SPAN_RE = re.compile(r'(`+)(?:(?!\1).)+?\1')
_LIGHT_FENCE_RE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
_SHARED_BEGIN, _SHARED_END = '# --- shared:', '# --- end shared:'


def _light_link_exempt_dirs():
    """The directories this repo's own tools/doc_lint.py already declares
    link-exempt (an eval fixture, a deck's asset paths, a template's links
    into the repo it is instantiated into). Two gates disagreeing about the
    same link is the finding the set's version hit on 2026-09-28; the one the
    repo wrote is the authority. An unimportable doc_lint exempts nothing."""
    try:
        dl = _doc_lint()
    except NotApplicable:
        return ()
    dirs = ()
    for name in ('LINK_CHECK_EXEMPT_DIRS', 'ANCHOR_CHECKED_EXEMPT_DIRS'):
        value = getattr(dl, name, ())
        if isinstance(value, str):
            value = (value,)
        dirs += tuple(str(v) for v in value if v)
    return dirs


def _light_broken_links(root, rel, text):
    # A piece of an index kept as a directory keeps the view's links word for
    # word, so they resolve from the view's folder; doc_lint.index_entry_base
    # is the one place that knows both split layouts (a downstream repo's
    # push check, 2026-10-12, flagged every link in a split glossary's rows).
    try:
        import doc_lint as _dl
        base = _dl.index_entry_base(root / rel) or (root / rel).parent
    except Exception:                               # practice: fail-gracefully
        base = (root / rel).parent
    fence, out = None, []
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = _LIGHT_FENCE_RE.match(line)
        if fence is None:
            if m and not (m.group(1)[0] == '`' and '`' in m.group(2)):
                fence = m.group(1)
                continue
        else:
            if (m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence)
                    and not m.group(2).strip()):
                fence = None
            continue
        for target in _LIGHT_MD_LINK_RE.findall(_LIGHT_CODE_SPAN_RE.sub('', line)):
            target = target.split(' ', 1)[0].strip()
            if (not target or target.startswith(('http://', 'https://', 'mailto:', '#'))
                    or target.startswith('<')):      # an install placeholder
                continue
            path_part = target.split('#', 1)[0]
            if path_part and not (base / path_part).resolve().exists():
                out.append(Finding(f'{rel}:{lineno}', f'broken relative link to '
                                   f'{target!r}', path=rel))
    return out


@check('light-check', 'tree',
       'no tracked file carries an unresolved conflict marker or a '
       'secret-shaped string; every JSON and YAML file, and every Markdown '
       'file\'s frontmatter, parses; every relative Markdown link resolves; '
       'and every `# --- shared:<id> ---` block in a check script is '
       'byte-identical wherever it is copied',
       'a secret in a shape not on its short list (an AWS key ID, a PEM '
       'private-key header, a GitHub or Slack token), and YAML entirely when '
       'PyYAML is not installed -- said on the run, never passed silently. '
       'Links are skipped in trees this repo mirrors, in the directories '
       'its own tools/doc_lint.py declares link-exempt, in the record '
       'files precedent.json declares in `record_paths`, and in history '
       '(a closed todo item, a finished document, a `## Story` section), '
       'the same history rename-updates-links leaves naming a path as it was.',
       practice_backed=False,
       # Any file a change touches can bring a conflict marker or a secret,
       # so any change summons it; the whole tree reads in about three
       # seconds, the price of a check meant to run before every commit.
       selects_on=('**',))
def _light_check(ctx):
    # Ported 2026-10-05 from the repo-maintenance set's check_light_check.py.
    # Its rule was folded into universal's two-check-levels on 2026-09-28
    # (Morgan, strength: assented), whose Detail carries this minimum audit
    # list; only the script had stayed behind. two-check-levels already owns
    # a check of its own -- that a repo names its two levels -- so this one
    # is registered as the engine's, not a practice's: it runs in every repo
    # that runs this engine, and no second copy of the rule is kept.
    try:
        import yaml as _yaml
    except ImportError:
        _yaml = None
    mirrors = _mirrored(ctx.root)
    # A declared record names files at the paths they had when it was
    # written -- an as-filed document, a dated audit -- and may never be
    # edited to follow a move. Every other check that reads paths already
    # honors `record_paths`; this one did not, and on 2026-10-05 it failed a
    # consumer's whole Update Vendors run on links inside its as-filed
    # patent packages, which that consumer had declared as records.
    exempt = mirrors + _light_link_exempt_dirs() + tuple(_declared_record_paths())
    out, shared = [], {}
    for rel in _ls_files_on_disk(root=ctx.root):
        try:
            text = (ctx.root / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _LIGHT_CONFLICT_RE.match(line):
                out.append(Finding(f'{rel}:{lineno}', f'unresolved conflict '
                                   f'marker: {line.strip()!r}', path=rel))
        for label, pattern in _LIGHT_SECRET_PATTERNS:
            m = pattern.search(text)
            if m:
                out.append(Finding(rel, f'looks like a {label} '
                                   f'({m.group(0)[:12]}...)', path=rel))
        if rel.endswith('.md'):
            fm = _LIGHT_FRONTMATTER_RE.match(text)
            if fm and _yaml is not None:
                try:
                    _yaml.safe_load(fm.group(1))
                except _yaml.YAMLError as e:
                    out.append(Finding(rel, f'frontmatter is not valid YAML '
                                       f'({str(e)[:160]})', path=rel))
            if not rel.startswith(exempt) and not (
                    _is_history(rel, text) and not _generated_label(rel, text)):
                out.extend(_light_broken_links(ctx.root, rel, _without_story(text)))
        elif rel.endswith('.json'):
            try:
                json.loads(text)
            except ValueError as e:
                out.append(Finding(rel, f'not valid JSON ({e})', path=rel))
        elif rel.endswith(('.yml', '.yaml')) and _yaml is not None:
            try:
                _yaml.safe_load(text)
            except _yaml.YAMLError as e:
                out.append(Finding(rel, f'not valid YAML ({str(e)[:160]})', path=rel))
        # A check script runs standalone and cannot import a sibling, so a
        # helper it needs is COPIED between scripts between marked lines;
        # the copies must not drift, and only a consumer's tools/checks/
        # ever holds them side by side.
        if '/checks/' in rel and rel.endswith('.py'):
            ident, buf = None, []
            for line in text.splitlines():
                if line.startswith(_SHARED_END):
                    if ident is not None:
                        shared.setdefault(ident, {}).setdefault(
                            '\n'.join(buf), []).append(rel)
                    ident, buf = None, []
                elif line.startswith(_SHARED_BEGIN):
                    ident = line[len(_SHARED_BEGIN):].split()[0].rstrip('-— ')
                    buf = []
                elif ident is not None:
                    buf.append(line)
            if ident is not None:
                out.append(Finding(rel, f'a `{_SHARED_BEGIN}{ident}` block is '
                                   f'never closed', path=rel))
    for ident, variants in sorted(shared.items()):
        if len(variants) > 1:
            where = '; '.join(', '.join(sorted(f)) for f in variants.values())
            out.append(Finding('tools/checks', f'shared block {ident!r} has '
                               f'{len(variants)} different versions ({where}) -- '
                               f'they are copies on purpose and must be kept '
                               f'byte-identical'))
    if _yaml is None:
        print('light-check: PyYAML is not installed, so YAML syntax was not '
              'checked here (pip install pyyaml); everything else was.',
              file=sys.stderr)
    return out


def _manifest_levels(root):
    """-> {slug: level} from `root`'s MANIFEST.json, which
    precedent_materialize writes beside the practices/ tree it fills from
    every source; {} where there is none."""
    levels = {}
    try:
        man = json.loads((root / 'MANIFEST.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return levels
    for row in (man.get('practices') or []) if isinstance(man, dict) else []:
        if isinstance(row, dict) and row.get('slug'):
            levels[row['slug']] = row.get('level')
    return levels


def _private_source_names(root):
    """-> sorted owner-qualified names ("owner/repo") of every source in
    force here that declares itself private, read from its own
    precedent-source.json and its own `origin`. A source that says nothing
    is private when its level is individual, as source-naming defaults it."""
    try:
        import precedent_resolve as pr
        sources = pr.load_config(str(root))
    except (Exception, SystemExit):                  # practice: fail-gracefully
        return []
    here, names = root.resolve(), set()
    for s in sources:
        path = pathlib.Path(s.get('path') or '')
        if not path.is_dir() or path.resolve() == here:
            continue
        try:
            decl = json.loads((path / 'precedent-source.json').read_text(
                encoding='utf-8'))
        except (OSError, ValueError):
            decl = {}
        vis = decl.get('visibility') or ('private' if _declared_level(s) == 'individual'
                                         else 'public')
        if vis == 'public':
            continue
        # A set copied in sits inside this repository, so git's origin there
        # is this repository's own (2026-10-28: a consumer was told it named
        # a private repository -- itself -- once a private set was copied
        # in). Such a set is named by the repository its entry declares.
        inside = path.resolve().is_relative_to(here)
        url = (str(s.get('repo') or '') if inside else
               _git('remote', 'get-url', 'origin', cwd=path).stdout.strip())
        m = re.search(r'[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$', url)
        if m:
            names.add(f'{m.group(1)}/{m.group(2)}')
    # A repository's own name is not a leak from inside it.
    own = re.search(r'[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$',
                    _git('remote', 'get-url', 'origin', cwd=here).stdout.strip())
    if own:
        names = {n for n in names
                 if n.lower() != f'{own.group(1)}/{own.group(2)}'.lower()}
    return sorted(names)


@check('private-repo-scrub', 'tree',
       'no practice file -- the content that ships into other repositories; '
       'a repository\'s own (repo-local) practice ships nowhere and is not '
       'read -- names a private source by its owner-qualified name ("owner/repo", or '
       'its github.com URL)',
       'a private repository this run does not have in force, since the names '
       'come from the sources resolved here; a bare convention name such as '
       '`precedent-individual`, which identifies nobody and is allowed; and '
       'identifying detail about a private repo\'s layout, which no word list '
       'can see.')
def _private_repo_scrub(ctx):
    # Ported 2026-10-05 from the repo-maintenance set's
    # check_private_repo_scrub.py, when the practice moved into universal.
    # That script carried its owner's private repositories as a literal
    # list; a universal check cannot, so it asks each source in force
    # whether it is private (its own `visibility`) and where it lives (its
    # own `origin`). The owner is what identifies: since 2026-09-06 the bare
    # set names are a convention every adopter uses.
    names = _private_source_names(ctx.root)
    if not names:
        raise NotApplicable('no source in force here declares itself private')
    # A repository's own practice (level repo-local, from MANIFEST.json)
    # never ships anywhere, and the rule lets content that stays in its
    # authoring repo name the real repo. 2026-10-29: a consumer's full
    # suite went red on main over its local practice naming its own private
    # repository (practice: private-repo-scrub).
    levels = _manifest_levels(ctx.root)
    out = []
    for f in sorted((ctx.root / 'practices').glob('*.md')):
        rel = f'practices/{f.name}'
        if levels.get(f.stem) == 'repo-local':
            continue
        try:
            lines = f.read_text(encoding='utf-8').splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(lines, start=1):
            low = line.lower()
            for name in names:
                if name.lower() in low:
                    out.append(Finding(f'{rel}:{lineno}', f'names the private '
                                       f'repository {name!r} -- describe it in '
                                       f'general terms ("a private set", "an '
                                       f'earlier project")', path=rel))
    return out


_DERIVED_FROM_RE = re.compile(r'DERIVED from\s+(.+?)\s+@\s+(\S+)')
_DERIVED_RECIPE_RE = re.compile(r'Recipe:\s*(\S+)')
_DERIVED_REGEN_RE = re.compile(r'Regenerate with:\s*(.+)')
_DERIVED_ROUTING = 'regeneration replaces this file'


@check('derived-file-marker', 'tree',
       'every tracked file whose first lines claim `DERIVED from <source> @ '
       '<sha>` also carries the `Recipe:` and `Regenerate with:` lines and '
       'the routing sentence, within its first eight lines',
       'a regenerated file that makes no claim at all -- nothing marks a '
       'file as derived but the file itself, by design -- and a header '
       'written in another shape: `DERIVED from X (sha256 ...)` with no `@` '
       'is not read as the claim. Trees this repository mirrors from '
       'elsewhere are skipped; their source fixes them.')
def _derived_file_marker(ctx):
    # Ported 2026-10-05 from the repo-maintenance set's
    # check_derived_file_marker.py, when the practice moved into universal.
    # There is deliberately no filename convention to key off: a file comes
    # under this check only by making the claim itself, on its opening lines.
    mirrors = _mirrored(ctx.root)
    out = []
    for rel in _ls_files_on_disk(root=ctx.root):
        if rel.startswith(mirrors):
            continue
        try:
            with open(ctx.root / rel, encoding='utf-8') as fh:
                header = ''.join(fh.readline() for _ in range(8))
        except (UnicodeDecodeError, OSError):
            continue
        if not _DERIVED_FROM_RE.search(header):
            continue
        missing = []
        if not _DERIVED_RECIPE_RE.search(header):
            missing.append('a `Recipe: <path>` line')
        if not _DERIVED_REGEN_RE.search(header):
            missing.append('a `Regenerate with: <command>` line')
        if _DERIVED_ROUTING not in ' '.join(header.split()):
            missing.append('the routing sentence ("... regeneration replaces '
                           'this file ...")')
        if missing:
            out.append(Finding(rel, 'claims DERIVED from but is missing '
                               + ', '.join(missing), path=rel))
    return out


# The one helper (tools/declared_base_branch.py) and the one tool allowed a
# copy of its own: doc_html.py is meant to be dropped into a host repository
# alone and imports nothing from the engine (its own _default_branch says so).
_BASE_BRANCH_HELPER = 'declared_base_branch.py'
_BASE_BRANCH_COPY_OK = {
    'doc_html.py': 'meant to be dropped into a host repository on its own, '
                   'so it imports nothing from the engine',
}


@check('declared-base-branch', 'tree',
       "every tool that resolves the repo's branch reads precedent.json's "
       "declared `base_branch` before falling back to inferring one from "
       "`refs/remotes/origin/HEAD`, and reads it through the one helper, "
       "tools/declared_base_branch.py, rather than a copy of its own",
       "whether the declared value is CORRECT, whether a tool that needs a "
       "base branch resolves one at all (a tool that hardcodes 'main' as a "
       "string and never touches origin/HEAD is invisible here), and every "
       "non-Python way of asking the same question -- a shell script or a "
       "workflow running `git symbolic-ref` itself is not scanned.",
       practice_backed=False)
def _declared_base_branch_is_read(ctx):
    """Asking `origin/HEAD` for the base branch is the wrong question, and
    it is wrong in a way that tests clean.

    `origin/HEAD` answers "what does GitHub show first". Callers mean "what
    lineage does this work belong to". Those are the same value in almost
    every repo, so the mistake is invisible until one pins its work to a
    branch that is not its default -- which is what this repo does while
    `precedent-beta-v01` is unmerged, and has done since 2026-09-03.

    Measured on 2026-09-06, on a real checkout of that branch: SIX separate
    tools carried their own copy of the inference, and two were actively
    wrong. `doc_lint.default_branch()` returned the literal string 'HEAD'
    (origin/HEAD unset, origin/main absent from a single-branch clone), so
    `changed_md()` diffed against a ref that does not resolve and returned
    ZERO files -- the markdown gate passing by scanning nothing.
    `doc_html._link_base()` emitted `/blob/main/` for content that exists
    only on the beta branch: every generated link dead.

    It demands that each tool ask the declared question first, and since
    2026-10-17 that it ask it through the one helper. The copies had been
    left deliberate on the reasoning that doc_lint.py and doc_html.py are
    droppable into a host repo alone; by then doc_lint.py imported two
    engine modules at load, and nine tools carried the helper in three
    wordings. Each now imports tools/declared_base_branch.py, and a tool
    that defines its own copy again is a finding, except doc_html.py
    (_BASE_BRANCH_COPY_OK), which really does run alone. Without a check the
    next tool copies the nearest existing resolver, inherits the bug, and
    tests clean again: that is precisely how this reached six copies, and
    then nine.
    """
    findings = []
    for path in _tools_py(ROOT / 'tools'):
        text = path.read_text(encoding='utf-8', errors='ignore')
        if path.name != _BASE_BRANCH_HELPER \
                and path.name not in _BASE_BRANCH_COPY_OK \
                and re.search(r'^\s*def _?declared_base_branch\(', text, re.M):
            findings.append(Finding(
                f'tools/{path.name}',
                'defines its own copy of the declared-base-branch helper -- '
                'import the one in tools/declared_base_branch.py instead '
                '(`from declared_base_branch import declared_base_branch`), '
                'so a fix to it reaches every tool'))
        if path.name in _BASE_BRANCH_INFERENCE_OK:
            continue
        for fn in _unguarded_branch_inferences(text):
            findings.append(Finding(
                f'tools/{path.name}',
                f"{fn}() resolves refs/remotes/origin/HEAD without a "
                "DECLARED branch being read first, so under this repo's "
                "branch pin it measures against a lineage the work never "
                "touched -- read precedent.json's `base_branch` (the "
                "helper in tools/declared_base_branch.py the other resolvers "
                "import), "
                "or the manifest's `upstream.branch` if the question is "
                "which branch a vendored copy tracks"))
    return findings


@check('verify-postcondition', 'turn-end',
       'the state you wanted after the operations this turn: nothing '
       'committed but unpushed on any local branch, and no tracked file '
       'left modified',
       'every other postcondition. It asserts the two this practice names '
       'as its own examples, for this repository; naming the postcondition '
       'for anything else is still yours.')
def _verify_postcondition(ctx):
    # The practice's own quoted example, verbatim, is "no unpushed commits on
    # ANY branch" -- and its Install section is explicit: "enumerate every
    # local branch against its remote and require the difference to be
    # empty... the postcondition is 'nothing unpublished anywhere'." This
    # used to check only the CURRENTLY CHECKED OUT branch against its own
    # configured upstream (`@{upstream}..HEAD`), which is a strictly weaker,
    # single-branch postcondition -- and misses exactly the practice's own
    # origin incident: work committed on a branch that was then left
    # un-checked-out and unpublished while a session moved on. Reproduced
    # directly: commit to a second local branch, leave the checked-out
    # branch clean and fully pushed, and the old check reported "0 violated"
    # with the stray commit sitting right there in `git branch -v`.
    #
    # Rather than per-branch `@{upstream}` tracking (absent for plenty of
    # real branches -- e.g. one whose remote counterpart exists under the
    # same name but was never explicitly set as its upstream), this asks the
    # more direct question the Rule actually names: is this commit
    # reachable from ANY remote-tracking ref at all? `--not --remotes`
    # answers that without depending on tracking configuration, and doubles
    # as the fallback for a branch that was never pushed under any name.
    branches = _git('for-each-ref', 'refs/heads', '--format=%(refname:short)')
    if branches.returncode != 0 or not branches.stdout.strip():
        raise NotApplicable('this repository has no local branches to check')
    if not _git('for-each-ref', 'refs/remotes').stdout.strip():
        raise NotApplicable('no remote-tracking refs exist, so "no unpushed '
                            'commits on any branch" is not a postcondition '
                            'that can be evaluated here')
    out = []
    for branch in branches.stdout.split():
        ahead = _git('rev-list', '--count', branch, '--not',
                     '--remotes').stdout.strip()
        if ahead and ahead != '0':
            out.append(Finding('', f'{ahead} commit(s) on {branch!r} are not '
                                   f'reachable from any remote — the command '
                                   f'that reported success is not the state '
                                   f'you wanted'))
    # `refs/heads` only lists named branches. A detached HEAD is committed
    # work reachable from neither a branch nor (if unpushed) a remote — one
    # level worse than the branch case this check was rewritten for: there
    # is not even a name to notice it by by via `git branch -v`. Caught
    # directly: `git symbolic-ref` fails exactly when HEAD is detached.
    if _git('symbolic-ref', '-q', 'HEAD').returncode != 0:
        ahead = _git('rev-list', '--count', 'HEAD', '--not',
                     '--remotes').stdout.strip()
        if ahead and ahead != '0':
            out.append(Finding('', f'{ahead} commit(s) on the detached HEAD '
                                   f'are not reachable from any remote and are '
                                   f'on no branch — the command that reported '
                                   f'success is not the state you wanted'))
    dirty = [l for l in _git('status', '--porcelain').stdout.splitlines()
             if l and not l.startswith('??')]
    if dirty:
        out.append(Finding('', f'{len(dirty)} tracked file(s) still modified '
                               f'in the working tree'))
    return out


@check('no-rewrite-for-warnings', 'turn-end',
       'the commit this branch was last published at is still an ancestor of '
       'its tip — published history has not been rewritten',
       'a rewrite that has already been force-pushed. It catches the rewrite '
       'before the push, which is the moment it is still free to undo.')
def _no_rewrite_for_warnings(ctx):
    up = _git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}')
    if up.returncode != 0:
        raise NotApplicable('this branch tracks no upstream, so there is no '
                            'published history to compare against')
    remote = up.stdout.strip()
    anc = _git('merge-base', '--is-ancestor', remote, 'HEAD')
    if anc.returncode != 0:
        return [Finding('', f'{remote} is no longer an ancestor of HEAD: '
                            f'history that was already published has been '
                            f'rewritten. Fix it forward; do not force-push')]
    return []


# --------------------------------------------------------------------------
# Delegating checks -- an existing gate owns the enforcement; this names which
# practice each of its findings belongs to, which is what the bare
# `checked_by: "tools/doc_lint.py"` never did.
# --------------------------------------------------------------------------

def _doc_lint():
    try:
        import doc_lint
    except Exception as e:
        raise NotApplicable(f'tools/doc_lint.py did not import: {e}')
    return doc_lint


# A consuming repo vendors this repo's whole tree at process/upstream/ and is
# forbidden to hand-edit it -- it must stay byte-identical to what the mirror
# last wrote, so a finding there is not actionable where it is reported. Every
# change-scope document check below runs on `ctx.changed`, and a re-vendor
# marks the entire vendored tree as changed: a consumer that pulled 167
# commits of upstream got acronyms-glossary, header-caps and no-stale-counts
# firing on UPSTREAM's own prose, none of which it may touch (2026-09-06).
# migration-scrubs-vocabulary already excluded this path for exactly this
# reason; centralizing it here so the same exemption reaches every check that
# walks changed markdown, rather than being re-derived per check.
# practice: scrub-gate (the vendored tree's own gate is practice_audit.py)
# The path is ASKED FOR, never written down here. The literal that used to
# sit at this line was 'process/upstream/' -- INSTALL.md §1's layout -- so
# every check routed through _is_vendored() below silently lost its exemption
# in a §0 install, where the vendored catalogue lives at whatever path
# precedent.json's `universal` source names. That is the broadest instance of
# the bug: this one exemption feeds acronyms-glossary, header-caps,
# no-stale-counts and migration-scrubs-vocabulary at once.
def _is_vendored(path):
    return path.startswith(_mirrored(ROOT))


def _in_record_path(rel, records):
    """True when `rel` is one of the repository's declared records
    (precedent.json `record_paths`): the path itself, or under an entry
    ending in "/"."""
    rel = str(rel).replace('\\', '/')
    return any(rel == r or (r.endswith('/') and rel.startswith(r))
               for r in records)


def _md_in_scope(ctx):
    """The changed Markdown the writing checks read: never a vendored file,
    and never a declared record.

    RECORDS ARE LEFT AS WRITTEN (2026-10-10, a consumer filing call
    transcripts). Its first two transcripts could not be committed: the
    acronym, figure and heading checks flagged what people SAID on the
    calls, and the only ways past were editing the record of their speech,
    exempting the whole repo, or storing it where no check reads it. Every
    caller of this is about how text is written -- strikethrough, heading
    levels, acronyms, figures, labels, current-state wording, indexes -- so
    a file the repository declares in record_paths is out of all of them.
    The leak and private-name checks are separate tools that read every
    file, records included."""
    records = _declared_record_paths()
    return [f for f in ctx.changed
            if f.endswith('.md') and not _is_vendored(f) and (ROOT / f).exists()
            and not _in_record_path(f, records)]


@check('doc-references-are-links', 'change',
       'a changed document must not render an accidental strikethrough span '
       '— use the approximately sign, never a tilde',
       'the other half of this practice. Whether a file reference is a link '
       'is a WARNING in doc_lint, not a gate, and this check inherits that.',
       # A tilde span renders as strikethrough wherever the practice lands, not
       # only in the set that wrote it.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _doc_references_are_links(ctx):
    dl = _doc_lint()
    if not dl.HAVE_GFM:
        raise NotApplicable('cmark-gfm is not installed, so strikethrough '
                            'cannot be detected exactly and this check will '
                            'not guess (pip install cmarkgfm)')
    files = _md_in_scope(ctx)
    if not files:
        raise NotApplicable('no changed markdown file is in scope')
    out = []
    for f in files:
        strikes, _u, _g, _t, _n = dl.check_file(f, fix=False, known=None)
        for i, txt in strikes:
            out.append(Finding(f'{f}:{i}', f'renders <del> on GitHub: {txt}'))
    return out


@check('heading-outline', 'change',
       'a changed document never jumps a heading level -- no heading is more '
       'than one level deeper than the one before it',
       'whether a heading sits at the RIGHT level for its meaning; only '
       'whether the outline it makes is well-formed. A section demoted by '
       'accident to a level that happens not to skip reads as fine here.',
       # A practice file has a fixed heading structure; a skipped level there is
       # a malformed document in every repo that receives it.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _heading_outline(ctx):
    dl = _doc_lint()
    files = _md_in_scope(ctx)
    if not files:
        raise NotApplicable('no changed markdown file is in scope')
    out = []
    for f in files:
        # One detector, two callers -- doc_lint reports these in the light
        # check and this gate fails on them, from the same function.
        for line, frm, to, txt in dl.scan_heading_skips(f):
            out.append(Finding(f'{f}:{line}',
                               f'h{frm} -> h{to}, with no h{frm + 1} between '
                               f'them: {txt}'))
    return out


@check('headline-capitalization', 'change',
       'a changed outward-facing document has every heading in New York '
       'Times headline capitalization',
       'headings outside the practice\'s scope (practice files, specs, the '
       'repo\'s own working documents), which are deliberately sentence '
       'case; a phrase whose capitalization carries meaning, which only '
       'a person can add to title_case.KEEP_PHRASES; a heading that is a '
       'SENTENCE rather than a title -- a rule stated outright, a question, '
       'an example line -- which --write capitalizes word by word into '
       'something correct by the NYT rule and wrong to read, and which only '
       'a person can rewrite as a title or exclude; and, in a CONSUMING '
       'repo, the scope boundary itself, since title_case.INTERNAL_DIRS is '
       'this repo\'s own list of directory names and a consumer\'s working '
       'directory that nobody thought to name there reads as publishable.')
def _headline_capitalization(ctx):
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import title_case
    except Exception as e:
        # This file is in ENGINE_FILES as of 2026-09-07, so it now runs
        # inside SOURCE sets, which carry no title_case.py (that is
        # CONSUMER_ENGINE_FILES only). An unguarded import turns a
        # legitimately absent dependency into an ERRORED check, which reads
        # as a broken tool rather than an absent one. A named skip says what
        # is missing; the runner already prints that a skip is not a pass.
        raise NotApplicable(f'tools/title_case.py did not import: {e}')
    # title_case.is_outward() is the one definition of "outward-facing"
    # -- everything except its INTERNAL_DIRS/INTERNAL_FILES plus whatever
    # this repo's own precedent.json adds under `internal_paths`. This gate
    # asks it rather than carrying a second copy of the boundary, and passes
    # ROOT so the repo-declared half is read from THIS repo's config rather
    # than the process's working directory.
    # A declared record keeps the headings it was filed with (2026-10-10,
    # the same transcripts as _md_in_scope's note).
    records = _declared_record_paths()
    scope = [f for f in ctx.changed
             if f.endswith('.md') and title_case.is_outward(f, root=ROOT)
             and (ROOT / f).exists() and not _in_record_path(f, records)]
    if not scope:
        raise NotApplicable('no changed outward-facing document is in scope')
    out = []
    for f in scope:
        for line, before, after in title_case.process(ROOT / f, write=False):
            out.append(Finding(f'{f}:{line}',
                               f'not headline case: {before!r} -> {after!r}'))
    return out


@check('whats-new', 'change',
       'a changed What\'s New log has every entry in the shape: a heading '
       '"<Weekday> <date>: <slug>" whose weekday is the date\'s own, the '
       'fixed opening line word for word, every bullet opening with a bold '
       'key phrase, '
       'and no approver named',
       'whether the bullets are the day\'s most noteworthy changes, whether '
       'a figure is real, whether every missing day was written and the '
       'quiet ones said in the reply -- judgment, the session\'s; and a log '
       'nobody changed, so an old entry is only flagged once a session '
       'touches the log, which is when the practice has it rewritten.')
def _whats_new(ctx):
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import precedent_whats_new as pwn
    except Exception as e:
        raise NotApplicable(f'tools/precedent_whats_new.py did not import: {e}')
    rel = pwn.feed_path(ROOT)
    if rel not in ctx.changed or not (ROOT / rel).is_file():
        raise NotApplicable(f'{rel} is not changed here')
    text = (ROOT / rel).read_text(encoding='utf-8')
    out = [Finding(f'{rel}:{n}', problem) for n, problem in pwn.shape_problems(text)]
    out += [Finding(f'{rel}:{n}', f'names an approval: {line.strip()[:100]}')
            for n, line in pwn.approval_lines(text)]
    return out


def _unglossed(text, known, path=None):
    """[(line, TOKEN)] via doc_lint's own acronym scan, so this check and the
    warning it replaces never drift apart -- one detector, two callers.

    This used to hold its own copy of doc_lint's scan loop, under this same
    docstring, and drifted from it exactly as the docstring said it must
    not: two filters added to doc_lint (an ALL-CAPS filename stem is not an
    acronym; a document naming itself in its own title is not either)
    fixed doc_lint's report while this gate went on failing on `LEDGER.md`.
    It now calls the shared function."""
    return _doc_lint().scan_unglossed(text, known, path)


def _grep_base_tree(base, needle, ignore_case=False):
    """Paths (relative) under BASE whose tracked `*.md` content contains
    NEEDLE literally.

    `ctx.read_base(f)` only ever asks "does THIS path exist in the base
    tree" -- so a migration that moves content to a new path (a rename, a
    directory reshuffle, or a monolithic file split into many, none of
    which git's own rename detection reliably catches when one old file
    becomes many new ones with none deleted) leaves it blind: the new path
    never existed in base, so every acronym or phrase the move merely
    carried over reads as newly introduced. Confirmed directly against the
    TODO.md -> todo/*.md migration: identical prose flagged at its new path
    and clean at its old one. Searching the base tree by CONTENT instead of
    by path answers the question the practice actually asks -- did the
    CHANGE introduce this, or did it already read this way somewhere in the
    repo -- regardless of which path it now sits at."""
    args = ['grep', '-F', '-l', '-z']
    if ignore_case:
        args.append('-i')
    args += ['--', needle, base, '--', '*.md']
    r = _git(*args)
    if r.returncode != 0:
        return []
    prefix = f'{base}:'
    return [e[len(prefix):] for e in r.stdout.split('\0')
            if e.strip().startswith(prefix)]


def _token_preexisted_in_base(base, token, known):
    """TOKEN already unglossed somewhere in the base tree, at any path --
    see _grep_base_tree's docstring. Bounded by grep's own candidate list,
    not a full-tree unglossed scan, and only ever called when the file at
    this path is genuinely new -- an ordinary edit to an existing file never
    reaches this."""
    for path in _grep_base_tree(base, token):
        text = _git('show', f'{base}:{path}').stdout
        if any(t == token for _i, t in _unglossed(text, known, path)):
            return True
    return False


@check('acronyms-glossary', 'change',
       'a changed document does not introduce a NEW unglossed acronym -- one '
       'not already in GLOSSARY.md and not expanded on first use',
       'the entire existing corpus. doc_lint reports every unglossed '
       'acronym in a file as a warning; most predate this practice and '
       'gating on all of them would fail forever and get switched off. This '
       'gates only what a change ADDS: an acronym unglossed in the base '
       'version and still unglossed here is pre-existing debt, not this '
       "change's doing -- same reasoning as doc_lint's own opt-in numbers "
       'gate, applied here without needing an opt-in marker because the '
       "diff itself is the scope.",
       # A practice file is read in every repo that resolves this set, so an
       # acronym left unexpanded here arrives unexpanded there, next to a
       # GLOSSARY.md the consumer cannot see.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _acronyms_glossary(ctx):
    dl = _doc_lint()
    known = dl.load_known_acronyms()
    if known is None:
        raise NotApplicable('no GLOSSARY.md in this repo, so the acronym '
                            'check has nothing to check unglossed terms '
                            'against')
    # A skip, deliberately, and never a pass: with too small a corpus the
    # word/initialism test answers False for both, so every shouted English
    # word in the vendored catalogue reads as a violation the adopter
    # cannot fix. practice: fail-gracefully -- degrade with a named reason.
    if not dl.corpus_is_decisive():
        raise NotApplicable(
            "this repo's own markdown is too small a corpus to tell a "
            'shouted English word from an initialism, so every ALL-CAPS '
            'token would be reported -- add prose, or gloss terms by hand, '
            'until tools/doc_lint.py corpus_is_decisive() is true')
    # The person's own material (precedent.json `content_paths`: a personal
    # to-do list, notes) is not session work, so its shorthand is theirs
    # to leave unglossed -- the same skip doc_lint's warning makes.
    files = [f for f in _md_in_scope(ctx) if f not in dl.ACRONYM_SKIP_FILES
             and not (hasattr(dl, 'is_content') and dl.is_content(f, ROOT))]
    if not files:
        raise NotApplicable('no changed markdown file is in scope')
    out = []
    for f in files:
        cur = _unglossed(ctx.read(f), known, f)
        base_text = ctx.read_base(f)
        base_toks = {tok for _i, tok in _unglossed(base_text, known, f)} if base_text else set()
        for i, tok in cur:
            if tok in base_toks:
                continue
            if base_text is None and _token_preexisted_in_base(ctx.base, tok, known):
                continue
            out.append(Finding(f'{f}:{i}',
                                f'{tok} used without expansion on first '
                                f'use or a GLOSSARY.md entry -- '
                                f'{dl.ACRONYM_FALSE_ALARM_HINT}'))
    return out


@check('deliverables-look-like-output', 'change',
       'a reader-facing document in scope carries no process residue — no '
       'verify-later flag, claims-to-source apparatus or decision provenance',
       'apparatus written in words its pattern list does not know. It catches '
       'the recurring forms, not the idea.',
       # Process residue written into a practice file ships with the practice.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _deliverables_look_like_output(ctx):
    dl = _doc_lint()
    files = _md_in_scope(ctx)
    if not files:
        raise NotApplicable('no changed markdown file is in scope')
    out = []
    for f in files:
        for i, why in dl.check_residue(f):
            out.append(Finding(f'{f}:{i}', why))
    return out


LABEL_RE = re.compile(
    r'^(#{1,6}\s+.*|\*\*[^*\n]+\*\*:?)\s*$', re.M)
# Deliberately narrow: a PARENTHETICAL claim ("(one line)"), or the whole
# label IS the claim ("TL;DR", "One-liner:"). A heading merely mentioning
# "one-line" while naming something else -- MOBILE.md's "how the one-line
# opener works" -- is not a claim about the section's own length, and an
# earlier, broader version of this regex fired on exactly that heading.
ONE_LINE_CLAIM_RE = re.compile(
    r'\(\s*(?:in\s+)?one[- ]lin(?:e|er)\s*\)'
    r'|^#{1,6}\s*TL;DR\s*:?\s*$'
    r'|^\*\*(?:TL;DR|One-liner)\*\*:?\s*$', re.I)
ONE_PARA_CLAIM_RE = re.compile(
    r'\(\s*one[- ]paragraph\s*\)|\(\s*one-pager\s*\)', re.I)


@check('label-describes-content', 'change',
       'a heading or bold lead-in that claims "one line" / "one-liner" / '
       '"TL;DR" / "one paragraph" / "one-pager" must match the length of '
       'what actually follows it',
       'a claim made in running prose rather than a heading or bold '
       'lead-in — the practice covers both, this check only the labelled '
       'form, because prose mentions of "one-line" are not a label on a '
       'section and free text has no reliable block boundary to measure.',
       # A practice file's own headings and bold lead-ins.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _label_describes_content(ctx):
    out = []
    for f in _md_in_scope(ctx):
        text = ctx.read(f)
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if not LABEL_RE.match(line):
                continue
            claims_line = ONE_LINE_CLAIM_RE.search(line)
            claims_para = ONE_PARA_CLAIM_RE.search(line)
            if not (claims_line or claims_para):
                continue
            # the block that follows: non-blank lines up to the next blank
            # line that precedes a heading/label or end of file, skipping
            # one immediate blank line after the label itself.
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            first_para = []
            while j < len(lines) and lines[j].strip():
                first_para.append(lines[j])
                j += 1
            if not first_para:
                continue
            # is there a second paragraph before the next label/heading?
            k = j
            while k < len(lines) and not lines[k].strip():
                k += 1
            has_second_para = k < len(lines) and not LABEL_RE.match(lines[k])
            if claims_line and (len(first_para) > 1 or has_second_para):
                out.append(Finding(f'{f}:{i + 1}',
                                    'labelled "one line" but the content '
                                    'runs to more than one line'))
            elif claims_para and has_second_para:
                out.append(Finding(f'{f}:{i + 1}',
                                    'labelled "one paragraph" but the '
                                    'content spans more than one paragraph'))
    return out


# WHERE DISCLOSURE COUNTS, and the three-way contradiction this settled
# (2026-09-10). The practice's Rule names one destination -- "for a
# dependent repo, that document is templates/GETTING_STARTED.md's
# administrator section". This check read a root GITHUB_ACTIONS.md and
# nothing else. And INSTALL.md §1 step 6's root-hygiene list names
# GITHUB_ACTIONS.md among the files that exist ONLY under
# `process/upstream/` and must never be copied to the root. So a dependent
# repo that FOLLOWED the practice failed the check, and one that satisfied
# the check tripped root hygiene -- unless it wrote its own,
# differently-scoped GITHUB_ACTIONS.md, which nothing asked it to. The
# check's own "blind to" text half-admitted it ("a README section would
# satisfy the practice's intent but not this check").
#
# Settled in the Rule's favour, because the Rule is the one of the three
# that carries the reasoning: the destination is "the document that
# project's own people actually read", and in a dependent repo that is
# GETTING_STARTED.md, which root hygiene explicitly DOES place at the root.
#
# Both are read, rather than swapping one hard-coded filename for another.
# A root GITHUB_ACTIONS.md stays a valid home for a repo that has its own --
# distinct from a vendored copy, which root hygiene still forbids at a
# dependent repo's root. BestPractice itself no longer IS that root case:
# its own copy moved to documentation/GITHUB_ACTIONS.md on 2026-09-20 (the
# same root-tidy pass that moved MOBILE.md and METHOD.md), so that path is
# read too -- a repo that discloses in any of the three has disclosed.
DISCLOSURE_DOCS = ('GETTING_STARTED.md', 'GITHUB_ACTIONS.md',
                    'documentation/GITHUB_ACTIONS.md')


@check('github-setup-disclosed', 'change',
       'a newly added GitHub Actions workflow file is named in '
       "GETTING_STARTED.md's administrator section -- the document a "
       "dependent repo's own people read -- or in a repo's own root "
       'GITHUB_ACTIONS.md, or in documentation/GITHUB_ACTIONS.md',
       'a workflow file that is EDITED rather than added (this only fires '
       "on new files, per no-version-suffix's ctx.added_files pattern); "
       'WHERE in the document the name appears, so a filename dropped '
       'anywhere in it passes; and whether the line says what the workflow '
       'does or what must be clicked to enable it, which is most of what '
       'the Rule actually asks for.')
def _github_setup_disclosed(ctx):
    added = [f for f in ctx.added_files()
             if re.match(r'^\.github/workflows/.+\.ya?ml$', f)]
    if not added:
        raise NotApplicable('no GitHub Actions workflow file was added by '
                            'this change')
    present = [(name, (ROOT / name).read_text(encoding='utf-8', errors='ignore'))
               for name in DISCLOSURE_DOCS if (ROOT / name).is_file()]
    if not present:
        return [Finding(f, f'adds a workflow file, but this repo has none of '
                           f'{" or ".join(DISCLOSURE_DOCS)} to disclose it '
                           f'in. A dependent repo instantiates '
                           f'GETTING_STARTED.md at its root '
                           f'(INSTALL.md §1 step 2); that is where its own '
                           f'people read about GitHub-specific setup')
                for f in added]
    out = []
    for f in added:
        name = pathlib.PurePath(f).name
        if not any(name in doc for _where, doc in present):
            out.append(Finding(
                f, f'{name} is not mentioned in '
                   f'{" or ".join(w for w, _ in present)} -- an install that '
                   f'turns a check on and records it only in the install log '
                   f'has informed nobody who will act on it'))
    return out


# WHAT COUNTS AS "THIS WORKFLOW COMMITS". Deliberately the shell verbs, not
# a YAML parse of every step: a workflow commits by running `git commit`,
# and that string is what a reader greps for too. A `uses:` action that
# commits on the caller's behalf is NOT caught -- named in the practice's
# own "blind to" rather than pretended away.
# Anchored at a WORD boundary, never at line start. The first version
# anchored at `^\s*[-|>]?\s*`, which reads a shell line as a commit only
# when `git` is the first word -- so `TZ="$ZONE" git commit -m ...`, the
# very shape a CORRECTLY-authored workflow uses, was classified as "this
# workflow does not commit" and skipped. A false negative, and the worse
# direction: it would equally have missed a bot-authored commit behind any
# env prefix. Caught by running the check against a correct fixture, which
# is the half checkable-gets-checked insists on.
CI_COMMIT_RE = re.compile(r'(?<![\w./-])git\s+commit\b')
# The bot account, in both spellings a workflow actually uses.
CI_BOT_RE = re.compile(r'github-actions\[bot\]|41898282\+github-actions')
# Configuring an identity at all.
CI_SETS_IDENTITY_RE = re.compile(r'git\s+config\s+(--\w+\s+)*user\.(name|email)', re.M)
# Reading a DECLARED one. identity.json is the declaration the practice
# names; PRECEDENT_COMMIT_* is the explicit override that outranks it.
CI_READS_DECLARED_RE = re.compile(r'identity\.json|PRECEDENT_COMMIT_')


@check('ci-commits-carry-identity', 'tree',
       'a .github/workflows/*.yml that runs `git commit` resolves the '
       'author from a declared identity (an identity.json, or an explicit '
       'PRECEDENT_COMMIT_*) rather than naming the github-actions bot or '
       'configuring a git identity from nothing',
       'whether the identity a workflow DOES read names the right person; a '
       '`uses:` action that commits on the workflow\'s behalf, which never '
       'shows a `git commit` line here at all; whether the workflow actually '
       'exits non-zero on a missing value, as opposed to reading one; and a '
       'commit made by anything other than a GitHub Actions workflow, which '
       'is the session-side commit-identity backstop\'s job and not this '
       'check\'s.')
def _ci_commits_carry_identity(ctx):
    wf_dir = ROOT / '.github' / 'workflows'
    if not wf_dir.is_dir():
        raise NotApplicable('this repo has no .github/workflows/ directory, '
                            'so it runs no workflow that could commit')
    workflows = sorted(list(wf_dir.glob('*.yml')) + list(wf_dir.glob('*.yaml')))
    if not workflows:
        raise NotApplicable('this repo declares no GitHub Actions workflow')

    committing, out = [], []
    for wf in workflows:
        try:
            text = wf.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        # COMMENTS ARE BLANKED, NOT DROPPED, AND EVERY TEST BELOW READS
        # `body` (corrected 2026-09-10, the same day this check landed).
        #
        # The first version stripped comments for the commit test and read
        # the RAW text for the bot test, four lines apart in this same
        # function. So a workflow explaining why it does NOT use the bot
        # was read as one that does -- and the workflow that hit it was the
        # one that had just been FIXED, carrying the incident note its own
        # fix is about. The check punished a repo for citing the incident,
        # which is the opposite of what cite-the-incident asks for, and the
        # only ways out were deleting the explanation or wording around it.
        # Found independently by two sessions within an hour, each against
        # a real workflow.
        #
        # Blanking rather than dropping keeps every line number equal to
        # the file's own, so a finding still points where a reader looks.
        body = '\n'.join('' if ln.lstrip().startswith('#') else ln
                          for ln in text.splitlines())
        if not CI_COMMIT_RE.search(body):
            continue                 # reads only -- nothing to author
        committing.append(wf)
        rel = wf.relative_to(ROOT).as_posix()
        bot = CI_BOT_RE.search(body)
        if bot:
            line = body.count('\n', 0, bot.start()) + 1
            out.append(Finding(
                f'{rel}:{line}',
                'commits as the github-actions bot. A workflow runs on a '
                'runner, where the session-side commit-identity hook never '
                'executes -- so this is the one commit nothing else will '
                'author correctly. Read name/email/timezone from the '
                'declared identity.json and exit non-zero if any is '
                'missing; falling back to the bot is the failure, not a '
                'lesser version of the fix'))
        elif CI_SETS_IDENTITY_RE.search(body) and not CI_READS_DECLARED_RE.search(body):
            m = CI_SETS_IDENTITY_RE.search(body)
            line = body.count('\n', 0, m.start()) + 1
            out.append(Finding(
                f'{rel}:{line}',
                'configures a git identity but reads no declared one (no '
                'identity.json, no PRECEDENT_COMMIT_*), so whatever it '
                'commits is authored by whatever that line happens to say'))
        elif not CI_READS_DECLARED_RE.search(body):
            out.append(Finding(
                rel,
                'runs `git commit` without resolving any declared identity, '
                'so the commit takes the runner\'s default author and its '
                'UTC clock -- both of which a repository\'s own author and '
                'timezone rules exist to refuse'))

    if not committing:
        raise NotApplicable(
            f'none of this repo\'s {len(workflows)} workflow(s) runs '
            f'`git commit`, so none of them authors anything')
    return out


REVISION_ANNOTATION_RE = re.compile(
    r'\((?:added|rewritten|updated|removed|revised)\s+\d{4}-\d{2}-\d{2}\)'
    r'|^#{1,6}.*\bRev(?:ision)?\.?\s*\d+\b', re.I | re.M)


@check('docs-are-current-state', 'change',
       'a changed document does not carry an in-document revision '
       'annotation -- an "(added <date>)" / "(rewritten <date>)" tag, or a '
       '"Rev N" heading ladder -- since version control already carries '
       'that losslessly',
       'the practice\'s real target: superseded text kept inline "for '
       'history" with no date tag at all, and three of the four narrow '
       'textual exemptions (dated decision records, volatile-fact freshness '
       'stamps, as-shipped artifacts), which this check does not try to '
       'distinguish -- it only catches the literal annotation forms named '
       'in the Rule. Legally load-bearing markers are skipped only where '
       'precedent.json\'s load_bearing_annotations declares them, and '
       'nothing checks that a declared file really needs them.',
       # An "(added <date>)" tag annotated into a practice file travels with it,
       # into repos whose history does not contain that date.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _docs_are_current_state(ctx):
    import precedent_paths as pp
    globs, out = _load_bearing_annotation_globs(ctx.root)
    for f in _md_in_scope(ctx):
        # Exemption (d) of the practice, the same one index-remembers-past
        # honours: a document whose own stated purpose is a historical
        # record -- the `<!--record-doc-->` marker, a record-shaped name, a
        # records directory -- carries dates as its content. An open-items
        # file that stamps when each item was opened is the origin case
        # (2026-09-20): it declared itself a record and was still flagged
        # for three item dates, because only the lineage check read the
        # declaration.
        if _is_historical_record(f):
            continue
        # Exemption (c): a legally load-bearing dated marker, in a file the
        # repo declared by path. Such a file is a working draft, still
        # edited, so it is not a record, and `not_binding` would switch the
        # practice off everywhere (a consumer, 2026-10-06).
        if any(pp.path_matches(f, g, ctx.root) for g in globs):
            continue
        text = ctx.read(f)
        for i, line in enumerate(text.splitlines(), 1):
            if REVISION_ANNOTATION_RE.search(line):
                out.append(Finding(f'{f}:{i}',
                                    'carries an in-document revision '
                                    'annotation -- state what is true now; '
                                    'version control holds the history'))
    return out


def _load_bearing_annotation_globs(root):
    """-> (globs, findings) from precedent.json's `load_bearing_annotations`:
    a list of {"paths": glob or [globs], "reason": why}. Read the way
    declined_adapters is: an entry with no reason buys nothing and is
    reported, because the reason is what lets the next reader disagree."""
    globs, out = [], []
    try:
        cfg = json.loads((pathlib.Path(root) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):                # practice: fail-gracefully
        return globs, out
    entries = cfg.get('load_bearing_annotations') if isinstance(cfg, dict) else None
    for e in entries or []:
        paths = e.get('paths') if isinstance(e, dict) else None
        paths = [paths] if isinstance(paths, str) else paths
        paths = [p.strip() for p in paths or [] if isinstance(p, str) and p.strip()]
        if not paths:
            out.append(Finding('precedent.json',
                               f'a load_bearing_annotations entry names no '
                               f'paths: {e!r}'))
        elif not str(e.get('reason') or '').strip():
            out.append(Finding('precedent.json',
                               f'load_bearing_annotations declares '
                               f'{", ".join(paths)} with no reason, so it '
                               f'exempts nothing -- say why a dated marker '
                               f'there carries legal or contractual weight'))
        else:
            globs.extend(paths)
    return globs, out


# Files whose stated purpose IS a historical record -- docs-are-current-state's
# own exemption (d), "as-shipped/as-filed artifacts whose purpose is
# historical". spec/LOADER.md keeps prior measurement runs (v2, v3, v4) as a
# deliberate appendix, each headed "superseded by vN above" -- exactly the
# phrase this check exists to catch everywhere else. An earlier version of
# this check had no exemption list and would have fired on that correct,
# intentional usage; add a file here only with the same kind of stated
# reason, never to silence a real finding.
INLINE_LINEAGE_SKIP_FILES = {'spec/LOADER.md'}


def _is_historical_record(f):
    """True when f's own stated purpose is a historical record.

    Two ways to qualify. The hardcoded set above is one file that declares
    it in prose and nowhere a script can read. The general way is
    doc_lint's own `is_record_doc()` -- a `<!--record-doc-->` marker, a
    record-shaped filename, or a records directory -- which any repo can
    use and this check should honour rather than making every record
    document earn its own line here.

    2026-09-07: CHANGES_TO_TELL_ALEX.md is the case that forced the
    generalization. It is a dated log of what changed in each inherited
    practice, kept for one future conversation, and it carries the
    `<!--record-doc-->` marker on line 2. Retiring a practice meant marking
    an earlier dated entry in that same log as superseded by a later one --
    structurally identical to spec/LOADER.md's superseded measurement runs,
    and flagged for the same phrase. Rewording to dodge the regex would
    have been gaming the check; hardcoding a second filename would have
    left the third one to rediscover this.
    """
    if f in INLINE_LINEAGE_SKIP_FILES:
        return True
    try:
        return _doc_lint().is_record_doc(f)
    except NotApplicable:
        # doc_lint did not import. Fail toward reporting, never toward a
        # silent pass -- a missed exemption is a false finding a human
        # reads, a missed finding is one nobody ever sees.
        return False
INLINE_LINEAGE_RE = re.compile(
    r'\bsuccessor to\b|\bsupersede[sd]?\s+by\b|\bsuperseded\s+by\b'
    r'|\breplaces?\s+the\s+(?:older|previous|prior)\b', re.I)


def _phrase_preexisted_in_base(base, line):
    """The LINE carrying an inline-lineage phrase already exists, verbatim,
    somewhere in the base tree -- not just the trigger words alone.

    A bare phrase match is too coarse: "successor to" legitimately recurs as
    documentation ABOUT this very check (an illustrative "no successor
    to..." mention elsewhere in the repo), and matching on the phrase alone
    treated that unrelated sentence as proof this change's own lineage
    language already existed -- caught by the harness's own planted-
    violation case, which stopped firing once phrase-only matching shipped.
    Requiring the full LINE to match ties this to "the same sentence
    moved," which is what the practice actually cares about, and a two- or
    three-word trigger phrase is not enough context to tell a genuine move
    from a coincidence."""
    for path in _grep_base_tree(base, line):
        text = _git('show', f'{base}:{path}').stdout
        if any(candidate.strip() == line.strip()
               for candidate in text.splitlines()):
            return True
    return False


@check('index-remembers-past', 'change',
       "a changed document does not carry inline lineage language naming "
       "what it replaced or what replaced it, since provenance belongs in "
       "the repository index, not annotated into the documents themselves",
       'the other half of the practice entirely: whether the INDEX actually '
       'carries the lineage row this check pushes the language out of. It '
       'only prevents the wrong home, never confirms there is a right one. '
       'Also blind to any file whose stated purpose is a historical record '
       'rather than a current-state document: the INLINE_LINEAGE_SKIP_FILES '
       'set (spec/LOADER.md, which keeps prior measurement runs as a '
       'deliberate, correct appendix) plus anything doc_lint calls a record '
       'doc -- a <!--record-doc--> marker, a record-shaped filename, or a '
       'records directory. A document that wrongly claims to be a record '
       'buys itself silence here, and nothing checks that claim.',
       # Inline lineage in a practice file travels to consumers; the index that
       # should have carried it instead does not.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _index_remembers_past(ctx):
    out = []
    for f in _md_in_scope(ctx):
        if _is_historical_record(f):
            continue
        cur = {(i, m.group(0), line) for i, line in enumerate(ctx.read(f).splitlines(), 1)
               for m in INLINE_LINEAGE_RE.finditer(line)}
        base_text = ctx.read_base(f)
        base = {m.group(0).lower() for line in (base_text or '').splitlines()
                for m in INLINE_LINEAGE_RE.finditer(line)} if base_text else set()
        for i, phrase, line in sorted(cur):
            if phrase.lower() in base:
                continue
            if base_text is None and _phrase_preexisted_in_base(ctx.base, line):
                continue
            out.append(Finding(f'{f}:{i}',
                                f'carries inline lineage language '
                                f'("{phrase}") -- provenance belongs in '
                                f'the repository index, not in the '
                                f'document'))
    return out


# The practice's Rule puts the two names in the repo's GLOSSARY.md and says
# any repo-chosen pair is fine; the check used to demand the literal bold
# pair `**light check**` ... `**deep check**` in the instructions file, which
# failed a repo that followed the Rule with its own names. The pair is now
# read from GLOSSARY.md -- every row whose link points at the practice file,
# wherever the repo keeps it (practices/, a mirror, a GitHub URL) -- and only
# where the glossary names none does the practice's own suggested pair stand
# in, so a repo that never wrote a glossary row is judged as before.
TWO_CHECK_LEVELS_DEFAULT = ('light check', 'deep check')
_TWO_CHECK_LEVELS_ROW_RE = re.compile(
    r'^\|\s*([^|]+?)\s*\|.*\]\([^)]*two-check-levels\.md(?:#[^)]*)?\)',
    re.M)


def _two_check_level_names():
    """-> (names, where) -- the repo's own level names from GLOSSARY.md, or
    the practice's default pair when the glossary names none."""
    g = ROOT / 'GLOSSARY.md'
    if g.is_file():
        try:
            text = g.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            text = ''
        names = []
        for m in _TWO_CHECK_LEVELS_ROW_RE.finditer(text):
            term = m.group(1).strip().strip('*`').strip()
            if term and term.lower() not in [n.lower() for n in names]:
                names.append(term)
        if names:
            return tuple(names), 'GLOSSARY.md'
    return TWO_CHECK_LEVELS_DEFAULT, None



# The one copy of this helper, imported (2026-10-17): nine tools carried
# their own. precedent_check.py's `declared-base-branch` refuses a new one.
from declared_base_branch import declared_base_branch as _declared_base_branch  # noqa: E402

def _landing_ref():
    """-> origin/<the branch this person's work lands on>, when
    precedent_branches.py sits beside this file and that branch is on
    origin, else None."""
    try:
        import importlib.util as _u
        spec = _u.spec_from_file_location(
            '_pc_precedent_branches', pathlib.Path(__file__).resolve().parent / 'precedent_branches.py')
        pb = _u.module_from_spec(spec)
        spec.loader.exec_module(pb)
        landing, _why = pb.landing_branch(ROOT)
    except Exception:
        return None
    if landing and _git('rev-parse', '--verify', '--quiet',
                        f'origin/{landing}').returncode == 0:
        return f'origin/{landing}'
    return None


def base_dependent_slugs():
    """-> every check whose answer depends on the branch a change is
    measured against: the change-scope ones, and each tree-scope one whose
    function reaches _published_default_branch, directly or through a
    helper. --base-dependent runs these alone.

    WHY (2026-10-17). A Debut judged staging against staging, so a file
    staging deleted while a page still named it passed, and main went red
    when GitHub judged the same tree against main. Judging against main as
    well costs a second pass, and the whole suite twice would double the
    Debut (Morgan, 2026-10-17: "will this do a second pass always, to go
    from like 12 min to 24 min each time? It should NOT"); these are the only
    checks a different base can change (4 s on staging, measured
    2026-10-17, against 56 s for the full sweep). The set is
    read from the code, so a new check that reads the base joins it with no
    list to keep. Blind to a check script from a practice source that reads
    git's base on its own, and to a tree check that reads the change
    through ctx without calling a helper that names the resolver."""
    import inspect, types
    g = globals()
    funcs = {n: f for n, f in g.items() if isinstance(f, types.FunctionType)
             and f.__module__ == __name__}
    src = {}
    for n, f in funcs.items():
        try:
            src[n] = inspect.getsource(f)
        except (OSError, TypeError):
            src[n] = ''
    reads = {'_published_default_branch'}
    grew = True
    while grew:
        grew = False
        for n in funcs:
            if n not in reads and any(
                    re.search(r'(?<![\w.])' + re.escape(d) + r'\(', src[n])
                    for d in reads):
                reads.add(n)
                grew = True
    direct = re.compile(r'\bctx\.(changed|added|range|base)\b')
    return sorted(s for s, c in CHECKS.items()
                  if c['scope'] == 'change'
                  or getattr(c['fn'], '__name__', '') in reads
                  or direct.search(src.get(getattr(c['fn'], '__name__', ''), '')))


def _published_default_branch():
    """The branch a change is measured against: where this person's work
    lands, then the declared base branch, then origin's default.

    WHERE THE WORK LANDS COMES FIRST (2026-10-12). A session on the direct
    route lands on main while precedent.json still declares staging, days
    behind it; a push check judged a branch against staging and blamed it
    for a rename already on main. A change is what it adds to the branch
    it will land on (checks-read-only-the-work).

    WHAT THE CALLER SAYS THE CHANGE IS MEASURED FROM COMES BEFORE THAT
    (2026-10-17). The push check sets PRECEDENT_CHANGED_SINCE for every
    check it runs -- a Produce sets it to main's tip -- and this resolver
    ignored it: a Produce's quick check judged rename-updates-links against
    staging, found nothing, and main went red on GitHub's test, which diffs
    the pull request against main. A Debut sets it to main's tip for its
    second pass (--base-dependent)."""
    since = os.environ.get('PRECEDENT_CHANGED_SINCE', '').strip()
    if since and _git('rev-parse', '--verify', '--quiet',
                      f'{since}^{{commit}}').returncode == 0:
        return since
    landing = _landing_ref()
    if landing:
        return landing
    declared = _declared_base_branch(ROOT)
    if declared and _git('rev-parse', '--verify', '--quiet',
                         f'origin/{declared}').returncode == 0:
        return f'origin/{declared}'
    head = _git('symbolic-ref', 'refs/remotes/origin/HEAD')
    if head.returncode == 0 and head.stdout.strip():
        return head.stdout.strip().replace('refs/remotes/', '', 1)
    for cand in ('origin/main', 'origin/master'):
        if _git('rev-parse', '--verify', '--quiet', cand).returncode == 0:
            return cand
    return None


_PATH_CHAR = re.compile(r'[\w.\-]')
_BRANCH_URL_TAIL = re.compile(
    r'(?:https?://github\.com/[\w.-]+/[\w.-]+/(?:blob|tree|raw)/[\w.\-]+/'
    r'|https?://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[\w.\-]+/)$')


def _names_path(line, path):
    """True when `line` names `path` itself: not as the tail of a longer
    path (process/pack/tools/x.py does not name tools/x.py), but with a
    ./ or ../ in front it still does, the way a link from a subdirectory
    writes it.

    WHY (2026-10-10, three consumers). A repo deleted its own
    tools/sound_human_freshness.py to run the copy its practice pack ships
    under process/<pack>/tools/ instead, repointed every
    reference, and every one of the repointed lines was refused as still
    naming the deleted file."""
    start = 0
    while True:
        i = line.find(path, start)
        if i < 0:
            return False
        start = i + 1
        k = i
        while k > 0 and (_PATH_CHAR.match(line[k - 1]) or line[k - 1] == '/'):
            k -= 1
        prefix = line[k:i]
        if not prefix or (prefix.endswith('/') and all(
                seg in ('.', '..') for seg in prefix[:-1].split('/'))):
            return True
        # A GitHub link to the file on a branch names it too (other
        # repositories' URLs are stripped before this is asked).
        if _BRANCH_URL_TAIL.search(line[:i]):
            return True


# A PATH READ AT A NAMED COMMIT IS HISTORY, NOT A LINK (2026-12-19). A
# consumer's test restored a deleted file from an old commit with git, and
# the deletion was refused because that line named the path. Two shapes
# read a path out of history rather than the working tree: `<rev>:<path>`
# (git show, cat-file), where the revision is a hash, a HEAD~N, or a
# placeholder an f-string fills; and `checkout`/`restore` given a revision
# before `--`. Both are blanked before the line is asked whether it names
# the path; `git checkout -- <path>`, which reads the index, still counts.
_PATH_AT_A_REV_RE = re.compile(
    r'(?:\b[0-9a-f]{7,40}|\{[^{}\s]+\}|\bHEAD(?:[~^]\d*)*):'
    r'[^\s\'"`),\]]+')
_CHECKOUT_AT_A_REV_RE = re.compile(
    r'\b(?:checkout|restore)\b(?P<mid>[^\n]*?)[\'"]?--[\'"]?(?=[\s,\]\)])')


def _strip_paths_read_at_a_commit(line):
    """`line` with every path it reads at a named revision blanked out."""
    line = _PATH_AT_A_REV_RE.sub('', line)
    m = _CHECKOUT_AT_A_REV_RE.search(line)
    if m:
        tokens = [t for t in re.split(r'[\s,\'"\[\]()]+', m.group('mid')) if t]
        if any(t.startswith('--source') or not t.startswith('-')
               for t in tokens):
            line = line[:m.end()]
    return line


PINNED_PERMALINK_RE = re.compile(
    r'https?://(?:github\.com/[^/\s]+/[^/\s]+/(?:blob|tree|raw)/'
    r'|raw\.githubusercontent\.com/[^/\s]+/[^/\s]+/)[0-9a-f]{40}/[^\s)\]>"\'`]*')

# A URL into a GitHub repository, with the owner and name captured, so a
# link into ANOTHER repository can be told from one into this one.
_REPO_URL_RE = re.compile(
    r'https?://(?:www\.)?(?:github\.com|raw\.githubusercontent\.com)/'
    r'([^/\s]+)/([^/\s#?)\]>"\'`]+)[^\s)\]>"\'`]*')


def _strip_other_repo_urls(line, own_slug):
    """`line` with every URL into a repository other than `own_slug` removed.

    A path this branch deleted is this repository's path. The same string
    inside a link to a different repository names THAT repository's file,
    which this branch did not touch: after go-update moved from the universal
    set to the ladder set, a consumer's Update Vendors deleted
    practices/go-update.md and was told to repoint its links -- and the
    repointed https://github.com/<owner>/precedent-shared-ladder/blob/main/
    practices/go-update.md was flagged again for containing the old path
    (a consumer, 2026-10-05). With no origin to compare against, nothing
    is removed: a URL is only "another repository" when this one is known."""
    if not own_slug:
        return line
    own = own_slug.lower().removesuffix('.git')

    def keep(m):
        slug = f'{m.group(1)}/{m.group(2)}'.lower().removesuffix('.git')
        return m.group(0) if slug == own else ''
    return _REPO_URL_RE.sub(keep, line)


def _names_another_repo(line, path, own_slug):
    """qualified_mention's rule, loaded lazily so a checkout without the
    module still runs this check (reading every mention as plain). It was
    reached through precedent_materialize until 2026-10-19, whose own
    imports failed in a partial checkout and errored this whole check."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    try:
        import qualified_mention
    except ImportError:
        return False
    finally:
        sys.path.pop(0)
    return qualified_mention.mention_names_another_repo(line, path, own_slug)


@check('rename-updates-links', 'tree',
       'no tracked file still references a path this branch renamed away '
       'or deleted',
       'a reference that was already dead before this branch started, and '
       'a rename whose old path is too generic to search for safely (a '
       'bare `README.md`, a single path segment) -- those are skipped '
       'rather than guessed at. It also cannot see a reference built by '
       'string concatenation at runtime, and it deliberately says nothing '
       'about a file the repo received rather than wrote: a vendored tree, '
       'a materialized practice or check, or the generated loader block, '
       'each of which is overwritten by its own next sync. It also says '
       'nothing about a file the decommissioning registry exempts -- the record OF a deletion naming what went is not a reference left behind '
       'by one -- or about a path inside a permalink pinned to a 40-hex '
       'commit, which cites the file as it was and cannot go stale, or '
       'inside a URL into another repository, which names that '
       'repository\'s file rather than this one\'s, or on a line that '
       'qualifies it by another repository ("OtherSet\'s tools/x.py"). Nor '
       'about history, which names a path as it was: a generated view (its '
       'source is read), a closed todo item, a `## Story` section, or a '
       'record file precedent.json declares in `record_paths`; nor a path a '
       'line reads at a named commit (`<rev>:path`, or checkout/restore '
       'given a revision before `--`).',
       selects_on_removal=True)
def _rename_updates_links(ctx):
    base = _published_default_branch()
    if base is None:
        raise NotApplicable(
            'no published default branch to compare against (no origin, or '
            'origin/HEAD unset), so there is no way to tell which paths '
            'THIS branch renamed from ones that moved long ago')
    r = _git('diff', '--name-status', '--find-renames', f'{base}...HEAD')
    if r.returncode != 0:
        raise NotApplicable(f'could not diff against {base}')
    # A practice a PUBLIC repo withholds is a third state this check had no
    # way to see. It was not renamed and it was not deleted: it is published
    # in a private source and deliberately kept out of this tree, so a
    # document that links to it is not a stale reference to repoint -- there
    # is nothing here to repoint it at. Found 2026-09-07: closing a public
    # consumer's disclosure produced 26 such findings in one repo, six of
    # them inside a vendored tree nobody can edit there, and every one of
    # them unactionable. MANIFEST.json's `withheld` list records exactly
    # this, written by precedent_materialize.py.
    withheld = set()
    # Materialized output is the same third state one level further out.
    # precedent_materialize.py DELETES AND REWRITES practices/ and
    # tools/checks/ from every declared source on every sync, so a reference
    # inside one of those files cannot be repointed in the consuming repo at
    # all -- an edit survives until the next `precedent_sync_views.py` run and
    # no longer. The reference belongs to whichever source wrote it, and so
    # does the fix. Attribution is by MANIFEST.json's own committed record
    # (which source produced each file), never by live resolution: a bare CI
    # checkout can reach universal and repo-local but never team or
    # individual, and "this source did not resolve here" is not evidence of
    # anything. Found 2026-09-07, a consumer renaming its content directory:
    # of eight findings, seven sat in an individual source's own practice
    # text, its check script and that check's test -- all of which use the
    # old directory name as the canonical EXAMPLE of a convention, none of
    # which points at anything in the consuming repo, and not one of which
    # that repo could fix.
    # Those files are dropped by run(), which drops a finding on any file
    # this repo received, for every check (see _received_owners()).
    _withheld = _withheld_from_manifest()
    if _withheld is not None:
        withheld = _withheld

    _retired_exempt = _decommissioning_record_exemptions()
    _records = _declared_record_paths()
    _own_slug = _origin_slug()

    old_paths = []
    for line in r.stdout.splitlines():
        parts = line.split('\t')
        if not parts or not parts[0]:
            continue
        status = parts[0]
        if status.startswith('R') and len(parts) >= 3:
            old_paths.append((parts[1], parts[2]))
        elif status.startswith('D') and len(parts) >= 2:
            old_paths.append((parts[1], None))
    if not old_paths:
        raise NotApplicable('this branch renames or deletes no file, so '
                            'there is no reference to repoint')
    # A path with one segment is too generic to search for: `README.md`
    # appears in prose everywhere and means a different file in every
    # directory. Skipping those is why this reports what it skipped.
    searchable = [(o, n) for o, n in old_paths if '/' in o]
    skipped = len(old_paths) - len(searchable)
    out = []
    tracked = _git('ls-files').stdout.split()
    # A path this branch took out of git that the repository now IGNORES was
    # not deleted: it became build output, built on demand and kept out of
    # the history (a consumer stopped committing its document renders,
    # 2026-10-04, and every ledger and index naming a render read as broken).
    # A reference to it still resolves wherever the build has run.
    _ign = subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '--no-index',
                           '--stdin'], input='\n'.join(o for o, n in searchable if not n),
                          capture_output=True, text=True)
    ignored_now = set(_ign.stdout.split()) if _ign.returncode in (0, 1) else set()
    # Files outer, paths inner, and each file read and parsed ONCE. Paths
    # outer re-read and re-parsed every tracked file once per removed path:
    # on a consumer whose update deleted a few hundred mirrored files that
    # was about 295 of its full sweep's 313 seconds, measured 2026-10-08,
    # with the same findings. A file that names none of the paths is
    # skipped before it is split into lines -- a line can only match a path
    # the text holds.
    paths = [(k, old, new_path) for k, (old, new_path) in enumerate(searchable)
             if old not in ignored_now      # build output now, not deleted -- see above
             and old not in withheld]       # withheld, not deleted -- see the note above
    moved_by_old = {old: _lives_on_in_own_engine(old) for _k, old, _n in paths}
    found = {}
    for rel in (tracked if paths else []):
        # A file the consuming repo RECEIVED cannot be repointed there:
        # a mirrored tree, the vendored engine and another source's
        # materialized files are copied wholesale, and an edit is
        # overwritten by the next refresh. run() drops those findings
        # for every check; asking the same one answer here as well only
        # saves reading the files (practice: upstream-fix).
        if _received_owner(rel) is not None \
                or rel == DECOMMISSIONED_PATHS_REGISTRY \
                or any(_exempt_matches(rel, e) for e in _retired_exempt):
            # The decommissioning registry names every path this repo has
            # deleted, on purpose (practice: decommission-deletes-files) --
            # it is the record OF the deletion, not a reference left
            # behind by one, so reading it as a stranded link would make
            # every decommissioning fail the moment it was recorded.
            #
            # And so is everything the registry's own `exempt_files`
            # names, which is the half this check was missing: the
            # migration record explaining the deletion, and the dated
            # backlog entry it closed, are the same kind of document as
            # the registry and were being flagged for doing their job.
            # See _decommissioning_record_exemptions() for the incident.
            continue
        if any(_exempt_matches(rel, e) for e in _records):
            continue      # a declared record: it names what was, then
        f = ROOT / rel
        if not f.is_file():
            continue
        try:
            text = f.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        here = [(k, old, new_path) for k, old, new_path in paths
                if old in text and rel != new_path and rel != old]
        if not here:
            continue
        if _is_history(rel, text):
            continue      # a generated view, or a closed todo item
        lines = text.splitlines()
        in_story = _story_mask(lines) if rel.endswith('.md') else [False] * len(lines)
        in_generated_mask = generated_blocks.mask(lines)
        # WHAT THE TOOLING WROTE ABOUT THE OLD PATH IS NOT A LINK TO IT
        # (2026-11-29, a consumer renaming one document: refused at landing
        # twice, then twice more). Two records are written by the engine
        # itself and name a path as it was when they were written. A fact
        # in a gate's ledger is keyed by the document it was taken from; it
        # is derived state, the gate drops it the next time it saves, and a
        # job recalculating the trunk writes it straight back while the
        # rename waits to land. And a failure item an unattended job files
        # quotes the finding that refused the landing, old path included,
        # so the record of the refusal refused the fix until it was closed
        # by hand. The prose of that item is still read: only its quoted
        # finding is spared.
        quoted_finding = _failure_item_quote_mask(rel, text, lines)
        for k, old, new_path in here:
            moved = moved_by_old[old]
            for i, (line, in_generated) in enumerate(zip(lines, in_generated_mask), 1):
                if in_story[i - 1]:
                    continue  # a Story section: what happened, named as it was
                # The loader block is rewritten wholesale by build_views.py
                # from the practice sources, so a reference inside it is the
                # sources' to fix, exactly like the materialized files it is
                # summarising. Skipped as a REGION, not as a file: the
                # hand-written half of the same document must still be
                # repointed, and usually is the thing that most needs to be.
                # Either marker style counts (tools/generated_blocks.py).
                if in_generated or quoted_finding[i - 1]:
                    continue
                if rel.endswith('.jsonl') and old in line and _is_ledger_fact(line):
                    continue
                # A permalink pinned to a commit names the file as it was at
                # that commit, which is the right way to cite a file that no
                # longer exists -- it cannot go stale. A link to a branch can,
                # and still counts.
                # And a URL into ANOTHER repository names that repository's
                # file, not this one's (_strip_other_repo_urls).
                # A manifest entry's notes are its history: what was done,
                # with the paths as they were then (2026-10-10, a consumer's
                # process/manifest.json recorded a rename of a file this
                # branch later deleted).
                if rel.endswith('.json') and line.lstrip().startswith('"notes"'):
                    continue
                # And a mention the line itself qualifies by another
                # repository ("OtherSet's tools/x.py") names that
                # repository's file: the same rule the sync uses before it
                # removes a file no source ships any more (2026-10-19).
                if old in line and _names_path(_strip_other_repo_urls(
                        PINNED_PERMALINK_RE.sub(
                            '', _strip_paths_read_at_a_commit(line)),
                        _own_slug), old) \
                        and not _names_another_repo(line, old, _own_slug):
                    if moved and is_guarded_fallback(rel, line, old):
                        continue  # the fallback beside tools/, as templates write it
                    where = f'renamed to {new_path}' if new_path else 'deleted'
                    if moved:
                        where = (f'deleted; the file is at tools/'
                                 f'{old.split("/tools/", 1)[-1]} now')
                    found.setdefault(k, []).append(Finding(
                        f'{rel}:{i}',
                        f'still references {old!r}, which this branch '
                        f'{where} -- repoint it in the same change, or the '
                        f'repository is broken at every commit in between',
                        cause=old))
                    break
    # The order paths-outer gave: by removed path, then by file.
    out = [x for k in sorted(found) for x in found[k]]
    # AND IN THE PRACTICE SETS BESIDE THIS CHECKOUT (2026-10-18), said and
    # never refused: an engine file this branch removes can still be named
    # in a set that vendors it, which only the set's next Update Vendors
    # used to catch. precedent_refresh_sources ships only in BestPractice,
    # so elsewhere this reads nothing.
    try:
        import precedent_refresh_sources as _prs
        for label, where, old in _prs.stranded_in_sets(
                [o for _k, o, _n in paths]):
            print(f'  ADVISORY (rename-updates-links): {label}/{where} still '
                  f'names {old}, which this branch removes -- fix it in that '
                  f'set before its next Update Vendors stops on it')
    except Exception:                                        # noqa: BLE001
        pass
    if not out and skipped:
        print(f'  (rename-updates-links: {skipped} single-segment path(s) '
              f'skipped as too generic to search)')
    return out


# A line that itself says the thing is gone is history, not a live pointer:
# "`x.template` (retired 2026-09-21)", "since removed", "was folded into".
_SAYS_GONE = re.compile(r'\b(retired|removed|deleted|folded|renamed|tombstoned|'
                        r'no longer|used to|was|until 20\d\d)\b', re.I)

# Where a Markdown paragraph starts: a blank line, a heading, a list item, a
# table row, a fence or a quote. Every other line continues the one above.
_BLOCK_START = re.compile(r'^\s*($|#|[-*+]\s|\d+[.)]\s|\||```|~~~|>)')
_SENTENCE_END = re.compile(r'[.!?](?=\s|$)')


def _sentences_saying_gone(lines, i, path):
    """True when a sentence that runs through line `i` (0-based), names
    `path`, and says the thing is gone. A sentence wrapped across lines
    puts "retired" on the line after the path, and judging one physical
    line at a time read that as a live pointer (2026-10-01, twice in one
    consumer session, both fixed by re-wrapping text and nothing else).
    The sentence, not the paragraph: "Read `x`. This was fine." stays a
    live pointer."""
    start = i
    while start > 0 and lines[start].strip() and not _BLOCK_START.match(lines[start]) \
            and lines[start - 1].strip() and not re.match(r'^\s*(#|\||```|~~~)', lines[start - 1]):
        start -= 1
    end = i + 1
    while end < len(lines) and lines[end].strip() and not _BLOCK_START.match(lines[end]):
        end += 1
    joined, span = '', None
    for j in range(start, end):
        if j == i:
            span = (len(joined), len(joined) + len(lines[j].strip()))
        joined += lines[j].strip() + ' '
    if span is None:
        return False
    bounds = [0] + [m.end() for m in _SENTENCE_END.finditer(joined)] + [len(joined)]
    for a, b in zip(bounds, bounds[1:]):
        if b <= span[0] or a >= span[1]:
            continue
        sentence = joined[a:b]
        if path in sentence and _SAYS_GONE.search(sentence):
            return True
    return False


def _paths_this_repo_removed(ctx=None):
    """-> every path THIS CHANGE deleted or renamed away and that is still
    gone, with a directory in it (a bare `README.md` means a different file
    in every directory). The change is ctx.range when the run has one, and
    otherwise this branch against the published default branch; with
    neither, nothing.

    Never the whole history (Morgan, 2026-10-08, strength: decided: "WE
    SHOULD NOT RUN ANY TESTS THAT CHECK THE FULL HISTORY ... THIS NEEDS TO
    BE A STRONG PRINCIPLE"; practice: checks-read-only-the-work). This read
    `git log HEAD` until then, so every run re-judged every deletion the
    repository ever made. A whole-history audit is a run asked for by name:
    `--only change-updates-its-docs --range <first commit>...HEAD`."""
    rng = getattr(ctx, 'range', None) if ctx is not None else None
    if not rng:
        base = _published_default_branch()
        if base is None:
            return set()
        rng = f'{base}...HEAD'
    r = _git('diff', '--diff-filter=DR', '-M', '--name-status', rng)
    if r.returncode != 0:
        return set()
    tracked = set(_git('ls-files').stdout.split())
    gone = set()
    for line in r.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) >= 2 and parts[0][:1] in ('D', 'R'):
            gone.add(parts[1])
    return {g for g in gone if '/' in g and g not in tracked
            and not (ROOT / g).exists() and not _lives_on_in_own_engine(g)}


_PATH_RUN = re.compile(r'[\w./-]+')


def gone_path_matcher(gone):
    """-> f(line): the first path of `gone`, in sorted order, that `line`
    names on a boundary -- not after [\\w./-], not before [\\w-], so
    `other-repo/practices/x.md` is not `practices/x.md` -- or None.

    The same answer as one regex per path tried in sorted order, which is
    what this check did until 2026-10-02 and what the harness compares it
    with. That cost one regex per deleted path over every line of every
    document: five to ten minutes on a consumer with thousands of documents
    and a long history of deletions. A path made only of [\\w./-] can match
    only where a run of those characters starts (the boundary before it
    rules out any later start), and ends at the run's end or at a `.` or
    `/` inside it, so its candidates are a handful of prefixes of each run,
    looked up in a set. A path with any other character keeps its regex."""
    simple, odd = set(), []
    for g in sorted(gone):
        if _PATH_RUN.fullmatch(g):
            simple.add(g)
        else:
            odd.append((g, re.compile(r'(?<![\w./-])' + re.escape(g) + r'(?![\w-])')))

    def first(line):
        hits = []
        if simple:
            for m in _PATH_RUN.finditer(line):
                run = m.group()
                ends = [k for k, c in enumerate(run) if c in './'] + [len(run)]
                hits += [run[:k] for k in ends if run[:k] in simple]
        hits += [g for g, pat in odd if pat.search(line)]
        return min(hits) if hits else None
    return first


@check('change-updates-its-docs', 'tree',
       'no live document names a path this change deleted or renamed away',
       'a document that is wrong in any other way: this sees only a path '
       'this change removed -- never one removed earlier in the history, '
       'unless a run asks for it with --range -- and never a wrong '
       'claim, a retired command, '
       'or a path this repository never had (a consuming repo\'s own layout, '
       'which docs here describe on purpose). History is left alone, as '
       'rename-updates-links leaves it: a generated view, a closed todo '
       'item, a `## Story` section, a declared record file, a commit-pinned '
       'permalink, and a line that itself says the thing was retired or '
       'removed.')
def _docs_name_no_removed_path(ctx):
    gone = _paths_this_repo_removed(ctx)
    if not gone:
        raise NotApplicable('this change deletes no path that is still gone '
                            '(it judges this branch against its base, never '
                            'the whole history)')
    first_gone = gone_path_matcher(gone)
    exempt = _declared_record_paths() + _decommissioning_record_exemptions()
    # A link to this repository's own branch names a path here too:
    # `https://github.com/<this>/blob/staging/practices/x.md` is x.md.
    slug = _origin_slug()
    own_url = (re.compile(r'https://github\.com/' + re.escape(slug)
                          + r'/(?:blob|tree)/[^/\s)]+/') if slug else None)
    out = []
    for rel in _git('ls-files', '*.md').stdout.split():
        if _received_owner(rel) is not None or rel == DECOMMISSIONED_PATHS_REGISTRY \
                or any(_exempt_matches(rel, e) for e in exempt):
            continue
        try:
            text = (ROOT / rel).read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        if _is_history(rel, text):
            continue
        lines = text.splitlines()
        story = _story_mask(lines)
        for i, (line, generated) in enumerate(
                zip(lines, generated_blocks.mask(lines)), 1):
            if story[i - 1] or generated or '/' not in line \
                    or _SAYS_GONE.search(line):
                continue
            live = PINNED_PERMALINK_RE.sub('', line)
            if own_url:
                live = own_url.sub(' ', live)
            # A consumer's mirror of this repository's own file, as
            # INSTALL-era docs name it: `process/upstream/<path here>`.
            live += ' ' + live.replace('process/upstream/', ' ')
            hit = first_gone(live)
            if hit and _sentences_saying_gone(lines, i - 1, hit):
                continue
            if hit:
                out.append(Finding(
                    f'{rel}:{i}', f'names {hit!r}, which this repository no '
                    f'longer has -- say what is true now, or that it was '
                    f'retired (practice: change-updates-its-docs)',
                    cause=hit))
    return out


DECOMMISSIONED_PATHS_REGISTRY = 'process/decommissioned_paths.json'



def _mirrored_ships():
    """-> {repo-relative path} of each file a catalogue mirror carries
    because a practice in that mirror ships it (checkin._shipped_by_practices).

    WHY (2026-12-01, a consumer). It had decommissioned process/upstream/tools
    when its engine moved to its own tools/; the mirror then began carrying
    the three tools/ files two catalogue practices ship, at the same place,
    and this check read them as the old engine copy come back. They are a
    different mechanism, delivered by declaration, and the sync needs them
    beside the practice that names them."""
    try:
        import checkin
    except ImportError:
        return set()
    out = set()
    for mf in sorted((ROOT / 'process').glob('manifest*.json')):
        try:
            up = json.loads(mf.read_text(encoding='utf-8')).get('upstream')
        except (OSError, ValueError, AttributeError):
            continue
        if not isinstance(up, dict):
            continue
        where = str(up.get('vendored_at') or
                    ('process/upstream' if mf.name == 'manifest.json' else '')).strip('/')
        if not where or '..' in pathlib.PurePosixPath(where).parts:
            continue
        out |= {f'{where}/{rel}' for rel in checkin._shipped_by_practices(ROOT / where)}
    return out


@check('decommission-deletes-files', 'tree',
       'every path this repo declared decommissioned is still absent, and '
       'every decommissioning carries the reason it happened',
       'the whole positive direction -- a deprecated file nobody has '
       'declared. Nothing here can tell a dead file from a live one, so '
       'this catches a decommissioning coming UNDONE (a vendored tree mirrored '
       'back over a deletion, a materialized directory rewritten from its '
       'source), never one that was never made. The audit that decides a '
       'path is safe to delete is tools/precedent_decommission.py, run by a '
       'person at the moment of decommissioning; this check is only the record '
       'holding afterwards.')
def _decommission_deletes_files(ctx):
    cfg_path = ROOT / DECOMMISSIONED_PATHS_REGISTRY
    if not cfg_path.is_file():
        raise NotApplicable(f'no {DECOMMISSIONED_PATHS_REGISTRY} -- this repo has '
                            f'decommissioned nothing, which is the correct '
                            f'state for a repo that has never '
                            f'decommissioned a mechanism')
    try:
        cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        return [Finding(DECOMMISSIONED_PATHS_REGISTRY, f'not valid JSON: {e}')]
    # Same guard, and the same reason, as migration-scrubs-vocabulary's:
    # a valid-JSON-wrong-shape config reaching `.get` below raises an
    # uncaught AttributeError that takes down every OTHER check in the run.
    if not isinstance(cfg, dict):
        return [Finding(DECOMMISSIONED_PATHS_REGISTRY,
                        f'must be a JSON object with a "decommissioned" list (e.g. '
                        f'{{"decommissioned": [{{"path": ..., "reason": ...}}]}}), '
                        f'not a {type(cfg).__name__}')]
    entries = cfg.get('decommissioned') or []
    if not isinstance(entries, list):
        return [Finding(DECOMMISSIONED_PATHS_REGISTRY,
                        f"'decommissioned' must be a JSON array of objects, not a "
                        f'{type(entries).__name__}')]
    if not entries:
        raise NotApplicable(f'{DECOMMISSIONED_PATHS_REGISTRY} declares no '
                            f'decommissioning -- nothing to hold')
    tracked = set(_git('ls-files').stdout.split()) - _mirrored_ships()
    out = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or not e.get('path'):
            out.append(Finding(f'{DECOMMISSIONED_PATHS_REGISTRY}[{i}]',
                               'every entry needs a "path"'))
            continue
        rel = str(e['path']).rstrip('/')
        if not str(e.get('reason') or '').strip():
            # The reason is the only part history does not already hold.
            out.append(Finding(f'{DECOMMISSIONED_PATHS_REGISTRY}[{i}]',
                               f'{rel!r} was decommissioned with no reason recorded '
                               f'-- git history holds what the file was; '
                               f'only this holds why it went'))
        back = sorted(f for f in tracked
                      if f == rel or f.startswith(rel + '/'))
        if back:
            out.append(Finding(
                DECOMMISSIONED_PATHS_REGISTRY,
                f'{rel!r} is declared decommissioned but is tracked again '
                f'({len(back)} file(s), e.g. {back[0]}) -- a mirror or a '
                f'materialization has undone the deletion, or the '
                f'decommissioning should be withdrawn from this file on purpose'))
    return out


@check('two-check-levels', 'tree',
       'the session instructions name both of the repo\'s two check levels '
       '-- the pair GLOSSARY.md defines against this practice, or "light '
       'check" / "deep check" where the glossary defines none -- and the '
       'glossary, when it names any, names two distinct levels',
       'whether those are the RIGHT two tools per level, whether the file '
       'says which level gates a commit and which a push, or whether a '
       'session actually runs the one it names -- only that a repo-chosen '
       'pair of names exists and the instructions use it, so "run the light '
       'check" and "run the deep check" are unambiguous requests rather than '
       'needing re-description every time.',
       skips_in_sets=("a set's AGENTS.md is the loader block build_views writes from its practices, and the hand-kept sections this looks for belong to a project's instructions, not a catalogue's"))
def _two_check_levels(ctx):
    name, text = _instructions_file()
    names, source = _two_check_level_names()
    if source and len(names) < 2:
        return [Finding(source, f'defines only one check level against '
                                f'two-check-levels ({names[0]!r}) -- the '
                                f'practice names two, a fast one and a full '
                                f'one')]
    missing = [n for n in names
               if not re.search(r'(?<![\w-])' + re.escape(n) + r'(?![\w-])',
                                text, re.I)]
    if missing:
        origin = (f'the pair {source} defines' if source else
                  'a fixed pair (GLOSSARY.md defines none, so "light check" '
                  '/ "deep check" stands in)')
        return [Finding(name, f'does not name {" or ".join(repr(n) for n in missing)} '
                              f'-- {origin} -- so a session asked to run '
                              f'"the check" has to re-derive what that '
                              f'means every time')]
    return []


@check('routing-reason', 'tree',
       'every active on-demand practice in the engine\'s own catalogue says '
       'why its applies_to is what it is, in its own applies_to_why field',
       'whether the reason is a GOOD one, or whether the globs match it -- '
       'only that a reason was written down where the practice is. A source '
       'set or consumer is not held to it: the field is optional there, '
       'since the second file that made it necessary only ever existed here.',
       practice_backed=False,
       selects_on=('practices/*.md', 'tools/routing_scope.json'))
def _routing_reason(ctx):
    # WHY THE REASON LIVES IN THE PRACTICE (2026-09-29). It used to live in
    # tools/routing_scope.json, one entry per practice, and a harness test
    # failed when a practice had none. The second list was the cause of the
    # failure it tested for: five new practices arrived without entries, the
    # test caught them only at staging, and a deleted practice would have
    # left its entry behind with nothing to notice. The list's own copy of
    # `gates` had already drifted on fourteen practices. Morgan, 2026-09-29:
    # prevent what caused it, not only check for it later. With the reason
    # in the file, a practice cannot arrive or leave without it, and this
    # check pins its finding to that one file, so the quick check runs it
    # (practice: upstream-fix).
    #
    # The engine's origin only: it vendors no engine into itself, so it has
    # no ENGINE_MANIFEST.json, and it carries the harness the old test
    # lived in.
    if _engine_manifest() or not (ctx.root / 'tools' / 'verify_harness.py').is_file():
        raise NotApplicable('not the engine\'s own repository -- '
                            'applies_to_why is optional here')
    practices_dir = ctx.root / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable('no practices/ directory')
    out = []
    for f in sorted(practices_dir.glob('*.md')):
        try:
            fm, _sections = sp._read_practice_file(f)
        except sp.PracticeFileError:
            continue
        if (fm.get('tier') or '').strip() != 'on-demand':
            continue
        if (fm.get('status', 'active') or 'active').strip().strip('"') != 'active':
            continue
        why = (fm.get('applies_to_why') or '').strip().strip('"').strip()
        if not why:
            out.append(Finding(
                str(f.relative_to(ctx.root)),
                'has no applies_to_why -- add one line under applies_to '
                'saying why these globs identify the practice\'s occasion, '
                'or why it stays at "**" and which channel reaches it '
                '(the occasion index, a gate, a check). '
                'See spec/PRACTICE_FORMAT.md, "applies_to_why".'))
    out += _glob_changed_reason_did_not(ctx, practices_dir)
    return out


def _glob_changed_reason_did_not(ctx, practices_dir):
    """A practice whose applies_to changed since the base while its
    applies_to_why stayed word for word the same.

    WHY (2026-09-29). While the reason lived in tools/routing_scope.json,
    changing a glob meant editing two files, which prompted a look at the
    reason. With the reason on the line under the glob that nudge is gone,
    and a glob can change under a sentence that explains the old one.
    Morgan, 2026-09-29, agreeing to this check: a pattern change must come
    with its reason looked at again. It cannot tell a real update from a
    token one; it makes the question unskippable, not the answer good.
    Only a practice that existed at the base is judged -- a new one has no
    old reason to compare."""
    base = (ctx.range.split('..')[0] if getattr(ctx, 'range', None)
            else _published_default_branch())
    if not base:
        return []
    rels = [str(f.relative_to(ctx.root)) for f in sorted(practices_dir.glob('*.md'))]
    return [Finding(rel, msg)
            for rel, msg in glob_changed_reason_did_not(ctx.root, base, rels)]


def glob_changed_reason_did_not(root, base, rels):
    """-> [(rel, message)]: each practice file in `rels` (paths relative to
    `root`) whose applies_to differs from `base`'s copy while its
    applies_to_why is word for word the same. The one comparison, shared by
    routing-reason here and the push check's per-file pass, which calls it
    with only the practice files a change touched (2026-11-01: a landing on
    staging changed two practices' globs, nothing compared them until the
    move into main, and the Produce was refused; Morgan, "Fix at the
    root"; practice: engine-plus-host-shims)."""
    out = []
    for rel in rels:
        path = pathlib.Path(root) / rel
        if not path.is_file():
            continue
        before = subprocess.run(['git', '-C', str(root), 'show', f'{base}:{rel}'],
                                capture_output=True, text=True)
        if before.returncode != 0:
            continue
        try:
            old_fm, _ = sp._parse_practice_text(before.stdout, rel)
            new_fm, _ = sp._read_practice_file(path)
        except sp.PracticeFileError:
            continue
        if (old_fm.get('applies_to') or '').strip() == (new_fm.get('applies_to') or '').strip():
            continue
        if (old_fm.get('applies_to_why') or '').strip() != (new_fm.get('applies_to_why') or '').strip():
            continue
        out.append((rel, f'applies_to changed since {base} '
                         f'({old_fm.get("applies_to", "").strip()} -> '
                         f'{new_fm.get("applies_to", "").strip()}) but '
                         f'applies_to_why did not -- update the reason '
                         f'for the new pattern, or, if it still holds, '
                         f'add a few words saying you checked it'))
    return out


@check('retired-words', 'tree',
       'no live text uses a retired word: the engine\'s own (tools/'
       'our_language.json, each finding naming the replacement) in Markdown, '
       'and -- where a repository declares process/retired_vocabulary.json -- '
       'that repository\'s own retired terms in any text file outside its '
       'declared exempt_files',
       'history, on purpose: todo/, decisions/, gotchas/, record/, evals/, a '
       'document whose frontmatter says kind: record or a finished status, '
       'a practice\'s ## Story, approved_by, text in quotation marks, and a '
       'line that says it is about the retirement itself -- the same rules '
       'for both lists, in Markdown. The engine\'s words are read in '
       'Markdown only (code comments and messages were cleaned by hand when '
       'each word was retired), and a consumer repository is not held to '
       'them: they are this engine\'s vocabulary. A repository\'s own terms '
       'are read in every text file, as they always were.',
       practice_backed=False,
       selects_on=('*.md', '**/*.md', 'tools/our_language.json',
                   'tools/our_language.py', 'process/retired_vocabulary.json'))
def _retired_words(ctx):
    # practice: rename-updates-links ("a term ... renamed or retired, every
    # place that still uses the old name ... is updated"). WHY THIS IS A
    # REGISTRY AND NOT A CHECK PER WORD (2026-09-29): "team set" was retired
    # by searching for that one phrase, so "team source", "team repo",
    # `--level team` and a code path that only read level "team" all
    # survived it, and the last one hid a real bug. Morgan asked for the old
    # word cleaned up everywhere and for the cause fixed rather than a check
    # added after it (practice: upstream-fix). Retiring the next word is one
    # entry in our_language.json's `retired` list.
    #
    # ONE SCANNER FOR BOTH LISTS (2026-09-29, Morgan: "if you now do the
    # whole job and that's redundant, then let's deprecate that"). A
    # repository's own process/retired_vocabulary.json used to be scanned by
    # migration-scrubs-vocabulary, with whole-file exemptions only; it is
    # read here now, with the same history rules as the engine's words, and
    # that check keeps only its other job (a leftover pre-migration pack).
    try:
        import our_language as _ol
    except ImportError:
        _ol = None
    out, applies = [], False
    if (_ol is not None and _ol.REGISTRY.is_file()
            and _engine_manifest().get('kind') != 'consumer'):
        applies = True
        out += [Finding(f'{rel}:{n}',
                        f'uses {word!r}, retired -- say {repl!r} instead '
                        f'(tools/our_language.json lists what replaced it; a '
                        f'quotation or a record of the past keeps the old word)')
                for rel, n, word, repl, _line in _ol.retired_uses(ctx.root)]
    cfg_path = ROOT / RETIRED_VOCAB_CONFIG
    if cfg_path.is_file():
        applies = True
        out += _repo_retired_terms(cfg_path, _ol)
    if not applies:
        raise NotApplicable('neither the engine\'s retired words (a consumer '
                            'is not held to them) nor a '
                            f'{RETIRED_VOCAB_CONFIG} of this repository\'s own')
    return sorted(out, key=lambda f: f.where)


def _repo_retired_terms(cfg_path, _ol):
    """Findings for a repository's own retired terms -- the scan that was
    migration-scrubs-vocabulary's second half until 2026-09-29, unchanged in
    what it reads and what it exempts, with the engine's history rules added
    for Markdown."""
    try:
        cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        return [Finding(RETIRED_VOCAB_CONFIG, f'not valid JSON: {e}')]
    if not isinstance(cfg, dict):
        # A bare `["OldName"]` array where `{"terms": [...]}` belongs once
        # raised an uncaught AttributeError and took every other check in
        # the run down with it (2026-09-03); it is a finding, not a crash.
        return [Finding(RETIRED_VOCAB_CONFIG,
                        f'must be a JSON object with a "terms" list (e.g. '
                        f'{{"terms": [...], "exempt_files": [...]}}), not a '
                        f'{type(cfg).__name__}')]
    terms = cfg.get('terms') or []
    exempt_files = cfg.get('exempt_files') or []
    if not isinstance(terms, list) or not isinstance(exempt_files, list):
        bad = 'terms' if not isinstance(terms, list) else 'exempt_files'
        return [Finding(RETIRED_VOCAB_CONFIG,
                        f'{bad!r} must be a JSON array of strings, not a '
                        f'{type(cfg[bad]).__name__}')]
    if not terms:
        return []
    # An exempt_files entry ending in `/` exempts a directory: a
    # materialized one holds other sources' content that can share a
    # retired term by coincidence, and its file list changes every sync.
    # A DECLARED RECORD KEEPS THE OLD NAMES TOO (2026-10-10, a consumer's
    # migration record). precedent.json's record_paths is the one list of
    # files that are records -- the citation, link and writing checks read
    # it -- so this scrub reads it as well, and a record is declared once.
    # exempt_files stays for what is not a record (a materialized tree, a
    # generated index), and still works for a record listed there before.
    # The decommission tool's own ledger names every retired path by
    # construction, the retired pack's among them, exactly as this config
    # names every retired term: a migration that followed step 5 to the
    # letter failed here on the record step 5 makes (2026-10-17, very deep
    # check's migration rehearsal).
    exempt_files = ([RETIRED_VOCAB_CONFIG, DECOMMISSIONED_PATHS_REGISTRY]
                    + exempt_files + _declared_record_paths())
    retired = [(t, 'this repository\'s current wording', [_retired_term_re(t)])
               for t in terms]
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = pathlib.Path(dirpath).relative_to(ROOT).as_posix()
        rel_dir = '' if rel_dir == '.' else rel_dir
        # .git is never this repo's content; process/upstream/ mirrors a
        # different repo; agent worktrees are other checkouts of this one.
        dirnames[:] = [d for d in dirnames
                       if (f'{rel_dir}/{d}' if rel_dir else d)
                       not in ('.git', 'process/upstream',
                               AGENT_WORKTREES.rstrip('/'))]
        for name in filenames:
            rel = f'{rel_dir}/{name}' if rel_dir else name
            if rel in RETIRED_VOCAB_SKIP_FILES or _is_harness_file(rel):
                continue
            if any(_exempt_matches(rel, e) for e in exempt_files):
                continue
            if rel in _vendored_engine_files():
                continue
            try:
                text = (ROOT / rel).read_text(encoding='utf-8')
            except (UnicodeDecodeError, OSError):
                continue
            if rel.endswith('.md') and _ol is not None:
                hits = [(n, w) for n, w, _r, _l in
                        _ol.retired_uses_in(rel, text, retired)]
            else:
                hits = [(i, term) for i, line in enumerate(text.splitlines(), 1)
                        for term in terms if _retired_term_re(term).search(line)]
            for i, term in hits:
                out.append(Finding(f'{rel}:{i}',
                                   f'still carries retired term {term!r} -- '
                                   f'scrub it, or add this file (or its '
                                   f'directory, trailing "/") to exempt_files '
                                   f'if it is genuinely a historical record or '
                                   f'materialized third-party content'))
    return out


_BARE_CITATION_RE = re.compile(r'\bpractice\s+(\d+)\b', re.IGNORECASE)
_SLUG_LINK_RE = re.compile(r'\]\(([a-z0-9]+(?:-[a-z0-9]+)*)\.md\)')
_GITHUB_REPO_RE = re.compile(
    r'https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)')
_UPSTREAM_OWNER_REPO = 'alex137/BestPractice'


# The placeholder precedent_move.py and precedent_land.py write into a
# practice moved or landed in universal, before anyone has approved it.
PENDING_APPROVAL_RE = re.compile(r'pending PR review', re.I)


@check('pending-approval-outlives-its-merge', 'tree',
       "no practice already on the base branch still says approved_by "
       "'pending PR review' -- the placeholder precedent_move.py and "
       "precedent_land.py write into a practice moved or landed in universal, "
       "meant to last only until its pull request merges",
       "a practice the change itself adds: its pull request is the review "
       "still pending, so it passes until it is on the base branch. Whether "
       "the approval written in its place is true -- only that the "
       "placeholder is gone. A repository with no base branch to compare "
       "against (no origin, or a base not fetched) skips.",
       practice_backed=False,
       selects_on=('practices/*.md',))
def _pending_approval_outlives_its_merge(ctx):
    """2026-10-05: 18 universal practices said approved_by "pending PR
    review" long after their pull requests had merged. precedent_move.py
    writes that text for a move into universal and precedent_land.py a
    shorter one for a landing there; nothing rewrote either after the merge,
    and a person reading the rule saw it as never approved. The very deep
    check fixed the text by hand (todo-2026-10-05-very-deep-check-pass-2-
    findings).

    WHEN IT JUDGES. The placeholder is right while the pull request that
    brings the practice is open, so a practice the base branch does not
    have yet is never a finding: the pull request that introduces a moved
    practice passes. Once the practice is on the base branch its review is
    over, and every later run that sees the placeholder in this checkout
    refuses it -- so the fix is one edit, on any branch."""
    practices_dir = ctx.root / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable('no practices/ directory')
    if ctx.range:
        base = ctx.range.split('...')[0].split('..')[0]
    else:
        base = _published_default_branch()
    if not base:
        raise NotApplicable('no base branch to compare against: no origin, '
                            'or none of its branches is the declared base')
    listed = _git('ls-tree', '-r', '--name-only', base, '--', 'practices/',
                  cwd=ctx.root)
    if listed.returncode != 0:
        raise NotApplicable(f'the base branch {base} could not be read: '
                            f'{listed.stderr.strip()[:200]}')
    on_base = set(listed.stdout.split())
    out = []
    for f in sorted(practices_dir.glob('*.md')):
        rel = f'practices/{f.name}'
        if rel not in on_base:
            continue
        head = f.read_text(encoding='utf-8', errors='replace').split('\n---\n', 1)[0]
        m = re.search(r'^approved_by:\s*(.*)$', head, re.M)
        if not (m and PENDING_APPROVAL_RE.search(m.group(1))):
            continue
        out.append(Finding(
            rel, f'approved_by still says {m.group(1).strip()[:160]}, but the '
                 f'practice is already on {base}, so its pull request merged. '
                 f'Write who approved it and where, in the shape the merged '
                 f'ones use: "<Name>, drafted <date>, moved from the <level> '
                 f'set <name>; merged in PR #<n> on <date>". `git log '
                 f'--diff-filter=A {base} -- {rel}` names the commit that '
                 f'added it; its pull request is the one that carried that '
                 f'commit'))
    return out


# What precedent_move.py --dedupe-only --accept-reach-loss writes into the
# universal copy's ## Story (and precedent_resolve.withdrawn_from_universal
# reads back): "Withdrawn from universal on <date>, deliberately, with
# --accept-reach-loss ...: ... in force only from the <level> set `<name>`".
_ACCEPT_REACH_LOSS_FLAG = '--accept-reach-loss'


@check('universal-dedup-lands-in-universal', 'tree',
       "no universal practice is deduplicated to a slug that is not active in "
       "the universal catalogue, unless its ## Story carries the line "
       "precedent_move.py --dedupe-only --accept-reach-loss writes ("
       "'Withdrawn from universal on <date>, deliberately, with "
       "--accept-reach-loss')",
       "whether the withdrawal was a good idea, or whether the set it went to "
       "is one the consumers that matter declare -- only that the reach loss "
       "was accepted on the record. A deduplication into another universal "
       "practice is judged by following its in_force_at, one hop at a time.",
       practice_backed=False,
       selects_on=('practices/*.md',))
def _universal_dedup_lands_in_universal(ctx):
    """2026-10-17 very deep check: a universal practice deduplicated by hand
    to a slug that only a set carries passed every check. The only signal
    was the view sync's stderr, IN FORCE NOWHERE, followed by a line that
    called the removal correct. Universal is the one level every consumer
    resolves, so such a stub leaves the rule in force nowhere for a consumer
    that declares universal alone. The move tool refuses that shape without
    --accept-reach-loss; this check refuses the same shape made by hand."""
    if _engine_manifest() or not (ctx.root / 'tools' / 'verify_harness.py').is_file():
        raise NotApplicable('not the engine\'s own repository')
    practices_dir = ctx.root / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable('no practices/ directory')
    parsed = {}
    for f in sorted(practices_dir.glob('*.md')):
        try:
            fm, sections = sp._read_practice_file(f)
        except sp.PracticeFileError:
            continue          # an unparseable file is another check's finding
        parsed[(fm.get('slug') or f.stem).strip()] = (f, fm, sections)

    def status(fm):
        return (fm.get('status') or 'active').strip().strip('"\'')

    def target(fm):
        return (fm.get('in_force_at') or '').strip().strip('"\'')

    def lands(slug):
        seen = set()
        while slug in parsed and slug not in seen:
            seen.add(slug)
            fm = parsed[slug][1]
            if status(fm) == 'active':
                return True
            if status(fm) != 'deduplicated':
                return False
            slug = target(fm)
        return False

    out = []
    for slug, (f, fm, sections) in parsed.items():
        if status(fm) != 'deduplicated':
            continue
        to = target(fm)
        if to in ('', 'null', 'none', 'engine') or lands(to):
            continue
        story = sections.get('story') or ''
        import precedent_resolve as pr
        if (_ACCEPT_REACH_LOSS_FLAG in story
                and pr.withdrawn_from_universal(sections)):
            continue
        out.append(Finding(
            f'practices/{f.name}',
            f'deduplicated to `{to}`, which is not an active practice in the '
            f'universal catalogue, so a consumer that declares only universal '
            f'gets this rule from nowhere. Either point in_force_at at the '
            f'universal practice that carries it, put it back to active, or '
            f'withdraw it on the record: tools/precedent_move.py --slug {slug} '
            f'--from universal --from-path . --to <level> --to-path <set> '
            f'--dedupe-only --accept-reach-loss --approved-by <name> writes '
            f'the Story line this check reads.'))
    return out


_MANDATORY_SECTIONS = ('rule', 'why', 'story', 'install')   # 'detail' is optional


@check('practice-file-shape', 'tree',
       'each practice file in the engine\'s own catalogue is well-formed on '
       'its own: its slug is its filename and no other file has it; a '
       'checked_by names a script that exists; its body cites no practice by '
       'number and every [slug](slug.md) link names a real practice; it '
       'links no GitHub repository but this one; its ## Rule is non-empty '
       'and does not end on a lead-in; and an on-demand practice has a '
       'written, complete index_clause within the length limit; a roles: '
       'field names only known roles; and it '
       'carries ## Rule, ## Why, ## Story and ## Install',
       'whether the Rule is good, or the index line apt -- only the shape a '
       'script can see. A source set or consumer is not held to it here: '
       'their practices link other sources\' slugs by URL, and a consumer\'s '
       'catalogue is materialized, not authored.',
       practice_backed=False,
       selects_on=('practices/*.md', 'AGENTS.md'))
def _practice_file_shape(ctx):
    # MOVED FROM THE TEST SUITE (2026-09-29). Each of these was a
    # verify_harness.py check -- check_slug_set, check_checked_by_targets_
    # exist, check_no_bare_numeric_citations, check_slug_link_integrity,
    # check_practices_link_only_reachable_repos, check_rule_is_self_
    # contained, check_index_clauses -- so a practice file broken in any of
    # these ways landed and was caught only at the full check, 20
    # minutes of suite later. Every one judges one file and takes
    # milliseconds, and a finding here names that file, so the quick
    # changed-files run keeps it (Morgan, 2026-09-29: make the quick
    # per-file checks thorough). The harness copies were deleted, not
    # kept beside these: two checks of one property is the redundancy the
    # very deep check's question 8 looks for.
    if _engine_manifest() or not (ctx.root / 'tools' / 'verify_harness.py').is_file():
        raise NotApplicable('not the engine\'s own repository')
    practices_dir = ctx.root / 'practices'
    if not practices_dir.is_dir():
        raise NotApplicable('no practices/ directory')
    try:
        import build_views as _bv
    except ImportError as e:
        raise NotApplicable(f'build_views did not import: {e}')
    parsed = {}
    for f in sorted(practices_dir.glob('*.md')):
        try:
            parsed[f.stem] = (f, *sp._read_practice_file(f))
        except sp.PracticeFileError:
            continue          # an unparseable file is another check's finding
    by_slug = collections.defaultdict(list)
    for stem, (f, fm, _s) in parsed.items():
        by_slug[(fm.get('slug') or '').strip()].append(f)
    out = []

    def rel(f):
        return str(f.relative_to(ctx.root))

    for stem, (f, fm, sections) in parsed.items():
        slug = (fm.get('slug') or '').strip()
        if slug != stem:
            out.append(Finding(rel(f), f'frontmatter slug {slug!r} is not the '
                                       f'filename {stem!r}'))
        elif len(by_slug[slug]) > 1:
            out.append(Finding(rel(f), f'slug {slug!r} is also used by '
                                       + ', '.join(rel(o) for o in by_slug[slug]
                                                   if o != f)))
        # A role a session can never declare would hide the practice from
        # nobody and mislead every reader (spec/ROLE_PACKAGES_PROPOSAL.md).
        try:
            import precedent_role as _pr
            bad = _pr.unknown(fm.get('roles'))
        except ImportError:
            bad = []
        if bad:
            out.append(Finding(rel(f), f'roles: names {", ".join(bad)}, which is '
                                       f'no known role -- the roles are '
                                       f'{", ".join(_pr.ROLES)}'))
        target = (fm.get('checked_by') or 'null').strip().strip('"')
        if target not in ('null', '') and not (ctx.root / target).exists():
            out.append(Finding(rel(f), f'checked_by names {target!r}, which does '
                                       f'not exist -- the practice claims '
                                       f'enforcement it does not have'))
        body = ' '.join(sections.get(k, '') for k in sections)
        for m in _BARE_CITATION_RE.finditer(body):
            out.append(Finding(rel(f), f'cites "practice {m.group(1)}" by number; '
                                       f'link it by slug, [slug](slug.md), instead'))
        for m in _SLUG_LINK_RE.finditer(body):
            if m.group(1) not in parsed:
                out.append(Finding(rel(f), f'links {m.group(1)}.md, which is not a '
                                           f'practice in this catalogue'))
        for m in _GITHUB_REPO_RE.finditer(f.read_text(encoding='utf-8', errors='ignore')):
            owner_repo = f'{m.group(1)}/{m.group(2)}'
            if not same_repo(owner_repo, _UPSTREAM_OWNER_REPO):
                out.append(Finding(rel(f), f'links {owner_repo}, a repository a '
                                           f'reader of a shipped practice has no '
                                           f'reason to be able to open -- name it '
                                           f'instead of linking it'))
        # The four mandatory sections (## Detail is optional). Moved here from
        # the test suite on 2026-10-11, the same move as the checks above:
        # a new practice without ## Install passed every push check and
        # turned main's GitHub test red, found by Update All Vendors' own
        # Produce.
        missing = [s for s in _MANDATORY_SECTIONS if s not in sections]
        if missing:
            out.append(Finding(rel(f), 'missing section(s) '
                               + ', '.join(f'## {s.title()}' for s in missing)
                               + ' -- or a heading with trailing whitespace, '
                               'silently merged into the section before it'))
        rule = (sections.get('rule') or '').strip()
        if not rule:
            out.append(Finding(rel(f), 'empty ## Rule -- a practice with nothing '
                                       'to do is not loadable on its own'))
        elif rule.endswith(':'):
            out.append(Finding(rel(f), f'## Rule ends on a colon '
                                       f'({rule.splitlines()[-1][:60]!r}) -- what it '
                                       f'introduces is not in the Rule'))
        if (fm.get('tier') or '').strip() == 'on-demand':
            clause = _bv._json_str(fm.get('index_clause', ''))
            if not clause:
                out.append(Finding(rel(f), 'no index_clause -- an on-demand '
                                           'practice needs the line that gets it '
                                           'opened'))
            else:
                if len(clause) > _bv.INDEX_CLAUSE_MAX:
                    out.append(Finding(rel(f), f'index_clause is {len(clause)} '
                                               f'characters, over '
                                               f'{_bv.INDEX_CLAUSE_MAX}'))
                if clause.rstrip().endswith(('...', '…', ':')):
                    out.append(Finding(rel(f), f'index_clause does not finish its '
                                               f'thought: {clause!r}'))
                if clause[:1].isupper() and not clause.startswith(('A ', 'I ')):
                    out.append(Finding(rel(f), f'index_clause reads as a sentence, '
                                               f'not a table cell: {clause!r}'))
    # The instructions file carried the same two citation rules in the
    # harness, and moves with them.
    agents = ctx.root / 'AGENTS.md'
    if agents.is_file():
        text = agents.read_text(encoding='utf-8', errors='ignore')
        for m in _BARE_CITATION_RE.finditer(text):
            out.append(Finding('AGENTS.md', f'cites "practice {m.group(1)}" by '
                                            f'number; link it by slug instead'))
        for m in re.finditer(r'\]\(practices/([a-z0-9]+(?:-[a-z0-9]+)*)\.md\)', text):
            if m.group(1) not in parsed:
                out.append(Finding('AGENTS.md', f'links practices/{m.group(1)}.md, '
                                                f'which is not a practice here'))
    return out


def _exemption_lists(cfg):
    """{key: [entry, ...]} for every exemption list precedent.json declares:
    each `*_exempt` key, and `not_binding`."""
    out = {}
    for k, v in (cfg or {}).items():
        if k.startswith('_') or not isinstance(v, list):
            continue
        if k.endswith('_exempt') or k == 'not_binding':
            out[k] = v
    return out


def _entry_identity(entry):
    # An entry is the same entry when everything but its root_fix is the
    # same, so adding a root_fix to an old entry never makes it "new".
    if isinstance(entry, dict):
        entry = {k: v for k, v in entry.items() if k != 'root_fix'}
    return json.dumps(entry, sort_keys=True)


def _received_edit_findings():
    """-> [Finding] for each engine file or engine hook this repo edited
    (its text no longer what tools/ENGINE_MANIFEST.json recorded) with no
    open item handing the root fix upstream: one that names the file and
    links the pull request or issue, or saves a Prompt Please for it
    (doc_lint.upstream_handoff). [] where no engine is vendored.

    Morgan, 2026-10-08: a local fix to an upstream file is allowed, "because
    sometimes it's urgent", but "they also must do a prompt please so the
    user can easily bring it upstream at his convenience later"."""
    mpath = ROOT / 'tools' / 'ENGINE_MANIFEST.json'
    try:
        manifest = json.loads(mpath.read_text(encoding='utf-8'))
        import precedent_vendor_engine as _pve
        import doc_lint as _dl
    except Exception:                                       # noqa: BLE001
        return []
    edited = [f'tools/{n}' for n, _w in _pve._local_drift(ROOT / 'tools', manifest)]
    edited += [f'{_pve.HOOK_DEST_DIR}/{n}' for n, _w in _pve._hook_drift(ROOT, manifest)]
    edited = [r for r in edited if (ROOT / r).is_file()]
    if not edited:
        return []
    handed = []
    for f in sorted((ROOT / 'todo').glob('todo-*.md')):
        text = f.read_text(encoding='utf-8', errors='ignore')
        st = re.search(r'^status:[ \t]*["\']?([\w-]+)', text, re.M)
        if (st.group(1) if st else 'open') == 'open' and _dl.upstream_handoff(text):
            handed.append(text)
    out = []
    for rel in edited:
        if any(rel in t for t in handed):
            continue
        out.append(Finding(
            rel, f'differs from the copy the engine shipped -- a local '
                 f'workaround to a file that comes from BestPractice. Fine '
                 f'when it cannot wait; hand the root fix upstream too: open '
                 f'it there (`python3 tools/upstream_fix.py {rel}`) and link '
                 f'the pull request from an open todo/ item naming {rel}, or '
                 f'save a `## Prompt Please` section with the paste-ready '
                 f'block in such an item, for the person to take upstream '
                 f'when it suits them (practice: upstream-fix)'))
    return out


@check('upstream-fix', 'tree',
       'every exemption-list entry in precedent.json that is new against the '
       'base branch carries a root_fix: what was fixed instead, or why the '
       'check cannot learn the case; and every engine file or engine hook '
       'this repo edited locally has an open todo/ item naming it that links '
       'the upstream pull request or issue, or saves a Prompt Please for it',
       'whether the root_fix is TRUE, or whether a root fix was really out of '
       'reach -- only that the question was answered in writing. Entries '
       'already on the base branch are left alone until someone touches '
       'them, and an exemption declared anywhere but precedent.json is not '
       'seen. Of received files, only the engine manifest\'s are judged: an '
       'edit to a vendored catalogue copy is Update Vendors\' to find, and '
       'whether the saved prompt is a good one is not judged at all.',
       selects_on=('precedent.json', 'tools/*', '.claude/hooks/*', 'todo/*'))
def _exemption_names_its_root_fix(ctx):
    return _received_edit_findings() + _exemption_findings(ctx)


def _exemption_findings(ctx):
    # practice: upstream-fix, point 6. Morgan, 2026-09-29: "whenever we need
    # to add an 'exemption' of any sort anywhere, we always use that as an
    # example of a root fix opportunity." The same day a set exempted its
    # whole root from filename-separator when the check only needed to learn
    # two names engine tools fix -- the exemption hid the cause.
    path = ctx.root / 'precedent.json'
    try:
        now = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('no readable precedent.json')
    lists = _exemption_lists(now)
    if not any(lists.values()):
        return []
    base = _published_default_branch()
    if not base:
        raise NotApplicable('no base branch to compare against, so no entry '
                            'can be told apart as new')
    shown = _git('show', f'{base}:precedent.json')
    try:
        before = _exemption_lists(json.loads(shown.stdout)) if shown.returncode == 0 else {}
    except ValueError:
        before = {}
    out = []
    for key, entries in lists.items():
        old = {_entry_identity(e) for e in before.get(key, [])}
        for e in entries:
            if _entry_identity(e) in old:
                continue
            fix = e.get('root_fix') if isinstance(e, dict) else None
            if isinstance(fix, str) and fix.strip():
                continue
            label = (e.get('path') or e.get('slug') or e.get('name') or '?') \
                if isinstance(e, dict) else str(e)
            out.append(Finding(
                'precedent.json',
                f'{key} gains an entry for {label!r} with no root_fix -- an '
                f'exemption is a sign the cause has not been fixed. First '
                f'ask why the check is wrong about this case and teach it if '
                f'it can learn (then drop the entry). If it cannot, or not in '
                f'this session, add "root_fix": saying which, and hand the '
                f'root fix off (practice: upstream-fix)'))
    return out


@check('routing-audit', 'tree',
       'tools/routing_audit.py exists, and tools/routing_audit_state.json '
       '(if present) has no rotation entry for a practice that is not '
       'currently active',
       'whether the audit is actually being RUN or a slice actually READ -- '
       'only that the tool exists and its own bookkeeping stays honest.',
       existence_only=True,
       skips_in_sets=('tools/routing_audit.py ships to consuming repos '
                      'only (precedent_vendor_engine.py\'s '
                      'CONSUMER_ENGINE_FILES), so a set has no copy to '
                      'keep'))
def _routing_audit(ctx):
    tool = _tool_path('tools/routing_audit.py')
    if tool is None:
        return [Finding('tools/routing_audit.py',
                        "does not exist -- routing-audit.md names it as "
                        "this practice's implementation")]
    state_path = tool.parent / 'routing_audit_state.json'
    if not state_path.exists():
        return []
    try:
        state = json.loads(state_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError) as e:
        return [Finding(str(state_path.relative_to(ROOT)),
                        f'is not valid JSON ({e})')]
    # The catalogue this repo actually has: the materialized/authored
    # practices/ at the root, or -- in the classic vendoring layout -- the
    # vendored tree this tool was copied alongside. Reading only the first
    # made `active` empty in every classic install, so every rotation entry
    # in the state file read as stale bookkeeping for a retired practice.
    practices_dir = ROOT / 'practices'
    if not practices_dir.is_dir():
        practices_dir = tool.parent.parent / 'practices'
    active = set()
    for f in sorted(practices_dir.glob('*.md')):
        try:
            fm, _sections = sp._read_practice_file(f)
        except sp.PracticeFileError:
            continue
        if (fm.get('status', 'active') or 'active').strip().strip('"') == 'active':
            active.add(fm.get('slug', f.stem))
    return [Finding(str(state_path.relative_to(ROOT)),
                    f'records a rotation entry for {slug!r}, which is not '
                    f'an active practice -- stale bookkeeping left behind '
                    f'by a retired or renamed practice')
            for slug in state if slug not in active]


# grok-build joined 2026-09-21 (Morgan, strength: decided -- "everything in
# .claude should have its parallel for the others"). Its own README had
# deferred exactly this addition, on the grounds that its hooks syntax is
# unverified; that reason held for WIRING a hook and never for RECORDING a
# verdict, which is all this list controls.
_LEDGER_MEMBER_DIRS = ('templates/harness/claude-code',
                       'templates/harness/codex',
                       'templates/harness/gemini-cli',
                       'templates/harness/grok-build')


def _ledger_row_added_by(full_hash):
    """-> True when commit `full_hash` itself added a ledger row with an
    Originating change cell, False when it added none, None when git could
    not say.

    WHY A ROW NEED NOT NAME ITS OWN COMMIT (2026-09-26). A commit cannot
    contain its own ID, so a row that names its change by ID can only be
    written in a SECOND commit. Every adapter change therefore failed the
    check once, then took a "LEDGER: pin the ... row to its commit" commit
    and a second full check. A row added in the same commit as the change
    is that change's row by construction: git records them together. The
    rule is unchanged -- a change with no row still fails -- and a rebased
    or squashed commit, whose ID changes, keeps its row. Morgan, 2026-09-26:
    "Okay, let's build it, go update" (decided)."""
    r = _git('show', '--format=', '--unified=0', full_hash, '--',
             'templates/harness/LEDGER.md')
    if r.returncode != 0:
        return None
    added = '\n'.join(line[1:] for line in r.stdout.splitlines()
                      if line.startswith('+') and not line.startswith('+++'))
    return any(re.search(r'\b20\d\d-\d\d-\d\d\b', line) and cell.strip()
               for line, cell in zip(
                   [l for l in added.splitlines() if l.startswith('|')],
                   _ledger_change_cells(added)))


def _ledger_change_cells(ledger_text):
    r"""The `Originating change` cell of every ledger row -- the one place a
    row's OWN change is named.

    A row's own change is the commit in cell 2; a commit link anywhere else
    on the line is a CITATION of another row ("no wiring change -- the same
    `SessionStart` entry from [`810a1dc`] runs it"), which the ledger does
    deliberately. Both halves of the check below key on this one definition,
    because keying them differently is what produced two opposite bugs in
    two days: the duplicate half counted whole lines and read three correct
    rows as three duplicates of one change (2026-09-11, red on
    precedent-beta-v01 against a tree nobody had edited), and the presence
    half matched the whole FILE, so a change named only inside somebody
    else's prose counted as ledgered and never needed a verdict of its own.

    Split on unescaped pipes only. No change cell in this repo's ledger
    contains `\|` today, so nothing shifts at index 2 -- but the pattern is
    already in the file one column over (a claude-code cell carrying
    `Edit\|Write\|NotebookEdit\|Bash`), so a plain `.split('|')` is one
    cell away from reading the wrong column."""
    cells = []
    for line in ledger_text.splitlines():
        if not line.startswith('|'):
            continue
        parts = re.split(r'(?<!\\)\|', line)
        cells.append(parts[2] if len(parts) > 2 else '')
    return cells


def _ledger_rows(ledger_text):
    """-> [(line number, cells, header width)] for every row of the ledger
    table: the lines from its `| Date |` header on that start with a pipe,
    the separator left out, split as _ledger_change_cells splits them."""
    split = lambda line: re.split(r'(?<!\\)\|', line.rstrip())[1:-1]
    rows, width = [], None
    for line_no, line in enumerate(ledger_text.splitlines(), 1):
        if line.startswith('| Date |'):
            width = len(split(line))
            continue
        if width is None or not line.startswith('|') \
                or re.match(r'^\|[-|: ]+\|\s*$', line):
            continue
        rows.append((line_no, split(line), width))
    return rows


def _shallow_boundary_commits():
    """Commits git's OWN `.git/shallow` file records as grafted boundaries --
    ground truth, unlike `git rev-list --max-parents=0` (used below to
    exempt the repository's real root commit) or `git log --format=%P`:
    this repo's own AGENTS.md documents both of those as unreliable at
    exactly a shallow boundary -- a commit that genuinely has two parents
    can be silently reported as having none, and the exact boundary a
    shallow fetch lands on is not something a caller of this function
    controls or can predict (it depends on the fetch depth requested, the
    target being a merge commit rather than a single ref, and apparently
    on the git version doing the negotiating -- confirmed 2026-09-05: a
    genuinely reproduced CI failure on a real PR whose LEDGER.md row for
    the flagged commit already existed and matched byte-for-byte, on a
    git version this session's own environment could not install to
    compare directly). `.git/shallow` is git's own bookkeeping for exactly
    this fact and isn't subject to either unreliability -- reading it
    directly, instead of inferring shallowness indirectly, sidesteps the
    whole class of version- and negotiation-dependent surprise rather than
    chasing one more instance of it."""
    git_dir = _git('rev-parse', '--git-dir').stdout.strip()
    if not git_dir:
        return set()
    git_dir_path = pathlib.Path(git_dir)
    if not git_dir_path.is_absolute():
        git_dir_path = ROOT / git_dir_path
    shallow_path = git_dir_path / 'shallow'
    if not shallow_path.is_file():
        return set()
    return set(shallow_path.read_text(encoding='utf-8', errors='ignore').split())


# cite-the-incident, 2026-09-05: this check was wired into CI the same day
# it was written (deep-check.yml) and immediately found a real, pre-existing
# gap -- templates/harness/LEDGER.md was missing a row for f2078d6, the
# commit that created the claude-code/codex/gemini-cli family in the first
# place, five weeks before the ledger file existed. That gap is fixed
# (backfilled in dfe504d). Two more, separately real fixes followed:
# b16b141 made the root/inception exemption above shallow-clone-safe (reads
# .git/shallow directly, since `git rev-list --max-parents=0` can't be
# trusted on a shallow checkout -- see this file's AGENTS.md for the
# general gotcha), and 2a0fbe0 added `fetch-depth: 0` to deep-check.yml's
# checkout (a real, repo-wide gap independent of this check).
#
# ROOT-CAUSED 2026-09-06 -- and it was never a false positive. The finding
# was true of the tree CI was actually standing on. verify_harness.py (step
# 5) invoked a vendored `precedent_vendor_engine.py refresh <ROOT> --force`,
# and refresh() then ran `git checkout precedent-beta-v01` + `git pull` in
# the clone it was handed -- which in CI is the job's own workspace. So step
# 5 moved the workspace onto the base branch, and precedent_check.py (step 6)
# ran the BASE branch's tree, where templates/harness/LEDGER.md genuinely has
# no row for f2078d6. The same substitution explains every other symptom:
# the summary line CI printed was the base branch's own pre-advisory format,
# and the diagnostic prints never appeared because by step 6 the file was no
# longer the file they had been added to. `git status` stays clean throughout
# -- a branch checkout leaves no dirty file to notice -- which is why four
# independent content verifications all came back correct while the workspace
# stood on a different commit. Reproduced deterministically: run
# verify_harness.py and then precedent_check.py in one checkout and the
# second reports this violation; run precedent_check.py alone on the same
# commit and it is clean. Fixed upstream in 25546bc (refresh() materializes
# blobs and never checks the clone out, with a regression case that fails
# against the pre-fix engine) and here by vendoring from a throwaway clone.
# Full account:
# https://github.com/alex137/BestPractice/pull/110#issuecomment-5556343855
#
# So this check is ENFORCING again, as originally written: there was no
# platform mystery, and nothing left to except it from. The lesson worth
# keeping is diagnostic -- when a check's finding contradicts the tree you
# believe you are on, confirm WHICH COMMIT is actually checked out before
# concluding the check is wrong. Four rounds of content verification cannot
# distinguish a wrong answer from a right answer about a different tree.
@check('parallel-artifact-ledger', 'tree',
       '`templates/harness/LEDGER.md` exists, and every commit that touched '
       'a harness-adapter member (claude-code/, codex/, or gemini-cli/) is '
       'named in exactly one row\'s `Originating change` cell, or added its '
       'own row in the same commit (a commit cannot name its own ID) -- a '
       'mention in another row\'s prose is a citation, not that commit\'s '
       'own row -- and every row under the table header has as many '
       'non-empty cells as the header',
       'whether a referenced row is actually CORRECT -- the right verdict '
       'per member, not a rubber-stamped one -- only that a complete row '
       'exists for every commit that changed a member, the "any marked date without a '
       'complete ledger row fails" half of the practice, added '
       'after a routing-audit run found the ledger itself had no audit. '
       'Enforcing; the 2026-09-05 advisory downgrade was lifted 2026-09-06 '
       'once the CI substitution above was root-caused.')
def _parallel_artifact_ledger(ctx):
    # The practice is generic -- ANY family of parallel artifacts -- but
    # this check knows exactly one family: this repo's own harness
    # adapters. A repo without those directories has no family for this
    # check to walk, which is not the same fact as "a ledger is missing":
    # every consuming repo reported a VIOLATION demanding a ledger for a
    # directory it does not have and should not have. Finding that repo's
    # OWN parallel-artifact families is not something a static check can
    # do, so it says so rather than guessing.
    # ONE member is not a family (2026-11-20): a shared practice set that
    # ships only a claude-code adapter template was told to keep a ledger of
    # changes across adapters it does not have, and had to declare the
    # check not binding to get past it.
    present = [d for d in _LEDGER_MEMBER_DIRS if (ROOT / d).is_dir()]
    if len(present) == 1:
        raise NotApplicable(
            f'this repo has one harness adapter ({present[0]}) and no other, '
            f'so there is no family of parallel artifacts to keep in step')
    if not present:
        raise NotApplicable(
            'this repo has none of the harness-adapter directories this '
            'check knows how to walk (' + ', '.join(_LEDGER_MEMBER_DIRS) +
            '), so there is no parallel-artifact family here for it to '
            'ledger. A family of its own still needs one -- that half is '
            'a review judgment, not something this check can find')
    incomplete = []
    ledger_path = ROOT / 'templates' / 'harness' / 'LEDGER.md'
    if not ledger_path.exists():
        return [Finding('templates/harness/LEDGER.md',
                        'does not exist -- parallel-artifact-ledger.md '
                        'names a ledger table as this practice\'s Install')]
    ledger_text = ledger_path.read_text(encoding='utf-8', errors='ignore')
    change_cells = _ledger_change_cells(ledger_text)
    # A ROW IS COMPLETE OR IT IS NOT A VERDICT (2026-10-19). The 2026-10-18
    # row stopped after its Originating change cell, with no member cell at
    # all, and this check only asked whether a row named the commit. An
    # unescaped `|` in a code span splits a row into one cell too many,
    # which GitHub renders shifted the same way.
    for line_no, cells, want in _ledger_rows(ledger_text):
        empty = sum(1 for c in cells if not c.strip())
        if len(cells) == want and not empty:
            continue
        what = (f'{len(cells)} cells, not {want}' if len(cells) != want
                else f'{empty} empty cell(s)')
        incomplete.append(Finding(
            f'templates/harness/LEDGER.md:{line_no}',
            f'a ledger row with {what} -- each row carries a date, its '
            f'change, and a verdict for every member; a literal pipe in a '
            f'cell is written \\|'))
    # A repo's (or a test scratch copy's) root commit -- the tree coming
    # into existence, zero parents -- is inception, not "a change to any
    # member" the practice's Rule is about; exclude it, or every squashed-
    # history scratch copy and this repo's own real "Initial import" commit
    # would need a ledger row for simply existing. Also exclude whatever
    # git's OWN `.git/shallow` bookkeeping records as a grafted boundary --
    # see _shallow_boundary_commits()'s own docstring: on a shallow clone (a
    # CI checkout, most obviously) `--max-parents=0` cannot be trusted to
    # find every commit this check should treat as "can't verify, don't
    # guess" the same way it already treats a genuine root.
    # A RANGED RUN READS ONLY THE RANGE (2026-09-29). The quick push
    # check passes --range <landing>...HEAD with --changed-files-only, and
    # this check used to walk each member directory's WHOLE history there
    # anyway -- and then pinned its finding to LEDGER.md, a file the push
    # usually did not change, so the changed-files filter dropped it: it
    # read the full history and could never refuse. Morgan, 2026-09-29:
    # the quick check should never read a full history. Ranged,
    # it reads only the commits the push brings and pins each finding to the
    # member file the commit changed, which the filter keeps. The full check
    # still reads everything.
    # This change only: the run's range, or this branch against the
    # published default branch -- never every commit the member
    # directories ever had (Morgan, 2026-10-08, strength: decided: "WE
    # SHOULD NOT RUN ANY TESTS THAT CHECK THE FULL HISTORY"; practice:
    # checks-read-only-the-work). Auditing every past change is a run asked
    # for by name, with --range starting at the first commit.
    rng = getattr(ctx, 'range', None)
    if not rng:
        base = _published_default_branch()
        if base is None:
            raise NotApplicable(
                'no published default branch to judge this branch against, '
                'and this check never walks the whole history unasked -- '
                'pass --range from the first commit to audit it on purpose')
        rng = f'{base}..HEAD'
    ranged = True
    roots = _shallow_boundary_commits()
    range_base = rng.split('..')[0]
    findings = []
    for member_dir in _LEDGER_MEMBER_DIRS:
        # `git log` is newest-first, so the LAST entry is this member
        # directory's own first commit -- the one that created it. A family
        # coming into existence is inception, not "a change to a member"
        # the practice's Rule is about: there is nothing for the other
        # members to have transferred from, because none of them existed
        # either. Exempted for the same reason the repository's own root
        # commit already is, one level down. Before this, f2078d6 -- the
        # 2026-07-20 commit that created all three harness adapters from
        # scratch, five weeks before the ledger file existed -- went
        # unflagged by every backfill pass until CI on an unrelated pull
        # request caught it, and had to be written into the ledger by hand
        # as a row saying, in effect, "no transfer verdict applicable".
        # (closed and pruned from TODO.md; was the `ledger-root-commit-exemption` item.)
        if ranged:
            out = _git('log', '--no-merges', '--format=%H', rng,
                       '--', member_dir).stdout.split()
            # A member created inside the range is inception, told apart by
            # its directory not existing at the range's base -- no history
            # walk needed.
            created_here = _git('cat-file', '-e',
                                f'{range_base}:{member_dir}').returncode != 0
            inception = {out[-1]} if out and created_here else set()
        for full_hash in out:
            if full_hash in roots or full_hash in inception:
                continue
            if not any(full_hash[:7] in cell or full_hash in cell
                       for cell in change_cells):
                arrived = _ledger_row_added_by(full_hash)
                if arrived:
                    continue
                if arrived is None:
                    findings.append(Unverified(
                        'templates/harness/LEDGER.md',
                        f'{full_hash[:7]} ({member_dir}) is named by no row, '
                        f'and git could not show whether it added one '
                        f'itself -- not a finding, and not a pass'))
                    continue
                where = 'templates/harness/LEDGER.md'
                if ranged:
                    touched = _git('show', '--name-only', '--format=',
                                   full_hash, '--', member_dir).stdout.split()
                    where = touched[0] if touched else where
                findings.append(Finding(
                    where,
                    f'no row references {full_hash[:7]} ({member_dir}), a '
                    f'commit that changed a member of the harness-adapter '
                    f'family -- add a dated row with a per-member verdict'))

    # A commit ledgered TWICE is the collision this check could not see,
    # because "a row exists" is satisfied by two of them. 2026-09-10: two
    # sessions working in parallel each noticed 82572e7 had no row and each
    # backfilled one, in different places in the file, so git merged both
    # cleanly and the audit stayed green on a ledger carrying two verdicts
    # for one change -- which is exactly the state the practice's "one dated
    # row per change" exists to prevent, since a later reader cannot tell
    # which verdict was the considered one. (practice: convention-to-audit)
    #
    # Counted per ROW rather than per occurrence: a single row names its
    # commit twice by design, in the link text and the URL.
    for full_hash in {h for d in _LEDGER_MEMBER_DIRS
                      for h in _git('log', '--no-merges', '--format=%H',
                                    rng,
                                    '--', d).stdout.split()}:
        # Counted over the change cells only -- see
        # _ledger_change_cells(). Counting whole lines made three correct
        # rows citing 810a1dc read as three duplicates of one change:
        # 2026-09-11, red on precedent-beta-v01 against a tree nobody had
        # edited, which checkable-gets-checked calls worse than no check.
        rows = [cell for cell in change_cells
                if full_hash[:7] in cell or full_hash in cell]
        if len(rows) > 1:
            findings.append(Finding(
                'templates/harness/LEDGER.md',
                f'{len(rows)} rows reference {full_hash[:7]} -- one change '
                f'gets one dated row, so a reader can tell which transfer '
                f'verdict was the considered one; merge them'))

    return incomplete + findings


@check('search-by-purpose', 'change',
       'a document carrying generated numbers is reachable from an index a '
       'reader actually consults',
       'whether anyone searched both vocabularies before starting. It '
       'enforces the durable half: the thing they would find exists and is '
       'indexed.')
def _search_by_purpose(ctx):
    dl = _doc_lint()
    wired = dl.wired_docs()
    if not wired:
        raise NotApplicable('no document is registered as carrying generated '
                            'numbers (tools/doc_sync.py PAIRS is empty), so '
                            'there is nothing whose findability can be checked')
    scope = set(ctx.changed)
    return [Finding(d, n) for d, n in dl.check_findability(wired) if d in scope]


def _tool_path(rel):
    """Resolve a repo-relative `tools/<name>` against the layout this repo
    actually has, or None.

    Two layouts, both real: the Precedent loader install (INSTALL.md
    section 0) puts the engine at `<repo>/tools/`, and the classic
    vendoring install (section 1) puts it at
    `<repo>/process/upstream/tools/`. Checks that shell out to a sibling
    tool assumed the first, so in a classic install `practice_audit.py`,
    `model_audit.py` and `doc_sync.py` were all sitting right there in
    `process/upstream/tools/` and their checks reported nothing --
    silently PASSING before _run() learned to refuse a missing script, and
    honestly but wrongly SKIPPING after. Neither is the truth: the tool is
    present and the check should run."""
    rel = str(rel).replace('\\', '/')
    name = rel.split('/')[-1]
    for cand in (ROOT / rel, _HERE_TOOLS / name,
                 ROOT / 'process' / 'upstream' / 'tools' / name):
        if cand.exists():
            return cand
    return None


def _run(script, *args):
    """Run one of this repo's own audit scripts, refusing loudly if it is
    not here.

    A missing script is NOT a clean run. Python exits 2 with "can't open
    file" on stderr, which carries no `FAIL:`, no `SCRUB:` and no `NOT
    APPLICABLE` -- so every caller below filtered zero lines out of it and
    returned no findings, i.e. PASS. Three enforced practices
    (scrub-gate, practice-export-loop, scripts-assert-properties) reported
    a clean pass in every consuming repo, because the tools they run are
    not in the vendored engine and nothing noticed. That is precisely the
    "a scan with an empty input set printing OK" failure this module's own
    docstring says it exists to prevent, and this module was doing it."""
    path = _tool_path(script)
    if path is None:
        raise NotApplicable(
            f'{script} is in neither this repo\'s own tools/ nor a vendored '
            f'process/upstream/tools/, so this check has nothing to run. It '
            f'is not part of the vendored engine '
            f'(precedent_vendor_engine.py\'s CONSUMER_ENGINE_FILES) -- copy '
            f'it from Precedent if this repo needs the practice enforced')
    r = subprocess.run([sys.executable, str(path), *args],
                       cwd=str(ROOT), capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


def _doc_sync_findings():
    code, out = _run('tools/doc_sync.py')
    if 'NOT APPLICABLE' in out:
        raise NotApplicable(out.strip().splitlines()[-1])
    restated, other = [], []
    for line in out.splitlines():
        if 'FAIL' not in line and 'DRIFT' not in line:
            continue
        (restated if 'restates' in line else other).append(line.strip())
    return code, restated, other


@check('computed-numbers-in-scripts', 'tree',
       'every generated block in a document matches what its script emits, '
       'is registered, and its document names the scripts that feed it',
       'a computed number that was never wrapped in a block at all. It gates '
       'the blocks that exist; it cannot see a figure nobody declared.')
def _computed_numbers_in_scripts(ctx):
    try:
        import doc_sync
    except Exception as e:
        raise NotApplicable(f'tools/doc_sync.py did not import: {e}')
    if not doc_sync.PAIRS:
        raise NotApplicable('tools/doc_sync.py registers no (document, block, '
                            'script) pair, so no generated block is under a '
                            'gate here. This is a gap, not a pass')
    _code, _restated, other = _doc_sync_findings()
    return [Finding('', line) for line in other]


@check('docs-track-models', 'tree',
       'a figure a script declares it owns is not hand-typed into the prose '
       'around its generated block',
       'a restatement of a figure the script has not declared it owns. Its '
       'reach is exactly owned_figures().')
def _docs_track_models(ctx):
    try:
        import doc_sync
    except Exception as e:
        raise NotApplicable(f'tools/doc_sync.py did not import: {e}')
    try:
        owned = [f for _d, _n, s in doc_sync.PAIRS
                 for f in doc_sync.owned_figures(s)]
    except doc_sync.OwnedFiguresUnavailable as e:
        # A vendored copy carries UPSTREAM's PAIRS, naming scripts this repo
        # never vendored -- so the import genuinely cannot happen here, and
        # that is a not-configured-yet fact about the copy, not a defect in
        # this repo. Distinct from an import that fails where the script IS
        # present, which doc_sync itself fails the gate on.
        raise NotApplicable(
            f'{e} -- if this is a vendored copy, replace PAIRS in '
            f'tools/doc_sync.py with this repo\'s own pairs')
    if not owned:
        raise NotApplicable('no script declares an owned figure '
                            '(owned_figures()), so no restatement can be '
                            'detected. This is a gap, not a pass')
    _code, restated, _other = _doc_sync_findings()
    return [Finding('', line) for line in restated]


@check('scrub-gate', 'tree',
       'every text file in a vendored tree destined for another repo is clean '
       'against that tree\'s blocklist, at all times',
       'a private word nobody put on the blocklist. It is a word list, and a '
       'word list only sees the words somebody thought of.')
def _scrub_gate(ctx):
    code, out = _run('tools/practice_audit.py')
    if 'NOT APPLICABLE' in out:
        raise NotApplicable(out.strip().splitlines()[-1])
    if 'scrub' in out and 'skipped' in out:
        raise NotApplicable('practice_audit skipped the scrub: no blocklist')
    found = [Finding('', l.strip()) for l in out.splitlines() if 'SCRUB:' in l]
    # practice_audit.EMPTY_BLOCKLIST: nothing was checked, which is not a pass.
    empty = [l.strip() for l in out.splitlines() if 'BLOCKLIST IS EMPTY' in l]
    if empty and not found:
        raise NotApplicable(empty[0])
    return found


@check('practice-export-loop', 'tree',
       'every manifest entry marked synced still matches its baseline — a '
       'local improvement to a vendored file has been exported, not absorbed',
       'an improvement to a practice that never touched a vendored file. The '
       'manifest can only see what it tracks.')
def _practice_export_loop(ctx):
    code, out = _run('tools/practice_audit.py')
    if 'NOT APPLICABLE' in out:
        raise NotApplicable(out.strip().splitlines()[-1])
    return [Finding('', l.strip()) for l in out.splitlines()
            if l.startswith('FAIL:') and 'SCRUB:' not in l]


@check('scripts-assert-properties', 'tree',
       'every instrumented script asserts its own properties, and every '
       'figure it recites from a source document still matches that document',
       'a script nobody added to INSTRUMENTED. Instrumentation is deliberate '
       'and per-script, so the check is exactly as wide as that list.')
def _scripts_assert_properties(ctx):
    code, out = _run('tools/model_audit.py')
    if 'NOT APPLICABLE' in out:
        raise NotApplicable(out.strip().splitlines()[-1])
    # model_audit.py itself treats "no self_check() or ANCHORS" as a WARN,
    # not a FAIL -- its own exit code is unaffected by warnings, by design,
    # since it is meant to run standalone without erroring on an
    # intentionally-uninstrumented script list. But that WARN line is
    # reporting exactly what this practice's Rule forbids: "every
    # instrumented script asserts its own properties." Filtering for only
    # `FAIL:` here silently passed a script explicitly listed in
    # INSTRUMENTED with zero assertions -- the practice's own Install
    # section calls this out by name ("keep the instrumented list explicit
    # so the audit can warn when a listed script has no assertions") and the
    # enforced gate must actually treat that warning as the violation it is,
    # not discard it.
    #
    # Matching is on the SPECIFIC warning text ("no self_check() or
    # ANCHORS"), not a bare `WARN:` prefix. model_audit.py currently emits
    # only this one kind of warning, so the two were equivalent -- but a
    # bare-prefix match would misclassify any future advisory WARN (e.g. "1
    # anchor instrumented, consider adding more") as a Rule violation just
    # because it happens to share the WARN: label. The Rule is about a
    # script asserting its own properties at all, which is exactly what
    # this one warning text reports; FAIL: stays a broad match, since every
    # kind of failure model_audit.py can emit already is a genuine assertion
    # or import failure by that script's own design, not an advisory note.
    return [Finding('', l.strip()) for l in out.splitlines()
            if l.startswith('FAIL:')
            or (l.startswith('WARN:') and 'no self_check() or ANCHORS' in l)]


_CODE_CITE_SLUG_RE = re.compile(r'\bpractice:\s*([a-z][a-z0-9-]*)')
_CODE_CITE_PAREN_SPAN_RE = re.compile(r'\(([^()]*)\)')
_CODE_CITE_HASH_COMMENT_RE = re.compile(r'#([^\n]*)')
# The parenthetical form matters: several existing citations are narrative,
# inside a module's own triple-quoted docstring ("the mechanism (practice:
# one-formatter-per-quantity) requires"), which is just as
# machine-checkable and just as much "right at the point of implementation"
# as a bare `#` comment. Requiring SOME anchor -- a `#` comment or a
# parenthetical -- is not cosmetic: an earlier, looser version of this
# pattern (bare "practice" + colon, no comment marker or parens) matched
# ordinary prose reading "Each PRACTICE_LABEL: the **rule**, **why**..."
# as a citation to a practice literally named "the"
# (tools/split_practices.py's own docstring, PRACTICE_LABEL standing in
# here for the actual word so THIS comment doesn't retrigger the very
# false positive it describes -- still unparenthesized prose today, which
# is why the anchor stays required rather than being dropped as "too
# strict").
#
# A 2026-09-03 deep-check audit found the FIRST version of this anchor
# requirement too strict in the other direction: requiring the slug to be
# immediately followed by `)` missed six real, live citations already in
# this codebase -- a trailing clause before the close-paren
# (`(practice: layered-practice-packs: "repo-local ... never leave")`,
# itself split across two physical lines by its own paragraph wrap), and
# more than one slug inside one parenthetical
# (`(practice: practice-export-loop; practice: scrub-gate; practice:
# layered-practice-packs)`), which a single `re.search()` per line could
# not have found either way -- only the first match on a line was ever
# checked. _iter_code_citations below scans the WHOLE FILE'S text (not
# line by line, so a citation split across a wrapped paragraph is not
# invisible) and every occurrence within a `#` comment or a parenthetical
# span (not just the first), while keeping the same anchor requirement
# that keeps ordinary prose from being read as a citation.


def _iter_code_citations(text):
    """Yield (line_no, slug) for every `practice: SLUG` citation in `text`,
    per the two forms this practice recognizes. A `#` comment never spans
    lines in Python, so that half is still naturally line-scoped; a
    parenthetical can (see above), so it is matched across the whole text
    with `re.finditer`, then the line number is recovered from the match's
    character offset. The same citation can never match twice (each
    character range belongs to exactly one comment, or to the innermost
    unnested parenthetical containing it), so no dedup is needed."""
    for m in _CODE_CITE_HASH_COMMENT_RE.finditer(text):
        line_no = text.count('\n', 0, m.start()) + 1
        for cm in _CODE_CITE_SLUG_RE.finditer(m.group(1)):
            yield line_no, cm.group(1)
    for m in _CODE_CITE_PAREN_SPAN_RE.finditer(text):
        for cm in _CODE_CITE_SLUG_RE.finditer(m.group(1)):
            line_no = text.count('\n', 0, m.start(1) + cm.start()) + 1
            yield line_no, cm.group(1)
CODE_PRACTICE_NUMBER_RE = re.compile(r'\bpractice\s+(\d+)\b')
# The exact anti-pattern this practice exists to end: citing by POSITION
# rather than by the slug that survives a renumbering. Flagged even with no
# slug anywhere nearby, so a citation can never quietly regress back to this
# form once fixed.
# tools/verify_harness.py plants both patterns as fixture text (to test this
# very check), so scanning it for real citations would fail on its own
# planted fixtures every time -- the one file excluded, and the reason is
# mechanical, not a carve-out for its content.
CODE_CITE_SKIP_FILES = {'verify_harness.py'}


@check('code-cites-practice', 'tree',
       'a `practice: SLUG` citation in tools/**/*.py names a real, active '
       'practice -- never a typo, a deleted file, one since retired, or a '
       'position number instead of a slug',
       'This only checks citations that EXIST -- it has no way to notice code '
       'that implements a practice but was never given a citation in the '
       'first place, since that requires knowing WHY a line of code exists, '
       'not just reading what it says. The forward direction (does this code '
       'need a citation?) stays a review judgment; this only keeps citations '
       'that already exist from silently going stale, which is exactly what '
       "happened to source_practice_number's old position-based citations "
       "(three tool comments cited a stale practice NUMBER after a "
       "renumbering -- fixed once by hand in 2026-08; this check is what "
       "makes sure that fix never has to happen by hand again). It is also "
       "blind to an UNANCHORED mention -- a bare `(some-slug)` or "
       "`# some-slug` with no `practice:` before it -- which this practice's "
       "own Rule already forbids as \"a bare mention of the practice's "
       "subject with no way to look it up\", and which no scanner can tell "
       "from ordinary hyphenated prose. That blindness is not theoretical: "
       "this repo's own tools/ still cite `fail-gracefully` in exactly that "
       "form in many places, written while the practice lived in a private "
       "set and the anchored form would have failed here. It is universal "
       "now, so `practice: fail-gracefully` resolves; "
       "todo/todo-2026-09-07-universal-code-cites-team-slug.md tracks the "
       "anchoring.")
def _code_cites_practice(ctx):
    known = {}
    # In a practice set, the sources it declares come last: a citation of
    # a universal slug is real there although the set's practices/ holds
    # only its own (2026-09-14 measurement: `timestamps-carry-offset` read
    # as a typo in every set). Last, so the deduplicated-stub rule below
    # lets universal's active copy stand over the set's stub of it.
    dirs = [ROOT / 'practices', ROOT / 'local' / 'practices']
    if _publishes_practices():
        dirs += list(_declared_source_practice_dirs())
    for d in dirs:
        for f in sorted(d.glob('*.md')):
            try:
                fm, _sections = sp._read_practice_file(f)
            except sp.PracticeFileError:
                continue
            slug = fm['slug']
            status = fm.get('status')
            # A LOCAL `status: deduplicated` stub whose `in_force_at` names
            # its OWN slug is the "promoted elsewhere, still in force under
            # this name" idiom (`_sibling_not_in_force` above tests the same
            # condition for links) -- it must not overwrite the materialized
            # copy's real, active status. Without this, a citation of that
            # slug in tools/ gets reported as citing a retired practice, when
            # the practice is very much in force, just under a copy that sits
            # earlier in this loop.
            in_force_at = (fm.get('in_force_at') or 'null').strip().strip('"').strip("'")
            if status == 'deduplicated' and in_force_at == slug and slug in known:
                pass
            elif known.get(slug) == 'active' and d not in dirs[:2]:
                pass    # a declared source never demotes the set's own
            else:
                known[slug] = status
            # A slug some IN-FORCE practice declares it overrides is
            # superseded, not missing. In a consuming repo a higher-precedence
            # source can replace a universal practice under a different name
            # -- precedent-shared-repo-maintenance' `rule-links` overrides the
            # universal `doc-references-are-links` -- and the overridden slug
            # then resolves to no file at all. The universal engine code that
            # cites it is still correct about why it exists; the rule simply
            # arrives under another name here. Reported as a typo or a
            # deletion (2026-09-06, in a real four-source consumer) it is
            # unfixable from the consuming repo: the citation is in vendored
            # code, and the "missing" practice is deliberately absent.
            ov = (fm.get('overrides') or 'null').strip().strip('"').strip("'")
            if ov and ov != 'null':
                known.setdefault(ov, fm.get('status'))
    # A VENDORED engine file's citations are upstream's, not this repo's.
    # In a consuming repo, tools/ IS the vendored engine, and its catalogue
    # under process/upstream/ tracks BestPractice's default branch -- so an
    # engine file refreshed from precedent-beta-v01 can legitimately cite a
    # practice the consumer's own catalogue does not carry yet. That is not
    # a typo and not a deletion; it is version skew, and it is unfixable
    # from the consuming repo: editing vendored code to silence it is the
    # one thing precedent_vendor_engine.py refuses outright. Reported for
    # real on 2026-09-06, in the first consumer refresh that pulled
    # precedent_resolve.py's `practice: source-naming` citations into a
    # repo whose catalogue predated the practice by hours.
    #
    # The exemption is deliberately keyed on ENGINE_MANIFEST.json rather
    # than on a filename list: BestPractice itself has no manifest -- it is
    # the origin, not a vendoree -- so the check keeps its full strength in
    # the one repo where these citations can actually be fixed. It is the
    # same accommodation the `overrides:` case above already makes, for the
    # same reason, in the other direction.
    vendored = set()
    manifest = ROOT / 'tools' / 'ENGINE_MANIFEST.json'
    if manifest.is_file():
        try:
            vendored = set(json.loads(manifest.read_text(encoding='utf-8'))
                           .get('files', []))
        except (json.JSONDecodeError, OSError):
            vendored = set()

    out = []
    for f in _tools_py(ROOT / 'tools'):
        if f.name in CODE_CITE_SKIP_FILES or f.name in vendored:
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        seen = set()
        for i, slug in _iter_code_citations(text):
            # A citation inside a `#` comment that itself sits inside a
            # multi-line parenthetical is found by both halves of
            # _iter_code_citations -- once per comment line, once as part
            # of the larger parenthetical span. Same (line, slug), reported
            # once.
            if (i, slug) in seen:
                continue
            seen.add((i, slug))
            status = known.get(slug)
            if status is None:
                out.append(Finding(f'tools/{f.name}:{i}',
                                    f'cites {slug!r}, which is not a real '
                                    f'practice slug (typo, or the file was '
                                    f'deleted instead of retired)'))
            elif status != 'active':
                out.append(Finding(f'tools/{f.name}:{i}',
                                    f'cites {slug!r}, which is status: '
                                    f'{status!r} -- this code implements a '
                                    f'practice that no longer is one; update '
                                    f'or remove it, or reconsider the '
                                    f'retirement'))
        for i, line in enumerate(text.splitlines(), 1):
            mn = CODE_PRACTICE_NUMBER_RE.search(line)
            if mn:
                out.append(Finding(f'tools/{f.name}:{i}',
                                    f'cites practice {mn.group(1)} by position '
                                    f'number, not by slug -- this is exactly '
                                    f'the citation form that already drifted '
                                    f'once after a renumbering; use `practice: '
                                    f'SLUG` instead'))
    return out


# A retired term is a NAME, so it matches at name boundaries -- not as a
# substring of a longer, current one. A plain `term in line` reported
# `voice_pack_sync.py` three times in a real consuming repo (2026-09-06) for
# carrying the retired term `pack_sync`: a live tool that syncs a voice pack,
# named years after and unrelated to the personal-pack sync that was retired.
# There is no way to satisfy that finding except by renaming a current file
# or exempting the document that mentions it, and both are worse than the
# collision. `_` and `-` count as name characters, so `pack_sync` no longer
# matches inside `voice_pack_sync` while `personal-pack-sync` still matches
# on its own.
@functools.lru_cache(maxsize=None)
def _vendored_engine_files():
    """Paths tools/ENGINE_MANIFEST.json records as vendored engine code.

    A consuming repo does not author these and cannot edit them: the next
    `precedent_vendor_engine.py refresh` overwrites whatever it changed.
    Reporting a finding inside one is unactionable -- 2026-09-06, seeding a
    real consumer's engine through the sanctioned tool immediately produced
    retired-vocabulary findings against the engine's own source code,
    including the comment in this very file explaining the voice_pack_sync
    collision.
    """
    manifest = (ROOT / 'tools').joinpath('ENGINE_MANIFEST.json')
    if not manifest.is_file():
        return frozenset()
    try:
        m = json.loads(manifest.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return frozenset()
    names = m.get('files') or []
    return frozenset([f'tools/{n}' for n in names] + ['tools/ENGINE_MANIFEST.json'])


@functools.lru_cache(maxsize=None)
def _retired_term_re(term):
    return re.compile(r'(?<![\w-])' + re.escape(term) + r'(?![\w-])')


def _is_harness_file(rel):
    """True for tools/verify_harness.py and its area files
    (tools/harness_parts.py). Imported here, not at the top: a tree that
    copies this file without harness_parts.py, as many fixtures and older
    vendored copies do, has no harness parts either."""
    try:
        import harness_parts
    except ImportError:
        return rel == 'tools/verify_harness.py'
    return harness_parts.is_harness(rel)


RETIRED_VOCAB_CONFIG = 'process/retired_vocabulary.json'
# tools/verify_harness.py and its area files under tools/harness/
# (_is_harness_file) plant retired-term fixture text (to test this
# very check) inside their own source, so scanning it for real violations
# would fail on its own planted fixtures every time it runs against a copy
# of this repo -- the one file excluded, mechanically, not a content carve-out.
RETIRED_VOCAB_SKIP_FILES = {'tools/verify_harness.py'}


# DATED RECORDS NAME THE PATH AS IT WAS (2026-09-30, a consumer's promote).
# rename-updates-links asks every mention of a deleted or renamed path to be
# repointed, which is right for a live document and wrong for history: a
# closed todo item, a gotcha's Story, a migration record or a dated audit
# names the old path because that was the path when it was written, and a
# really deleted path has nowhere to be repointed to. Four kinds are left
# alone, agreed with that consumer's session. Open items and live documents,
# a gotcha's Symptom and Fix included, are still read.
TODO_CLOSED_STATUSES = ('done', 'dropped')


def _declared_record_paths():
    """-> precedent.json's `record_paths` entries ({"path", "reason"}), as
    path strings; an entry ending in "/" covers a directory. A whole record
    file names paths as they were -- a migration record, a dated audit --
    and is declared, with its reason, rather than folded into the
    decommissioning registry's exempt_files, which is for records OF a
    decommissioning. Read by precedent_resolve.declared_record_paths(), the
    one reader the citation scan shares. A resolver that cannot answer (an
    older or stubbed engine file) declares nothing: fewer exemptions, never
    more."""
    try:
        import precedent_resolve as _pr
        return list(_pr.declared_record_paths(ROOT))
    except (ImportError, AttributeError):
        return []


# A document whose lifecycle header says it is finished is a record of what
# was, like a closed todo item (spec/DOCUMENT_LIFECYCLE.md's statuses).
DOCUMENT_DONE_STATUSES = ('closed', 'executed', 'superseded', 'expired', 'declined')


def _is_ledger_fact(line):
    """True for one line of a gate's fact ledger (tools/fact_ledger.py):
    a JSON object recording what a unit's code, reads and output were."""
    try:
        f = json.loads(line)
    except ValueError:
        return False
    return isinstance(f, dict) and all(k in f for k in ('doc', 'block', 'code', 'reads'))


def _failure_item_quote_mask(rel, text, lines):
    """-> one bool per line: True inside a fenced block of an open item an
    unattended job filed (tools/open_failures.py writes `batch: failures`
    and puts the finding in a fence). All False for any other file."""
    mask = [False] * len(lines)
    if not (rel.startswith('todo/') and rel.endswith('.md')):
        return mask
    m = re.match(r'---\n(.*?)\n---', text, re.S)
    try:
        import open_failures
        batch = open_failures.BATCH
    except Exception:                                          # noqa: BLE001
        batch = 'failures'
    if not m or not re.search(rf'^batch:\s*"?{re.escape(batch)}"?\s*$', m.group(1), re.M):
        return mask
    inside = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith('```'):
            inside = not inside
            mask[i] = True
            continue
        mask[i] = inside
    return mask


def _is_history(rel, text):
    """-> True for a whole file that is not live text: a generated view (its
    source is read instead, and the fix belongs there), a todo item whose
    status is closed, or a document whose lifecycle header says it is
    finished."""
    if rel.endswith('.md') and _generated_label(rel, text):
        return True
    if rel.endswith('.md') and not rel.startswith('todo/'):
        m = re.match(r'---\n(.*?)\n---', text, re.S)
        if m and re.search(r'^kind:', m.group(1), re.M):
            st = re.search(r'^status:\s*"?(\w+)', m.group(1), re.M)
            if st and st.group(1) in DOCUMENT_DONE_STATUSES:
                return True
    if rel.startswith('todo/') and rel.endswith('.md'):
        m = re.match(r'---\n(.*?)\n---', text, re.S)
        st = re.search(r'^status:\s*"?(\w+)', m.group(1), re.M) if m else None
        if st and st.group(1) in TODO_CLOSED_STATUSES:
            return True
    return False


def _without_story(text):
    """-> `text` with every `## Story` line blanked, line numbers kept.

    History names a path as it was, so rename-updates-links never asks a
    closed todo item, a finished document or a Story section to follow a
    move. light-check's link sweep read all three, and refused at the Debut
    a change the quick check had passed: links from untouched closed items
    to paths the change deleted (2026-10-30, a consumer moving onto
    declared exports). The sweep now skips the same history."""
    lines = text.splitlines()
    return '\n'.join('' if story else line
                      for line, story in zip(lines, _story_mask(lines)))


def _story_mask(lines):
    """-> one bool per line: True inside a `## Story` section, heading
    included, up to the next level-2 heading."""
    out, inside = [], False
    for line in lines:
        if line.startswith('## '):
            inside = line.strip().lower() == '## story'
        out.append(inside)
    return out


def _exempt_matches(rel, exempt_entry):
    """True if `rel` (a POSIX-relative path) is covered by one
    `exempt_files` entry. An entry ending in `/` is a DIRECTORY exemption --
    `rel` matches if it equals that directory or sits under it; anything
    else is an exact file match, unchanged from before this existed."""
    if exempt_entry.endswith('/'):
        return rel == exempt_entry.rstrip('/') or rel.startswith(exempt_entry)
    return rel == exempt_entry


def _decommissioned_paths():
    """-> the set of paths the decommissioning registry records as deleted
    on purpose, or an empty set."""
    try:
        cfg = json.loads(
            (ROOT / DECOMMISSIONED_PATHS_REGISTRY).read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return set()
    return {e.get('path') for e in cfg.get('decommissioned') or []
            if isinstance(e, dict) and e.get('path')}


def _decommissioning_record_exemptions():
    """-> the `exempt_files` list from the decommissioning registry, or [].

    THE SAME LIST, FOR THE SAME REASON, READ BY ONE MORE CHECK. A repo that
    retires a mechanism writes two things: the registry saying what went, and
    a record saying why. `decommission-deletes-files` and
    `migration-scrubs-vocabulary` both already read this list; that the
    registry FILE ITSELF was hard-coded into rename-updates-links, and
    nothing else was, is how the gap stayed invisible -- the one file the
    author happened to be looking at got covered and the category did not.

    2026-09-07, a real migration: retiring a vendored practice pack produced
    four findings, and three were the record OF the deletion being read as a
    reference left behind BY one -- a migration record's own "what was
    deleted" table, and a closed, dated backlog entry quoting the notice that
    prompted it. Neither can be repointed at anything: naming the dead path
    is the entire content. The fourth was a genuine stranded reference in a
    merge runbook, which is the finding this check exists for and which the
    three false ones were burying.

    Deliberately NOT a blanket exemption for any file mentioning a retired
    path. The list is written by a person at the moment of retirement,
    through tools/precedent_decommission.py, which refuses while any
    undeclared reference remains -- so an entry here is somebody's stated
    reason, reviewable in the same diff, not a wildcard.
    """
    try:
        cfg = json.loads(
            (ROOT / DECOMMISSIONED_PATHS_REGISTRY).read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return []
    ex = cfg.get('exempt_files')
    return ex if isinstance(ex, list) else []


# The old pack mechanism's own marker file. layered-practice-packs' Install
# section defines the pre-migration shape: the tree at `process/<pack>/`,
# declared by `process/manifest_<pack>.json`. That manifest name belongs to
# nothing else, which is what makes a leftover detectable without the repo
# having to declare anything.
OLD_PACK_MANIFEST_GLOB = 'manifest_*.json'


def _copied_in_sets():
    """-> (names, paths): every set precedent.json declares as copied in
    (`"vendored": true`), and every set such a copy carries inside itself
    (its precedent-source.json `carries`). Copy-in records each one at
    process/manifest_<name>.json, the old pack's own file name, so a copy
    was read as a leftover pack (2026-10-28, a consumer's main went red on
    its two copied-in shared sets). Read here, not through
    precedent_resolve, because a consumer runs this file from its vendored
    tools with only its neighbours beside it."""
    names, paths = set(), set()
    try:
        cfg = json.loads((ROOT / 'precedent.json').read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return names, paths
    for e in (cfg.get('sources') if isinstance(cfg, dict) else None) or []:
        if not (isinstance(e, dict) and e.get('vendored') is True and e.get('path')):
            continue
        root = str(e['path']).strip('/')
        if e.get('name'):
            names.add(str(e['name']))
        paths.add(root)
        try:
            man = json.loads((ROOT / root / 'precedent-source.json').read_text(
                encoding='utf-8'))
        except (ValueError, OSError):
            continue
        for c in (man.get('carries') if isinstance(man, dict) else None) or []:
            if isinstance(c, dict) and c.get('name'):
                names.add(str(c['name']))
                if c.get('path'):
                    paths.add(f"{root}/{str(c['path']).strip('/')}")
    return names, paths


def _leftover_old_packs():
    """-> [(manifest_rel, tree_rel or None)] for a repo that MIGRATED and
    still carries the old pack mechanism.

    THE POINT IS THAT THIS NEEDS NO DECLARATION. Both existing retirement
    checks are opt-in: migration-scrubs-vocabulary fires only once a repo
    writes retired_vocabulary.json, and decommission-deletes-files only once
    it records a retirement in decommissioned_paths.json. A repo that migrated
    WITHOUT running spec/MIGRATING_EXISTING_INSTALLS.md's step 5 declares
    neither, so both stay silent and the leftover tree sits there
    indefinitely -- which is exactly the state Morgan asked about on
    2026-09-07 ("I already migrated a bunch, so even if it was migrated and
    that still exists, it should still be deleted"). Nothing was watching
    for it.

    Scoped to a repo that has ALREADY migrated (a precedent.json at the
    root). The pack mechanism is still supported for a repo that has not --
    that document's own "When this applies" section says so in as many
    words, and firing there would be telling a working install it is broken.
    """
    if not (ROOT / 'precedent.json').is_file():
        return []
    proc = ROOT / 'process'
    if not proc.is_dir():
        return []
    out = []
    copied_names, copied_paths = _copied_in_sets()
    for man in sorted(proc.glob(OLD_PACK_MANIFEST_GLOB)):
        if man.stem.replace('manifest_', '', 1) in copied_names:
            continue                  # a copied-in set's record, not a pack
        # A pack manifest may name its tree; fall back to the conventional
        # `process/<pack>/` derived from the manifest's own suffix.
        tree = None
        try:
            data = json.loads(man.read_text(encoding='utf-8'))
            if isinstance(data, dict):
                if data.get('kept_after_migration'):
                    continue          # a declared, reasoned keep -- see below
                at = (data.get('upstream') or {}).get('vendored_at') \
                    if isinstance(data.get('upstream'), dict) else None
                if at and str(at).strip('/') in copied_paths:
                    continue          # a copied-in set's record, by its tree
                tree = ((data.get('upstream') or {}).get('path')
                        if isinstance(data.get('upstream'), dict) else None)
        except (ValueError, OSError):
            pass
        if not tree:
            guess = proc / man.stem.replace('manifest_', '', 1)
            tree = guess.relative_to(ROOT).as_posix() if guess.is_dir() else None
        out.append((man.relative_to(ROOT).as_posix(), tree))
    return out


@check('migration-scrubs-vocabulary', 'tree',
       "a migrated repo carries no leftover pre-migration practice pack "
       "(process/manifest_*.json and its tree)",
       "the vocabulary half moved to retired-words on 2026-09-29, which reads "
       "a declared process/retired_vocabulary.json with history-aware rules. "
       "This half is scoped to a repo that has already migrated (a "
       "precedent.json at the root) -- the old pack mechanism is still "
       "supported for one that has not, and firing there would call a "
       "working install broken. It cannot tell whether the pack's CONTENT "
       "actually reached a Precedent source: it sees that the tree is still "
       "here, never whether deleting it would lose a rule.")
def _migration_scrubs_vocabulary(ctx):
    leftover = [
        Finding(man,
                f'is the pre-migration practice-pack mechanism, in a repo '
                f'that has already migrated to the Precedent loader'
                + (f' (its tree is still at {tree}/)' if tree else '')
                + '. A pack\'s rules live in a shared or individual source '
                  'now, so the tree is a second, unsynced copy of rules '
                  'nobody reads. Retire it through the audit rather than by '
                  'hand: `python3 tools/precedent_decommission.py '
                  + (f'{tree} {man}' if tree else man)
                  + '` reports every file still referencing it and refuses '
                    'while any remain; then re-run with --reason "..." '
                    '--apply. If this pack is deliberately kept -- its '
                    'upstream never split into Precedent sources -- record '
                    'why with a "kept_after_migration" key in the manifest '
                    'and this stops asking.')
        for man, tree in _leftover_old_packs()]

    # THE WORD SCAN MOVED (2026-09-29). This check also used to scan for a
    # repository's own retired terms (process/retired_vocabulary.json); that
    # is retired-words' job now, one scanner for the engine's words and a
    # repository's own, with history left alone by section, quotation and
    # document status rather than by whole file (Morgan, 2026-09-29: "if you
    # now do the whole job and that's redundant, then let's deprecate
    # that"). What stays here is the half nothing else does.
    if leftover:
        return leftover
    raise NotApplicable('carries no leftover pre-migration practice pack '
                        '(a declared retired_vocabulary.json is read by '
                        'retired-words)')


# practice: open-item-disposition -- the grammar of the disposition line, so
# that "an item with no disposition is `wait`" can be relied on. A malformed
# line is the dangerous case, not a missing one: absence is a defined state
# (quiet), while `**Disposition:** parkd` reads as parked to a person
# skimming and as nothing at all to a session grepping for the word.
DISPOSITION_VALUES = ('parked', 'wait', 'ask')
DISPOSITION_RE = re.compile(
    r'^[ \t]*\*\*Disposition:\*\*[ \t]*'
    r'(?P<value>[^\s(]*)[ \t]*'
    r'(?:\((?P<stamp>[^)]*)\))?', re.M)
DISPOSITION_STAMP_RE = re.compile(r'^(?P<date>\d{4}-\d{2}-\d{2}),[ \t]*(?P<who>\S.*)$')
# Mirrors the practice's own applies_to. Kept as a literal rather than read
# out of the practice file: a check that derives its own scope from the
# document it is checking cannot report that the two disagree.
DISPOSITION_FILE_GLOBS = ('**/TODO.md', 'templates/TODO.md.template')
# The per-item format's half of the same applies_to (`**/todo/todo-*.md`).
# Until 2026-09-28 only the two globs above were read, so after the
# 2026-09-16 migration nothing validated the frontmatter `disposition:` the
# items actually carry -- two open items sat on `raise`, a word that is not a
# disposition at all, until a very deep check read them by hand. The
# prose-line grammar above cannot see a frontmatter field, so it is read
# separately. `null` is allowed: absence already means `wait`.
DISPOSITION_ITEM_GLOB = '**/todo/todo-*.md'
# A harness's agent worktrees: whole other checkouts of this repo, gitignored
# (templates/gitignore.template, since 2026-09-28's 3f6cce0f). An rglob
# reaches into them and judges another branch's items as this one's.
AGENT_WORKTREES = '.claude/worktrees/'
DISPOSITION_ITEM_CLOSED = ('done', 'dropped', 'closed')
_DISPOSITION_FM_RE = re.compile(r'\A---\n(.*?)\n---', re.S)
_DISPOSITION_FM_FIELD_RE = re.compile(r'^(status|disposition):[ \t]*(.*?)[ \t]*$', re.M)


def _item_disposition_findings(rel, text, copies=False):
    """Findings for one todo/todo-*.md item's frontmatter `disposition:`.

    `copies=False` (the open-item-disposition check, which refuses): a value
    that is not a disposition at all. `copies=True` (the
    open-item-disposition-copies check, which only warns): a park with no
    dated, named body line, and a body line the frontmatter disagrees with.
    Those two arrived on 2026-10-05 and every item written before then
    predates them, so they are tidied, never refused (practice:
    format-rules-grandfather).

    Only an OPEN item is judged: a done or dropped item's disposition no
    longer governs anything, and several closed items carry `done` there,
    which is harmless history rather than a word a session acts on."""
    fm = _DISPOSITION_FM_RE.match(text)
    if not fm:
        return []
    fields = {}
    for mm in _DISPOSITION_FM_FIELD_RE.finditer(fm.group(1)):
        fields.setdefault(mm.group(1), mm.group(2).strip().strip('"\''))
    value = fields.get('disposition')
    line_no = text.count('\n', 0, fm.start(1) + fm.group(1).find('disposition:')) + 1
    where = f'{rel}:{line_no}'
    body = list(DISPOSITION_RE.finditer(text, fm.end()))
    out = []
    if not copies:
        if fields.get('status', '').lower() in DISPOSITION_ITEM_CLOSED:
            return out
        if not (value is None or value in ('null', '~', '')
                or value in DISPOSITION_VALUES):
            out.append(Finding(where,
                f'open item has disposition {value!r}, which is not one '
                f'of {", ".join(DISPOSITION_VALUES)} (or null, meaning '
                f'wait) -- a session reading it cannot tell whether it '
                f'may raise the item'))
        return out
    # A park is a record of who said "Drop it" and when, whatever the item's
    # status: the frontmatter says THAT it is parked, the body line says by
    # whom. One item reached 2026-10-05 with the first and neither of the
    # second (practice: park-it; tools/todo_disposition.py writes both).
    if value == 'parked' and not any(
            m.group('value') == 'parked' and m.group('stamp')
            and DISPOSITION_STAMP_RE.match(m.group('stamp').strip())
            for m in body):
        out.append(Finding(where, 'parked in the frontmatter, but no '
                                  '"**Disposition:** parked (YYYY-MM-DD, who)" '
                                  'line records when or by whom -- write it with '
                                  'tools/todo_disposition.py park, and "who not '
                                  'recorded" when nobody knows'))
    if fields.get('status', '').lower() in DISPOSITION_ITEM_CLOSED:
        return out
    if not (value is None or value in ('null', '~', '') or value in DISPOSITION_VALUES):
        return out
    # The two copies must agree, and the frontmatter is the one that counts:
    # it is what build_todo_index.py and every reader acts on. Only checked
    # where a body line exists -- most items carry the frontmatter alone,
    # which is the per-item format's own convention.
    if body:
        said = body[-1].group('value')
        counted = 'wait' if value in (None, 'null', '~', '') else value
        if said in DISPOSITION_VALUES and said != counted:
            if said == 'parked':
                why = ('the body says parked but the frontmatter says '
                       f'{counted!r}, so the item is still raised after it was '
                       'dropped -- run tools/todo_disposition.py park')
            else:
                why = (f'the body says {said!r} but the frontmatter says '
                       f'{counted!r}; the frontmatter is what every reader acts '
                       'on, so make the two agree')
            out.append(Finding(where, why))
    return out


def _disposition_items():
    """Every per-item todo/todo-*.md file this repository holds."""
    items = []
    for p in sorted(ROOT.rglob(DISPOSITION_ITEM_GLOB.split('/')[-1])):
        if p.parent.name != 'todo' or not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.split('/')[0] == '.git' or rel.startswith(_mirrored(ROOT)) \
                or rel.startswith(AGENT_WORKTREES):
            continue
        items.append(rel)
    return items


@check('open-item-disposition', 'tree',
       'every `**Disposition:` line in a TODO file names one of the three '
       'dispositions, and a `parked` or `ask` line records the date it was '
       'set and who set it; and every OPEN todo/todo-*.md item\'s frontmatter '
       '`disposition:` is one of the three, or null',
       'whether a disposition is HONOURED -- nothing mechanical can see a '
       'session raising a parked item in chat, which is the behaviour the '
       'practice is actually about. It also cannot tell a correct `wait` '
       '(the default, written as nothing) from an item whose disposition '
       'nobody has ever considered: those are the same text by design, '
       'because the alternative was backfilling 52 items to say "quiet".')
def _open_item_disposition(ctx):
    # Resolved without precedent_paths: this module is copied ALONE into
    # fixtures that carry no sibling tools (the source-check harness builds
    # exactly that), so a module-level import of a neighbour takes those
    # fixtures down with a ModuleNotFoundError that reads as a broken check.
    # Both globs here are simple enough to resolve directly -- "**/x" is a
    # basename match, anything else is an exact path.
    files = []
    for glob in DISPOSITION_FILE_GLOBS:
        if glob.startswith('**/'):
            found = [p.relative_to(ROOT).as_posix()
                     for p in sorted(ROOT.rglob(glob[3:]))]
        else:
            found = [glob] if (ROOT / glob).is_file() else []
        for rel in found:
            # _mirrored() guards its own import, so the fixture-safety
            # note above still holds: copied alone, it falls back.
            if rel.split('/')[0] == '.git' or rel.startswith(_mirrored(ROOT)) \
                    or rel.startswith(AGENT_WORKTREES):
                continue
            if rel not in files:
                files.append(rel)
    items = _disposition_items()
    if not files and not items:
        raise NotApplicable('this repository has no TODO file to check')

    out = []
    for rel in items:
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError) as e:
            out.append(Finding(rel, f'could not be read ({e})'))
            continue
        out.extend(_item_disposition_findings(rel, text))
    for rel in sorted(files):
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError) as e:
            out.append(Finding(rel, f'could not be read ({e})'))
            continue
        for m in DISPOSITION_RE.finditer(text):
            line_no = text.count('\n', 0, m.start()) + 1
            where = f'{rel}:{line_no}'
            value, stamp = m.group('value'), m.group('stamp')
            if value not in DISPOSITION_VALUES:
                out.append(Finding(where, f'disposition {value!r} is not one of '
                                          f'{", ".join(DISPOSITION_VALUES)}'))
                continue
            if value == 'wait':
                continue
            if stamp is None:
                out.append(Finding(where, f'{value!r} carries no "(YYYY-MM-DD, who)" '
                                          f'-- a disposition nobody owns is the '
                                          f'silence this practice replaces'))
                continue
            if not DISPOSITION_STAMP_RE.match(stamp.strip()):
                out.append(Finding(where, f'{value!r} stamp {stamp.strip()!r} is not '
                                          f'"YYYY-MM-DD, who"'))
    return out


@check('open-item-disposition-copies', 'tree',
       'every todo/todo-*.md item parked in its frontmatter also carries a '
       'dated, named `**Disposition:** parked` line, and an item whose body '
       'carries a disposition line agrees with its frontmatter',
       'whether the park was what the person meant. A warning, never a '
       'refusal: items written before 2026-10-05 predate the two-copy rule '
       'and are tidied with tools/todo_disposition.py, never stopped '
       '(practice: format-rules-grandfather).',
       advisory=True,
       # Never stopped: Morgan, 2026-10-05.
       advisory_term={'term': 'permanent',
                      'why': 'a shape rule over records written before it '
                             'existed: the item still works, and the tool '
                             'that writes parks fixes it in one command'},
       practice_backed=False,
       selects_on=('todo/todo-*.md', 'tools/todo_disposition.py'))
def _open_item_disposition_copies(ctx):
    items = _disposition_items()
    if not items:
        raise NotApplicable('this repository has no todo/todo-*.md items')
    out = []
    for rel in items:
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue                 # open-item-disposition reports it
        out.extend(_item_disposition_findings(rel, text, copies=True))
    return out


# spec/OPEN_ITEM_AND_GOTCHA_PLAN.md Part 4.1 step 7 (extended by step 10,
# Part 4.4): the 2026-09-16 todo/gotcha migration retired TODO.md's item
# format for todo/*.md and gotchas/*.md, one file per item. Three shapes of
# reference go stale the moment that migration lands, and nothing else in
# this repository catches any of them -- without this check the migration
# decays within a week, which is the failure the plan's own step 7 names.
# `practice_backed=False`: this binds the migration's own integrity, not a
# catalogue practice -- there is no practices/<slug>.md for it to be in
# force against, the same shape as open-item-disposition's sibling checks
# that guard a file's grammar rather than a rule a session follows.
# Not todo/TODO.md: that is the live generated index, and a link to one
# of its sections (#due-reminders) is current, not a pre-migration
# citation (2026-10-10, a people-facing page linking the Due Reminders
# table was refused).
TODO_STALE_LINK_RE = re.compile(r'(\.\./)?(?<!todo/)\bTODO\.md#[a-zA-Z0-9-]+')
BARE_GOTCHA_ANCHOR_RE = re.compile(r'\]\(#g\d+\)')
ITEM_N_PHRASE_RE = re.compile(
    r'\bTODO(?:\.md)?\s+item\s+\d+\b|\bitem\s+\d+\s*\(\s*(?:was|closed)\b',
    re.IGNORECASE)
# Old-format item bullets -- `- <a id="slug">` or a bare `- **Title.**` --
# reappearing in TODO.md itself is new content added the old way after the
# cutover (Part 4.4 step 1): the stub this migration left behind is prose
# only, never a bulleted item.
TODO_OLD_ITEM_BULLET_RE = re.compile(r'^-\s+(?:\[ \]\s+)?(?:<a id="|\*\*)', re.M)
# This sub-check only makes sense once TODO.md HAS become the redirect
# stub -- a downstream project installed from templates/TODO.md.template
# never underwent this repo's own 2026-09-16 migration, and its TODO.md
# opens with "# Repo TODO -- ..." and legitimately carries `- [ ]
# **Title:**` bullets under "## Recurring" (the same shape the stub
# forbids). Firing on every TODO.md regardless of that heading made this
# vendored check block a clean install of every downstream project the
# moment it ran precedent_check.py against its own fresh template --
# caught by check_installer_produces_a_clean_install's fixture, which
# installs into a scratch repo and expects `0 violated`.
TODO_STUB_HEADING_RE = re.compile(r'\A#\s+TODO has moved\b')
# This check's own file (it must be able to document the very shapes it
# forbids), the migration's own historical records (a mapping table and a
# measured-in-the-past spec, both meant to freeze old identifiers on
# purpose, not to be repointed as the tree changes), and the harness
# (whose own test for this check plants every one of these shapes as a
# literal Python string, on purpose, to prove the check fires on it --
# fixture-owns-its-state, one level out: the fixture's planted strings
# live in the fixture, but the check that scans them runs against the
# real tree, including this file).
STALE_TODO_REF_EXEMPT_FILES = {
    'tools/precedent_check.py',
    'tools/verify_harness.py',
    'spec/OPEN_ITEM_AND_GOTCHA_PLAN.md',
    'spec/TODO_GOTCHA_MIGRATION_MAP.md',
}
# record/GOTCHAS.md and record/GOTCHAS_ARCHIVE.md still carry `<a
# id="gN">` anchors themselves (Part 4.3: the migration moved TRACKING to
# gotchas/*.md, not the story text, which stays here) -- a bare `#gN`
# inside either one is a same-document jump and genuinely resolves, unlike
# the same bare anchor copied into any other file.
BARE_GOTCHA_ANCHOR_EXEMPT_FILES = {
    'record/GOTCHAS.md',
    'record/GOTCHAS_ARCHIVE.md',
}


@check('todo-is-a-handoff', 'change',
       'a line this change adds to an open item that admits work left undone '
       '("no test", "not built", "not fixed", "deferred", "left for later") '
       'says on the same line what blocks it -- the same rule and patterns the '
       'reply gate reads (reply_check.json, gap-names-its-reason)',
       'a gap said in other words, a reason given on the next line rather than '
       'the same one, and whether a reason given is true: a person judges that. '
       'Lines already in the item before this change are not read.',
       selects_on=('todo/todo-*.md',))
def _gap_names_its_reason(ctx):
    """2026-10-20: a session wrote "the practice-hook refusal has no test that
    triggers it" and "Not built." into an open item's progress notes with
    nothing blocking either; Morgan asked why a todo and not a fix, and then
    how to stop it happening again (practice: todo-is-a-handoff)."""
    # The rule is read as the reply gate reads it, from every source this
    # repository declares (precedent_reply_check.declared_requirements):
    # universal's declaration sits at the repository root only in
    # BestPractice, and in an installed repository beside the vendored
    # catalogue (precedent/universal/reply_check.json), where reading the
    # root alone made this check skip on every install (2026-10-31).
    try:
        import precedent_reply_check as _rc
        rule = [r for r in _rc.declared_requirements(ROOT)[0]
                if r.get('id') == 'gap-names-its-reason']
    except (ImportError, OSError, ValueError, AttributeError):
        raise NotApplicable('reply_check.json or the reply check engine could '
                            'not be read here')
    pats = (rule[0].get('require_reason_on_gap_line') or {}) if rule else {}
    gap, reason = pats.get('if_matches'), pats.get('must_match_on_line')
    if not (gap and reason and hasattr(_rc, 'unexplained_gaps')):
        raise NotApplicable('no gap-names-its-reason rule is declared here')
    out = []
    for f in ctx.changed_matching(r'^todo/todo-[^/]+\.md$'):
        old = set((ctx.read_base(f) or '').splitlines())
        added = '\n'.join(l for l in ctx.read(f).splitlines() if l not in old)
        for line in _rc.unexplained_gaps(added, gap, reason):
            out.append(Finding(f, f'"{line[:120]}" leaves work undone and names '
                                  f'nothing blocking it: do it now, or say on that '
                                  f'line what blocks it'))
    return out


@check('todo-gotcha-stale-reference', 'tree',
       'nothing in the tracked tree cites an open item or a gotcha the way '
       'the pre-2026-09-16 format did -- a `TODO.md#slug` link, a bare '
       '`#gN` anchor with no file, an "item N" phrase, or TODO.md itself '
       'growing a new old-format bullet',
       'a reference this pattern set does not recognise -- a paraphrase '
       'with no link at all, or a slug guessed rather than copied, reads '
       'as clean prose to a regex and is exactly the kind of drift a '
       'person re-reading the migration would still have to catch by eye',
       practice_backed=False)
def _todo_gotcha_stale_reference(ctx):
    tracked = _git('ls-files', '*.md', '*.py').stdout.split()
    mirrored = _mirrored(ctx.root)
    out = []
    for rel in sorted(tracked):
        if rel in STALE_TODO_REF_EXEMPT_FILES or _is_harness_file(rel) \
                or rel.startswith(mirrored):
            continue
        text = ctx.read(rel)
        if not text:
            continue
        checks = [
            (TODO_STALE_LINK_RE, 'links to TODO.md by anchor -- TODO.md is a '
             'redirect stub since the migration; repoint it into todo/'),
            (ITEM_N_PHRASE_RE, 'cites an open item by number ("item N") -- '
             'numbers shifted before the migration and mean nothing after '
             'it; cite the item\'s slug'),
        ]
        if rel not in BARE_GOTCHA_ANCHOR_EXEMPT_FILES:
            checks.append(
                (BARE_GOTCHA_ANCHOR_RE, 'links to a bare `#gN` anchor with no '
                 'file -- link the trap\'s own gotchas/*.md '
                 'file instead'))
        for pat, label in checks:
            for m in pat.finditer(text):
                line_no = text.count('\n', 0, m.start()) + 1
                out.append(Finding(f'{rel}:{line_no}', f'{m.group(0)!r} {label}'))
        if rel == 'TODO.md' and TODO_STUB_HEADING_RE.match(text):
            for m in TODO_OLD_ITEM_BULLET_RE.finditer(text):
                line_no = text.count('\n', 0, m.start()) + 1
                out.append(Finding(f'{rel}:{line_no}',
                    'a new item bullet in TODO.md -- TODO.md is a redirect '
                    'stub since the 2026-09-16 migration and takes no new '
                    'items; file it under todo/ instead '
                    '(spec/OPEN_ITEM_AND_GOTCHA_PLAN.md)'))
    return out


@check('manifest-entries-resolve', 'tree',
       'every process/manifest*.json entry (a declined one aside) names a '
       'local_path that exists -- practice_audit.py fails on one that does '
       'not, and the push gate does not run that audit',
       'an entry whose file exists but holds the wrong thing -- that is '
       'practice_audit.py\'s drift and hash comparison, which needs the '
       'upstream tree; this sees only a path that is gone',
       practice_backed=False, selects_on=('*', '*/*', 'process/manifest*.json'))
def _manifest_entries_resolve(ctx):
    # 2026-10-01, from a consumer's Update Vendors: the catalogue sweep
    # deleted process/upstream/tools/ and left the doc-lint entry pointing
    # into it. The update said DONE, every push check passed, and the audit
    # failed. One question for every step that deletes, asked of the result
    # (precedent_vendor_engine.dead_manifest_entries).
    import precedent_vendor_engine as pve
    return [Finding(f'process/{m}', f'entry {name!r} names {rel}, which does not '
                                    f'exist -- restore the file, or drop the '
                                    f'entry if it is gone on purpose')
            for m, name, rel in pve.dead_manifest_entries(ROOT)]


_COPY_DRIFT_SHOWN = 25


@check('vendored-copy-matches-record', 'tree',
       'the vendored catalogue copy (process/upstream/, and each mirror a '
       'process/manifest_*.json records) is still what was recorded when its '
       'commit was recorded: the fingerprint process/manifest.json keeps '
       '(upstream.copy_tree) is compared with the copy as it stands, with no '
       'BestPractice clone. A file the manifest marks diverged or local-only, '
       'or that precedent.json keeps under kept_template_divergences with a '
       'reason, is exempt by name. A manifest written before the fingerprint existed is '
       'reported COULD NOT VERIFY, and the next Update Vendors records one',
       'whether the recorded copy was right in the first place -- Update '
       'Vendors checks that against the upstream commit before it records '
       'the fingerprint, and that needs the clone. It is blind to a drift '
       'committed together with a new fingerprint, since the fingerprint is '
       'the record; and where the recorded tree is not in this clone (a '
       'shallow clone, or a copy changed before its first commit) it can say '
       'the copy changed but not which files',
       practice_backed=False, judges_received=True,
       selects_on=('process/**', 'tools/checkin.py'))
def _vendored_copy_matches_record(ctx):
    # 2026-10-08, a consuming repository: its records named one upstream
    # commit while most of process/upstream/ held other versions, and nothing
    # in the repository could tell without a BestPractice clone to compare
    # with (gotchas/gotcha-2026-10-08-a-vendored-copy-can-claim-a-commit-it-
    # does-not-hold.md). checkin.copy_drift() is the one answer; this says it.
    try:
        import checkin
        drift = checkin.copy_drift(ROOT)
    except Exception as e:                           # practice: fail-gracefully
        raise NotApplicable(f'tools/checkin.py could not be loaded here ({e}), '
                            f'so there is nothing to compare the copy with')
    if not drift:
        raise NotApplicable('no process/manifest*.json here records a vendored '
                            'copy at an upstream commit')
    remedy = ('Run Update Vendors once, from a BestPractice clone with its full '
              'history (python3 ../BestPractice/tools/precedent_update.py '
              '--repo .): it puts back upstream\'s text at the recorded commit, '
              'reports any edit of yours instead of overwriting it, and records '
              'the copy again. To keep a change on purpose, send it upstream, '
              'or record it under precedent.json\'s kept_template_divergences '
              'with a reason')
    out = []
    for manifest, tree, state, detail in drift:
        if state == 'unrecorded':
            out.append(Unverified(manifest, f'records upstream commit '
                                  f'{detail[:12]} but no fingerprint of {tree}/ '
                                  f'(upstream.copy_tree) -- it was written before '
                                  f'the fingerprint existed, so nothing here can '
                                  f'tell whether the copy has changed since. The '
                                  f'next Update Vendors records one (for a shared '
                                  f'set\'s mirror, the next checkin.py --source '
                                  f'record)'))
        elif state == 'unreadable':
            out.append(Unverified(manifest, f'{detail}, so the copy could not be '
                                  f'compared with its recorded fingerprint'))
        elif state == 'unnamed':
            out.append(Finding(manifest, f'{tree}/ has changed since this '
                               f'manifest recorded it (fingerprint '
                               f'{detail[:12]}), and the recorded tree is not '
                               f'in this clone, so the files cannot be named '
                               f'here. {remedy}'))
        elif state == 'drifted':
            for path, how in detail[:_COPY_DRIFT_SHOWN]:
                out.append(Finding(f'{tree}/{path}', f'{how} since {manifest} '
                                   f'recorded the copy'))
            more = len(detail) - _COPY_DRIFT_SHOWN
            out.append(Finding(manifest, f'{len(detail)} file(s) in {tree}/ '
                               f'differ from the copy it recorded'
                               + (f' ({more} more not listed above)' if more > 0
                                  else '')
                               + f'. The copy is meant to be what the recorded '
                               f'upstream commit gives, plus the local edits '
                               f'Update Vendors kept. {remedy}'))
    return out


OPEN_ITEM_FILE_RE = re.compile(r'(?:^|/)(todo|gotcha)-\d{4}-\d{2}-\d{2}-[^/]*\.md$')



@check('upstream-bug-stops-here', 'tree',
       'every file this repository received from upstream -- an engine file '
       'or hook tools/ENGINE_MANIFEST.json records, a shipped file, adapter or '
       'materialized check MANIFEST.json records -- is what was delivered, or '
       'carries its answer under "upstream_edits" in precedent.json: '
       '"owed-upstream" with the link that carries the fix up, or '
       '"local-need" with how the need is met and the person\'s quoted, '
       'dated approval. An answer for a file that matches again is stale',
       'whether a fix belongs upstream: it can tell a file changed, never '
       'which answer is right -- the recorded answer is a session\'s or the '
       'person\'s. A file no delivery record names is this repository\'s own '
       'and is not judged; neither is the vendored catalogue under '
       'process/upstream/, which vendored-copy-matches-record compares',
       judges_received=True,
       selects_on=('MANIFEST.json', 'tools/ENGINE_MANIFEST.json',
                   'precedent.json', '.claude/hooks/**'))
def _upstream_bug_stops_here(ctx):
    # 2026-10-17 (Morgan, "Act"): the rule had no check, so a session read it
    # and edited a shipped copy anyway; the next sync put upstream's copy
    # back, often over a different fix made upstream for the same problem.
    # tools/upstream_edits.py is the one answer; the edit-time hook
    # (tools/precedent-paths.sh) asks the same question before the edit.
    try:
        import upstream_edits
    except Exception as e:                           # practice: fail-gracefully
        raise NotApplicable(f'tools/upstream_edits.py could not be loaded '
                            f'here ({e})')
    if not upstream_edits.owned(ROOT):
        raise NotApplicable('no delivery record here (tools/ENGINE_MANIFEST.json '
                            'or MANIFEST.json) names a file received from '
                            'upstream -- the expected state in a repository '
                            'that is itself upstream')
    return upstream_edits.findings(ROOT)

@check('exported-files-received', 'tree',
       'a test or check a declared source ships that this repository never '
       'received, because no practice in force here claims it -- recorded by '
       'the sync in MANIFEST.json under "not_received"',
       'whether the file should reach this repository: the fix is at the '
       'source (a checked_by, or a `practice: SLUG` line in the test\'s '
       'header), never here. Files the sync was never told about, and a '
       'repository with no MANIFEST.json, are not judged',
       practice_backed=False,
       selects_on=('MANIFEST.json',))
def _exported_files_received(ctx):
    # 2026-10-31 (Morgan, strength: decided): a consuming repository's push
    # check printed "no practice in force here claims these, not vendored"
    # for two of a shared set's tests, and passed. Every file a source is
    # meant to copy in is checked as copied in; the sync records what it
    # left behind (precedent_materialize.NOT_RECEIVED_KEY) and this fails on it.
    path = ROOT / 'MANIFEST.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise NotApplicable('no MANIFEST.json here: nothing was synced from a source')
    left = data.get('not_received') or []
    return [Finding('MANIFEST.json',
                    f'{item}: shipped by its source, never received here -- no '
                    f'practice in force here claims it. Fix it at the source: '
                    f'name it in the practice\'s checked_by, or add a '
                    f'`practice: SLUG` line to its header naming the practice '
                    f'it tests; then sync again')
            for item in left if isinstance(item, str)]


@check('open-items-outside-todo', 'tree',
       'an open item (todo-<date>-*.md) or gotcha (gotcha-<date>-*.md) '
       'filed anywhere but the repository\'s root todo/ or gotchas/, where '
       'the index, the closing check and every other tool look',
       'an item filed under its own name in the right directory but with '
       'broken frontmatter -- that is the item format\'s own checks; this '
       'sees only where the file sits',
       practice_backed=False,
       selects_on=('*todo-*.md', '*gotcha-*.md', 'tools/todo_migrate.py'))
def _open_items_outside_todo(ctx):
    # 2026-10-01, from a consumer's Update Vendors: `todo_migrate.py --repo
    # docs` wrote 33 items under docs/todo/, and build_todo_index.py and
    # every check read only <repo>/todo -- so for 13 days they were
    # invisible, closed items unrecognised, and nothing said so.
    home = {'todo': 'todo/', 'gotcha': 'gotchas/'}
    mirrored = _mirrored(ctx.root)
    out = []
    for rel in _git('ls-files', '*.md').stdout.split():
        m = OPEN_ITEM_FILE_RE.search(rel)
        if not m or rel.startswith(home[m.group(1)]) or rel.startswith(mirrored) \
                or _received_owner(rel) is not None:
            continue
        text = ctx.read(rel) or ''
        if not (text.startswith('---') and re.search(r'^status:', text, re.M)):
            continue
        out.append(Finding(rel, f'an item outside the root {home[m.group(1)]} -- '
                                f'nothing indexes or closes it here; git mv it '
                                f'into {home[m.group(1)]} and run '
                                f'python3 tools/build_todo_index.py'))
    return out


@check('todo-migrate-available-but-unused', 'tree',
       'a repo that has tools/todo_migrate.py vendored in (source or '
       'consumer engine alike) but has never run it -- TODO.md still '
       'carries real old-format item bullets, no todo/ directory exists, '
       'and the file does not open on the "# TODO has moved" stub heading',
       'a repo that migrated by hand, without ever invoking the tool, '
       'and happens to have written its own todo/ directory and stub '
       'heading the same way this tool would -- indistinguishable from '
       'having run it, and does not need to be told apart, since both '
       'leave the same signals the tool itself checks for',
       practice_backed=True)
def _todo_migrate_available_but_unused(ctx):
    if not (ROOT / 'tools' / 'todo_migrate.py').exists():
        return []
    if not _engine_manifest().get('kind'):
        # BestPractice itself: vendors nothing into itself, so it never
        # resolves a `kind` here at all. A vendored repo of either kind
        # (source or consumer) DOES have its own TODO.md to convert -- see
        # this practice's own Story and precedent_vendor_engine.py's
        # ENGINE_FILES entry for build_todo_index.py/todo_migrate.py.
        return []
    if not (ROOT / 'TODO.md').exists():
        return []
    # At least one migrated ITEM, not the directory alone (2026-09-28). A
    # classic-layout migration rehearsal ran todo_migrate.py, which failed,
    # then build_todo_index.py, which wrote todo/TODO.md and todo/CLOSED.md
    # over an empty directory -- and this check went green with zero items
    # migrated and every old bullet still sitting in TODO.md. An index with
    # nothing to index is not evidence the migration ran.
    if any((ROOT / 'todo').glob('todo-*.md')):
        return []
    text = ctx.read('TODO.md')
    if TODO_STUB_HEADING_RE.match(text):
        return []
    if not TODO_OLD_ITEM_BULLET_RE.search(text):
        # No real old-format bullet in it either -- this is a genuinely
        # fresh install's templates/TODO.md.template (a pointer, never
        # populated), not an old TODO.md nobody migrated. Caught 2026-09-19
        # by verify_harness.py's check_installer_produces_a_clean_install:
        # a fresh install vendors todo_migrate.py same as any consumer, and
        # its template TODO.md has neither the stub heading nor a todo/
        # directory yet either -- the same two signals a genuinely
        # unmigrated repo has, with nothing to migrate. Real old-format
        # content is the one signal that tells them apart.
        return []
    return [Finding('TODO.md',
        'tools/todo_migrate.py is vendored into this repo but TODO.md is '
        'still the old single-file format and no todo/todo-*.md item exists '
        '-- run `python3 tools/todo_migrate.py --source todo.md --apply` then `python3 '
        'tools/build_todo_index.py` (practices/vendor-update-runbook.md)')]


# practice: practice-standing -- a standing is one of three words, says who
# set it, and a Protocol or a Principle was set by someone the source's own
# registry names. The words and the rule are tools/practice_standing.py's;
# this only walks the files.
@check('practice-standing', 'tree',
       'every practice this repository publishes that carries `standing:` '
       'holds protocol, principle or preference, names who set it in '
       '`standing_by:`, and, for a Protocol or a Principle, names someone the '
       'source\'s authority registry lists (CODEOWNERS, approvers.json, '
       'precedent.json maintainers, or an individual set\'s identity.json)',
       'whether the label is RIGHT, and whether the person named really said '
       'so in a message of their own rather than through a relayed summary. '
       'Both live in the conversation. Blind to absence on purpose: no '
       '`standing:` means Protocol, the default.',
       binds_publishers=True,
       selects_on=('practices/*.md', 'tools/practice_standing.py',
                   'approvers.json', 'precedent.json', 'identity.json',
                   'CODEOWNERS', '.github/CODEOWNERS'))
def _practice_standing(ctx):
    try:
        import practice_standing as pst
    except ImportError:
        raise NotApplicable('practice_standing.py is not in this engine')
    pdir = ROOT / 'practices'
    if not pdir.is_dir():
        raise NotApplicable('this repository publishes no practices')
    auth = None
    out = []
    for path in sorted(pdir.glob('*.md')):
        rel = str(path.relative_to(ROOT))
        if _foreign_practice(rel):
            continue
        try:
            fm, _sections = sp._read_practice_file(path)
        except Exception:
            continue                    # a parse failure is another check's
        if not pst.declared(fm) and not pst._raw(fm, 'standing_by'):
            continue
        if auth is None:
            auth = pst.authority(ROOT)
        for p in pst.problems(fm, ROOT, _authority=auth):
            out.append(Finding(rel, p))
    return out


# practice: decision-strength -- the grammar of the strength mark, so that
# "unmarked means unknown" stays a reliable reading. A malformed or invented
# value is the dangerous case: `strength: strong` reads as an endorsement to
# a person skimming and as nothing at all to a session looking for one of
# the two defined words. Absence is never a finding -- an unmarked approval
# is legal on purpose, in every source, forever, because the alternative was
# backfilling a catalogue of approvals by guessing at somebody's state of
# mind months after the fact.
STRENGTH_VALUES = ('decided', 'assented')
STRENGTH_FM_RE = re.compile(r'^strength:[ \t]*(?P<value>.*?)[ \t]*$', re.M)
STRENGTH_PROSE_RE = re.compile(
    r'^[ \t]*\*\*Strength:\*\*[ \t]*'
    r'(?P<value>[^\s(]*)[ \t]*'
    r'(?:\((?P<stamp>[^)]*)\))?', re.M)
# Mirrors the practice's own applies_to, as a literal for the same reason
# DISPOSITION_FILE_GLOBS is one.
STRENGTH_FILE_GLOBS = ('practices/*.md', 'local/practices/*.md', 'decisions/*.md')
# Who approved the thing. A strength with no approver names a firmness
# belonging to nobody, which is the silence this practice replaces.
STRENGTH_APPROVER_KEYS = ('approved_by', 'decided_by')


def _names_an_approver(block):
    """True if this frontmatter records a real person (or body) as having
    approved the thing, rather than an empty or null placeholder."""
    for key in STRENGTH_APPROVER_KEYS:
        m = re.search(r'^%s:[ \t]*(.*?)[ \t]*$' % key, block, re.M)
        if m and m.group(1).strip().strip('"\'') not in ('', 'null', '~'):
            return True
    return False


@check('decision-strength', 'tree',
       'every `strength:` in a practice file or a decision record holds one '
       'of the two defined words, and the file it sits in also records who '
       'approved the thing; and every `**Strength:` line in prose records '
       'the date it was set and who set it',
       'whether the word is the RIGHT one, which is the whole substance of '
       'the practice. Nothing mechanical can read the conversation an '
       'approval happened in, so a session that writes `decided` over a '
       'shrug passes this cleanly. It is also deliberately blind to '
       'ABSENCE: an unmarked approval is a defined state (unknown), so '
       'silence is never reported here -- which means this check cannot '
       'tell a catalogue that considered the question from one that has '
       'never heard of it.',
       # Reads `strength:` out of practice files, which a source set has and
       # every consumer of it receives.
       # Audit: spec/PUBLISHER_GATE_AUDIT.md.
       binds_publishers=True)
def _decision_strength(ctx):
    files = []
    for glob in STRENGTH_FILE_GLOBS:
        for path in sorted(ROOT.glob(glob)):
            rel = path.relative_to(ROOT).as_posix()
            if rel not in files and not _foreign_practice(rel):
                files.append(rel)
    if not files:
        raise NotApplicable('this repository has no practice files or '
                            'decision records to check')

    out = []
    for rel in sorted(files):
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError) as e:
            out.append(Finding(rel, f'could not be read ({e})'))
            continue

        fm = _FRONTMATTER_RE.match(text)
        block = fm.group(1) if fm else ''
        marks = list(STRENGTH_FM_RE.finditer(block))
        if len(marks) > 1:
            out.append(Finding(rel, f'carries {len(marks)} `strength:` keys -- '
                                    f'an approval has one firmness'))
        for m in marks:
            value = m.group('value').strip().strip('"\'')
            where = f'{rel}:{block.count(chr(10), 0, m.start()) + 2}'
            if value in ('', 'null', '~'):
                # Written out as empty rather than omitted. That is the
                # unknown state said aloud, which is allowed and sometimes
                # clearer than absence -- but it carries no claim, so the
                # approver requirement below does not apply to it.
                continue
            if value not in STRENGTH_VALUES:
                out.append(Finding(where, f'strength {value!r} is not one of '
                                          f'{", ".join(STRENGTH_VALUES)}'))
                continue
            if not _names_an_approver(block):
                out.append(Finding(where,
                                   f'records strength {value!r} but names '
                                   f'nobody in '
                                   f'{" or ".join(STRENGTH_APPROVER_KEYS)} -- '
                                   f'a firmness belonging to no one'))

        body = text[fm.end():] if fm else text
        offset = fm.end() if fm else 0
        for m in STRENGTH_PROSE_RE.finditer(body):
            line_no = text.count('\n', 0, offset + m.start()) + 1
            where = f'{rel}:{line_no}'
            value, stamp = m.group('value'), m.group('stamp')
            if value not in STRENGTH_VALUES:
                out.append(Finding(where, f'strength {value!r} is not one of '
                                          f'{", ".join(STRENGTH_VALUES)}'))
                continue
            if stamp is None:
                out.append(Finding(where, f'{value!r} carries no '
                                          f'"(YYYY-MM-DD, who)"'))
                continue
            if not DISPOSITION_STAMP_RE.match(stamp.strip()):
                out.append(Finding(where, f'{value!r} stamp {stamp.strip()!r} '
                                          f'is not "YYYY-MM-DD, who"'))
    return sorted(out, key=lambda f: f.where)


# --- a dated list runs forward (practice: dated-list-runs-forward) ---------

# The opt-in mark. A dated list is checked only where somebody put this
# directly above the first entry -- see that practice's Rule for why
# guessing which dated lists are date-ordered would fire on correct work.
DATED_LIST_MARK = '<!--dated-list-->'
DATED_LIST_FILE_GLOBS = ('practices/*.md', 'local/practices/*.md',
                         'decisions/*.md')
# The entry's OWN date: the first YYYY-MM-DD inside its leading bold run.
# Deliberately not "the first date anywhere in the entry" -- that is the bug
# this practice exists for. very-deep-check's own history had an entry whose
# body ran on into a clause carrying a later date than the change the entry
# recorded, and keying on it filed that entry a day late.
DATED_LIST_LEAD_RE = re.compile(r'^-\s+\*\*(?P<lead>.+?)\*\*', re.S)
DATED_LIST_DATE_RE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')


def _dated_list_blocks(text):
    """-> [(mark_line_no, [(line_no, entry_text), ...]), ...]

    An entry is a `- ` bullet plus any continuation lines under it, so a
    wrapped entry is one entry rather than several. The block ends at the
    first line that is neither.
    """
    lines = text.splitlines()
    blocks = []
    fenced = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith('```'):
            fenced = not fenced
            continue
        # Column 0 and outside a fence, both deliberately. A mark shown as an
        # EXAMPLE sits in an indented or fenced code block, and the first run
        # of this check flagged its own practice file's example as a mark with
        # no list under it (practice: checkable-gets-checked -- a check that
        # fires on correct work teaches the next session to ignore the gate).
        if fenced or line != DATED_LIST_MARK:
            continue
        entries, j = [], i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        while j < len(lines):
            s = lines[j]
            if s.startswith('- '):
                entries.append([j + 1, s])
            elif entries and (s.startswith(('  ', '\t')) or not s.strip()):
                entries[-1][1] += '\n' + s
            else:
                break
            j += 1
        blocks.append((i + 1, [(n, e) for n, e in entries]))
    return blocks


def _dated_list_entry_date(entry):
    """-> the entry's own date, or None. Reads the leading bold run only."""
    m = DATED_LIST_LEAD_RE.match(entry.strip())
    if not m:
        return None
    d = DATED_LIST_DATE_RE.search(m.group('lead'))
    return d.group(1) if d else None


@check('dated-list-runs-forward', 'tree',
       'every list marked `<!--dated-list-->` runs oldest first, and no '
       'entry after the first dated one is missing a date of its own',
       'whether a date is the RIGHT one, and every list nobody marked. '
       'Nothing mechanical can read the conversation an entry records, so '
       'an entry dated plausibly and wrongly passes cleanly; and the mark '
       'is opt-in, so a dated list somebody forgot to mark is not checked '
       'at all. That is the deliberate cost of never firing on a list that '
       'is correctly ordered by something other than date.',
       # Reads practice files, which a source set has and every consumer of
       # it receives.
       binds_publishers=True)
def _dated_list_runs_forward(ctx):
    files = []
    for glob in DATED_LIST_FILE_GLOBS:
        for path in sorted(ROOT.glob(glob)):
            rel = path.relative_to(ROOT).as_posix()
            if rel not in files and not _foreign_practice(rel):
                files.append(rel)
    if not files:
        raise NotApplicable('this repository has no practice files or '
                            'decision records to check')

    out, marked = [], 0
    for rel in sorted(files):
        try:
            text = (ROOT / rel).read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError) as e:
            out.append(Finding(rel, f'could not be read ({e})'))
            continue
        for mark_line, entries in _dated_list_blocks(text):
            marked += 1
            if not entries:
                out.append(Finding(f'{rel}:{mark_line}',
                                   'carries a `<!--dated-list-->` mark with '
                                   'no list under it'))
                continue
            prev_date = prev_line = None
            for line_no, entry in entries:
                date = _dated_list_entry_date(entry)
                if date is None:
                    # Legal only before the first dated entry -- the state a
                    # list starts in, where there is no date to give.
                    if prev_date is not None:
                        out.append(Finding(
                            f'{rel}:{line_no}',
                            'dated-list entry carries no date of its own. An '
                            'entry dated by pointing at another one ("same '
                            'day", "in the same turn") is unreadable alone '
                            'and repoints when anything moves -- give it a '
                            'real date'))
                    continue
                if prev_date is not None and date < prev_date:
                    out.append(Finding(
                        f'{rel}:{line_no}',
                        f'dated list runs backwards here: {date} follows '
                        f'{prev_date} (line {prev_line}). A new entry is '
                        f'appended at the BOTTOM'))
                prev_date, prev_line = date, line_no
    if not marked:
        raise NotApplicable('no `<!--dated-list-->` mark in this tree, so no '
                            'list has opted in to being checked')
    return sorted(out, key=lambda f: f.where)


# --------------------------------------------------------------------------
# Runner
# --------------------------------------------------------------------------

def load_exemptions():
    """{slug: reason} for the practices this repo declared `not_binding`
    and that may actually be exempted, plus the slugs whose exemption is
    REFUSED because the practice is `severity: blocking`.

    WHY THIS EXISTS, and what was broken without it (2026-09-10).
    precedent_resolve.load_not_binding()'s own docstring describes the
    mechanism exactly -- "whether a rule binds is a property of the PAIR,
    not of the rule: `commit-author` binds a repo one person authors alone
    and not one with many contributors" -- and this module read that list
    in exactly ONE place, `_unreachable_practices`, where it only ever
    suppressed a REACHABILITY finding. `main()` built its slug list from
    `sorted(CHECKS)` and never consulted it at all, so declaring
    `{"slug": "commit-author", "reason": "..."}` in a consuming repo's
    precedent.json changed nothing about the run: the practice was still
    checked, still violated, still counted, still exit 1. There was NO WAY
    for a consuming repo to declare a practice non-binding and get a clean
    check, and a real install ended on two permanent violations it had
    written reasoned exemptions for. The 17 entries in
    templates/document-project/precedent.json were, for check
    purposes, decorative.

    EXEMPTED IS ITS OWN STATUS, never silence. Dropping these slugs from
    the run would trade one problem for a worse one -- an exemption that
    leaves no trace in the output is how a rule gets switched off and
    forgotten. They are reported by name, with their recorded reasons, and
    counted in their own summary category.

    `severity: blocking` may not be exempted, the same rule
    _unreachable_practices already applies, for the same reason: a
    blocking practice is exactly the one no downstream declaration is
    allowed to switch off. A refused exemption runs normally here; the
    reachability check is what reports the refusal itself as a finding, so
    it is stated once rather than twice."""
    try:
        import precedent_resolve as pr
        not_binding = pr.load_not_binding(ROOT)
    except Exception as e:                                   # noqa: BLE001
        # A malformed list exempts NOTHING -- every check runs. Loud, not
        # silently permissive: an exemption mechanism that swallows its own
        # bad entries is a way to opt out of a rule by typo.
        # _unreachable_practices reports the malformed file itself.
        print(f'precedent_check note: `not_binding` could not be read '
              f'({e}), so no check is exempted this run.', file=sys.stderr)
        return {}, {}

    exempt, refused = {}, {}
    for slug, reason in sorted(not_binding.items()):
        path = _practice_file(slug)
        severity = 'default'
        if path is not None:
            try:
                fm, _sections = sp._read_practice_file(path)
                severity = (fm.get('severity') or 'default').strip('" ')
            except Exception:                                # noqa: BLE001
                severity = 'default'
        if severity == 'blocking':
            refused[slug] = reason
        else:
            exempt[slug] = reason
    return exempt, refused


# code-cites-practice: session-load-budget -- what a session loads, and how
# a part is measured, are session_load_trend's (SURFACES, as_measured,
# approx_tokens, total_tokens): the session check's row and Update Vendors'
# close read the same functions, so the three can never disagree about a
# total (practice: engine-plus-host-shims; 2026-10-30, a third copy here).
# A copy of this file with no session_load_trend.py beside it (a fixture,
# a hand-copied engine) still loads; the check says it cannot run there.
try:
    import session_load_trend as _slt  # noqa: E402
except ImportError:                                           # noqa: BLE001
    _slt = None
SESSION_LOAD_SURFACES = _slt.SURFACES if _slt else ()
_as_measured = _slt.as_measured if _slt else (lambda rel, text: text)

# --- duplicated always-loaded text (practice: session-load-budget) ---------
#
# The FIRST of that practice's three reduction moves is "delete what is
# duplicated somewhere the session already reads -- and check that it really
# is, word for word, rather than assuming". Two passes over this repo's own
# instructions file found 903 tokens of exactly that by hand: eight standing
# commands whose coining stories sat in full in their own practice files'
# `## Story`, and three convention bullets restating practices the loader
# already carries. Nothing detected either. It is the cheapest reduction
# available -- the text is provably reachable, so removing it loses a session
# nothing -- and it was the one nobody could find without reading everything.
#
# WHAT IS DELIBERATELY NOT SCANNED: the generated loader block. It is a copy
# of practice text ON PURPOSE, which is the whole design, so reporting it
# would be reporting the mechanism working. Every generated block, in either
# marker style, is cut before the scan (tools/generated_blocks.py).
_DUP_SHINGLE = 12
_DUP_MIN_RUN = 3


def _dup_words(text):
    """-> normalized words. Markup differs between a practice file and the
    prose quoting it -- backticks, link syntax, bolding, line wrapping -- and
    comparing raw text finds nothing. Compare what a reader would hear."""
    # `[^)\n]`: a destination never spans lines, and this runs over whole
    # files, where `[^)]` can swallow text up to a ")" paragraphs away.
    text = re.sub(r'\[([^\]]*)\]\([^)\n]*\)', r'\1', text)
    text = re.sub(r'[`*_#>|]', ' ', text)
    return re.findall(r"[a-z0-9']+", text.lower())


def _dup_shingles(words, n=_DUP_SHINGLE):
    return [' '.join(words[i:i + n]) for i in range(len(words) - n + 1)]


def _strip_generated(text):
    return generated_blocks.blank(text)


def _practice_corpus(root):
    """-> {shingle: practice path} for every practice file's prose.

    Built from the catalogue a session can reach on demand: if a sentence is
    here, the standing instruction and the occasion index already route to it,
    so an always-loaded file repeating it is paying twice for one sentence.
    """
    corpus = {}
    d = root / 'practices'
    if not d.is_dir():
        return corpus
    for f in sorted(d.glob('*.md')):
        try:
            body = f.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        body = re.sub(r'(?s)\A---.*?\n---\n', '', body)   # front matter
        rel = f'practices/{f.name}'
        for sh in _dup_shingles(_dup_words(body)):
            corpus.setdefault(sh, rel)
    return corpus


def duplicated_resident_text(root, text, corpus=None):
    """-> [(where, quote, words)] for runs of `text` already in the catalogue.

    A RUN, never a single shingle: any two documents about the same subject
    share a phrase, and reporting those would bury the real finding in noise.
    Three consecutive 12-word shingles is a sentence and a half that exists
    twice, which is the shape worth a person's attention.
    """
    corpus = _practice_corpus(root) if corpus is None else corpus
    if not corpus:
        return []
    words = _dup_words(_strip_generated(text))
    shingles = _dup_shingles(words)
    hits, out, i = [], [], 0
    while i < len(shingles):
        src = corpus.get(shingles[i])
        if src is None:
            i += 1
            continue
        j = i
        while j + 1 < len(shingles) and corpus.get(shingles[j + 1]) == src:
            j += 1
        run = j - i + 1
        if run >= _DUP_MIN_RUN:
            quote = ' '.join(words[i:i + _DUP_SHINGLE + run - 1])
            out.append((src, quote, _DUP_SHINGLE + run - 1))
            i = j + 1
        else:
            i += 1
    return out


# --- budgets in force stay within what the person approved -----------------
#
# WHY (2026-09-29). A session changed how precedent-individual's session-file
# ceiling was COMPUTED, and the number in force went from 5,200 to 6,200 with
# nobody asked; the `ceiling` field did not move. Morgan: "I REALLY DON'T like
# that you raised it without asking me." A first attempt compared registry
# fields with the change's base; it could not see a computed raise, and on a
# direct push or a Promote the base was HEAD itself, so it compared nothing.
#
# So this compares the budgets IN FORCE -- build_views.effective_budgets(),
# which reads each one through the function that enforces it -- with an
# approvals list in the registry, and needs no base: it gives the same answer
# at commit, push, merge, CI and Promote, whoever merged what.
_BUDGET_REGISTRY = 'tools/session_load_budgets.json'
# 'offset' (Morgan, 2026-10-08): a raise paid for by tokens freed elsewhere in
# the same change -- "if we remove a supporting set repo then it's okay to
# allocate its tokens to the new repo". It names what was removed and how
# many tokens that freed, and is never larger than what it freed.
_BUDGET_STRENGTHS = ('decided', 'assented', 'baseline', 'offset',
                     'source-added')


def _declared_source_share(name):
    """-> (declared: bool, share: int|None) for a source this repository's
    precedent.json declares by `name`, its share read from that source's own
    precedent-source.json where its clone is here."""
    try:
        import precedent_resolve as _pr
        for src in _pr.load_config(str(ROOT)):
            if src.get('name') != name:
                continue
            try:
                m = _pr.read_source_manifest(src['path']) or {}
            except Exception:                                # noqa: BLE001
                m = {}
            v = m.get('occasion_share_tokens')
            return True, (v if isinstance(v, int) and not isinstance(v, bool)
                          else None)
    except (Exception, SystemExit):                          # noqa: BLE001
        pass
    return False, None


def _budget_approval_problem(entry):
    """-> why an approved_budgets entry is not a usable approval, or None."""
    if not isinstance(entry, dict) or not isinstance(entry.get('max'), int):
        return 'has no integer "max"'
    who = str(entry.get('approved_by') or '')
    strength = entry.get('strength')
    if strength not in _BUDGET_STRENGTHS:
        return (f'has strength {strength!r}; it must be one of '
                f'{", ".join(_BUDGET_STRENGTHS)}')
    if not _APPROVAL_DATE.search(who):
        return 'has an approved_by with no YYYY-MM-DD date'
    if strength == 'offset':
        freed, was = entry.get('freed'), entry.get('previous_max')
        if not (isinstance(freed, int) and isinstance(was, int)
                and str(entry.get('offset_from') or '').strip()):
            return ('is an offset with no "offset_from" (what was removed), '
                    '"freed" (the tokens that removal freed) and '
                    '"previous_max" (the approved number before it)')
        if entry['max'] - was > freed:
            return (f'raises {was:,} to {entry["max"]:,}, more than the '
                    f'{freed:,} tokens its offset freed -- the rest needs '
                    f'the person\'s own words')
        return None
    if strength == 'source-added':
        # A practice set the person asked to add brings the share its own
        # approvers already capped (occasion_share_tokens, held by this same
        # check in the set). Their request for the set is the approval for
        # that much and no more (Alex, 2026-11-20: "I don't understand why
        # we have that limit. So please raise it. ... Perhaps we need to fix
        # whatever rule is deciding we should have a limit like that.").
        name, share, was = (entry.get('source'), entry.get('share'),
                            entry.get('previous_max'))
        if not (isinstance(share, int) and isinstance(was, int)
                and str(name or '').strip()):
            return ('is source-added with no "source" (the set added), '
                    '"share" (its declared occasion_share_tokens) and '
                    '"previous_max" (the approved number before it)')
        if not _APPROVAL_QUOTE.search(who):
            return ('is source-added but approved_by quotes nobody asking '
                    'for the set')
        declared, actual = _declared_source_share(name)
        if not declared:
            return (f'is source-added for {name!r}, which precedent.json does '
                    f'not declare')
        if actual is not None and share > actual:
            return (f'claims a share of {share:,} for {name!r}, which '
                    f'declares {actual:,}')
        if entry['max'] - was > share:
            return (f'raises {was:,} to {entry["max"]:,}, more than the '
                    f'{share:,} tokens {name!r} brings -- the rest needs the '
                    f"person's own words")
        return None
    if strength != 'baseline' and not _APPROVAL_QUOTE.search(who):
        return ('is marked decided/assented but approved_by quotes nobody\'s '
                'words')
    return None


@check('budget-within-approval', 'tree',
       'every session-load budget in force -- the resident cap, the occasion '
       "cap, this source's occasion_share_tokens, and each surface's ceiling, "
       'target and hard_ceiling, as build_views.effective_budgets() computes '
       'them -- is at or under the "max" the person approved for it in '
       "approved_budgets in tools/session_load_budgets.json, and main's "
       'approvals list has not been removed',
       'whether the approval is genuine: it requires a date and, above a '
       'baseline, quoted words, and cannot tell real words from invented '
       'ones. It sees only the budgets effective_budgets() knows about, so a '
       'new place the engine takes a number from must be added there. A '
       'lowered budget leaves its approval where it was, so lower the "max" '
       'in the same change or a later re-raise to the old value passes.',
       practice_backed=False,
       selects_on=(_BUDGET_REGISTRY, 'precedent-source.json',
                   'precedent.json', 'tools/build_views.py'))
def _budget_within_approval(ctx):
    reg = _session_load_budgets()
    if reg is None:
        raise NotApplicable('this repo has no tools/session_load_budgets.json')
    approved = reg.get('approved_budgets')
    if not isinstance(approved, dict):
        main = _git('show', f'origin/main:{_BUDGET_REGISTRY}')
        try:
            had = main.returncode == 0 and isinstance(
                json.loads(main.stdout).get('approved_budgets'), dict)
        except ValueError:
            had = False
        if had:
            return [Finding(_BUDGET_REGISTRY,
                            'approved_budgets is gone, but origin/main has one. '
                            'Removing the list switches this check off, which '
                            'loosens every budget at once: put it back '
                            '(practice: session-load-budget)')]
        raise NotApplicable(
            'no approved_budgets in tools/session_load_budgets.json, so a '
            'raise here is not checked. Seed it with the values in force as '
            '"strength": "baseline", after checking none of them is a raise '
            'nobody approved (practice: session-load-budget)')
    try:
        import build_views as _bv
        now = _bv.effective_budgets(ROOT)
    except Exception as e:                               # noqa: BLE001
        # practice: fail-gracefully -- a check that cannot read its input
        # says so loudly; it never passes quietly.
        return [Finding(_BUDGET_REGISTRY,
                        f'could not compute the budgets in force ({e}), so '
                        'no raise can be ruled out')]
    out = []
    for key, entry in sorted(approved.items()):
        if key.startswith('_'):
            continue
        bad = _budget_approval_problem(entry)
        if bad:
            out.append(Finding(_BUDGET_REGISTRY,
                               f'approved_budgets["{key}"] {bad}'))
    for key, value in sorted(now.items()):
        entry = approved.get(key)
        if not isinstance(entry, dict) or not isinstance(entry.get('max'), int):
            if not isinstance(entry, dict):
                out.append(Finding(
                    _BUDGET_REGISTRY,
                    f'{key} is {value if value is not None else "uncapped"} '
                    f'in force and has no entry in approved_budgets. A budget '
                    f'nobody approved is the finding: show the person the '
                    f'number and ask, then record their words '
                    f'(practice: session-load-budget)'))
            continue
        if value is None or value > entry['max']:
            shown = 'uncapped' if value is None else f'{value:,}'
            out.append(Finding(
                _BUDGET_REGISTRY,
                f'{key} is {shown} in force, above the {entry["max"]:,} the '
                f'person approved ({entry.get("approved_by")}). Only the '
                f'person raises a budget. Show them the number before and '
                f'after, in their terms, and ask; only with their own words '
                f'for THIS raise, set approved_budgets["{key}"] to '
                f'{{"max": {value if value is not None else "N"}, '
                f'"approved_by": "<Name>, <YYYY-MM-DD>: \\"<their words>\\"", '
                f'"strength": "decided"}}. If the rise is a practice set '
                f'the person asked to add, their request is the approval for '
                f'that set\'s declared share: record "strength": '
                f'"source-added" with "source", "share" and "previous_max" '
                f'and their quoted words asking for it. Otherwise undo the '
                f'change that raised it (practice: session-load-budget)'))
    return out


# --- the session-start file fits its hard ceiling by construction -----------
#
# Morgan, 2026-09-29 (strength: decided): "The target should be 4000 or less
# but at the 4000 level, you get warnings, with every session to bring it
# down, and it doesn't let you commit, it blocks you, if it is above 4400."
# On 2026-09-30 he took the proposal to enforce the 4,400 where the growth is
# made, rather than by refusing every commit in the repo that loads the file
# ("Act! I liked all of A to F", strength: assented): that file is
# rebuilt each session from OTHER repositories, and its measured size moves
# with whichever branch their clones are on. So the hard ceiling is a sum that
# must fit: each carried source's occasion allowance and resident cap -- which
# that source's own build already refuses to exceed -- plus this file's own
# fixed_allowance for its prose. If the sum fits, the file cannot exceed it.
_SESSION_FILE = '.precedent/SESSION_PRACTICES.md'


def _source_resident_cap(path):
    f = pathlib.Path(path) / 'tools' / 'session_load_budgets.json'
    try:
        v = json.loads(f.read_text(encoding='utf-8')).get('resident_block_tokens')
    except (OSError, ValueError, AttributeError):
        return None
    return v if isinstance(v, int) else None


# The checks that hold a session-load size cap. At the quick check
# (--changed-files-only) their findings WARN and do not refuse; the full
# check, at the Debut into staging, refuses them as before. Morgan,
# 2026-09-30, strength: decided: "just have it give the session user a
# warning, including telling the user that it needs to be fixed before it
# can get onto staging; but no change for the rules for staging".
# budget-within-approval is not one of them: raising a budget
# still needs the person's words, on every tier.
SIZE_CAP_CHECKS = frozenset({'loader-within-caps', 'session-load-budget',
                             'session-file-allowances-fit'})


# THE CHECKS A LANDING RUNS ON A CHANGED PRACTICE FILE (2026-10-29). The
# landing tier's quick check ran no practice check at all once they moved
# to the Debut (2026-10-16), so a relative ../gotchas/ link in
# practices/prompt-please.md (5fd34d4b3) passed it with 0 problems while
# --only practice-links-travel reported it, and only a later branch's
# clean-tree baseline caught it on staging. A check marked binds_publishers
# judges the published practice files themselves, so with
# --changed-files-only it judges the changed one: --practice-file-checks
# runs those, in about three seconds. Two are left to the Debut for cost,
# measured on that commit: generated-artifact-provenance (7.4 s) and
# cite-the-incident (3.1 s, a change check reading history).
PRACTICE_FILE_CHECKS_LEFT_TO_DEBUT = frozenset({
    'generated-artifact-provenance', 'cite-the-incident'})


def practice_file_checks():
    """-> the slugs --practice-file-checks runs, in registration order."""
    return [s for s, c in CHECKS.items() if c.get('binds_publishers')
            and s not in PRACTICE_FILE_CHECKS_LEFT_TO_DEBUT]


@check('loader-within-caps', 'tree',
       'the generated loader block is within its caps: the resident block, '
       'the occasion index and this source\'s own occasion share, as '
       '`build_views.py --budgets` measures them',
       'anything outside the loader block -- the whole instructions file is '
       'session-load-budget\'s. At the quick check a finding here warns and '
       'does not refuse (SIZE_CAP_CHECKS); the full check refuses',
       practice_backed=False,
       selects_on=('practices/*.md', 'local/practices/*.md', 'AGENTS.md',
                   _BUDGET_REGISTRY, 'precedent-source.json',
                   'tools/build_views.py'))
def _loader_within_caps(ctx):
    # build_views.py writes an over-cap block with a warning since
    # 2026-09-30, so a branch can still land; this is where the cap
    # is held, at the tier that must hold it.
    if _session_load_total() is not None:
        raise NotApplicable('a session-load total is declared '
                            '(session_load_tokens), so the loader block\'s '
                            'parts are measured, not capped: '
                            'session-load-budget holds the total')
    builder = _tool_path('tools/build_views.py')
    if builder is None:
        raise NotApplicable('tools/build_views.py is absent')
    _n, instructions = _instructions_file()
    if '<!-- BEGIN GENERATED: precedent-loader -->' not in instructions:
        raise NotApplicable('no generated loader block here to measure')
    r = subprocess.run([sys.executable, str(builder), '--repo', str(ROOT),
                        '--budgets', '--agents-only'],
                       cwd=str(ROOT), capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode == 0:
        # A source this repo declares is not on disk (a bare CI checkout has
        # no sibling practice sets): the caps were not measured, which is
        # neither a violation nor a pass (2026-09-30).
        if 'budgets NOT VERIFIED' in out:
            said = next((l.split('NOT VERIFIED', 1)[1].strip(' :')
                         for l in out.splitlines() if 'budgets NOT VERIFIED' in l),
                        '')
            return [Unverified('AGENTS.md', said or 'the loader block\'s caps '
                               'were not measured: a declared source is not '
                               'reachable here')]
        return []
    why = [l for l in out.splitlines() if 'FAIL' in l]
    # A block over its cap is the registry's doing when a change lowers the
    # cap and leaves the block alone: the block's heading carries no figure,
    # so AGENTS.md does not change with the cap, and --changed-files-only
    # would set the finding aside as one in a file the change never touched.
    changed = set(getattr(ctx, 'changed', None) or ())
    about = (_BUDGET_REGISTRY if _BUDGET_REGISTRY in changed
             and 'AGENTS.md' not in changed else None)
    return [Finding('AGENTS.md', (why[-1] if why else
                                  'build_views.py --budgets failed').strip(),
                    path=about)]


@check('session-file-allowances-fit', 'tree',
       'where tools/session_load_budgets.json gives the session-start file a '
       'hard_ceiling, the sources it carries fit under it by their declared '
       'numbers: each one\'s occasion_share_tokens plus its resident cap, plus '
       'the entry\'s fixed_allowance, is at or under the hard_ceiling',
       'the measured size. It proves the parts fit by their allowances, and '
       "each source's own build is what holds the source to them. It needs "
       'the sources on disk; where they are not, it says so and does not pass.',
       practice_backed=False,
       selects_on=(_BUDGET_REGISTRY, 'precedent.json'))
def _session_file_allowances_fit(ctx):
    if _session_load_total() is not None:
        raise NotApplicable('a session-load total is declared '
                            '(session_load_tokens), so the session file\'s '
                            'sources are measured, not held to allowances')
    reg = _session_load_budgets() or {}
    row = (reg.get('surfaces') or {}).get(_SESSION_FILE) or {}
    hard = row.get('hard_ceiling')
    if not isinstance(hard, int):
        raise NotApplicable(f'{_SESSION_FILE} declares no hard_ceiling')
    fixed = row.get('fixed_allowance')
    if not isinstance(fixed, int):
        return [Finding(_BUDGET_REGISTRY,
                        f'{_SESSION_FILE} declares hard_ceiling {hard:,} but no '
                        'fixed_allowance for its own prose, so the sum cannot '
                        'be checked')]
    try:
        import build_views as _bv
        import precedent_resolve as _pr
        _carried, deferred, _notes = _bv.sources_for_tracked_block(
            ROOT, _pr.load_config(str(ROOT)))
    except (Exception, SystemExit) as e:                 # noqa: BLE001
        return [Finding(_BUDGET_REGISTRY,
                        f'could not read the declared sources ({e}), so the '
                        f'{hard:,}-token hard ceiling cannot be shown to hold')]
    total, parts, missing = fixed, [f'fixed_allowance {fixed:,}'], []
    for src in deferred:
        name = src.get('name') or src.get('path')
        try:
            m = _pr.read_source_manifest(src['path']) or {}
        except Exception:                                # noqa: BLE001
            m = {}
        share = m.get('occasion_share_tokens')
        res = _source_resident_cap(src['path'])
        if not isinstance(share, int) or res is None:
            missing.append(f'{name} ({"no occasion_share_tokens" if not isinstance(share, int) else "no resident_block_tokens"})')
            continue
        total += share + res
        parts.append(f'{name} {share:,}+{res:,}')
    if missing:
        return [Finding(_BUDGET_REGISTRY,
                        f'{_SESSION_FILE}: cannot show the {hard:,}-token hard '
                        f'ceiling holds, because these carried sources declare '
                        f'no number for it: {"; ".join(missing)}')]
    if total > hard:
        return [Finding(_BUDGET_REGISTRY,
                        f'{_SESSION_FILE}: its sources\' allowances add up to '
                        f'{total:,} ({" + ".join(parts)}), over its '
                        f'{hard:,}-token hard ceiling. Lower an allowance or a '
                        f'resident cap in the source it belongs to, with the '
                        f'person choosing which (practice: session-load-budget)')]
    return []


def _session_load_budgets():
    """-> the one registry of always-loaded ceilings, or None if absent.

    Read here rather than duplicated: tools/build_views.py and
    tools/very_deep_check.py read the same file for the resident cap and the
    section flag, so no cap is spelled twice (registry-source-of-truth).
    """
    f = ROOT / 'tools' / 'session_load_budgets.json'
    if not f.is_file():
        return None
    try:
        return json.loads(f.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None


def _session_load_total():
    """-> the `session_load_tokens` total this repository declares, or None.
    Declared, it is the one session-load budget that refuses; the parts are
    measured and reported (build_views.TOTAL_KEY says why)."""
    v = (_session_load_budgets() or {}).get('session_load_tokens')
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _charge_brought_share(n):
    """-> (n less the brought sets' share, Finding or None) for the session
    file. The share is measured by rendering the file with and without the
    sets the person brings; it is held to `brought_sets_tokens` in their
    individual set's precedent-source.json. With no such budget the share
    stays charged to the repository, as it was before the budget existed."""
    try:
        import precedent_session_practices as _psp
        # Undeclared: charged to the repository, as before the budget
        # existed, so nobody's check changes until they declare one -- and a
        # rollout need not land the individual set first (charged_to_repo).
        charged, share, names, budget = _psp.charged_to_repo(ROOT, n)
    except Exception:                                         # noqa: BLE001
        return n, None
    rel = '.precedent/SESSION_PRACTICES.md'
    # The individual set's own budget (precedent_session_practices.
    # INDIVIDUAL_BUDGET_KEY), when it declares one.
    try:
        ind, ind_budget = _psp.individual_charge(ROOT)
    except Exception:                                         # noqa: BLE001
        ind, ind_budget = 0, None
    if ind_budget is not None and ind > ind_budget:
        return charged, Finding(rel, (
            f"{ind:,} tokens of it come from this person's individual set, "
            f"over the {ind_budget:,}-token `{_psp.INDIVIDUAL_BUDGET_KEY}` "
            f"budget it declares. Reduce in the individual set, or the person "
            f"raises their own budget"))
    if budget is not None and share > budget:
        return charged, Finding(rel, (
            f"{share:,} tokens of it come from the set(s) this person brings "
            f"({', '.join(names)}), over the {budget:,}-token "
            f"`{_psp.BROUGHT_BUDGET_KEY}` budget in their individual set. "
            f"Reduce in the brought set, or the person raises their own budget"))
    return charged, None


def _change_grew_surface(ctx, rel, n, approx):
    """True when the change in scope is what put `rel` at `n` tokens, so an
    over-ceiling surface is this change's to fix; False when it was already
    that size before the change, or grew from a source the change did not
    touch.

    An over-ceiling surface the change did not grow is not a finding: the
    merge and push gates print it as "OVER by" (session_load_trend.
    headroom_notice), and the person decides between a reduction pass and a
    new ceiling. Blocking every branch on it held a filing record off a
    consumer's trunk for hours on 2026-10-16, when the session-start file
    grew because the universal catalogue added spoken commands -- growth no
    branch there wrote, and the same wall for every other branch too
    (S. Alexander Jacobson, 2026-10-16: "Yes, build the warning change").

    With no change in scope (a sweep of a clean trunk) there is nothing to
    excuse, and the ceiling is reported as before. The session-start file is
    generated and untracked, so no diff of it exists: the change grew it
    when it touched what this repository owns among its inputs --
    precedent.json, or its repo-local practice source. A change to the
    registry itself always owns the result, since it set the ceiling."""
    if getattr(ctx, 'base', None) is None:
        return True
    # A change that edits the registry set the ceiling it now stands against.
    if 'tools/session_load_budgets.json' in (ctx.changed or ()):
        return True
    if rel == '.precedent/SESSION_PRACTICES.md':
        owned = ['precedent.json']
        try:
            import precedent_resolve as _pr
            for s in _pr.load_config(str(ROOT)):
                if s.get('level') != 'repo-local':
                    continue
                p = pathlib.Path(str(s.get('path') or ''))
                p = p if p.is_absolute() else ROOT / p
                try:
                    owned.append(str(p.resolve().relative_to(ROOT.resolve())) + '/')
                except ValueError:
                    continue
        except Exception:                           # practice: fail-gracefully
            pass
        return any(f == o or (o.endswith('/') and f.startswith(o))
                   for f in ctx.changed for o in owned)
    try:
        base = ctx.read_base(rel)
    except Exception:                               # practice: fail-gracefully
        base = None
    if base is None:
        return True
    return n > approx(_as_measured(rel, base))


@check('session-load-budget', 'tree',
       'every file a session loads before it works is declared in '
       'tools/session_load_budgets.json and is under its declared ceiling '
       'or, when over it, was not grown by the change in scope (that case '
       'prints at the merge and push gates instead), '
       'a repo that declares ceilings also declares headroom_floor_pct so '
       "the early-warning notice is not silently off, and a change does "
       'not add text the practice catalogue already holds',
       'what any of that text is worth. It measures a surface and compares it '
       "to a number somebody wrote down; whether an entry still earns its "
       'place is the reduction pass the practice asks for, and no script can '
       'make that call. The duplication half finds text repeated close to '
       'VERBATIM and nothing else: the same point made again in fresh words '
       'costs a session exactly as much and is invisible to it. It also sees '
       'only THIS repo -- the sum across every attached source is '
       "very_deep_check.py's SESSION LOAD section.",
       binds_when=('tools/session_load_budgets.json',),
       selects_on=('AGENTS.md', 'CLAUDE.md',
                   'tools/session_load_budgets.json'))
def _session_load_budget(ctx):
    reg = _session_load_budgets()
    if reg is None:
        raise NotApplicable('this repo has no tools/session_load_budgets.json, '
                            'so no ceiling has been declared to check against')
    if _slt is None:
        raise NotApplicable('tools/session_load_trend.py is not beside this '
                            'check, and it is the one measurement of what a '
                            'session loads')
    surfaces = reg.get('surfaces') or {}
    _MISSING = object()
    floor_pct = reg.get('headroom_floor_pct', _MISSING)
    # practice: session-load-budget -- a repo that declares ceilings but never
    # sets this leaves tools/session_load_trend.py's headroom_notice() a
    # silent no-op, so a session hits the ceiling cold instead of getting the
    # early notice the merge/push gates are built to give (checks-carry-a-
    # declared-decline: `false` is a decision and stays quiet; a forgotten
    # key is the finding).
    if surfaces and floor_pct is _MISSING:
        out = [Finding('tools/session_load_budgets.json',
                        'declares surfaces and ceilings but no '
                        'headroom_floor_pct, so the early-warning notice at '
                        'merge/push (tools/session_load_trend.py) is '
                        'silently off -- a session hits the ceiling with no '
                        'warning. Set it (BestPractice declares 5), or set '
                        'it to false to decline on purpose')]
    else:
        out = []
    corpus = None
    approx = _slt.approx_tokens
    total_cap = _session_load_total()
    if total_cap is not None:
        # ONE TOTAL (build_views.TOTAL_KEY): the sum of what a session loads
        # is held to the declared number, and no part has a ceiling of its
        # own, so moving tokens from one part to another never refuses.
        sizes, total = _slt.total_tokens(ROOT)
        grew = any(_change_grew_surface(ctx, rel, n, approx)
                   for rel, n in sizes.items())
        if total > total_cap and grew:
            parts = ' + '.join(f'{rel} {n:,}' for rel, n in sizes.items())
            out.append(Finding(
                'tools/session_load_budgets.json',
                f'a session here loads {total:,} tokens before it works '
                f'({parts}), over the {total_cap:,}-token session_load_tokens '
                f'total. Run the reduction pass on whichever part grew -- '
                f'delete what is duplicated, retire what cannot happen any '
                f'more, move what is live and long behind a path or a gate -- '
                f'rather than raising the total; only the person raises it '
                f'(practice: session-load-budget)'))
    for rel in SESSION_LOAD_SURFACES:
        f = ROOT / rel
        if not f.is_file():
            continue
        text = f.read_text(encoding='utf-8', errors='replace')
        n = approx(_as_measured(rel, text))
        # Under a total no file has a ceiling of its own; only the
        # duplication half below still applies to each one.
        if total_cap is None:
            entry = surfaces.get(rel)
            if entry is None:
                out.append(Finding(rel, f'is loaded into every session '
                                        f'({n:,} tokens) and has no ceiling in '
                                        f'tools/session_load_budgets.json, so '
                                        f'nothing can tell you it grew'))
                continue
            ceiling = entry.get('ceiling')
            if not isinstance(ceiling, int):
                out.append(Finding(rel, 'has a registry entry with no integer '
                                        '"ceiling"'))
                continue
            if rel == '.precedent/SESSION_PRACTICES.md':
                # The sets a person brings are charged to that person's own
                # budget, not to this repository's ceiling (Morgan,
                # 2026-10-03, strength: assented;
                # precedent_session_practices.brought_share).
                n, brought_finding = _charge_brought_share(n)
                if brought_finding:
                    out.append(brought_finding)
            if n > ceiling and _change_grew_surface(ctx, rel, n, approx):
                out.append(Finding(rel, f'{n:,} tokens, every session, over '
                                        f'its declared ceiling of {ceiling:,}. '
                                        f'Run the reduction pass -- delete '
                                        f'what is duplicated, retire what '
                                        f'cannot happen any more, split what '
                                        f'is still live and still long -- '
                                        f'rather than raising the number'))
        # ...and whether this CHANGE added text the catalogue already holds.
        # Scoped to what the change adds, deliberately: reporting every
        # pre-existing overlap would fail forever on day one and get switched
        # off, which is the same reasoning acronyms-glossary is built on.
        # Silent rather than wrong when there is no base to compare against --
        # a check that cannot see the change has not found the change clean.
        base = None
        try:
            base = ctx.read_base(rel)
        except Exception:
            base = None
        if base is None:
            continue
        if corpus is None:
            corpus = _practice_corpus(ROOT)
        was = {(src, q) for src, q, _n in
               duplicated_resident_text(ROOT, base, corpus)}
        for src, quote, words in duplicated_resident_text(ROOT, text, corpus):
            if (src, quote) in was:
                continue
            out.append(Finding(rel, f'this change adds {words} words that '
                                    f'already sit in {src}, which a session '
                                    f'reaches on demand -- so the sentence is '
                                    f'paid for twice, every session. Link it '
                                    f'or cut it: "{quote[:70]}..."'))
    for rel in surfaces:
        if rel not in SESSION_LOAD_SURFACES:
            out.append(Finding('tools/session_load_budgets.json',
                               f'declares a ceiling for {rel!r}, which this '
                               f'check does not know how to find; add it to '
                               f'SESSION_LOAD_SURFACES or drop the entry'))
    return out


# code-cites-practice: github-api-budget
GITHUB_API_BUDGETS = 'tools/github_api_budgets.json'
_API_URL_RE = re.compile(r'https://api\.github\.com/')


def _api_callers(ctx):
    """-> tracked .py files that both build a GitHub API URL and send it.

    Building the URL is not enough: a test fixture or a harness asserting on a
    recorded response has the string and makes no request. The distinguishing
    mark is a request verb in the same file. A file that has both and is still
    not a caller says so in the registry's `unrouted_callers` -- the check
    cannot tell a fixture URL from a live one by reading, and one that guessed
    would be worse than one that asks for a line.
    """
    r = _git('ls-files', '-z')
    if r.returncode != 0:
        raise NotApplicable('git ls-files failed, so the tools that call the '
                            'API could not be enumerated')
    found = []
    for rel in r.stdout.split('\0'):
        if not rel.endswith('.py') or rel == 'tools/github_budget.py':
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        if _API_URL_RE.search(text) and re.search(
                r"curl|urlopen|opener\.open|requests\.", text):
            found.append(rel)
    return found


@check('github-api-budget', 'tree',
       'every tool that builds a GitHub API URL is routed through '
       'tools/github_budget.py or declared in tools/github_api_budgets.json '
       'with a reason, the registry declares a core floor and a budget per '
       'tool that still exists, and nothing has quietly gone back to reading '
       '/rate_limit',
       'what anything actually spent. It reads declarations, not traffic: a '
       'routed tool whose budget is generous enough to hide a runaway loop '
       'passes here, and the figure that would catch it is the GITHUB API '
       "BUDGET section of very_deep_check.py, printed per run. It also "
       'cannot see the calls that matter most -- the harness-side '
       'mcp__github__* tools spend the same account allowances and no file '
       'in this repo describes them.')
def _github_api_budget(ctx):
    reg_path = ROOT / GITHUB_API_BUDGETS
    callers = _api_callers(ctx)
    if not reg_path.is_file():
        # A repo with no registry AND no caller has nothing to declare, and a
        # check that fired there would be noise in every consumer that never
        # touches GitHub's API. A repo with a caller and no registry is the
        # finding itself -- it is spending an allowance it has not named,
        # which is the state this whole practice was written out of.
        #
        # A caller THIS REPO RECEIVED is not its finding, though. The engine
        # vendors precedent_source_names.py into every consumer, and the
        # registry that declares it is deliberately not vendored (it is the
        # repo's own declaration, like session_load_budgets.json) -- so on
        # 2026-09-14 two by-the-book installs, a fresh one and an update,
        # came back `1 violated` on a tool the adopter had never seen, with a
        # remedy ("copy one from upstream") that produced a second violation
        # about a budget for a tool the consumer does not have. A file in
        # tools/ENGINE_MANIFEST.json was audited where it was written
        # (practice: very-deep-check, pass 2 question 1 -- bucket a finding by
        # who wrote it); what this check owns here is what the repo itself
        # wrote. Practice: github-api-budget.
        vendored = set(_engine_manifest().get('files') or [])
        mirrored = _mirrored(ROOT)
        own = [rel for rel in callers
               if not (rel.startswith('tools/') and rel[len('tools/'):] in vendored)
               and not rel.startswith(mirrored)]
        if not own:
            raise NotApplicable(
                f'this repo has no {GITHUB_API_BUDGETS} and nothing it wrote '
                f'calls the GitHub API'
                + (f' (the vendored engine files that do -- '
                   f'{", ".join(sorted(set(callers) - set(own)))} -- are '
                   f'declared where they were written)' if callers else '')
                + ', so there is no spend to declare')
        return [Finding(rel, f'calls the GitHub API, and this repo has no '
                             f'{GITHUB_API_BUDGETS} declaring what that '
                             f'should cost. Write one naming THIS repo\'s '
                             f'tools -- a "core" floor and a run budget for '
                             f'each caller here (upstream\'s file is the '
                             f'shape, not the content: it budgets tools this '
                             f'repo does not have) -- or declare the tool '
                             f'under "unrouted_callers" with the reason')
                for rel in own]
    try:
        reg = json.loads(reg_path.read_text(encoding='utf-8'))
    except ValueError as e:
        return [Finding(GITHUB_API_BUDGETS, f'is not valid JSON ({e}), so '
                                            f'every floor and budget in it is '
                                            f'unreadable and nothing is '
                                            f'judged against anything')]
    out = []
    floors = {k: v for k, v in (reg.get('floors') or {}).items()
              if not k.startswith('_')}
    if not isinstance(floors.get('core'), (int, float)):
        out.append(Finding(GITHUB_API_BUDGETS,
                           'declares no numeric "core" floor. The core pool is '
                           'the one a session can actually measure, so a '
                           'registry without a floor for it reports numbers '
                           'and judges nothing'))
    budgets = {k: v for k, v in (reg.get('run_budgets') or {}).items()
               if not k.startswith('_')}
    for tool, value in sorted(budgets.items()):
        if not isinstance(value, int):
            out.append(Finding(GITHUB_API_BUDGETS,
                               f'the run budget for {tool} is not a whole '
                               f'number of calls ({value!r})'))
        if not (ROOT / 'tools' / tool).is_file():
            out.append(Finding(GITHUB_API_BUDGETS,
                               f'declares a run budget for tools/{tool}, which '
                               f'does not exist here. A budget for a deleted '
                               f'tool is never compared against anything, and '
                               f'reads as coverage'))
    for name, row in sorted((reg.get('unmeasurable') or {}).items()):
        if name.startswith('_') or not isinstance(row, dict):
            continue
        if not row.get('why'):
            out.append(Finding(GITHUB_API_BUDGETS,
                               f'`{name}` is listed as unmeasurable with no '
                               f'"why". An allowance nobody can measure is '
                               f'worth recording only with the reason beside '
                               f'it'))
        if row.get('limit') is not None and not row.get('published_figure_read'):
            out.append(Finding(GITHUB_API_BUDGETS,
                               f'`{name}` carries a published limit with no '
                               f'"published_figure_read" date. A figure about '
                               f'the outside world carries the date it was '
                               f'read (practice: volatile-rules-carry-dates)'))

    declared = {k for k, v in (reg.get('unrouted_callers') or {}).items()
                if not k.startswith('_') and v}
    for rel in callers:
        text = (ROOT / rel).read_text(encoding='utf-8', errors='replace')
        # A key ending in "/" declares a folder: the harness's area files,
        # tools/harness/, one entry for every file of them (2026-10-31).
        if 'import github_budget' in text or rel in declared or any(
                k.endswith('/') and rel.startswith(k) for k in declared):
            continue
        out.append(Finding(rel, 'calls the GitHub API directly. Route it '
                                'through tools/github_budget.py so its calls '
                                'are counted and cached, or declare it in '
                                f'{GITHUB_API_BUDGETS} under '
                                '"unrouted_callers" with the reason it cannot '
                                'be. An uncounted caller is exactly what makes '
                                '"what is spending our allowance" unanswerable'))

    if (ROOT / 'tools' / 'github_budget.py').is_file():
        gb = (ROOT / 'tools' / 'github_budget.py').read_text(encoding='utf-8')
        # Everything after the module docstring: the docstring's whole job is
        # to explain why /rate_limit is not used, so finding the word there is
        # the rule working rather than breaking.
        body = gb.split('"""', 2)[-1]
        # A REQUEST to it, not a mention of it. This module's own prose names
        # the endpoint constantly -- explaining why it is not used is half of
        # what the file is for -- and a check that fired on the word would be
        # unfixable without deleting the explanation.
        if re.search(r"""(?:call|urlopen|get|open)\(\s*['"]/?rate_limit"""
                     r"""|api\.github\.com/rate_limit""", body):
            out.append(Finding('tools/github_budget.py',
                               'requests /rate_limit. Measured 2026-09-14, that '
                               'endpoint answers a pristine window from inside '
                               'a session while the response headers on an '
                               'ordinary call report the truth -- a budget read '
                               'from it is green on the day the account runs '
                               'out'))
    return out


# 1 bucket in NUM_BUCKETS runs each commit -- so a `scope: 'tree'` check
# that isn't directly or indirectly touched this commit is still covered
# within NUM_BUCKETS consecutive commits, guaranteed by the commit count
# rather than left to chance. Not a persisted cursor on purpose: CI's
# checkout is thrown away after every run, so nothing written during a run
# survives to the next one -- the commit count is the one number every
# checkout, CI or local, can derive identically without state to carry.
ROTATION_BUCKETS = 10


def _touched_files():
    """-> sorted list of paths this commit touched (committed diff vs the
    published default branch, staged, and untracked), falling back to the
    WHOLE tracked tree -- never silently narrowing -- when there's no base
    branch to diff against.

    Deliberately NOT tools/parse_check.py's own `changed()`, which does
    exactly this: that module is BestPractice's own tooling and is not in
    precedent_vendor_engine.py's ENGINE_FILES or CONSUMER_ENGINE_FILES, so
    it never travels to a repo this file is vendored into. This file DOES
    travel everywhere (INSTALL.md sec.0), so it carries its own copy of the
    same small logic rather than an import that works here and breaks on
    every consumer -- caught directly: check_installer_produces_a_clean_install
    hit exactly this ModuleNotFoundError against a fresh install fixture,
    2026-09-19."""
    head = _git('symbolic-ref', 'refs/remotes/origin/HEAD')
    base = None
    if head.returncode == 0:
        base = head.stdout.strip().replace('refs/remotes/', '', 1)
    else:
        for cand in ('origin/main', 'origin/master'):
            if _git('rev-parse', '--verify', '--quiet', cand).returncode == 0:
                base = cand
                break
    if base is None:
        return sorted(_ls_files_on_disk())
    out = set()
    for args in (['diff', '--name-only', '--diff-filter=d', f'{base}...HEAD'],
                 ['diff', '--name-only', '--diff-filter=d'],
                 ['diff', '--name-only', '--diff-filter=d', '--cached'],
                 ['ls-files', '--others', '--exclude-standard']):
        r = _git(*args)
        if r.returncode == 0:
            out.update(x for x in r.stdout.split() if x)
    return sorted(out)


# BOOKED KEEPS A TREE CHECK'S FINDING THIS PUSH CAUSED (Morgan, 2026-10-07,
# strength: decided: "Okay, approved. Let's do it ... We can do it your
# way"). A tree check judges how files fit together, so what a change
# breaks can land in a file it never touched: the permanent-pointer hook
# change added .claude/hooks/precedent-hooks.sh and no row for it in
# templates/harness/PARALLELS.md, Booked dropped that finding as outside
# the change, and the Debut into staging found it -- for whichever session
# promoted next. Keeping every tree finding, as first proposed, would also keep
# the repository's standing debt, and refuse an unrelated push over it:
# the 2026-10-07 note in a private consuming repository refused four times
# over files it never touched. So the question is the one the push check
# already asks of a working-branch push (already_landed): did THIS push
# cause it? Today's rules -- this commit's tools/ and practices/ -- are
# laid over the tree the push started from, the same checks run there, and
# a finding that was already there is the repository's, not this push's.
_RULE_PATHS = ('tools', 'practices', 'local/tools', 'local/practices',
               'precedent.json')
_LINE_NO_RE = re.compile(r':\d+(?::\d+)?(?=[:\s]|$)')
_COMMIT_FINDING_RE = re.compile(r'\bcommit [0-9a-f]{7,40}\b')


def _finding_key(f):
    """A finding's text with line numbers taken out, so the same problem
    reads the same before and after a push that moved lines around."""
    return _LINE_NO_RE.sub('', str(f)).strip()


def _findings_in_output(stdout, slug):
    """-> the finding keys `slug` printed in a precedent_check run's output,
    or None when that run could not judge it (skipped, errored).

    An advisory check prints its findings under ADVISORY, never VIOLATION:
    reading only the latter made every advisory finding look new, and "this
    push caused them" named findings no push had touched (2026-10-17). A
    check the earlier tree could not run says nothing about before, so none
    of its findings is held against the push."""
    m = re.search(rf'^(?:VIOLATION|ADVISORY)\s+{re.escape(slug)}(?=\s)', stdout, re.M)
    if m is None and re.search(rf'^(?:SKIPPED|ERRORED)\s+{re.escape(slug)}(?=\s)',
                               stdout, re.M):
        return None
    lines = (stdout[m.end():].split('  the rule:', 1)[0].splitlines()
             if m else [])
    return {_LINE_NO_RE.sub('', l).strip() for l in lines
            if l.startswith('    ') and l.strip()}


def _findings_before(rng, slugs):
    """-> {slug: {finding key} or None} for each check in `slugs`, run with
    this commit's rules on the tree at the start of `rng` (A...B or A..B),
    None for a check that tree could not run; or None when that tree could
    not be laid out."""
    import shutil
    import tempfile
    start = rng.split('...')[0] if '...' in rng else rng.split('..')[0]
    base = _git('merge-base', start, 'HEAD', cwd=ROOT)
    base = base.stdout.strip() if base.returncode == 0 else ''
    if not base:
        return None
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='precedent-before-'))
    wt = tmp / 'tree'
    out = {}
    try:
        if _git('worktree', 'add', '-q', '--detach', str(wt), base,
                cwd=ROOT).returncode != 0:
            return None
        # This commit's rules, by sha: inside the worktree HEAD is the base.
        head = _git('rev-parse', 'HEAD', cwd=ROOT).stdout.strip()
        rules = [r for r in _RULE_PATHS
                 if _git('cat-file', '-e', f'{head}:{r}', cwd=ROOT).returncode == 0]
        if not head or (rules and _git('checkout', head, '--', *rules,
                                       cwd=wt).returncode != 0):
            return None
        here = wt / pathlib.Path(__file__).resolve().relative_to(ROOT)
        for slug in slugs:
            r = subprocess.run([sys.executable, str(here), '--only', slug,
                                '--full-sweep'], cwd=str(wt),
                               capture_output=True, text=True, timeout=300)
            out[slug] = _findings_in_output(r.stdout, slug)
        return out
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    finally:
        _git('worktree', 'remove', '--force', str(wt), cwd=ROOT)
        shutil.rmtree(tmp, ignore_errors=True)
        _git('worktree', 'prune', cwd=ROOT)


def _caused_by_this_push(results, in_change, gone_in_change, rng):
    """-> {slug: {finding key}}: the tree-scope findings outside the change
    that were not there before this push. {} without a range, or when the
    tree before could not be laid out -- then nothing more is kept than
    before this existed, and the full check still judges it."""
    if not rng:
        return {}
    outside = {}
    for slug, status, findings, _why, _uv in results:
        if status != 'VIOLATION' or CHECKS.get(slug, {}).get('scope') != 'tree':
            continue
        for f in findings:
            where = (f.file() if hasattr(f, 'file') else
                     str(getattr(f, 'where', '') or '').split(':', 1)[0])
            # A finding about a commit -- its author, date or trailer -- is
            # the push check's history step's to judge (HISTORY_CHECKS),
            # which reads exactly the commits a push carries.
            if _COMMIT_FINDING_RE.search(str(f)):
                continue
            if where not in in_change and \
                    getattr(f, 'cause', None) not in gone_in_change:
                outside.setdefault(slug, set()).add(_finding_key(f))
    if not outside:
        return {}
    before = _findings_before(rng, sorted(outside))
    if before is None:
        return {}
    return {slug: keys - (before.get(slug) or set())
            for slug, keys in outside.items()
            if before.get(slug, set()) is not None
            and keys - (before.get(slug) or set())}


def _removed_files():
    """-> the paths this commit deleted or renamed away, measured the way
    _touched_files measures what it touched (against the published default
    branch, plus the working tree and index). Empty when git cannot say."""
    head = _git('symbolic-ref', 'refs/remotes/origin/HEAD')
    base = head.stdout.strip().replace('refs/remotes/', '', 1) \
        if head.returncode == 0 else None
    if base is None:
        for cand in ('origin/main', 'origin/master'):
            if _git('rev-parse', '--verify', '--quiet', cand).returncode == 0:
                base = cand
                break
    out = set()
    diffs = [['diff', '--name-status', '--find-renames'],
             ['diff', '--name-status', '--find-renames', '--cached']]
    if base:
        diffs.insert(0, ['diff', '--name-status', '--find-renames', f'{base}...HEAD'])
    for args in diffs:
        r = _git(*args)
        if r.returncode != 0:
            continue
        for line in r.stdout.splitlines():
            parts = line.split('\t')
            if len(parts) >= 2 and parts[0][:1] in ('D', 'R'):
                out.add(parts[1])
    return sorted(out)


def _gone_in_change(ctx):
    """-> the paths the change in scope deleted or renamed away: its range
    when it has one, else what the working tree and index changed against
    HEAD. Empty when git cannot say."""
    if ctx.range:
        diffs = [['diff', '--name-status', '--find-renames', ctx.range]]
    else:
        diffs = [['diff', '--name-status', '--find-renames', 'HEAD']]
    gone = set()
    for args in diffs:
        r = _git(*args)
        if r.returncode != 0:
            continue
        for line in r.stdout.splitlines():
            parts = line.split('\t')
            if len(parts) >= 2 and parts[0][:1] in ('D', 'R'):
                gone.add(parts[1])
    return gone


def _scoped_tree_slugs(tree_slugs, buckets=None):
    """-> the subset of `tree_slugs` (all `scope: 'tree'` CHECKS keys) to
    actually run this invocation, per Morgan's 2026-09-18 direction: don't
    sweep every tree-scope check every time, but never leave one uncovered
    for long. Three tiers, unioned:

      1. DIRECTLY touched -- this commit's diff includes the check's own
         `practices/<slug>.md`.
      2. LIKELY INDIRECTLY touched -- the diff includes a file matching
         one of the practice's own `applies_to` globs (narrower than
         `**`; a practice whose only glob is `**` can never be "indirectly"
         matched by a specific file, so it always falls to tier 3).
      3. A ROTATING slice of whatever's left, keyed by `git rev-list
         --count HEAD` mod ROTATION_BUCKETS -- deterministic, not random,
         so ROTATION_BUCKETS consecutive commits cover the whole remaining
         set exactly once each, not "probably."

    `buckets` is normally left as `None`, which selects the single current
    bucket (`commit_count % ROTATION_BUCKETS`) exactly as before. Passing
    an explicit set of bucket indices instead selects the UNION of those
    buckets' slices -- the knob `_run_with_coverage_retry` turns when the
    single current bucket comes back covering nothing (see its docstring
    for why a single bucket can do that on a small catalogue).

    Retired/deduplicated practices are never scheduled at all (tier 3
    would otherwise round-robin dead checks). A slug with no resolvable
    practices/<slug>.md here (this repo doesn't carry that practice) is
    passed through unfiltered -- run()'s own gate reports the ordinary
    SKIPPED reason for it, cheaply, before this scoping would matter."""
    import build_views as _bv
    import precedent_paths as pp

    touched_set = set(_touched_files())

    active = []
    globs_by_slug = {}
    for slug in tree_slugs:
        # A check's OWN declared paths, which exist whether or not it has a
        # practice file -- the only tier-2 route open to an engine-property
        # check (see check()'s `selects_on` docstring for the 2026-09-22
        # incident this closes). Collected before the practice file is even
        # looked for, so the `p is None` path below keeps them.
        declared = [g for g in (CHECKS.get(slug, {}).get('selects_on') or ())
                    if g != '**']
        p = _practice_file(slug)
        if p is None:
            active.append(slug)
            if declared:
                globs_by_slug[slug] = declared
            continue
        try:
            fm, _sections = sp._read_practice_file(p)
        except sp.PracticeFileError:
            active.append(slug)
            if declared:
                globs_by_slug[slug] = declared
            continue
        if not _bv.is_in_force(fm):
            continue
        active.append(slug)
        globs_by_slug[slug] = declared + [
            g for g in pp._globs(fm.get('applies_to', '[]')) if g != '**']

    directly = {s for s in active if f'practices/{s}.md' in touched_set}
    # A change that deletes or renames a file selects every check that
    # declares it judges what a removal leaves behind (check()'s
    # `selects_on_removal`).
    if _removed_files():
        directly |= {s for s in active
                     if CHECKS.get(s, {}).get('selects_on_removal')}
    indirectly = {s for s in active if s not in directly
                  and any(pp.path_matches(t, g)
                          for g in globs_by_slug.get(s, ())
                          for t in touched_set)}
    remaining = sorted(set(active) - directly - indirectly)

    if remaining:
        if buckets is None:
            commit_count = int(_git('rev-list', '--count', 'HEAD').stdout.strip() or 0)
            buckets = {commit_count % ROTATION_BUCKETS}
        round_robin = {s for i, s in enumerate(remaining)
                       if i % ROTATION_BUCKETS in buckets}
    else:
        round_robin = set()

    return sorted(directly | indirectly | round_robin)


def _run_with_coverage_retry(tree_slugs, other_slugs, ctx, scopes, exempt):
    """-> (slugs, results, scoped_tree, buckets_added) for the default (not
    --only, not --full-sweep/--all) selection path, widening the tree-scope
    rotation slice when the first slice selected turns out to cover nothing.

    Why this exists (practice: cite-the-incident). `_scoped_tree_slugs`'s
    rotation guarantees coverage of the WHOLE tree-scope catalogue across
    ROTATION_BUCKETS commits, but says nothing about any SINGLE commit --
    a repo whose practice catalogue is small relative to the full CHECKS
    registry (a source set, not BestPractice itself, where most checks bind
    a practice the set does not carry) can land on a bucket where every
    slug the rotation slice picked, and every always-run non-tree check
    besides, is inapplicable there. Measured 2026-09-20 against two real
    PRs: precedent-shared-repo-maintenance PR #102 (commit count 253,
    bucket 3) and precedent-shared-writing PR #57 (commit count 146,
    bucket 6) both reported `0 passed` under the plain default selection,
    on commits with real, passing coverage elsewhere in the same
    catalogue -- `--full-sweep` against the identical trees found 19 and 17
    passing checks respectively. Checked out each repo's pre-change `main`
    tip too, with the identical zero-passed result, which rules out either
    PR's own diff as the cause: this is a property of how the rotation
    interacts with a sparse catalogue, not something either PR introduced.

    The CI backstop ("Refuse a run that checked nothing") did exactly its
    job given what it was handed -- it saw a summary line with `0 passed`
    and correctly refused it. The gap is upstream of the backstop, in what
    got selected to run in the first place, so the fix belongs here rather
    than in the backstop's bash (fixing it there would only help that one
    caller; every other caller of this module still gets the false alarm).

    One additional bucket is folded in at a time -- never straight to
    --full-sweep -- so a repo that is genuinely covered by its second
    bucket still only pays for two slices, not the whole tree. If every
    bucket has been folded in and the run STILL reports nothing but SKIPPED
    and EXEMPT, that is no longer an unlucky rotation number; it is a
    catalogue with nothing checkable at all, and main()'s own `0 passed`
    refusal is the correct, loud outcome -- this function must not paper
    over that by looping forever or manufacturing a result."""
    commit_count = int(_git('rev-list', '--count', 'HEAD').stdout.strip() or 0)
    base_bucket = commit_count % ROTATION_BUCKETS
    buckets = {base_bucket}
    while True:
        scoped_tree = _scoped_tree_slugs(tree_slugs, buckets)
        slugs = sorted(set(other_slugs) | set(scoped_tree))
        results = run(slugs, ctx, scopes, exempt=exempt)
        covered = any(r[1] in ('PASS', 'VIOLATION', 'ERROR') for r in results)
        if covered or len(buckets) >= ROTATION_BUCKETS:
            return slugs, results, scoped_tree, len(buckets) - 1
        buckets.add((base_bucket + len(buckets)) % ROTATION_BUCKETS)


def run(slugs, ctx, scopes, exempt=None):
    exempt = exempt or {}
    results = []
    ctx.received_dropped = {}       # per owner; main() prints it as a note
    for slug in slugs:
        c = CHECKS[slug]
        if c['scope'] not in scopes:
            continue
        # Declared non-binding in THIS repo, with a reason. Reported before
        # the check runs, because the point of the declaration is that the
        # pair (this repo, this rule) has no relationship -- running it and
        # then discarding the findings would still cost the run its time
        # and would still be reading a verdict this repo has said is not
        # about it. See load_exemptions() for the whole story.
        if slug in exempt:
            results.append((slug, 'EXEMPT', [], exempt[slug], []))
            continue
        if c.get('skips_in_sets') and _publishes_practices():
            results.append((slug, 'SKIPPED', [],
                            f'a practice set is not the kind of repository '
                            f'this check is about: {c["skips_in_sets"]}', []))
            continue
        # A check whose practice is not in force here has nothing to
        # enforce. This file is vendored verbatim into consuming repos
        # (INSTALL.md §0 step 1), and it registers every check
        # BestPractice itself needs -- including ones for practices only
        # BestPractice has. Before this gate, a brand-new install's very
        # first `precedent_check.py` run reported a VIOLATION for
        # `merge-target-is-beta-branch`, this repo's own temporary
        # repo-local rule about ITS beta branch, which no consumer can
        # act on, satisfy, or even read the Rule of (`rule_of` prints
        # "(no practice file for ...)"). SKIPPED, never PASS: the check
        # did not run, and a skip is not a pass.
        # The one exception: a check that binds a PUBLISHER (see check())
        # runs in a repo that publishes practices, where the practice text
        # is upstream by design rather than absent by accident. Without
        # this, the repositories that PUBLISH the catalogue are the least
        # checked repositories in the system.
        # The other exception: a check the repo opted into by keeping the
        # registry file that carries the rule (see check()'s `binds_when`).
        if (c['practice_backed'] and _practice_file(slug) is None
                and not (c.get('binds_publishers')
                         and _publishes_practices())
                and not any((ROOT / rel).exists()
                            for rel in c.get('binds_when') or ())):
            results.append((slug, 'SKIPPED', [],
                            f'no practices/{slug}.md in this repo, so the '
                            f'practice is not in force here -- this check '
                            f'belongs to a source this repo does not resolve',
                            []))
            continue
        try:
            returned = c['fn'](ctx) or []
            # Partitioned here rather than by each check, so a check reports
            # what it could not resolve by returning an Unverified in the
            # same list and nothing else changes. A PASS means the findings
            # list is empty -- an Unverified is not a finding, and must not
            # make the check red.
            unverified = [f for f in returned if isinstance(f, Unverified)]
            findings = [f for f in returned if not isinstance(f, Unverified)]
            # A finding on a file this repo RECEIVED belongs to the source
            # that wrote it, and that source's own run judges it; an edit
            # here lasts until the next sync. Dropped here, once, for every
            # check, so no check has to remember -- the one that forgot
            # (checks-use-generated-blocks, 2026-09-29) judged a consumer's
            # received check files. A check whose subject IS the received
            # copy opts out with judges_received (see check()).
            if findings and not c.get('judges_received'):
                kept = []
                for f in findings:
                    owner = _received_owner(f.file()
                                            if hasattr(f, 'file') else None)
                    if owner is None:
                        kept.append(f)
                    else:
                        ctx.received_dropped[owner] = \
                            ctx.received_dropped.get(owner, 0) + 1
                findings = kept
            results.append((slug, 'VIOLATION' if findings else 'PASS',
                            findings, None, unverified))
        except NotApplicable as e:
            results.append((slug, 'SKIPPED', [], str(e), []))
        except Exception as e:
            # A check's own bug (a malformed config it didn't validate, an
            # unhandled edge case) must not take the other checks down with
            # it -- a 2026-09-03 deep-check audit found a malformed
            # process/retired_vocabulary.json (a JSON array instead of an
            # object) raised AttributeError straight out of
            # migration-scrubs-vocabulary's check, uncaught here, aborting
            # the whole run before any of the other ~40 checks got a
            # chance to report anything at all -- loud, but a crash, not
            # the isolated refusal this repo's own "refuse loudly, never
            # silently" philosophy calls for. ERROR is its own status,
            # never folded into VIOLATION (a check that could not run
            # found no evidence either way) or SKIPPED (that means the
            # check legitimately does not apply here, not that it broke).
            results.append((slug, 'ERROR', [],
                            f'{type(e).__name__}: {e}', []))
    return results


def stale_exemptions(exempt, scopes=('tree', 'change')):
    """Each `not_binding` entry whose check would now PASS or be SKIPPED
    here without it, as (slug, status, why): an exemption the repository no
    longer needs.

    An exempted check is never run (see run()), so nothing used to notice
    when the reason for an exemption went away. On 2026-11-01 a shared set
    exempted deep-check over a false alarm, with a root_fix naming the
    engine; the engine was fixed the same day, and nothing would have told
    the next Update Vendors session there that the entry could come out --
    it would have stayed, switching the rule off for good. Run on purpose
    (--stale-exemptions, a full sweep, --only, and Update Vendors), never
    on the bare rotation, since it runs checks the repo chose not to pay
    for. A VIOLATION or ERROR means the exemption still does its job, and
    is not reported."""
    out = []
    for slug in sorted(exempt):
        if slug not in CHECKS or CHECKS[slug]['scope'] not in scopes:
            continue
        # The whole tree, as --all: a change-scope check with nothing
        # changed skips, and that says nothing about whether the exemption
        # is needed (headline-capitalization read as stale this way on the
        # same set, on a clean checkout, the first time this ran).
        for r in run([slug], Ctx(whole_tree=True), set(scopes)):
            if r[1] in ('PASS', 'SKIPPED'):
                out.append((slug, r[1], r[3]))
    return out


def print_stale_exemptions(stale):
    for slug, status, why in stale:
        said = 'passes' if status == 'PASS' else f'is skipped ({why})'
        print(f'STALE EXEMPTION  {slug} — declared not-binding in this '
              f"repo's precedent.json, but run without that entry it {said}, "
              f'so the entry is no longer needed: remove it from not_binding.')


SWEEP_FAILED = 'precedent_check --full-sweep'


def record_sweep_result(root, failed_slugs):
    """A full sweep that failed on a committed, clean tree writes that tree
    down where the global pre-push hook reads it (precedent_push_check's
    FAILED_TREES), and a full sweep that passed clears what a sweep wrote.

    2026-10-17: a session rooted above the repositories it worked in -- so
    none of their harness hooks ran -- chained `git push` after a full sweep
    piped into `tail`, twice, and both pushes went out over a failing sweep.
    The global pre-push already refused a tree the push check had failed;
    the sweep wrote nothing there. A pass clears only the sweep's own entry:
    a push-check failure on the same tree is the push check's to clear.
    Never raises."""
    try:
        import precedent_push_check as ppc
        r = subprocess.run(['git', '-C', str(root), 'status', '--porcelain',
                            '--untracked-files=no'],
                           capture_output=True, text=True)
        if r.returncode != 0 or r.stdout.strip():
            return
        tree = subprocess.run(['git', '-C', str(root), 'rev-parse',
                               'HEAD^{tree}'], capture_output=True,
                              text=True).stdout.strip()
        if not tree:
            return
        if failed_slugs:
            ppc.note_failed_tree(root, tree, [f'{SWEEP_FAILED}: '
                                              + ', '.join(failed_slugs)])
            return
        path = ppc.failed_trees_path(root)
        rec = ppc._failed_trees(path).get(tree) if path and path.is_file() else None
        if rec and all(str(f).startswith(SWEEP_FAILED)
                       for f in rec.get('failed') or []):
            ppc.clear_failed_tree(root, tree)
    except Exception:                                        # noqa: BLE001
        pass


def main():
    args = sys.argv[1:]
    flags = {a for a in args if a.startswith('--')}
    # A run from inside a different repo reads THIS repo, silently -- say so
    # (precedent_which_repo.py; gotcha-2026-09-29). Where that repo has its
    # own copy, refuse with no pass/fail line: a pass here would be about
    # this repo, and read as one about that (2026-10-20). `--repo PATH`
    # naming this repo is the deliberate run.
    repo = None
    if '--repo' in args:
        i = args.index('--repo')
        repo = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
    try:
        import precedent_which_repo
        refusal = precedent_which_repo.elsewhere_refusal(
            ROOT, 'precedent_check.py', repo=repo)
        if refusal:
            print(refusal, file=sys.stderr)
            return 2
        if repo is None:
            precedent_which_repo.warn_if_elsewhere(ROOT, 'precedent_check.py')
    except Exception:                                        # noqa: BLE001
        pass
    # Before --list/--explain/--only read CHECKS, so a source-supplied
    # check script is a first-class member of all three.
    register_materialized_checks()
    if '--list' in flags:
        for slug, c in sorted(CHECKS.items()):
            print(f"  {slug:32} [{c['scope']:8}] {c['what']}")
        print(f"\n{len(CHECKS)} practice(s) enforced.")
        return 0
    if '--explain' in flags:
        print(__doc__)
        print('What each check does NOT catch — its limits belong beside it:\n')
        for slug, c in sorted(CHECKS.items()):
            print(f"  {slug}  [{c['scope']}]")
            print(f"    checks:   {c['what']}")
            print(f"    blind to: {c['blind_to']}\n")
        return 0

    if '--stale-exemptions' in flags:
        stale = stale_exemptions(load_exemptions()[0])
        print_stale_exemptions(stale)
        print(f'precedent_check: {len(stale)} stale exemption(s).')
        return 0

    only = None
    if '--practice-file-checks' in flags:
        only = ','.join(practice_file_checks())
    elif '--only' in args:
        # A comma-separated list runs several checks in one process: the
        # landing tier's quick check asks for the checks whose subject is a
        # practice file, and one import is most of each one's cost.
        only = args[args.index('--only') + 1]
        unknown = [s for s in only.split(',') if s not in CHECKS]
        if unknown:
            sys.exit(f'precedent_check FAIL: no check registered for {unknown[0]!r} '
                     f'— run --list.')
    rng = args[args.index('--range') + 1] if '--range' in args else None
    paths = None
    if '--paths' in args:
        paths = [a for a in args[args.index('--paths') + 1:]
                 if not a.startswith('--')]
        missing = [p for p in paths if not (ROOT / p).exists()]
        if missing:
            sys.exit('precedent_check FAIL: path(s) not found under the repo '
                     f'root: {", ".join(missing)} — a path that resolves to '
                     'nothing is a silent no-op, not a pass.')

    scopes = {'turn-end'} if '--turn-end' in flags else {'tree', 'change'}
    if '--turn-end' in flags and '--all' in flags:
        scopes = {'tree', 'change', 'turn-end'}
    ctx = Ctx(paths=paths, rng=rng, whole_tree='--all' in flags)
    tree_scope_note = None
    coverage_note = None
    exempt, refused_exemptions = load_exemptions()
    if only:
        slugs = only.split(',')
        results = run(slugs, ctx, scopes, exempt=exempt)
    else:
        tree_slugs = sorted(s for s in CHECKS if CHECKS[s]['scope'] == 'tree')
        other_slugs = sorted(s for s in CHECKS if CHECKS[s]['scope'] != 'tree')
        # checks-carry-a-declared-decline -- a repo that wants every
        # tree-scope check run every time can always reach that state,
        # on purpose, with a reason to type: --full-sweep, or --all
        # (which already means "treat everything as changed" for ctx).
        if '--base-dependent' in flags:
            slugs = base_dependent_slugs()
            results = run(slugs, ctx, scopes, exempt=exempt)
        elif '--full-sweep' in flags or '--all' in flags:
            slugs = sorted(set(other_slugs) | set(tree_slugs))
            results = run(slugs, ctx, scopes, exempt=exempt)
        else:
            slugs, results, scoped_tree, buckets_added = _run_with_coverage_retry(
                tree_slugs, other_slugs, ctx, scopes, exempt)
            skipped_this_run = sorted(set(tree_slugs) - set(scoped_tree))
            if skipped_this_run:
                tree_scope_note = (
                    f'{len(skipped_this_run)} of {len(tree_slugs)} tree-scope '
                    f'check(s) not run this invocation (not directly or '
                    f'indirectly touched, and not in this commit\'s rotation '
                    f'slice{" (widened -- see the coverage note below)" if buckets_added else ""} '
                    f'-- covered within {ROTATION_BUCKETS} commits): '
                    f'{", ".join(skipped_this_run)}. Run --full-sweep for all '
                    f'of them.')
            if buckets_added:
                coverage_note = (
                    f"this commit's own rotation bucket reported nothing to "
                    f"verify (every check it selected was SKIPPED or EXEMPT), "
                    f"so {buckets_added} additional rotation bucket(s) were "
                    f"pulled in to find real coverage before reporting a "
                    f"result (practice: cite-the-incident -- see "
                    f"_run_with_coverage_retry's docstring for the incident "
                    f"this closes).")

    # --changed-files-only: judge a push by what it brings, never by the
    # repository's standing state (Morgan, 2026-09-27, strength: decided:
    # "let's do it ONLY for files that changed (or were added) in that
    # session ... NOT for every file in the repo"). Every check still runs;
    # a finding is kept only when it names a file in the change -- or, for a
    # tree check, when this push caused it (since 2026-10-07; see
    # _caused_by_this_push). The rest -- and any finding that names no
    # file -- wait for the full check, which
    # a Promote runs on the whole tree.
    outside_change = 0
    caused = {}
    set_aside = {}       # slug -> [file], what --changed-files-only did not judge
    materialized = 0
    if '--changed-files-only' in flags:
        in_change = {c.rstrip('/') for c in ctx.changed}
        # A practice file sync wrote -- any the committed MANIFEST.json names
        # -- is not this change's own writing, even when this change is the
        # update that wrote it. Found 2026-09-28: a consuming repo's Update
        # Vendors failed its quick check on an acronym inside
        # vendor-update-runbook, a file it cannot change. run() now drops
        # findings on another source's files for every check; what is left
        # for this to catch is a materialized copy of the repo's OWN
        # repo-local practice, which is judged where it is authored.
        for c in list(in_change):
            if c.startswith('practices/') and c.endswith('.md') \
                    and _manifest_entry(c) is not None:
                in_change.discard(c)
                materialized += 1
        # A path this change deleted or renamed away is the change's own
        # doing wherever the mention it strands sits, and that is never in
        # the change: the quick check could not see a stranded
        # reference at all, so a consumer's Update Vendors passed Booked and
        # the Debut into staging refused on about 15 files no earlier run
        # had named (2026-09-30). Narrows the rule above, it does not undo
        # it: what the push brings includes what it takes away.
        gone_in_change = _gone_in_change(ctx)
        # A TREE CHECK'S FINDING THIS PUSH CAUSED is kept wherever it lands
        # (Morgan, 2026-10-07, strength: decided -- see
        # _caused_by_this_push). Asked once, of the checks that set
        # something aside, and only with a --range to measure from.
        caused = _caused_by_this_push(results, in_change, gone_in_change, rng)
        kept_results = []
        for slug, status, findings, why, uv in results:
            if status == 'VIOLATION':
                kept = [f for f in findings
                        if (f.file() if hasattr(f, 'file') else
                            str(getattr(f, 'where', '') or '').split(':', 1)[0])
                        in in_change
                        or getattr(f, 'cause', None) in gone_in_change
                        or _finding_key(f) in caused.get(slug, ())]
                outside_change += len(findings) - len(kept)
                for f in findings:
                    if f not in kept:
                        set_aside.setdefault(slug, []).append(
                            (f.file() if hasattr(f, 'file') else None)
                            or str(getattr(f, 'where', '') or '').split(':', 1)[0]
                            or '(no file named)')
                status = 'VIOLATION' if kept else 'PASS'
                findings = kept
            kept_results.append((slug, status, findings, why, uv))
        results = kept_results

    all_violated = [r for r in results if r[1] == 'VIOLATION']
    skipped = [r for r in results if r[1] == 'SKIPPED']
    errored = [r for r in results if r[1] == 'ERROR']
    passed = [r for r in results if r[1] == 'PASS']
    exempted = [r for r in results if r[1] == 'EXEMPT']
    # Orthogonal to the status above -- a check that PASSED can still have
    # looked at something it could not resolve, and that is the common case.
    unverified = [r for r in results if r[4]]

    # advisory=True (see check()'s own docstring) is a per-check, incident-
    # justified exception, not a general severity dial, and each one says
    # whether it is permanent or temporary in its advisory_term
    # (advisory-checks-declare-their-term). Its findings still print in
    # full; they just don't fail the run.
    violated = [r for r in all_violated if not CHECKS[r[0]].get('advisory')]
    advisory = [r for r in all_violated if CHECKS[r[0]].get('advisory')]
    # Size caps warn at the quick check (SIZE_CAP_CHECKS).
    held_for_staging = []
    if '--changed-files-only' in flags:
        held_for_staging = [r for r in violated if r[0] in SIZE_CAP_CHECKS]
        violated = [r for r in violated if r[0] not in SIZE_CAP_CHECKS]

    for slug, _st, findings, _why, _uv in violated:
        print(f'\nVIOLATION  {slug}')
        for f in findings:
            print(f'    {f}')
        print('  the rule:')
        for line in rule_of(slug).splitlines():
            print(f'    {line}')

    for slug, _st, findings, _why, _uv in advisory:
        print(f'\nADVISORY   {slug} — findings below do not fail this run '
              f'(see this check\'s own registration for why)')
        for f in findings:
            print(f'    {f}')
        print('  the rule:')
        for line in rule_of(slug).splitlines():
            print(f'    {line}')

    for slug, _st, findings, _why, _uv in held_for_staging:
        print(f'\nWARNING    {slug} — over a size cap. The quick check '
              f'lets it through; the full check refuses it, so it must be '
              f'brought under the cap before it goes further. Tell the '
              f'person (practice: reduction-pass).')
        for f in findings:
            print(f'    {f}')

    for slug, _st, _f, why, _uv in errored:
        print(f'\nERROR      {slug} — the check itself failed to run: {why}')

    for slug, _st, _f, why, _uv in skipped:
        print(f'SKIPPED    {slug} — {why}')

    # Every run, whether the check passed or not: this is the half of the
    # answer that is missing, and a run that prints it only on failure lets
    # a green summary stand for a verification that did not happen
    # (practice: fail-gracefully, clause 1).
    for slug, _st, _f, _why, uv in unverified:
        print(f'\nCOULD NOT VERIFY  {slug} — checked, and this much could not '
              f'be resolved from this repository:')
        for f in uv:
            print(f'    {f}')

    # Named, with the recorded reason, every run. An exemption that leaves
    # no trace in the output is how a rule gets switched off and forgotten,
    # which is worse than the problem this fixed.
    for slug, _st, _f, why, _uv in exempted:
        print(f'EXEMPT     {slug} — declared not-binding in this repo\'s '
              f'precedent.json: {why}')
    if exempted and (only or '--full-sweep' in flags or '--all' in flags):
        print_stale_exemptions(stale_exemptions(
            {r[0]: r[3] for r in exempted}, scopes))
    for slug, why in sorted(refused_exemptions.items()):
        print(f'\nNOTE       {slug} is declared not-binding here, but it is '
              f'`severity: blocking` — a blocking practice is exactly the one '
              f'a downstream repo may not switch off, so the check ran '
              f'anyway. (Recorded reason: {why})')
    if ctx.scope_reason and any(CHECKS[s]['scope'] == 'change' for s in slugs):
        print(f'note: {ctx.scope_reason}')
    if tree_scope_note:
        print(f'note: {tree_scope_note}')
    if coverage_note:
        print(f'note: {coverage_note}')
    received_dropped = getattr(ctx, 'received_dropped', None) or {}
    if received_dropped:
        owners = ', '.join(f'{n} for {o}' for o, n in sorted(
            received_dropped.items()))
        print(f'note: {sum(received_dropped.values())} finding(s) were on files '
              f'this repository received rather than wrote, and were not judged '
              f'here -- {owners}. Each is that source\'s to fix, where its own '
              f'run judges it; an edit here lasts until the next sync.')

    n_uv = sum(len(r[4]) for r in unverified)
    # The repo this run checked, on the line a reader keeps, when it is not
    # the one they stand in (precedent_which_repo.elsewhere_note).
    try:
        import precedent_which_repo
        where = precedent_which_repo.elsewhere_note(ROOT)
    except Exception:                                        # noqa: BLE001
        where = ''
    print(f'\nprecedent_check: {len(passed)} passed, {len(violated)} violated, '
          f'{len(advisory)} advisory, {len(errored)} errored, {len(skipped)} '
          f'skipped, {len(exempted)} exempted, {n_uv} could not be verified '
          f'(a skip is not a pass, and neither is a could-not-verify; '
          f'advisory findings do not fail the run; an exemption is this repo '
          f'declaring the rule does not bind it, with a reason, in '
          f'precedent.json){where}.')
    if '--changed-files-only' in flags:
        if materialized:
            print(f'note: --changed-files-only: {materialized} changed practice '
                  f'file(s) are materialized from another source (MANIFEST.json '
                  f'names them), so they were not judged as this change\'s '
                  f'writing -- their source judges them.')
        if caused:
            print(f'note: --changed-files-only: '
                  f'{sum(len(v) for v in caused.values())} finding(s) in files '
                  f'this change does not touch were kept, because they were not '
                  f'there before it: this push caused them '
                  f'({", ".join(sorted(caused))}).')
        if outside_change:
            print(f'note: --changed-files-only: {outside_change} finding(s) in '
                  f'files this change does not touch, or naming no file, were '
                  f'not judged here -- the full check judges them.')
            # Named, not only counted (2026-10-07): a rule that just arrived
            # can have standing findings the person has never seen, and the
            # Debut into staging is where they would first refuse. Seeing
            # them here, at Booked, is the warning; the full check still
            # judges them.
            for slug_, files in sorted(set_aside.items()):
                shown = sorted(set(files))
                more = f' (+{len(shown) - 5} more)' if len(shown) > 5 else ''
                print(f'      {slug_}: {", ".join(shown[:5])}{more}')
        if errored:
            # A check that crashed names no file, so it cannot be this
            # change's doing; it is reported and left to the full check.
            print(f'note: --changed-files-only: {len(errored)} check(s) '
                  f'errored and were not held against this change.')
        return 1 if violated else 0
    if ('--full-sweep' in flags and only is None and paths is None
            and '--turn-end' not in flags):
        record_sweep_result(ROOT, sorted({r[0] for r in violated + errored}))
    if violated or errored:
        return 1
    if (skipped or unverified) and '--strict' in flags:
        print('--strict: a check that could not run, and a thing a check '
              'could not resolve, are both failures here.')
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
