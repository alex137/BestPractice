#!/usr/bin/env python3
"""Vendors the minimal source-repo engine (this file, precedent_gate/paths/show.py, split_practices.py, a trimmed routing_scope.json) into an individual or shared set, and keeps it refreshable

precedent_vendor_engine.py — vendors Precedent's engine into a repo that
consumes it, as real tracked files instead of an undocumented hand-copy.
Two KINDS, sharing one mechanism:

  'source'   — an individual or shared practice SET (precedent-individual,
               precedent-team-repo-maintenance, precedent-team-tms). Needs
               ENGINE_FILES: enough to run its own AGENTS.md loader block
               (precedent_show.py's Rule/Detail/Why/Story/Install split,
               build_views.py's `--agents-only` regeneration,
               precedent_paths.py's path-trigger channel, precedent_gate.py's
               closed gate vocabulary), AND enough to resolve the person's
               own individual source, since a practice set is a repository
               somebody works in like any other (precedent_source_
               credentials.py, precedent_source_bootstrap.py). This is the
               original, narrower case this tool closed first — see
               spec/BOOTSTRAP_NEW_SOURCES.md.

  'consumer' — a real four-source CONSUMER repo (universal + team +
               individual + repo-local, a vendored process/upstream/, the
               full precedent_materialize.py/precedent_sync_views.py
               toolchain that resolves all of them into one materialized
               tree). Needs CONSUMER_ENGINE_FILES: everything 'source'
               needs, PLUS those materializing tools — see this repo's own
               engine-plus-host-shims practice ("domain-neutral mechanism
               lives in the vendored tree"). Piloted 2026-09-05 against
               a private consumer repo — INSTALL.md §1 step 12 and §2
               step 6 document the consumer-repo procedure this closes.

THE GAP 'source' CLOSED FIRST. tools/precedent_bootstrap_source.py has only
ever written practice content, config, approvers and the leak-blocklist —
never an engine file. Every individual/shared set that existed before this
tool got its tools/build_views.py, precedent_gate.py, precedent_paths.py,
precedent_show.py and split_practices.py into place by an undocumented,
one-off hand-copy, so none of them could tell a stale copy from a current
one, and precedent-team-tms's copy was simply missing outright.

THE GAP 'consumer' CLOSES. A real consumer's own tools/ needing the same
treatment was named explicitly as future work when 'source' shipped
(the TODO item that named it — since closed and removed — said: "not
piloted... deliberately not folded into the source-repo fix"). A private consumer repo — a real four-source
consumer, not a fixture — had the identical undocumented-hand-copy problem
'source' closed for practice sets: its top-level tools/ held
build_views.py, precedent_gate.py, precedent_paths.py, precedent_show.py,
split_practices.py, precedent_materialize.py, precedent_resolve.py and
precedent_sync_views.py, all copied in by hand at some point in the past
with no manifest, no recorded source commit, and (confirmed 2026-09-05) six
of those eight files had already drifted from BestPractice's current
tools/ — including the --repo-awareness fix (commit 7c8d33d) and the
repo-local `path: "."` safety fix (commit 29148bc's sibling changes to
precedent_resolve.py/precedent_materialize.py), silently missing from the
consumer's copy the whole time.

Distinct from tools/checkin.py, which mirrors a CONSUMER's whole
process/upstream/ tree, deleting anything the tree no longer has, in BOTH
directions (a consumer pulls upstream content AND pushes its own
check-ins back). This engine is one-directional in both kinds —
downstream from BestPractice only, since neither a source set nor a
consumer's own tools/ has engine code of its own to contribute back — and
it sits inside tools/ ALONGSIDE non-vendored, repo-owned files (tools/checks/,
routing_scope.json is vendored but trimmed, a source set's own
build_codeowners.py, a consumer's own light_check.py/
report_automation_issue.py -- and its tools/bootstrap.sh, which since
2026-09-25 is refreshed only while it carries no local edits; see
TEMPLATE_INSTANCES) that a whole-directory mirror-and-delete would
destroy. So this is a NEW, narrower tool, not an extension of checkin.py:
it touches only the files it knows about, by name, per kind.

ENGINE_FILES / CONSUMER_ENGINE_FILES both name this script itself last, on
purpose: it travels WITH the engine it defines, so a future improvement to
the vendoring mechanism itself reaches every already-vendored repo the same
way an improvement to build_views.py does — not a second, undocumented gap
one layer up from the one this tool closes. precedent_sync_views.py is
never in ENGINE_FILES (source) — a source set has no process/upstream/ and
materializes nothing — but it IS in CONSUMER_ENGINE_FILES, where resolving
four sources into one materialized tree is the entire point.
precedent_materialize.py was consumer-only beside it until 2026-10-17; a
set now carries it for its session file's ships and hooks, and its writer
refuses to materialize into a set.

precedent_resolve.py WAS in that consumer-only group until 2026-09-13, on
the reasoning that a source set has "nothing to resolve against more than
one tree". That half was wrong, and it cost a measured failure: a set
resolves nothing, so its generated occasion index carried its own entries
and not one of universal's 94, and a session rooted there worked with every
universal rule silently absent. A set has exactly one other tree to resolve
against — universal's — and resolving it is how those rules reach the
session. So precedent_resolve.py and precedent_session_practices.py are now
in ENGINE_FILES, and the set reads universal out of an UNTRACKED
.precedent/SESSION_PRACTICES.md rather than a committed copy
(spec/SOURCE_SET_PROSE_GAP.md, shape 3, approved 2026-09-13).

WHAT IS DELIBERATELY IN NEITHER LIST: verify_harness.py, its area files
under tools/harness/ (2026-10-31), and split_verify_harness.py, which made
them. They are this repo's own harness for this repo's own engine; a
consumer has nothing for them to verify.

THIS PARAGRAPH USED TO NAME leak_gate.py AND very_deep_check.py TOO, and
that stopped being true on 2026-09-20/21 -- both are vendored now, in
ENGINE_FILES above. The old reasoning was that they "run only from a
BestPractice checkout, against whatever repositories that session can
see", so improving them reached every repo for free. That was accurate
while nobody could run them anywhere else, and it is exactly what made
them unreachable in a consuming repo: a leak gate that only upstream can
run does not guard a downstream tree, and a "Very deep check" a person
says in their own project cannot be carried out.

It is kept here rather than deleted because the incident it records still
teaches: on 2026-09-07 a change to those two tools was written up as
needing a per-set engine refresh, and an item was opened saying the sets
were running stale copies -- of files they had never held. The reasoning
came from cross-source-rollout, a real practice that simply did not apply.
Nobody checked these lists first. CHECK THEM BEFORE COSTING A ROLLOUT, and
note that the answer changed: a claim about this file's contents made from
memory is now wrong in both directions.

routing_scope.json is vendored in both kinds too, but it is not a
byte-identical copy: precedent_gate.py's SCOPE file carries two things in
this repo — the closed GATE vocabulary (`gates`, the moments a practice can
fire at, which is the same everywhere Precedent's loader runs, regardless
of kind) and a `practices` key documenting the routing reason for every one
of BestPractice's OWN 60-odd practices, which has no meaning in either a
source set or a consumer repo with a different catalogue entirely.
`_trim_routing_scope` below keeps only the first and drops the second — the
same trim a prior, undocumented hand-copy already applied by hand to every
repo that needed it (precedent-individual, precedent-shared-repo-maintenance, and
and a private consumer repo's own top-level tools/routing_scope.json, all three
confirmed byte-identical to this function's output before this tool
existed, or was extended to the consumer kind); this tool just makes that
trim mechanical instead of a fact only the session that did it once
remembered.

SINCE 2026-09-15, the .claude/hooks/*.sh adapter scripts travel with the
engine too -- seed/status/refresh all cover them alongside tools/, tracked
in the same ENGINE_MANIFEST.json (see the HOOK_SOURCE_DIR block below for
why they are a second, smaller mechanism rather than folded into
ENGINE_FILES). Before this date they were installed once by
precedent_install.py and never refreshed, so a fix landing in a hook script
-- the freshness-guard.sh shallow-clone false-positive, gotchas/gotcha-2026-09-13-on-a-shallow-clone-git-merge-base-between-two-different-bran.md,
is the incident that prompted this -- never reached an already-vendored
repo no matter how many times it ran `refresh`. .claude/settings.json itself
is still never touched by this tool, on purpose; see that block.

Five subcommands:

  seed <dest-dir> [--kind source|consumer]
                                  Run from BESTPRACTICE'S OWN checkout (the
                                  case tools/precedent_bootstrap_source.py
                                  needs — no clone required, the source IS
                                  this checkout). --kind defaults to
                                  'source' (unchanged CLI/API for every
                                  existing caller — precedent_bootstrap_
                                  source.py calls seed(dest) with no kind
                                  argument at all, and gets the same
                                  narrower set it always has). Copies the
                                  kind's file list and a trimmed
                                  routing_scope.json into <dest-dir>/tools/,
                                  and writes
                                  <dest-dir>/tools/ENGINE_MANIFEST.json
                                  recording this checkout's HEAD commit,
                                  the kind, and a sha256 per vendored file.

  status <bestpractice-clone>    Run from an ALREADY-VENDORED repo of
                                  either kind (same shape checkin.py's
                                  verbs use): reads `kind` back out of
                                  ENGINE_MANIFEST.json (no --kind flag
                                  needed — the manifest already says which
                                  file list applies) and compares the
                                  vendored files against its recorded
                                  hashes (local hand-edit?) and against the
                                  clone's current tools/ (upstream moved?).
                                  Exit 1 if either differs.

  refresh <bestpractice-clone> [--force] [--from-ref REF] [--take-anyway]
                                  Same kind auto-detection as status. Pulls
                                  the clone's SOURCE_BRANCH (see below —
                                  NOT the clone's configured default
                                  branch), refuses if a vendored file was
                                  hand-edited since the last seed/refresh
                                  (its sha256 no longer matches
                                  ENGINE_MANIFEST.json) unless --force, then
                                  re-copies + re-trims (the kind's own file
                                  list) and updates the manifest. Also keeps
                                  any file this repo's precedent.json maps
                                  under `engine_paths` (upstream path ->
                                  local path) current; see ENGINE_PATHS_KEY.
                                  Following main, it refuses a tip whose
                                  GitHub test has not passed, as Update
                                  Vendors does; --take-anyway takes it on
                                  the person's word (untested_tip_refusal).

  fresh                          Clone-free staleness notice, no argument
                                  needed: one `git ls-remote` of
                                  ENGINE_MANIFEST.json's recorded repo,
                                  compared to the recorded commit. Always
                                  exits 0 (a notice, never a gate); silent
                                  on network failure vs. loud on a fast,
                                  clean failure (checkin.py's fresh() carries
                                  the same distinction and the same reason:
                                  an unreachable remote must never read as
                                  "confirmed fresh").

  record-ci                      Clone-free, like `fresh`: re-baseline THIS
                                  repo's own ci_workflow_files/ci_workflows_
                                  sha256 against whatever CI workflow
                                  file(s) are on disk right now, for the
                                  kind ENGINE_MANIFEST.json already
                                  declares. Content is never touched -- only
                                  the recorded hash. For the moment a CI
                                  workflow file was fixed BY HAND (an
                                  incident too urgent to wait for a
                                  `refresh --force`, which would also
                                  overwrite it back to the generic
                                  template) and now needs the manifest to
                                  stop calling it drifted. Also drops any
                                  RETIRED_CI_WORKFLOW_FILES entry the
                                  manifest still carries.

  drop-retired [REPO] [--dry-run] [--offline]
                                 Clone-free. Drop from REPO's precedent.json
                                  every shared or individual set that says
                                  it is retired (`"retired"` in its own
                                  precedent-source.json) or that GitHub
                                  reports archived -- but only when every
                                  active rule it holds is in force in
                                  another declared source; otherwise it is
                                  kept and the rule is named. "Not Found"
                                  is reported, never acted on. Update
                                  Vendors runs this on its own.

Run (from an already-vendored repo's own checkout, either kind):
  python3 tools/precedent_vendor_engine.py fresh
  python3 tools/precedent_vendor_engine.py status  ../BestPractice
  python3 tools/precedent_vendor_engine.py refresh ../BestPractice
  python3 tools/precedent_vendor_engine.py record-ci
  python3 tools/precedent_vendor_engine.py drop-retired .

Run once, from BestPractice's own checkout, to vendor a NEW consumer repo
(status/refresh above then work unchanged, kind auto-detected):
  python3 tools/precedent_vendor_engine.py seed <consumer-repo> --kind consumer

seed copies this checkout's HEAD, and refuses a HEAD that main does not
contain: such an engine is one main has never had, and no refresh brings
it current until that work lands. --off-main does it on purpose, and the
manifest then names the real branch as seeded_from_branch (2026-10-02).

SOURCE_BRANCH is 'main', for every install at once, since 2026-09-25 --
the branch whose content has passed every local check AND the GitHub test
on the pull request into it (spec/BRANCH_TIERS_PLAN.md, "Installs take
their updates from main"). Morgan, 2026-09-25, after the first merge of staging into main: "Yes, switch all installs to main. ... Let's do it, go ahead, go update" (strength: decided). An install pinned to staging (or to
precedent-beta-v01, its name until that morning) takes this update from
main and is repointed there in the same update, per runbook step 1.

The history, because it was tried once before: on 2026-09-24 this read
'main' for a few hours on an approval Morgan later called assent rather
than a decision ("That was more an assent, than a decision. I didn't think
about it."), which left the installs split across two branches, and it went
back to precedent-beta-v01 ("for now, they should all follow
precedent-beta-v01"; "maybe later we'll move them all to follow main").
This is that later move, decided, and for every install at once.
"""
import collections
import contextlib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve()
ENGINE_DIR = HERE.parent
ROOT = ENGINE_DIR.parent
SOURCE_REPO = 'https://github.com/alex137/BestPractice'
SOURCE_BRANCH = 'main'  # the default every install follows -- see docstring

# A BestPractice clone is known by its origin, not its directory name.
# 2026-10-08, from a consumer: the attach tool cloned it at a lowercase
# <owner>/<repo> path (alex137/bestpractice), and the runbook's
# ../BestPractice found nothing there. Any host, any case, .git or not.
_SOURCE_ORIGIN = re.compile(r'[/:]alex137/bestpractice(?:\.git)?/*$', re.I)


def is_source_clone(path):
    """True when `path` is the top of a git checkout whose origin is
    BestPractice and which carries tools/precedent_update.py."""
    path = pathlib.Path(path)
    if not ((path / '.git').exists()
            and (path / 'tools' / 'precedent_update.py').is_file()):
        return False
    r = subprocess.run(['git', '-C', str(path), 'remote', 'get-url', 'origin'],
                       capture_output=True, text=True)
    return r.returncode == 0 and bool(_SOURCE_ORIGIN.search(r.stdout.strip()))


def find_source_clones(near):
    """-> the BestPractice clones near the repository `near`, by origin: its
    siblings, and one level further down for the attach tool's
    <owner>/<repo> layout. ../BestPractice first when it is one."""
    near = pathlib.Path(near).resolve()
    base = near.parent
    found = []
    try:
        cands = [base / 'BestPractice'] + sorted(base.iterdir()) + sorted(
            p for d in base.iterdir() if d.is_dir() and d != near
            and not d.name.startswith('.')
            for p in (d.iterdir() if os.access(d, os.R_OK | os.X_OK) else ()))
    except OSError:
        cands = [base / 'BestPractice']
    for c in cands:
        try:
            c = c.resolve()
            if c != near and c not in found and c.is_dir() and is_source_clone(c):
                found.append(c)
        except OSError:
            continue
    return found

# WHICH BRANCH ONE INSTALL FOLLOWS (2026-10-05). SOURCE_BRANCH is the
# default; a consuming repo may name `staging` instead, in its own
# precedent.json, as `"upstream_branch": "staging"`. Alex, 2026-10-05, in
# a consumer session: "Let's do option 2" -- the per-repo choice, offered
# because a change took about 25 minutes to reach main and only a few to
# reach staging (strength: decided). Staging has passed every local check
# and lacks only GitHub's clean-environment test. Nothing else changes for
# a repo that names nothing: it follows main, as decided 2026-09-25.
# spec/BRANCH_TIERS_PLAN.md, "Installs take their updates from main".
UPSTREAM_BRANCH_KEY = 'upstream_branch'
FOLLOWABLE_BRANCHES = ('main', 'staging')


def declared_upstream_branch(repo):
    """-> the `upstream_branch` `repo`'s precedent.json declares, verbatim,
    or None when it declares none (or the file cannot be read)."""
    try:
        value = json.loads((pathlib.Path(repo) / 'precedent.json').read_text(
            encoding='utf-8')).get(UPSTREAM_BRANCH_KEY)
    except (OSError, ValueError, AttributeError):
        return None
    return value.strip() if isinstance(value, str) and value.strip() else None


def followed_branch(repo):
    """-> the BestPractice branch `repo` takes its updates from: its declared
    `upstream_branch` when that is one of FOLLOWABLE_BRANCHES, else
    SOURCE_BRANCH. A value outside the list falls back to SOURCE_BRANCH and
    is reported by upstream_branch_problem(), never followed."""
    declared = declared_upstream_branch(repo)
    return declared if declared in FOLLOWABLE_BRANCHES else SOURCE_BRANCH


def upstream_branch_problem(repo):
    """-> a one-line message when `repo` declares an `upstream_branch` this
    engine will not follow, else None."""
    declared = declared_upstream_branch(repo)
    if declared is None or declared in FOLLOWABLE_BRANCHES:
        return None
    return (f"precedent.json declares {UPSTREAM_BRANCH_KEY} {declared!r}, which "
            f"is not one of {', '.join(FOLLOWABLE_BRANCHES)}; following "
            f"{SOURCE_BRANCH} instead")


# The branch THIS copy's repository follows. In BestPractice's own checkout
# that is SOURCE_BRANCH (its precedent.json declares no upstream_branch); in
# a consumer's vendored copy it is that consumer's choice. Code that acts on
# another repository (precedent_update.py, checkin.py) calls
# followed_branch(that repo) instead.
FOLLOWED_BRANCH = followed_branch(ROOT)

# Every real hook script, by the name its stub in .claude/hooks/ carries.
# Moved out of templates/harness/claude-code/hooks/ on 2026-10-07; see the
# note at their entry in ENGINE_FILES below.
HOOK_SCRIPT_FILES = [
    # Its logic is answer_first_gate.py, in ENGINE_FILES (2026-10-17).
    'answer-first-gate.sh',
    'artifact-publish-gate.sh',
    'commit-identity-once.sh',
    'commit-identity-push-gate.sh',
    'commit-identity.sh',
    'doc-lint-gate.sh',
    'freshness-guard.sh',
    # The logic behind the individual set's own startup hook, whose
    # instantiated .template is a stub holding only the person's values.
    'individual-source-bootstrap.sh',
    'merge-check-gate.sh',
    # Their logic is outbound_privacy_gate.py and outbound_privacy_scan.py, in
    # ENGINE_FILES (2026-10-18).
    'outbound-privacy-gate.sh',
    'outbound-privacy-scan.sh',
    'precedent-hooks.sh',
    'precedent-paths.sh',
    'precedent-universal-catalogue.sh',
    'push-check-gate.sh',
    'reply-gate.sh',
    # Its logic is repo_attach_gate.py, in ENGINE_FILES (2026-10-29).
    'repo-attach-gate.sh',
    'seeded-prompt-gate.sh',
    'session-start.sh',
    'stop-git-check.sh',
    'stop-reply-check.sh',
    # Its logic is precedent_heartbeat.py, in ENGINE_FILES (2026-10-20).
    'maintainer-heartbeat.sh',
    'wait-loop-gate.sh',
    'workflow-write-gate.sh',
]

ENGINE_FILES = [
    # What answer-first-gate.sh runs (HOOK_SCRIPT_FILES).
    'answer_first_gate.py',
    # What outbound-privacy-gate.sh and outbound-privacy-scan.sh run
    # (HOOK_SCRIPT_FILES), practice outbound-privacy (2026-10-18).
    'outbound_privacy_gate.py',
    'outbound_privacy_scan.py',
    # What repo-attach-gate.sh runs (HOOK_SCRIPT_FILES), practice
    # reach-or-ask (2026-10-29).
    'repo_attach_gate.py',
    'build_views.py',
    # The one place this engine asks GitHub anything, and the counter behind
    # precedent_check.py's github-api-budget check (added 2026-09-14). It
    # travels with the engine because the check travels with it: a consumer
    # told to "route this caller through tools/github_budget.py" needs the
    # file the finding names, and its own API-calling tools draw on the same
    # account allowances this repo's do. Its companion registry
    # (github_api_budgets.json) is deliberately NOT vendored -- a repo's
    # floors and per-tool budgets are its own declaration, the same way
    # session_load_budgets.json is.
    'github_budget.py',
    # build_views.py's companion word list, and the reason it is here rather
    # than left behind: the engine vocabulary it declares (level, source,
    # catalogue, slug, gate, resident block) is what an adopter needs to read
    # ANY practice at all, and every kind that gets build_views.py builds its
    # own GLOSSARY.md. Vendoring it verbatim is correct where
    # routing_scope.json needs trimming, because none of these terms is
    # specific to BestPractice's own catalogue. Caught 2026-09-08 by
    # vendored-engine-file-refs-resolve, on the run that added it -- a
    # vendored build_views.py naming a companion nobody had copied.
    'glossary_terms.json',
    # The record of shared sets whose repositories are deleted
    # (precedent_resolve.deleted_sets, 2026-10-08): every person's sessions
    # and Update Vendors read it, so it travels with the resolver.
    'deleted_sets.json',
    # A shared set's approvers.json -> CODEOWNERS generator. In the engine
    # rather than in one shared set's own tools/ because that is where it
    # was, and the consequence was a second shared set with declared
    # approvers and no way to enforce them (2026-09-06). No-ops in an
    # individual set, which has no approvers.json and needs none.
    'build_codeowners.py',
    'precedent_gate.py',
    'precedent_paths.py',
    'precedent_show.py',
    'split_practices.py',
    # Classifies practices carrying the OLD status vocabulary, where
    # `retired` meant both "the copy here is redundant" and "nobody wants
    # this rule anywhere" (2026-09-06). The legacy records are in the
    # private sets, never in BestPractice's own catalogue, so a migration
    # that only existed upstream could not reach the repos that need it.
    # It is also the only compliance signal a SOURCE set has for this:
    # verify_harness.py is deliberately not vendored, so
    # check_status_contract never runs there.
    'precedent_migrate_status.py',
    # The retirement audit (added 2026-09-07). In ENGINE_FILES rather than
    # the consumer half because retiring a mechanism is not a consumer-only
    # act -- a practice set retires its own tooling too, and the repo most
    # likely to be carrying dead files is one that migrated off something.
    # decommission-deletes-files' Install names it, so a repo resolving that
    # practice and lacking the file has a rule it cannot obey.
    'precedent_decommission.py',
    # The enforced channel itself (added 2026-09-07). Until then a SOURCE set
    # enforced nothing mechanically: this file was in CONSUMER_ENGINE_FILES
    # but not here, so a consuming repo got the checks and a practice set --
    # exactly where a migrated catalogue lands -- never did. That is why
    # cite-the-incident's demand for a ## Story did not reach the sets that
    # were migrated in with 36 empty ones, and why the status-contract check
    # was unreachable there too (TODO.md's convert-team-set-retired-statuses
    # records that half).
    #
    # A source set does NOT get this file's four optional dependencies:
    # doc_lint.py, doc_sync.py, title_case.py and precedent_resolve.py are
    # CONSUMER_ENGINE_FILES only, since a source set resolves no catalogue
    # and vendors no upstream tree. Every check needing one raises
    # NotApplicable by name, so those report SKIPPED with the missing module
    # named -- never ERRORED, and never a silent pass.
    'precedent_check.py',
    # Who cites a practice, across every source a repo declares (added
    # 2026-09-27). precedent_check.py's practice-change-propagates check
    # imports it, and it has to run in the SETS above all: a practice renamed
    # in BestPractice left `go-merge` citations in the private sets, whose
    # own sessions are the ones that can fix them. Update Vendors runs it
    # from the source clone as well. practice: practice-change-propagates
    'precedent_practice_refs.py',
    # Whether this environment can reach its PRIVATE sources at all, and the
    # credential helper that lets a SessionStart hook clone one without
    # add_repo (added 2026-09-09). In the shared engine rather than the
    # consumer half because a source set is itself a repo somebody works in:
    # a session rooted in precedent-shared-writing needs the person's
    # individual set exactly as much as a consumer does, and had the same
    # silent absence. precedent_source_bootstrap.py imports it by name and
    # says so out loud when it is missing, so a tree vendored before this
    # date degrades visibly rather than ignoring a token that is set.
    'precedent_source_credentials.py',
    # The other half of that same mechanism: the clone-or-pull that actually
    # WRITES ~/.config/precedent/config.json, which is the only thing that
    # makes an individual source resolve at all. Promoted out of the consumer
    # half on 2026-09-13, and the sentence above -- "a session rooted in
    # precedent-shared-writing needs the person's individual set exactly as
    # much as a consumer does" -- is the whole argument; the credential
    # helper travelled on it and this file did not.
    #
    # THE INCIDENT. A session rooted in any of the four real practice sets
    # (precedent-individual, precedent-shared-writing,
    # precedent-shared-repo-maintenance, precedent-shared-working-style) resolved
    # NO individual source, every session, because nothing there ever wrote
    # that config. The canonical remedy already existed and could not be
    # installed: templates/harness/claude-code/hooks/
    # individual-source-bootstrap.sh.template execs this file, and a set was
    # not allowed to have it. Hand-copying it in is correctly refused --
    # `precedent_vendor_engine.py status` reports UNTRACKED ENGINE FILE for a
    # known name the manifest does not record -- so the hook a set needed
    # called a tool a set could not hold, and the gap could only be closed
    # here. Measured in a live container: running the hook by hand, with the
    # token set, cloned the set and wrote the config with no add_repo and no
    # manual step, after which precedent_source_credentials.py went from SET
    # to OK. The mechanism was sound; only its distribution was wrong.
    'precedent_source_bootstrap.py',
    # The lock precedent_source_bootstrap and precedent_update take on a clone
    # several runs share, so Update Vendors in several repos at once waits its
    # turn instead of losing a ref lock (2026-10-10). Standard library only.
    'precedent_clone_lock.py',
    # Where each harness keeps practice-source trees, and the one test for
    # "these two paths are one tree" every setup and listing tool asks
    # (2026-10-19, Morgan, strength: decided). precedent_source_bootstrap,
    # precedent_container_safe, precedent_session_check,
    # precedent_stale_branches and precedent_run_session_hooks import it and
    # fall back to their old behaviour when it is missing. Standard library.
    'precedent_source_home.py',
    'source_homes.json',
    # precedent_check.py imports it at module scope, so a vendored engine
    # without it does not degrade -- it raises ModuleNotFoundError and takes
    # the whole check run down. Found 2026-09-09 by verify_harness the moment
    # the import landed: thirteen fixtures that build a scratch engine tree
    # from this list failed at once. Every repo that stamps a date needs it
    # anyway (practice: timestamps-carry-offset); it has no dependencies of
    # its own beyond the standard library.
    # one-python: what makes python3 the declared Python in a session, and
    # says so when it is not (added 2026-10-15)
    'precedent_python.py',
    # the launcher every document and runbook runs a file with: reads the
    # declared Python itself, so it needs no PATH line (added 2026-11-22)
    'py',
    'precedent_time.py',
    # Files a failure an unattended job could not report anywhere else as an
    # open item under todo/, and lists the open ones at session start
    # (tools/bootstrap.sh runs it; practice: automation-issues, added
    # 2026-10-08). In ENGINE_FILES so a practice set's own jobs get it too.
    'open_failures.py',
    # The full check of a commit that already landed, run in the background
    # (`update_full_check: after` in precedent.json); files a failure through
    # open_failures.py (added 2026-10-08).
    'precedent_check_after.py',
    # The lander and its queue (added 2026-10-08): land every queued branch
    # on the trunk, then take Update Vendors. Built in a consumer repository
    # on 2026-10-04 and moved here; the repository's own audits, caches and
    # ledgers are its precedent.json "lander" block.
    'land_queue.py',
    'land_next.py',
    # land_queue.py's git store on the coord branch (also the lease board's
    # and the result cache's), imported at module level.
    'branch_store.py',
    # WHO this repo's commits belong to, resolved the way commit-identity.sh
    # already resolves it. In ENGINE_FILES rather than CONSUMER-only,
    # unlike precedent_resolve.py which it was carved out of: a practice
    # SET is the repository that most certainly HAS an identity -- a root
    # identity.json is what declares one -- so a set that could not import
    # this had its own commit-author and buenos-aires-dates checks degrade
    # from enforcing to SKIPPED (2026-09-10, reported by the set that
    # adopted the helper). Identity is about a person; the resolver is
    # about a catalogue, and only the second reason keeps a file out of a
    # set.
    'precedent_identity.py',
    # The two commit-identity checks, one copy for every kind of repo
    # (Morgan, 2026-10-10: "build the shared check"). Before, the individual
    # set shipped them in tools/checks/ for consumers to materialize and
    # BestPractice kept a port; the copies drifted, and a consumer's merge
    # gate refused every GitHub-button merge. precedent_push_check.py runs
    # them on every gate, and precedent_check.py registers them.
    'check_commit_author.py',
    'check_commit_dates.py',
    # What those two share, in one copy beside them (2026-10-17): both
    # import it at load.
    'commit_checks_common.py',
    # Whether this session's person is one of the repository's code owners,
    # so a practice marked `visible_to: code-owners` reaches only them
    # (2026-10-05). Beside precedent_identity.py, which it reads, and in
    # every kind of repo, since each channel that filters runs in all of them.
    'precedent_audience.py',
    # The session's declared role, which the gates filter by and the practice
    # check validates (spec/ROLE_PACKAGES_PROPOSAL.md, 2026-12-03). Every kind
    # of repo, beside precedent_audience.py: the gates run in all of them.
    'precedent_role.py',
    # The remote branches a code owner can delete across the session's
    # repositories, for the ladder set's stale-branch-cleanup (2026-10-05).
    'precedent_stale_branches.py',
    # The last step before an engine tool writes an HTML page: finished
    # typography through typography.py, below (practice: curly-quotes,
    # 2026-10-16). Imported at module level by
    # precedent_stale_branches.py and precedent_review_page.py, which every
    # kind of repository gets, so it travels with them.
    'finish_html.py',
    # The one copy of the typography rules (practice: curly-quotes): every
    # builder of an outside reader's file imports it from beside itself, and
    # finish_html.py runs every engine page through it. An engine file since
    # 2026-10-16, when the practice moved here from the writing set.
    'typography.py',
    # The resolver and the untracked-block writer, added 2026-09-13 so a
    # session rooted in a practice SET reads the universal catalogue instead
    # of that set's own practices alone. Until then a set resolved nothing:
    # its generated occasion index carried its own entries and not one of
    # universal's 94, so a session there worked with the universal rules
    # silently absent -- measured, and the incident is in
    # practices/seeded-prompt-names-its-origin.md's Story.
    #
    # THE DOCSTRING ABOVE SAYS THESE ARE NEVER IN ENGINE_FILES, on the
    # reasoning that "a source set has no process/upstream/ and nothing to
    # resolve against more than one tree". The first half is still true --
    # precedent_sync_views.py stays consumer-only, because a set materializes
    # nothing (precedent_materialize.py joined below on 2026-10-17, for the
    # session file's ships and hooks). The second half was the mistake: a
    # set has exactly one other tree to resolve against, universal's, and
    # resolving it is how the rules reach the session. Costed in
    # spec/SOURCE_SET_PROSE_GAP.md, approved 2026-09-13 as shape 3.
    #
    # These two are a pair: precedent_session_practices.py imports the
    # resolver at module scope, so a set with one and not the other raises
    # ModuleNotFoundError from its own session-start hook.
    'precedent_resolve.py',
    'precedent_session_practices.py',
    # Whether this session can actually PUSH to each repo in force, probed at
    # session start (added 2026-09-14). In ENGINE_FILES rather than
    # consumer-only because the question is sharpest exactly where a practice
    # SET is attached: a set is normally another owner's repository, which is
    # the wall that produced the incident in this file's own docstring -- a
    # session that built a seven-commit patch it could not push and sat
    # blocked on it for four days.
    #
    # It imports precedent_resolve (above, and in both lists) to enumerate the
    # sources, and precedent_source_credentials (also in both) to authenticate
    # the probe; both degrade to a narrower answer rather than raising, so a
    # tree older than either still starts. It deliberately does NOT import
    # very_deep_check, which is in neither list -- the probe was moved out of
    # that file into this one precisely so it would travel.
    'precedent_access_check.py',
    # The command vocabulary, read off the `command:` field of every
    # practice a repo resolves (added 2026-09-13 with practices/vocabulary.md).
    # In ENGINE_FILES rather than the consumer half for the same reason
    # precedent_show.py is: the phrases are answered from wherever the
    # session is rooted, and a session working in a practice SET is exactly
    # where somebody types "Vocabulary" at a catalogue. It degrades by
    # design without precedent_resolve.py -- which a source set does not get
    # -- reading that repo's own practices/ and saying so.
    'precedent_vocabulary.py',
    # Whether the five-stage ladder is in force for the person here
    # (spec/LADDER_OPT_IN_PLAN.md D5, 2026-10-02). In ENGINE_FILES because
    # every engine line that says a ladder word asks it first, in a practice
    # set as much as a consumer, and the hooks call its --in-force exit code.
    # It imports precedent_resolve, which is in this list too.
    'precedent_ladder.py',
    # The one matcher for a set's own words, which precedent_check's
    # set-words-stay-in-their-set imports in every practice set; the words
    # are each set's own, in its precedent-source.json (2026-10-17).
    'set_words.py',
    # Which upstream-owned files were edited here, and each one's recorded
    # answer (practice: upstream-bug-stops-here, 2026-10-17). precedent_check
    # imports it in every kind of repository, the edit-time hook
    # (precedent-paths.sh) runs its --guard, and the sync asks it which
    # edits are answered.
    'upstream_edits.py',
    # One answer to "is this the same repository?" (2026-10-31):
    # precedent_check's declared-repo-spelling and repo-name checks import
    # it in every kind of repository, so a consumer without it errored.
    'precedent_repo_id.py',
    # Its second list, "Our language" (2026-09-29,
    # spec/FIVE_STAGES_AND_OUR_LANGUAGE_PLAN.md step 2): the word list and the
    # loader precedent_vocabulary.py imports to read it. They travel with it
    # because a vendored Vocabulary without them prints only the commands --
    # it says so rather than failing, but the words are the half a new
    # person most needs.
    'our_language.py',
    'our_language.json',
    # The reply gate's BLOCKING half. Left out when it landed 2026-09-13,
    # which had two costs the same day: the stop-hook check never reached a
    # consuming repo at all (its hook guards on the file existing, so it
    # skipped silently), and precedent_gate.py -- which DOES travel -- began
    # importing it hours later to print the declared requirements before the
    # reply. A vendored repo then printed "could not be read (No module
    # named 'precedent_reply_check')" on every single turn. Reproduced in a
    # stripped vendor tree before this line was added.
    'precedent_reply_check.py',
    # Opt-in, read-only measurement of the Stop checks; no enforcement change.
    'precedent_stop_check.py',
    # The registry of files the engine reads from a set's own folder, which
    # the reply check, close detection, the vocabulary list, the resolver and
    # the set copier all take their names from (2026-11-01,
    # spec/SET_COPY_CARRIES_WHAT_THE_ENGINE_READS_PLAN.md). Imports nothing.
    'precedent_set_files.py',
    # The one predicate in that file that looks at the DISK rather than at
    # the reply (2026-09-22): does this container hold work that exists
    # nowhere else? It travels for the same reason the reply check itself
    # does -- `require_container_safe_if_says` is declared in a source's
    # reply_check.json, read live, and evaluated by the VENDORED engine, so
    # a consumer without this file would silently evaluate the archive rule
    # to "nothing to report" in exactly the containers most likely to be
    # holding somebody's unpushed clone. It is useful on its own, too: a
    # person or a session can run it at any time and get a straight answer.
    'precedent_container_safe.py',
    # The stop hook's other half: close detection (2026-09-14). Same argument
    # as the line above it, and caught the same way -- Morgan asked whether
    # updating the vendored engine would carry this to a repo that has it,
    # and the honest answer was no, because nobody had added it here. The
    # hook guards on the file existing, so a consuming repo would have gone
    # on skipping it silently and forever.
    #
    # What travels in tools/ is the MECHANISM only. A team's or a person's
    # close_detect.json and reply_check.json are authored at that source's
    # root and never vendored here: each declares that source's own
    # convention, and an engine that shipped somebody's phrases would bind
    # every adopter to them (practice: rule-level-by-reach). Universal's own
    # two declarations are the exception, and they travel beside its
    # catalogue rather than in tools/ (precedent_update.CATALOGUE_COMPANIONS:
    # close_detect.json since 2026-10-17, reply_check.json since
    # 2026-10-31), because they bind every adopter by the practices they
    # enforce. A source that declares nothing still detects nothing -- the
    # honest default, not a gap.
    'precedent_close_detect.py',
    # ...and the detector it imports for the one signal that needs no
    # declaration: a person saying "from now on, always ...". The import is
    # guarded, so until 2026-09-28 every install silently got an empty list
    # and the pitch's "it notices and offers a rule" never fired anywhere
    # but here (very deep check, pass 1). precedent_detect imports the other
    # two.
    'precedent_detect.py',
    'precedent_promote.py',
    'precedent_candidate.py',
    # What a user-level SessionStart hook calls when a session opens above
    # the repos it works in, so each repo's own SessionStart hooks run
    # anyway (2026-09-28). Every repo carries it, so the hook finds a copy
    # in whichever clones a session has.
    'precedent_run_session_hooks.py',
    # ...and its counterpart for every other moment (2026-10-19): the
    # user-level UserPromptSubmit, PreToolUse, PostToolUse and Stop lines
    # call it, and it runs the hooks of the repository the action is about.
    # Every repo carries it for the same reason.
    'precedent_run_repo_hooks.py',
    # What maintainer-heartbeat.sh runs (HOOK_SCRIPT_FILES), and what the
    # master maintainer runs to beat: practice master-maintainer (2026-10-20).
    'precedent_heartbeat.py',
    # The one place a session's feature branch name is built (2026-10-01).
    # act's Rule names it, so every repo resolving act needs the file; it
    # reads the session ID through precedent_detect and the date through
    # precedent_time, both already here.
    'precedent_branch_name.py',
    # The generator and the one-time converter for the 2026-09-16 todo/gotcha
    # migration's per-item TODO.md format (spec/OPEN_ITEM_AND_GOTCHA_PLAN.md
    # Part 1 and Part 4.2). Both were CONSUMER-only until 2026-09-19, on the
    # reasoning that "a source set has no TODO.md of its own to convert" --
    # wrong: confirmed the same day that precedent-individual and
    # precedent-shared-writing (both `kind: source`) carry real, long-lived
    # TODO.mds of their own (520 and 112 lines) and were structurally unable
    # to run the migration, exactly like todo-migrate-available-but-unused's
    # own Story. A practice set is a repository somebody works in like any
    # other and accumulates its own open items the same way a consumer does.
    'build_todo_index.py',
    'todo_migrate.py',
    # The gotcha-catalogue generator, moved here from the consumer half on
    # 2026-10-19 for the reason build_todo_index.py moved: a practice set
    # keeps its own gotchas/ too. A private shared set was made that day with
    # nine gotchas and a generated gotchas/INDEX.md, and the set engine had
    # no tool to rebuild it, so its generated-files check could never pass.
    'build_gotcha_index.py',
    # The "Drop it" writer (added 2026-10-05): park-it tells every session
    # to run it, and every kind of repo keeps todo items -- the same reason
    # build_todo_index.py is here.
    'todo_disposition.py',
    # A practice's standing (added 2026-10-05): every source's practices may
    # carry one, and every channel that shows a practice reads the label.
    'practice_standing.py',
    # title_case.py was CONSUMER-only until 2026-09-19, since headline
    # capitalization was thought of as a consumer-catalogue concern. Moved
    # here the same day build_todo_index.py was: it imports title_case at
    # module level, and vendored-import-refs-resolve caught the resulting
    # gap directly -- a source set receiving build_todo_index.py without
    # this would crash importing it with ModuleNotFoundError on its first
    # real run, the same failure shape precedent_check.py's own promotion
    # (see below) was caught by.
    'title_case.py',
    # artifact_publish_gate.py -- docs-track-models rule 4, run by
    # hooks/artifact-publish-gate.sh. Here rather than consumer-only because
    # the hooks/ directory reaches both kinds (shipped-hook-carries-its-script);
    # only a consumer wires it, and in a set it stays unwired.
    'artifact_publish_gate.py',
    # The one way a generator copies prose into a summary field: links out,
    # then the cut (added 2026-09-25). build_todo_index.py, todo_migrate.py,
    # build_views.py and build_gotcha_index.py all import it at module level,
    # so it rides here for the same reason title_case.py does just above.
    'summary_text.py',
    # THE SCRIPT leak-gate.yml.template RUNS (added 2026-09-21, practice:
    # cite-the-incident). CI_WORKFLOW_TEMPLATES has listed
    # leak-gate.yml.template for BOTH kinds since 2026-09-20 (item 12), and
    # that workflow's only substantive step is
    # `python3 tools/leak_gate.py --structural-only`. Neither of these two
    # names was in either engine list, and no step in the workflow fetches
    # them -- so the workflow shipped WITHOUT the thing it runs. Any repo
    # installing it got a guaranteed red check and a billed minute per
    # trigger, on the public repos it was meant to protect.
    #
    # Caught 2026-09-21 by a session told to install it: it read
    # ENGINE_FILES and CONSUMER_ENGINE_FILES, found neither name, refused to
    # install on a broken premise, and refused equally to hand-copy the
    # script -- a copy outside ENGINE_MANIFEST.json being exactly what this
    # mechanism exists to prevent. Both refusals were right.
    #
    # The blocklist travels with the script: leak_gate.py resolves
    # DEFAULT_BLOCKLIST relative to its own __file__, so a vendored copy
    # without it cannot run. The INDIVIDUAL half (leak-blocklist.txt in a
    # person's own source) is resolved at runtime and is deliberately not
    # vendored.
    'leak_gate.py',
    'leak-blocklist.default.txt',
    # THE DEEP CHECK, AND THE MEANS TO AUTHOR A PRACTICE SET (2026-09-21).
    # very_deep_check.py shipped to nobody until now -- it existed only in
    # the engine's own repo, which is why running it could never find a
    # stale or drifted vendored tree: there was no copy in the repo that had
    # one. A repo carrying its own practices, its own situation and its own
    # drift is exactly where a deep read pays, and it is now the ONE place
    # a check can compare a vendored tree against what it was supposed to
    # be.
    #
    # parse_check.py and precedent_bootstrap_source.py come with it because
    # very_deep_check imports both at MODULE level -- without them the
    # vendored copy raises ImportError on its first line, which is a worse
    # failure than not shipping it. (checkin.py is imported too, inside a
    # function and already guarded; it reaches a consumer through the
    # vendored process/upstream/ tree rather than through this list.)
    #
    # precedent_bootstrap_source.py CREATES a practice set, and shipping it
    # everywhere is deliberate rather than tolerated. Morgan, 2026-09-21,
    # on being told it was a cost of vendoring the deep check: "it is GREAT
    # that the user can create a practice set. WE WANT THEM TO. WE WANT TO
    # ENCOURAGE THEM TO." A person who has been writing rules into one
    # repo's instructions file and wants to reuse them across their repos,
    # or share them with a team, should find the tool already in their
    # hands -- not discover that authoring a set is something only the
    # upstream repo can do. See documentation/FOR_DEVELOPERS.md and
    # templates/GETTING_STARTED.md, which now say so.
    'very_deep_check.py',
    # Written by very_deep_check.py's PRACTICE CATALOGUE section, so it
    # travels with it.
    'precedent_review_page.py',
    # Its CI FLEET AUDIT section runs this beside it (2026-09-26): every
    # workflow on every branch, asked of GitHub (practice:
    # ci-workflow-approved).
    'ci_fleet_audit.py',
    # Its CONTRIBUTOR BOUNDARY section imports this beside build_codeowners
    # (already vendored). Missing, the section printed "not checked: No
    # module named 'precedent_boundary_check'" in every consumer and set --
    # found 2026-10-11, the first very deep check run in a consumer. Its
    # one import, precedent_source_credentials, is in both lists.
    'precedent_boundary_check.py',
    # Its WARNINGS section imports this (2026-10-11): every warning the
    # routine checks print, matched against the repo's own
    # tools/warning_exclusions.json, which a consumer starts without.
    'warning_review.py',
    # Its TEST WORTH section imports this (2026-10-17): every test the repo
    # owns, its time and its leads, against its own tools/test_verdicts.json,
    # which a consumer starts without.
    'test_review.py',
    # Which files are the harness (2026-10-31, the split into
    # tools/harness/vh_<area>.py): test_review, very_deep_check, the push
    # check and precedent_check read the harness through it. In a consumer,
    # which has no harness, it answers "none".
    'harness_parts.py',
    'parse_check.py',
    'precedent_bootstrap_source.py',
    # THE ONE CHECK THAT LOOKS OUTWARD (2026-09-21). Every other check in
    # this system runs inside one repository and compares it against
    # itself. This one reads THIS manifest's source_commit against the live
    # upstream branch and says whether the vendored engine has fallen
    # behind -- the question nothing could answer before, which is why a
    # fix merged upstream reached an installed repo only when somebody
    # remembered to run "Update Vendors" there. Measured 2026-09-20: 18 of
    # 22 repositories had never taken one.
    #
    # It prints and never refreshes. Wired into the session-start hook and
    # precedent_gate.py's push/merge moments precisely because a reminder
    # is what already failed.
    'precedent_engine_freshness.py',
    # The fix to a vendored file goes upstream, set up in one command
    # (2026-10-06): doc_lint.py's open-item check names it, so every kind
    # that carries doc_lint.py needs it.
    'upstream_fix.py',
    # ...and what takes the notice at a merge (2026-10-02, Alex: "Can we
    # set up a system so merge also does vendor updates?"): behind, it runs
    # Update Vendors from the source clone and commits the result on its
    # own, or takes it all back and says why. Never blocks the merge.
    'precedent_merge_vendors.py',
    # "What's new?" works in every project, so the log's mechanics ship
    # (practice: whats-new); each project's own log never does.
    'precedent_whats_new.py',
    # Who made each commit in a range: Update Vendors' note of what others
    # changed upstream reads it, and so does a set's daily report of what
    # others landed (split out of precedent_others_did.py, 2026-10-17).
    'precedent_commit_owners.py',
    # EVERY VOCABULARY WORD HAS TO WORK WHERE THE ENGINE IS VENDORED
    # (2026-09-21, Morgan: "ALL of our vocabulary words should"). A standing
    # command a session cannot carry out is worse than one that does not
    # exist: the person says it, the session recognises it -- the practice
    # is right there in the loader block -- and then reaches for a tool that
    # was never shipped. These three are what the audit found missing:
    # "Practice check" needs full_practice_audit.py, "Reduction pass" needs
    # session_load_trend.py, "Three Things" needs todo_progress.py.
    # precedent_check.py's `vocabulary-reaches-the-consumer` now fails the
    # build if a command practice names a tool that is not here.
    # THE LIGHT CHECK HAS TO EXIST WHERE THE COMMIT GATE RUNS (2026-09-21).
    # These two were CONSUMER-ONLY, on the reasoning that a consumer's
    # enforced checks import doc_lint and a practice set's do not. That was
    # true and it stopped being sufficient the moment the Markdown lint left
    # GitHub Actions and .claude/hooks/doc-lint-gate.sh became the only
    # thing checking Markdown before a shared branch.
    #
    # A practice set got the hook and not the tool. The hook's own
    # `[[ -f "$script" ]] || exit 0` then fired on every commit -- failing
    # open exactly as designed, and gating nothing at all. All four sets had
    # neither the CI check nor its replacement, and nothing said so.
    #
    # Found by a session auditing the four sets after the update, not by
    # anything here: `wired-hooks-can-reach-a-consumer` asks whether the
    # HOOK can travel and never asked whether what it RUNS can.
    # `shipped-hook-carries-its-script` now does.
    #
    # frontmatter_yaml.py rides along because doc_lint.py imports it
    # unconditionally at module level -- without it doc_lint does not fail a
    # check, it fails to import.
    'doc_lint.py',
    'frontmatter_yaml.py',
    # The one declared-base-branch helper (2026-10-17): doc_lint.py,
    # parse_check.py, precedent_check.py, very_deep_check.py, routing_audit.py
    # and checkin.py import it at load, where each used to carry a copy.
    'declared_base_branch.py',
    # The one "is this line inside a generated block?" (added 2026-09-29).
    # doc_lint.py, doc_sync.py and precedent_check.py import it at module
    # level, and a practice source's own checks are meant to import it from
    # the engine beside them, so every kind needs it.
    'generated_blocks.py',
    # The one "does this line name another repository's copy?" (added
    # 2026-10-19): precedent_materialize and precedent_check's
    # rename-updates-links load it lazily, in every kind.
    'qualified_mention.py',
    # The document status header's reader (added 2026-10-06).
    # precedent_check.py's document-status-header and speculation-is-marked
    # checks import it, and both practices are universal, so every repo
    # that runs the check resolves them. Missing from both lists until the
    # 2026-10-05 very deep check installed a consumer and found both checks
    # SKIPPED there ("did not import") while the practices were in force.
    # Standard library only.
    'doc_lifecycle.py',
    'full_practice_audit.py',
    'session_load_trend.py',
    # THE READER SHIPS WITH THE LEDGER IT READS (2026-11-15). The stop hook's
    # reply check has written .precedent/reply_refusals.jsonl in every
    # consumer since 2026-11-04, and practice the-boildown tells a session to
    # read it with this tool -- which was added to tools/ and never to this
    # list, so a consumer got the ledger and the instruction and not the
    # reader (found in the consumer that asked for the measure, eleven days
    # on). Standard library only.
    'reply_refusals.py',
    # The "you are reading a different repo than the one you are standing
    # in" warning (added 2026-09-29). session_load_trend.py, precedent_check.py,
    # build_views.py, precedent_show.py and precedent_push_check.py import it
    # lazily, so a tree without it only loses the warning -- but every kind
    # runs those tools, so every kind gets it.
    'precedent_which_repo.py',
    # precedent_check.py's boildown-moments-named imports it (2026-10-20), and
    # a set runs that check on its own practices, so every kind gets it.
    'precedent_moments.py',
    'todo_progress.py',
    # The SessionStart self-heal: "did this repo's own hooks actually run,
    # and repair it by hand if not" (added 2026-09-08, in BestPractice only
    # until 2026-09-24). Never vendored, so no source set had it -- and a
    # source set is exactly where the failure this tool exists for bites,
    # since a shared source resolving as a sibling clone is what roots a
    # session one directory ABOVE every repo's hooks in the first place
    # (this file's own docstring). In ENGINE_FILES rather than consumer-only
    # for the same reason precedent_vocabulary.py is: the guarantee it
    # checks -- and the additionalContext-emitting hook this file's own
    # apply_repair() was found, the same day, to be silently skipping
    # because its hook list was hardcoded rather than read from
    # settings.json -- belongs to whatever repo the session is rooted in,
    # source set or consumer alike.
    'precedent_session_check.py',
    # Everything CI used to run on a push, run locally instead (added
    # 2026-09-25). A practice source runs no CI at all and a private
    # consumer may run none, so this list is the only check their pushes
    # get; push-check-gate.sh runs it before a session's `git push`. Every
    # kind needs it, and it reads its own kind back from ENGINE_MANIFEST.json.
    'precedent_push_check.py',
    # The branch tiers (spec/BRANCH_TIERS_PLAN.md, 2026-09-25): which
    # branch is staging and main in this repository, and which
    # tier of the push check a push to each one gets. precedent_push_check.py
    # asks it whenever the push gate names the push; every kind pushes.
    'precedent_branches.py',
    # Which branch holds each long-lived engine record -- the push check's
    # receipts, Promote's lock -- data- on the ladder, the old name
    # elsewhere (2026-10-11). Both files above import it, guarded.
    'precedent_data_branches.py',
    # Finishes a session's own merge that stopped on generated files, with
    # precedent_branches.py's resolver (2026-10-18); shared-index-is-a-
    # directory names it, so every kind that gets that practice needs it.
    'precedent_resolve_merge.py',
    # The commit backstop's engine fixer (spec/GENERATED_FILES_PLAN.md step
    # 3): commit-identity.sh's hook runs it from the repository's own copy,
    # so every kind that receives the hook receives the script it calls.
    'precedent_regenerate.py',
    # The one-time move of a hand-written MAP.md / GLOSSARY.md into their
    # source files (spec/GENERATED_FILES_PLAN.md step 5): a repository runs
    # its own copy at its next Update Vendors.
    'precedent_migrate_views.py',
    # The merge gate's engine: the push check, run on the merge GitHub would
    # make, before a session merges a pull request through GitHub -- a push
    # no local hook sees. merge-check-gate.sh calls it; every kind merges.
    'precedent_merge_check.py',
    # A practice source's check tests, run the way a consuming repository
    # runs them (added 2026-09-25): precedent_push_check.py runs it in a
    # source's full tier, so a test that only passes in its home layout
    # fails there rather than in every consumer. Shared rather than
    # source-only because a consumer's push check names nothing it needs,
    # and a person in a consumer can still run it by hand on a source clone.
    'precedent_consumer_shape.py',
    # THE REAL HOOK SCRIPTS (2026-10-07). .claude/hooks/<name>.sh in every
    # repository is one permanent stub that runs tools/<name>.sh, so a change
    # to what a hook does travels here, with the engine, and never touches
    # .claude/ -- where Claude Code's auto mode held every such commit for
    # the person's yes (templates/harness/claude-code/hooks/README.md).
    # HOOK_SCRIPT_FILES lists them; every kind gets all of them, and a
    # script nothing wires is inert (the stub is what wiring reaches).
    *HOOK_SCRIPT_FILES,
    # What .claude/hooks/precedent-hooks.sh runs, and the list it reads: the
    # engine's hooks added from 2026-10-07 on reach a repository here, never
    # through a new settings.json entry (precedent_hooks.py says why).
    'precedent_hooks.py',
    'hook_wiring.json',
    # What precedent_session_practices.py delivers a practice's `ships:` and
    # registers its `hooks:` with (deliver_session_ships), and the module it
    # imports at load. Consumer-only until 2026-10-17, so in a session rooted
    # in a set the session file printed "No module named
    # 'precedent_materialize'" and no practice's hooks ran there -- not the
    # set's own, nor those of the sets it resolves.
    'precedent_materialize.py',
    'precedent_source_pins.py',
    # Update Vendors steps 8 and 9 (vendor-update-runbook): is every source
    # still CALLED what this repo calls it, and should one be added or
    # dropped. precedent_source_names.py was CONSUMER-only from 2026-09-11,
    # on the reasoning that it "reads a multi-source config, which a
    # practice SET does not have". That stopped being true: sets have
    # resolved precedent_resolve.py from ENGINE_FILES since 2026-09-13, and
    # a set declares sources in its own precedent.json (one private shared
    # set declares the universal set and a shared one). On 2026-11-01 a session
    # running Update Vendors in that set found step 8's tool missing and ran
    # it from the BestPractice clone instead. Both steps apply wherever a
    # repo declares sources, so both tools ship to every kind of repo.
    'precedent_source_names.py',
    'precedent_source_survey.py',
    'precedent_vendor_engine.py',
]

# A consumer needs everything a source set does, PLUS the three multi-source
# tools that only make sense once more than one tree is being resolved
# together -- see the docstring's "'consumer' closes" section. Built by
# extending ENGINE_FILES rather than listing all nine names flat, so a
# future addition to the shared engine (a new file every kind needs) only
# has to be added in one place.
CONSUMER_ENGINE_FILES = ENGINE_FILES[:-1] + [
    # precedent_resolve.py and precedent_session_practices.py were listed
    # here until 2026-09-13 and are now in ENGINE_FILES, so a practice set
    # gets them too -- see their entry there. Repeating them here is refused
    # by the duplicate guard below, which is how this was caught.
    # precedent_materialize.py and precedent_source_pins.py (the commit
    # each live source was synced at, 2026-10-05) joined them there on
    # 2026-10-17: a set's session file needs the first, which imports the
    # second.
    'precedent_sync_views.py',
    # precedent_source_names.py was listed here until 2026-11-01 and is now
    # in ENGINE_FILES, with precedent_source_survey.py -- see their entry
    # there. Repeating it here is refused by the duplicate guard below.
    # Named by a universal practice's own Install, so a consumer that
    # resolves that practice needs the file (added 2026-09-06, after
    # installing into a scratch repo exactly as INSTALL.md section 0
    # describes and running precedent_check.py on the result):
    #
    #   doc_lint.py      -- four enforced checks import it
    #                       (acronyms-glossary, deliverables-look-like-output,
    #                       doc-references-are-links, search-by-purpose).
    #                       Without it all four reported "did not import: No
    #                       module named 'doc_lint'" -- SKIPPED, which is
    #                       honest, and useless. It is also the light check
    #                       AGENTS.md tells every session to run before every
    #                       commit.
    #   doc_sync.py      -- two more (computed-numbers-in-scripts,
    #                       docs-track-models). Its PAIRS list is empty until
    #                       a repo fills it in, so it reports NOT APPLICABLE
    #                       there rather than failing.
    #   routing_audit.py -- routing-audit's Install names it as the practice's
    #                       implementation, so the check flagged its absence
    #                       as a violation in every consuming repo. It needs
    #                       only split_practices and precedent_paths, both
    #                       already here.
    # doc_lint.py and frontmatter_yaml.py MOVED TO ENGINE_FILES on
    # 2026-09-21 -- see their entry there. Repeating them here is refused by
    # the duplicate guard below, which is how a stray re-add gets caught.
    'doc_sync.py',
    'routing_audit.py',
    # ONE COPY OF THE TOOLS (2026-09-30, Morgan: "All your suggestions ...
    # let's do. Act!"). A consumer that mirrors the catalogue at
    # process/upstream/ ran these three from the mirror's tools/, the only
    # copy it had -- so the mirror carried all of BestPractice's tools/
    # beside the engine this list vendors into the repo's own tools/: 57
    # files twice, measured in a real consumer. Vendored here, the mirror
    # can leave tools/ out once the repo's own copy is whole (checkin.py,
    # _copy_carries_tools). precedent_local_edits.py comes with them because
    # checkin.py imports it for `push`.
    'checkin.py',
    'practice_audit.py',
    'precedent_local_edits.py',
    # Move tracked files or directories and repoint every reference in the
    # same change (rename-updates-links made mechanical; added 2026-09-17
    # from a consumer's repository reshape -- 366 files, 2,900 references,
    # four tranches). A consumer's own tools are what reshape its tree, so
    # the tool lives in the consumer half; a practice set moves nothing.
    'move_paths.py',
    # PRACTICE ENGINES A CONSUMER'S HOST SHIMS LOAD (2026-10-01). Until
    # 2026-09-30 a consumer ran these from the catalogue copy's tools/; when
    # the copy stopped carrying tools/ (ONE COPY OF THE TOOLS, above) they
    # were on neither list, so an update deleted them out from under the
    # shims that load them -- found taking that update into a consumer whose
    # renders, formatter, model audit, lease board and shared result cache
    # all load one of these by path. Each is a named practice's mechanism:
    #   doc_html.py      -- tabular-shared-renderer
    #   table_fmt.py     -- one-formatter-per-quantity
    #   model_audit.py   -- scripts-assert-properties (precedent_check runs
    #                       tools/model_audit.py; a consumer's own list is
    #                       tools/model_audit_host.json, never this file)
    #   lease_board.py   -- lease-in-flight-work
    #   (branch_store.py, the git store under the lease board and the
    #   cache, moved to ENGINE_FILES on 2026-10-08: land_queue.py imports
    #   it at module level, and a source set gets land_queue.py)
    #   result_cache.py  -- shared-result-cache
    #   reach_key.py     -- the memo key shared-result-cache keys on
    #   fact_ledger.py   -- gate-ledger (doc_sync and model_audit import it)
    #   content_record.py -- the file hashes fact_ledger checks reads with
    'doc_html.py',
    'table_fmt.py',
    'model_audit.py',
    'lease_board.py',
    'result_cache.py',
    'reach_key.py',
    'fact_ledger.py',
    'content_record.py',
    # title_case.py was listed here until 2026-09-19 and is now in
    # ENGINE_FILES -- build_todo_index.py imports it at module level and
    # moved into the shared list the same day, so a source set that got one
    # without the other would crash on its first real run. See the entry
    # there. Repeating it here is refused by the duplicate guard below.
    #
    # build_gotcha_index.py was listed here from 2026-09-16 (consumer-only:
    # "a source set materializes no catalogue of its own gotchas/*.md") and
    # moved to ENGINE_FILES on 2026-10-19, when a set turned out to keep
    # one. Repeating it here is refused by the duplicate guard below.
    # precedent_source_bootstrap.py is NOT re-listed here, for the same
    # reason precedent_check.py is not (see the note below): it was
    # consumer-only when this list was written -- the individual-source
    # SessionStart hook this repo ships as a template execs it, and in a
    # consuming repo the hook exec'd a path that did not exist -- and on
    # 2026-09-13 it was promoted into ENGINE_FILES, which this list already
    # inherits. Naming it in both halves would write it twice and record it
    # twice in every consumer's tracked manifest; the duplicate assertion
    # below now refuses that at import time rather than shipping it.
    # The REPLACEMENT channel for what a public repo's tracked files may not
    # carry. build_views.py excludes team- and individual-level sources from
    # a public repo's block and precedent_sync_views.py now keeps their text
    # out of its materialized tree -- and this is the tool that renders them
    # into .precedent/SESSION_PRACTICES.md instead, untracked, per session.
    # It was never vendored, so a consumer got the exclusion with no
    # replacement and those practices simply stopped binding there. Found
    # 2026-09-07 repairing a real public consumer's install: half a
    # mechanism shipped, and the missing half was the half that keeps the
    # rules in force.
    #
    # Promoted into ENGINE_FILES on 2026-09-13 -- a practice set needs the
    # same tool for the mirror-image reason -- so it is no longer re-listed
    # here. Same shape as precedent_check.py's note below, and the duplicate
    # guard is what caught both.
    # precedent_check.py is NOT re-listed here. It was consumer-only when
    # this list was written, and was later promoted into ENGINE_FILES
    # (a source set runs the enforced channel too) without being removed
    # from here -- so it arrived in this list twice, was written twice, and
    # landed twice in every consumer's tracked ENGINE_MANIFEST.json while
    # the seed reported one more file than it had. Harmless to the tree,
    # wrong in a tracked artifact, and invisible because writing a file
    # twice looks exactly like writing it once.
    'precedent_vendor_engine.py',  # last, same reason as ENGINE_FILES above
]

# A name in both halves would be written twice and recorded twice in the
# manifest -- see the note above, which is the incident this guards. Cheap,
# and at import time so no caller can miss it.
for _lst, _nm in ((ENGINE_FILES, 'ENGINE_FILES'),
                  (CONSUMER_ENGINE_FILES, 'CONSUMER_ENGINE_FILES')):
    _dupes = sorted({f for f in _lst if _lst.count(f) > 1})
    if _dupes:
        raise AssertionError(
            f'{_nm} lists {", ".join(_dupes)} more than once: the engine '
            f'would be written and recorded twice')

KINDS = {'source': ENGINE_FILES, 'consumer': CONSUMER_ENGINE_FILES}
DEFAULT_KIND = 'source'  # unchanged default -- see seed()'s docstring note
MANIFEST_NAME = 'ENGINE_MANIFEST.json'

# Engine files this tool once shipped and no longer does. A NAME, once
# vendored anywhere, never becomes safe to forget: the copy sitting in an
# adopter's tools/ outlives every list that could still name it.
#
# WHY A TOMBSTONE AND NOT A DERIVED SET. Both live mechanisms are keyed on
# the CURRENT lists -- _untracked_engine_files asks "known name, not in this
# manifest", and _remove_dropped_engine_files asks "in this manifest, not in
# this kind". A file renamed AWAY upstream is in neither: it is gone from
# KINDS, and a pre-2026-09-08 `seed` wrote a manifest that had already
# forgotten it while leaving it on disk. So it was invisible to every
# mechanism at once, which is how three real practice sets each sat on a
# dead `precedent_retire_path.py` with `status` reporting them healthy.
#
# Adding a name here is the cost of renaming an engine file, and it is the
# whole cost: KINDS says what an install should have, this says what it must
# no longer have.
RETIRED_ENGINE_FILES = {
    'precedent_retire_path.py':
        'renamed to precedent_decommission.py, 2026-09-07 '
        '(the mechanism sense of "retire" became "decommission")',
    'ladder_words.py':
        'replaced by set_words.py, 2026-10-17: the words are each set\'s own, '
        'declared in its precedent-source.json',
    'precedent_others_did.py':
        'moved to the ladder set as tools/ladder/others_did.py, 2026-10-17; '
        'its commit sorting stayed, as precedent_commit_owners.py',
    'precedent_upstream_review.py':
        'moved to the ladder set as tools/ladder/upstream_review.py, 2026-10-17; '
        'the engine finds a set\'s step_review through precedent_resolve.load_set_tool',
    'precedent_switchboard_offer.py':
        'retired with its SessionStart hook: one master maintainer per '
        'repository replaces the per-person switchboard offer (practice '
        'master-maintainer; S. Alexander Jacobson, decided)',
    'switchboard-offer.sh':
        'retired with precedent_switchboard_offer.py; '
        'maintainer-heartbeat.sh holds its SessionStart slot',
}
_SECOND_PASS_ENV = 'PRECEDENT_VENDOR_ENGINE_SECOND_PASS'
_WAS_COMMIT_ENV = 'PRECEDENT_REFRESH_WAS_COMMIT'  # the pre-refresh source_commit, for a second pass
# The first pass's Left-for-you list, as JSON, for the second pass to print.
# See _take_carried_left.
_CARRIED_LEFT_ENV = 'PRECEDENT_REFRESH_LEFT_FOR_YOU'

# --- Hook files: the .claude/hooks/*.sh adapter scripts --------------------
# Distinct from ENGINE_FILES above in two ways: they live in a different
# source directory (templates/harness/claude-code/hooks/, not tools/) and a
# different destination (.claude/hooks/, not tools/). Until now they were
# installed once by precedent_install.py's _harness() and never refreshed --
# "Update Vendors" refreshed tools/ and the catalogue and silently left the
# hook scripts wherever initial install had put them. That is the same gap
# ENGINE_FILES closed for tools/precedent_reply_check.py and
# tools/precedent_close_detect.py (see this file's docstring above): a fix
# that lands upstream and never reaches an already-vendored repo because
# nothing carries it there. The freshness-guard.sh shallow-clone false-
# positive (gotchas/gotcha-2026-09-13-on-a-shallow-clone-git-merge-base-between-two-different-bran.md) is the concrete incident this closes --
# every consumer that vendored before that fix landed would otherwise keep
# hitting it, forever, no matter how many times it ran "Update Vendors".
#
# Deliberately NOT folded into ENGINE_FILES/KINDS: that machinery assumes one
# shared source dir and one shared dest dir (both `tools/`). Reusing it here
# would mean smuggling a relative `../` path into a manifest key to reach
# outside tools/ -- workable, but a trap for the next reader who assumes
# every name in `files` resolves inside tools/. A second, smaller, explicitly
# separate mechanism is the honest shape, tracked in the SAME
# ENGINE_MANIFEST.json under its own `hook_files`/`hooks_sha256` keys so
# there is still one provenance record per repo, not two.
#
# HOW A HOOK LEAVES A CONSUMER (corrected 2026-09-24; this passage used to
# say no removal existed, which stopped being true on 2026-09-21). A hook
# the previous manifest recorded and upstream no longer ships, or one named
# in RETIRED_HOOK_FILES, is deleted by _remove_dropped_hook_files when its
# hash still matches. An UNTRACKED copy of a RETIRED_HOOK_FILES name --
# vendored before `hook_files` existed -- is deleted by
# retire_legacy_leftovers when its content matches the recogniser and
# nothing in .claude/settings.json still calls it. A hook upstream never
# shipped at all is the repo's own and nothing here touches it.
#
# .claude/settings.json is never OVERWRITTEN here.
# precedent_install.py's _harness() already leaves it alone once it exists,
# on purpose -- a consumer may have wired its own extra hooks alongside the
# vendored ones -- and a routine refresh has no business replacing a repo's
# own hook wiring. What a refresh DOES do, since 2026-09-25, is ADD the
# entry for a hook HOOK_WIRING says this repo's kind gets and that the repo
# neither wires nor declined -- see HOOK_WIRING below. It adds; it never
# edits or removes an entry that is already there.
HOOK_SOURCE_DIR = 'templates/harness/claude-code/hooks'
HOOK_DEST_DIR = '.claude/hooks'

# WHICH HOOKS EACH KIND OF REPO GETS -- declared, never inferred from what a
# repo happens to wire already (Morgan, 2026-09-25, strength: decided: "I
# like the lists of 'repos that [are of this type] get [these hooks]' --
# approved"). Keyed by KIND, never by repository: a repo nobody has ever
# heard of gets its kind's list, exactly like a repo on every list we keep.
#
# THE BUG THIS CLOSES (todo-2026-09-21-a-new-hook-cannot-reach-an-installed-
# consumer.md). Vendoring used to be gated on the repo's own settings.json
# alone, and a refresh never wrote that file -- so a hook added upstream
# could not reach a repo that was already installed. It was not vendored
# until it was wired, and wiring it meant naming a file that was not there
# yet. The engine read "not wired" as "declined", when for a new hook it
# only ever means "not yet". doc-lint-gate.sh made that a correctness bug:
# Markdown lint left CI on 2026-09-21 because the hook replaced it, so a
# repo that took the update and never got the hook lost lint entirely.
#
# HOW IT IS APPLIED (_hook_wiring_plan, _apply_hook_wiring). For each entry
# here, on each refresh: if the repo already runs that hook at that event
# (from ANY path -- a set that calls a script in place from its own
# bootstrap/ is already wired), or declared it in precedent.json's
# `declined_adapters`, nothing happens. Otherwise the entry is ADDED to
# .claude/settings.json, and the ordinary vendoring below -- still gated on
# wiring -- then delivers the file on the same run. Adding the entry first
# is what keeps the gate's own guarantee: no file is ever planted that
# nothing calls (hooks-on-disk-are-reachable).
#
# The two reasons the wiring gate existed both still hold, and this list is
# how each is kept rather than broken:
#   1. a source set and a consumer run different subsets of the one shared
#      hooks/ directory -- so each kind has its own list;
#   2. a repo that declined a hook stays declined -- by declaring it in
#      `declined_adapters` with a reason, never by leaving it unwired and
#      hoping the engine guesses.
#
# Each entry: (event, matcher or None, hook file, arguments). `{base}` in
# the arguments is the repo's base branch, read off the freshness-guard
# entries it already has; where there are none the entry is reported and
# left for a person, never guessed. A manifest with no `kind` (vendored
# before kinds existed) gets NO list applied: guessing a kind is how a
# consumer would receive a set's hooks.
#
# ADDING A HOOK (practice: new-hook-joins-the-registry). A new *.sh in
# HOOK_SOURCE_DIR goes on a kind's list here AND into that kind's template
# -- templates/harness/claude-code/settings.json for a consumer,
# precedent_bootstrap_source.py's settings payload for a set -- or into
# HOOKS_NO_KIND with the reason no kind gets it. precedent_check.py's
# `new-hook-joins-the-registry` refuses a tree where any of those disagree.
_SEEDED_PROMPT_MATCHER = ('mcp__.*__(create_session|create_trigger|'
                          'update_trigger|fire_trigger|send_later)')
# The merge gate fires on the GitHub MCP server's merge tool and on Bash,
# where it looks for `gh pr merge` and exits at once on anything else.
MERGE_GATE_MATCHER = 'Bash|mcp__.*__merge_pull_request'
# The workflow-write gate fires on the tools that write a file straight onto
# GitHub, the one route a push gate never sees (ci-workflow-approved).
WORKFLOW_WRITE_MATCHER = 'mcp__.*__(create_or_update_file|push_files)'
# THE LAST ENTRIES THIS LIST TAKES (2026-10-07). One per hook event, every
# tool, all running .claude/hooks/precedent-hooks.sh with the event's name,
# which runs whatever tools/hook_wiring.json and process/practice_hooks.json
# list for it. A hook added from now on goes in tools/hook_wiring.json, never
# here: an entry here is a change to .claude/settings.json in every
# repository, which Claude Code's auto mode holds for the person's yes, and
# Morgan's call that day was that Update Vendors should no longer ask.
# verify_harness's check_hook_wiring_takes_no_new_hook holds the list to it.
DISPATCH_EVENTS = ('SessionStart', 'UserPromptSubmit', 'PreToolUse',
                   'PostToolUse', 'Stop')
DISPATCH_WIRING = tuple((ev, None, 'precedent-hooks.sh', ev)
                        for ev in DISPATCH_EVENTS)
HOOK_WIRING = {
    'consumer': (
        ('SessionStart', None, 'session-start.sh', ''),
        ('SessionStart', None, 'freshness-guard.sh', 'session-start {base}'),
        ('SessionStart', None, 'commit-identity.sh', ''),
        ('UserPromptSubmit', None, 'reply-gate.sh', ''),
        ('UserPromptSubmit', None, 'freshness-guard.sh', 'user-prompt {base}'),
        ('PreToolUse', 'Edit|Write|NotebookEdit', 'precedent-paths.sh', ''),
        ('PreToolUse', 'Edit|Write|NotebookEdit|Bash', 'freshness-guard.sh',
         'pre-write {base}'),
        # Added to the consumer list by the 2026-09-25 sweep: shipped and
        # wired in this repo since 2026-09-22, and never in the consumer
        # template, so no consumer ever received it. Its reason applies to
        # a consumer unchanged -- a session rooted one directory above the
        # repo runs none of its SessionStart hooks (gotcha-2026-09-13), and
        # this is the only other moment commit-identity.sh gets to run.
        ('PreToolUse', 'Edit|Write|NotebookEdit|Bash', 'commit-identity-once.sh', ''),
        ('PreToolUse', 'Bash', 'doc-lint-gate.sh', ''),
        ('PreToolUse', _SEEDED_PROMPT_MATCHER, 'seeded-prompt-gate.sh', ''),
        # Everything CI used to run on a push, run before it (2026-09-25).
        ('PreToolUse', 'Bash', 'push-check-gate.sh', ''),
        # No wait loop on pgrep -f, which always finds itself (2026-10-01).
        ('PreToolUse', 'Bash', 'wait-loop-gate.sh', ''),
        # The same check before a merge through GitHub, which no push gate
        # sees (spec/BRANCH_TIERS_PLAN.md, hole 1).
        ('PreToolUse', MERGE_GATE_MATCHER, 'merge-check-gate.sh', ''),
        # ...and after it, on the merge commit itself, since the base can
        # move between the check and the merge (2026-09-30).
        ('PostToolUse', MERGE_GATE_MATCHER, 'merge-check-gate.sh', ''),
        # No workflow file written straight onto GitHub, past the push gate
        # that checks its approval (2026-09-26).
        ('PreToolUse', WORKFLOW_WRITE_MATCHER, 'workflow-write-gate.sh', ''),
        # Only a fresh render of a registered document reaches a link; a
        # page typed by hand never meets a model check (2026-10-05).
        ('PreToolUse', 'Artifact', 'artifact-publish-gate.sh', ''),
        ('Stop', None, 'stop-git-check.sh', ''),
        ('Stop', None, 'stop-reply-check.sh', ''),
        *DISPATCH_WIRING,
    ),
    # precedent-individual-bootstrap.sh is not here: it is rendered from a
    # .template by precedent_bootstrap_source.py, not shipped as a *.sh this
    # engine copies, and every set is created with it wired.
    'source': (
        ('SessionStart', None, 'precedent-universal-catalogue.sh', ''),
        ('SessionStart', None, 'freshness-guard.sh', 'session-start {base}'),
        ('SessionStart', None, 'commit-identity.sh', ''),
        ('UserPromptSubmit', None, 'freshness-guard.sh', 'user-prompt {base}'),
        ('PreToolUse', 'Edit|Write|NotebookEdit|Bash', 'freshness-guard.sh',
         'pre-write {base}'),
        ('PreToolUse', 'Bash', 'doc-lint-gate.sh', ''),
        # Added to the set list by the 2026-09-25 sweep. The practice it
        # enforces (seeded-prompt-names-its-origin) is universal, a session
        # in a set can spawn sessions like any other, and the hook needs
        # nothing but bash and jq -- no engine file a set lacks.
        ('PreToolUse', _SEEDED_PROMPT_MATCHER, 'seeded-prompt-gate.sh', ''),
        # A set runs no CI at all (source-sets-run-no-ci), so this is the
        # only thing that runs its checks before a push (2026-09-25).
        ('PreToolUse', 'Bash', 'push-check-gate.sh', ''),
        ('PreToolUse', 'Bash', 'wait-loop-gate.sh', ''),
        ('PreToolUse', MERGE_GATE_MATCHER, 'merge-check-gate.sh', ''),
        ('PostToolUse', MERGE_GATE_MATCHER, 'merge-check-gate.sh', ''),
        ('PreToolUse', WORKFLOW_WRITE_MATCHER, 'workflow-write-gate.sh', ''),
        *DISPATCH_WIRING,
    ),
}
# A hook that needs more than the harness's default time gets its own
# `timeout` (seconds) on the entry a refresh adds. push-check-gate.sh can run
# BestPractice's whole harness, about six minutes, and enforces its own
# 840-second deadline inside this one, so an expiry refuses the push instead
# of the harness killing the hook -- which it treats as a non-blocking error,
# letting the push through unchecked.
HOOK_TIMEOUTS = {'push-check-gate.sh': 900, 'merge-check-gate.sh': 900,
                 # Whatever it runs carries its own timeout, inside this one.
                 'precedent-hooks.sh': 900}
# Shipped in HOOK_SOURCE_DIR and on NO kind's list, each with the reason. A
# repo that wires one itself still has it vendored and kept current -- the
# wiring gate below still applies -- but no refresh adds it anywhere.
HOOKS_NO_KIND = {
    'commit-identity-push-gate.sh':
        'runs tools/check_commit_author.py and tools/check_commit_dates.py, '
        'which every repo\'s push check already runs on every push '
        '(precedent_push_check.IDENTITY_CHECKS), so wiring it everywhere '
        'would run them twice; a repo that wires it keeps it',
}


def _hook_file_names(hooks_dir):
    """Every real (non-template) hook script BestPractice SHIPS at this
    source directory -- not what any one repo wants. `.template` files (e.g.
    individual-source-bootstrap.sh.template) are a different mechanism
    (rendered per-source, not copied verbatim) and are excluded by the glob.

    Callers vendoring INTO a repo must intersect this with
    _wired_hook_names(dest_root) -- see that function's docstring for why:
    the shared hooks/ directory holds scripts that only a practice SET wires
    (precedent-universal-catalogue.sh) alongside ones only a CONSUMER wires,
    and vendoring the full glob into every repo regardless of kind is
    exactly how hooks-on-disk-are-reachable's own incident happened."""
    if not hooks_dir.is_dir():
        return []
    return sorted(p.name for p in hooks_dir.glob('*.sh'))


_HOOK_CMD_RE = re.compile(r'hooks/([\w.-]+\.sh)')
# Any hook script a command names, wherever it lives. Used ONLY to describe
# what a repo already wires, never to decide what to vendor -- see
# _wired_hook_names_anywhere.
_HOOK_CMD_ANY_RE = re.compile(r'([\w.-]+\.sh)')


def _wired_hook_names(dest_root):
    """Hook script basenames `dest_root`'s OWN .claude/settings.json
    actually wires -- the same regex precedent_install.py's _harness() uses
    to decide what to copy at initial install.

    THE BUG THIS CLOSES. A first version of hook-vendoring vendored every
    `*.sh` HOOK_SOURCE_DIR contains, unconditionally. That is wrong for two
    reasons at once: a source practice set and a consumer repo wire
    different subsets of the same shared hooks/ directory (only a set wires
    precedent-universal-catalogue.sh, only a consumer's settings.json wires
    the rest), and a repo that deliberately declined an adapter (see
    tools/precedent_check.py's hooks-on-disk-are-reachable and its
    `declined_adapters` mechanism) must stay declined -- a routine refresh
    re-planting a hook nobody wired is exactly the orphan that check exists
    to catch. Caught here, before ever shipping, by running verify_harness.py
    before push: `tools/precedent_install.py yields a project whose own
    gates come back clean` failed with exactly that VIOLATION the moment
    this vendored precedent-universal-catalogue.sh into a plain consumer
    install. Scoping to what settings.json already wires makes this
    impossible by construction -- there is no name to vendor that the repo
    did not already choose to wire.

    Returns an empty set, never an error, when settings.json does not exist
    yet: INSTALL.md's own order writes it (precedent_install.py) before this
    tool ever runs, so an absence here means "nothing to reconcile yet", not
    "broken" (practice: fail-gracefully)."""
    return _settings_hook_names(dest_root, _HOOK_CMD_RE)


def _wired_hook_names_anywhere(dest_root):
    """Hook script basenames this repo wires from ANY path, not only from
    `.claude/hooks/`.

    REPORTING ONLY, and the separation from `_wired_hook_names` above is the
    whole point. That function decides what gets VENDORED, and it is right to
    look only under `.claude/hooks/` -- a repo that calls a script in place
    from somewhere else in its own tree does not want a second copy planted
    beside it. Widening the vendoring test would plant exactly that.

    What the narrow test cannot do is describe the repo truthfully, and the
    NOTE was using it for both jobs. Measured 2026-09-22 in
    `precedent-individual`, which authors these scripts and wires four of them
    straight out of its own tracked `bootstrap/` -- its settings.json says so
    in as many words: *"bootstrap/ IS a tracked directory of this repo, so
    every entry calls its script in place -- one file, no second copy to drift
    from it."* The refresh told it that `commit-identity.sh`,
    `freshness-guard.sh` and `precedent-universal-catalogue.sh` were "not
    wired in this repo's own .claude/settings.json". All three are wired, on
    consecutive lines of that file.

    That is worse than noise, because the NOTE beside it says to break the
    loop by hand -- copy the entry from upstream's settings.json, re-run, and
    the file arrives. Following that advice here would plant the second copy
    the repo deliberately does not keep, and the drift would look like a
    hand-edit months later. So the NOTE now names these separately and tells
    the reader there is nothing to do about them.
    """
    return _settings_hook_names(dest_root, _HOOK_CMD_ANY_RE)


_HOOK_CMD_PATH_RE = re.compile(r'([\w.${}/-]*?)([\w.-]+\.sh)\b')


def _wired_hook_paths(dest_root):
    """-> {basename: {repo-relative path}} for every hook script this repo's
    .claude/settings.json runs, wherever it lives -- the paths behind
    _wired_hook_names_anywhere, for saying WHICH copy is wired."""
    settings_path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    try:
        settings = json.loads(settings_path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return {}
    out = collections.defaultdict(set)
    for group in (settings.get('hooks') or {}).values():
        for entry in group if isinstance(group, list) else ():
            for h in (entry or {}).get('hooks', []) if isinstance(entry, dict) else ():
                cmd = (h.get('command', '') or '').replace('"', '').replace("'", '')
                for where, name in _HOOK_CMD_PATH_RE.findall(cmd):
                    for lead in ('$CLAUDE_PROJECT_DIR/', '${CLAUDE_PROJECT_DIR}/', './'):
                        if where.startswith(lead):
                            where = where[len(lead):]
                    if '$' not in where and not where.startswith('/'):
                        out[name].add(where + name)
    return dict(out)


def _settings_hook_names(dest_root, pattern):
    """The shared walk behind the two functions above, so a change to how
    settings.json is read cannot reach one and miss the other.

    Returns an empty set, never an error, when settings.json does not exist
    yet: INSTALL.md's own order writes it (precedent_install.py) before this
    tool ever runs, so an absence here means "nothing to reconcile yet", not
    "broken" (practice: fail-gracefully)."""
    settings_path = dest_root / '.claude' / 'settings.json'
    if not settings_path.is_file():
        return set()
    try:
        settings = json.loads(settings_path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return set()
    names = set()
    for group in (settings.get('hooks') or {}).values():
        for entry in group:
            for h in entry.get('hooks', []):
                m = pattern.search(h.get('command', '') or '')
                if m:
                    names.add(m.group(1))
    return names



_BASE_BRANCH_RE = re.compile(
    r'freshness-guard\.sh\s+(?:session-start|user-prompt|pre-write)\s+(\S+)')


def _declined_hook_names(dest_root):
    """Basenames of the hooks this repo declares in precedent.json's
    `declined_adapters` -- the one way a repo says it does not want a hook
    its kind gets. A decline without a reason still counts here: the
    reason is precedent_check.py's business (hooks-on-disk-are-reachable
    reports it), and re-wiring a hook somebody said no to, because they
    forgot to say why, would be the worse error."""
    try:
        cfg = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return set()
    return {pathlib.PurePosixPath(str(e['path'])).name
            for e in (cfg.get('declined_adapters') or [])
            if isinstance(e, dict) and e.get('path')}


def _wiring_base_branch(dest_root, commands):
    """-> (base, source) for a freshness-guard.sh entry the refresh writes:
    the branch an existing entry already passes, else precedent.json's
    `base_branch`, else (None, None).

    The precedent.json fallback, 2026-10-02. Until then only an existing
    entry counted, so a repo that had never run the guard -- a classic
    install migrated onto the loader -- could not get it from a refresh:
    the NOTE said "not guessed. Wire it by hand", and the harness refuses a
    session hand-editing .claude/settings.json, so the remedy it printed
    was one no session could carry out. precedent.json's base_branch is not
    a guess: it is the repo's own declaration, the one _agents_md_subs
    already reads for the same purpose. An existing entry still wins, so a
    repo whose guard deliberately watches another branch keeps it."""
    for cmd in (c for cs in commands.values() for c in cs):
        m = _BASE_BRANCH_RE.search(cmd)
        if m:
            return m.group(1), 'an existing freshness-guard.sh entry'
    try:
        branch = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                            .read_text(encoding='utf-8')).get('base_branch')
    except (OSError, ValueError, AttributeError):
        branch = None
    if isinstance(branch, str) and branch.strip() \
            and not any(ch.isspace() for ch in branch.strip()):
        return branch.strip(), "precedent.json's base_branch"
    return None, None


def _hook_wiring_plan(dest_root, kind, hooks_src_dir):
    """-> (to_add, unresolved): HOOK_WIRING[kind] entries this repo does not
    run yet and should, and entries it should but that cannot be written
    without a guess.

    Pure: reads, never writes. refresh() asks it before deciding whether a
    run at an unchanged commit has anything to do, and _apply_hook_wiring
    asks it again at write time.

    An entry is ALREADY SATISFIED when any command at that event names the
    hook file from any path -- `.claude/hooks/`, a set's own `bootstrap/`,
    anything -- and carries the entry's mode word where it has one
    (freshness-guard.sh runs three times, once per mode). The matcher is
    deliberately not compared: a repo that runs doc-lint-gate.sh under a
    wider matcher of its own already runs it, and a second entry would run
    it twice.

    Nothing is planned for a hook upstream does not ship at this commit
    (an old ref), one the repo declined, one RETIRED_HOOK_FILES names, or
    a kind this module does not know -- the last is how a manifest with no
    `kind` stays untouched rather than guessed at."""
    entries = HOOK_WIRING.get(kind)
    if not entries:
        return [], []
    settings_path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    if not settings_path.is_file():
        return [], []
    try:
        settings = json.loads(settings_path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return [], []
    shipped = set(_hook_file_names(hooks_src_dir)) - set(RETIRED_HOOK_FILES)
    declined = _declined_hook_names(dest_root)
    hooks = settings.get('hooks') if isinstance(settings, dict) else None
    hooks = hooks if isinstance(hooks, dict) else {}
    commands = {}
    for event, groups in hooks.items():
        for g in groups if isinstance(groups, list) else []:
            for h in (g.get('hooks') or []) if isinstance(g, dict) else []:
                commands.setdefault(event, []).append(
                    str((h or {}).get('command') or ''))
    base, _source = _wiring_base_branch(dest_root, commands)
    to_add, unresolved = [], []
    for event, matcher, name, args in entries:
        if name not in shipped or name in declined:
            continue
        mode = args.split()[0] if args else None
        if any(re.search(r'(^|[/\s])' + re.escape(name) + r'(\s|$)', c)
               and (mode is None or mode in c.split())
               for c in commands.get(event, [])):
            continue
        if '{base}' in args and base is None:
            unresolved.append((event, matcher, name, args))
            continue
        to_add.append((event, matcher, name,
                       args.replace('{base}', base or '')))
    return to_add, unresolved


def _add_hook_entry(hooks, event, matcher, command, timeout=None):
    """Append one command entry to a settings.json `hooks` mapping: into the
    first group at `event` with the same matcher, or a new group at the end.
    Add-only -- nothing already there is edited, moved or removed. The one
    writer for both callers below, so the two cannot disagree about where an
    entry goes."""
    entry = collections.OrderedDict([('type', 'command'), ('command', command)])
    if timeout is not None:
        entry['timeout'] = timeout
    groups = hooks.setdefault(event, [])
    home = next((g for g in groups if isinstance(g, dict)
                 and g.get('matcher') == matcher
                 and isinstance(g.get('hooks'), list)), None)
    if home is None:
        home = collections.OrderedDict()
        if matcher is not None:
            home['matcher'] = matcher
        home['hooks'] = []
        groups.append(home)
    home['hooks'].append(entry)


PRACTICE_HOOKS_FILE = 'process/practice_hooks.json'


def _settings_commands(dest_root, event):
    settings_path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    try:
        hooks = json.loads(settings_path.read_text(encoding='utf-8')).get('hooks') or {}
    except (OSError, ValueError, AttributeError):
        return None
    return [str((h or {}).get('command') or '')
            for g in (hooks.get(event) or []) if isinstance(g, dict)
            for h in (g.get('hooks') or [])]


def _registered_practice_hooks(dest_root):
    try:
        data = json.loads((pathlib.Path(dest_root) / PRACTICE_HOOKS_FILE)
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [(h.get('event'), h.get('matcher'), h.get('command'))
            for h in (data.get('hooks') or []) if isinstance(h, dict)]


def _practice_hooks_to_register(dest_root, entries):
    """-> the declared (event, matcher, command) entries .claude/settings.json
    does not already run (any command at that event naming the same script,
    from any path), or None when the repo has no settings.json -- it runs no
    Claude Code hooks from its tree."""
    out = []
    for event, matcher, command in entries:
        have = _settings_commands(dest_root, event)
        if have is None:
            return None
        words = command.split()
        script = (words[1] if len(words) > 1 else command).rsplit('/', 1)[-1]
        if not any(script in c for c in have):
            out.append((event, matcher, command))
    return out


def add_practice_hooks(dest_root, entries):
    """Write the hooks practices in force declare (build_views.practice_hooks)
    into PRACTICE_HOOKS_FILE, which .claude/hooks/precedent-hooks.sh runs.
    -> [commands it did not list before]. Writes nothing, and returns [],
    when the repo has no .claude/settings.json.

    NOT INTO .claude/settings.json (since 2026-10-07). Until then each was
    added there, and Claude Code's auto mode holds a commit touching .claude/
    for the person's yes, so a set adding a hook-declaring practice meant a
    question in every repository that declares it (precedent_hooks.py). One
    already wired in settings.json before that date stays there, and is left
    out of this file so it never runs twice. The file is regenerated whole:
    a practice that stops declaring a hook drops out of it."""
    todo = _practice_hooks_to_register(dest_root, entries)
    if todo is None:
        return []
    before = {c for _e, _m, c in _registered_practice_hooks(dest_root)}
    path = pathlib.Path(dest_root) / PRACTICE_HOOKS_FILE
    text = json.dumps({
        '_comment': 'Generated by tools/precedent_sync_views.py from the '
                    'hooks: fields of the practices in force; run by '
                    '.claude/hooks/precedent-hooks.sh. Never edit by hand.',
        'hooks': [collections.OrderedDict([('event', e), ('matcher', m),
                                           ('command', c)]) for e, m, c in todo],
    }, indent=2, ensure_ascii=False) + '\n'
    if todo or path.is_file():
        old = path.read_text(encoding='utf-8') if path.is_file() else None
        if old != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
    return [c for _e, _m, c in todo if c not in before]


def missing_practice_hooks(dest_root, entries):
    """-> the (event, matcher, command) entries neither .claude/settings.json
    nor PRACTICE_HOOKS_FILE runs yet, writing nothing: what `--check`
    reports."""
    todo = _practice_hooks_to_register(dest_root, entries)
    if not todo:
        return []
    have = set(_registered_practice_hooks(dest_root))
    return [t for t in todo if t not in have]


def _apply_hook_wiring(dest_root, kind, hooks_src_dir):
    """ADD the settings.json entries _hook_wiring_plan names. -> [added]

    Add-only, and that is the whole safety argument: an entry already in
    the file is never edited, moved or removed, so a repo's own hooks,
    its own matchers and its own order all survive. A new entry joins the
    first group at its event with the same matcher (no matcher for
    SessionStart/UserPromptSubmit/Stop), or a new group at the end.

    Written by a tool, never by the session: the harness refuses a session
    hand-editing .claude/settings.json, and precedent_bootstrap_source.py's
    ensure_hook_wired already showed the refusal does not reach a vendored
    tool writing entries the engine defines. Said out loud on every run
    that adds something, with how to decline instead."""
    to_add, unresolved = _hook_wiring_plan(dest_root, kind, hooks_src_dir)
    for event, matcher, name, args in unresolved:
        print(f"NOTE: precedent_vendor_engine: {name} ({event}"
              f"{', ' + matcher if matcher else ''}) is on the {kind} hook "
              f"list and this repo does not run it, but its entry needs the "
              f"repo's base branch, and neither a freshness-guard.sh entry "
              f"here nor precedent.json's base_branch says what that is -- "
              f"not guessed. Set base_branch in precedent.json and re-run "
              f"the refresh, or decline it in precedent.json's "
              f"declined_adapters with the reason.", file=sys.stderr)
    if not to_add:
        return []
    settings_path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    data = json.loads(settings_path.read_text(encoding='utf-8'),
                      object_pairs_hook=collections.OrderedDict)
    hooks = data.setdefault('hooks', collections.OrderedDict())
    before_cmds = [str((h or {}).get('command') or '')
                   for gs in hooks.values() if isinstance(gs, list)
                   for g in gs if isinstance(g, dict)
                   for h in (g.get('hooks') or [])]
    added = []
    for event, matcher, name, args in to_add:
        cmd = f'$CLAUDE_PROJECT_DIR/{HOOK_DEST_DIR}/{name}' + (
            f' {args}' if args else '')
        _add_hook_entry(hooks, event, matcher, cmd, HOOK_TIMEOUTS.get(name))
        added.append(f'{event}: {name}' + (f' {args}' if args else ''))
    settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False)
                             + '\n', encoding='utf-8')
    based = ''
    if any(n == 'freshness-guard.sh' for _, _, n, _ in to_add):
        _b, source = _wiring_base_branch(dest_root, {})
        if source and not any(_BASE_BRANCH_RE.search(c) for c in before_cmds):
            based = (f" The freshness-guard.sh entries watch {_b!r}, from "
                     f"{source}.")
    print(f"precedent_vendor_engine refresh: wired {len(added)} hook "
          f"entr{'y' if len(added) == 1 else 'ies'} this repo's kind "
          f"({kind}) gets and it did not run yet, into .claude/settings.json "
          f"-- added only, nothing already there was changed: "
          f"{'; '.join(added)}.{based} To opt out of one, remove its entry and "
          f"declare it in precedent.json's declined_adapters with the "
          f"reason; a later refresh then leaves it alone.")
    return added

# THE READ-ONLY ALLOW RULES A REFRESH ADDS (2026-10-14, a consuming
# repository's Update Vendors). Its .claude/settings.json allowed none of the
# engine's read-only tools, because a refresh wired hooks into a consumer but
# never merged permissions: a session's `precedent_show.py` read then went to
# auto mode's classifier, which refused it beside an unrelated denied call,
# and Claude Code put a "3 consecutive actions were blocked" dialog on the
# person's phone for a read. The rules themselves are the settings template's
# (SETTINGS_TEMPLATE), read from the commit being vendored, so there is one
# list; this names which of its tools only read and so are safe to add
# without a person choosing each. Morgan, 2026-10-14 (strength: decided):
# "let session start add the read-only Precedent tools to the allow list".
# A repo that does not want one lists it in precedent.json's
# `declined_allow_rules`; a later refresh then leaves it out.
SETTINGS_TEMPLATE = 'templates/harness/claude-code/settings.json'
READ_ONLY_ALLOW_TOOLS = ('precedent_show.py', 'precedent_paths.py',
                         'precedent_gate.py', 'precedent_check.py',
                         'precedent_session_check.py', 'doc_lint.py',
                         'routing_audit.py', 'practice_audit.py')
DECLINED_ALLOW_KEY = 'declined_allow_rules'
# THE ALLOW-LIST ANSWER IS KEPT IN THE REPOSITORY (Morgan, 2026-11-02: "I
# should get a reminder with update vendors to say that for any BP repo that
# I didn't say that for previously"). Update Vendors offered the allow-list
# change once per run among its other questions, and in one repository it
# went unanswered for over two weeks without his noticing. His answer is
# recorded here, the way a copy-in answer is: a yes is never asked again, a
# no stops the refresh adding the rules and is never raised again.
ALLOW_LIST_KEY = 'allow_list_answer'
ALLOW_LIST_SENTENCE = 'Commit the .claude/settings.json allow-list change'


def allow_list_answer(dest_root):
    """-> 'yes', 'no' or None: the person's recorded answer to the
    allow-list change in precedent.json's ALLOW_LIST_KEY."""
    try:
        cfg = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    rec = cfg.get(ALLOW_LIST_KEY) if isinstance(cfg, dict) else None
    answer = rec.get('answer') if isinstance(rec, dict) else None
    return answer if answer in ('yes', 'no') else None


def record_allow_list_answer(dest_root, answer, answered_by):
    """Record the person's answer to the allow-list change. -> (changed,
    what happened or why not). `answered_by` carries a date and their words
    in quotes, as a copy-in answer does; the name may be left out when the
    run does not know it."""
    answer = str(answer).strip().lower()
    if answer not in ('yes', 'no'):
        return False, f'the allow-list answer must be yes or no, not {answer!r}'
    if not _ANSWER_DATE.search(answered_by or '') \
            or not _ANSWER_QUOTE.search(answered_by or ''):
        return False, ('the allow-list answer needs a date and the person\'s '
                       'words in quotes ("Name, YYYY-MM-DD: \\"...\\"")')
    path = pathlib.Path(dest_root) / 'precedent.json'
    try:
        cfg = json.loads(path.read_text(encoding='utf-8'),
                         object_pairs_hook=collections.OrderedDict)
    except (OSError, ValueError):
        return False, 'there is no readable precedent.json'
    want = {'answer': answer, 'answered_by': answered_by}
    if cfg.get(ALLOW_LIST_KEY) == want:
        return False, f'"{answer}" was already recorded'
    cfg[ALLOW_LIST_KEY] = want
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True, f'recorded "{answer}" in precedent.json\'s {ALLOW_LIST_KEY}'


def strip_refresh_allow_rules(dest_root, head_text):
    """Take back out of .claude/settings.json every allow or ask rule the
    refresh adds (is_read_only_allow_rule, _is_engine_ask_rule) that
    `head_text`, the committed settings, does not have: what a recorded no
    leaves behind from this run or an earlier one. Nothing else in the file
    is touched. -> [rules removed]."""
    path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'),
                          object_pairs_hook=collections.OrderedDict)
        head = json.loads(head_text) if head_text else {}
    except (OSError, ValueError):
        return []
    perms = data.get('permissions') if isinstance(data, dict) else None
    if not isinstance(perms, dict):
        return []
    hp = (head.get('permissions') if isinstance(head, dict) else None) or {}
    removed = []
    for key, ours in (('allow', is_read_only_allow_rule), ('ask', _is_engine_ask_rule)):
        had = set(hp.get(key) or []) if isinstance(hp, dict) else set()
        rules = perms.get(key)
        if not isinstance(rules, list):
            continue
        keep = [r for r in rules if r in had or not ours(r)]
        removed += [r for r in rules if r not in keep]
        if keep or key in hp:
            perms[key] = keep
        else:
            perms.pop(key)
    if not perms and 'permissions' not in (head if isinstance(head, dict) else {}):
        data.pop('permissions')
    if removed:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    return removed
_ALLOW_RULE_RE = re.compile(r'^Bash\(python3 tools/([\w.-]+)( \*)?\)$')
# EVERY ENGINE TOOL IS ALLOWED (Morgan, 2026-10-17: "why not include all on
# that list"). One allow rule covers every tools/precedent_*.py, so a new
# engine tool needs no settings change and no approval in any repository.
# From 2026-10-17 to 2026-10-18 the template also listed the tools that
# land, produce, merge or update other repositories under permissions.ask;
# Claude Code applies ask before allow, auto mode included, so every
# Booked, Produce, merge and Update Vendors stopped for a click Morgan
# always gave (2026-10-18: "I urgently need a fix so you stop asking me so
# much"). The list is gone: when work moves is the rules' call (go-update,
# produce), checked by the tools themselves.
ENGINE_ALLOW_RULE = 'Bash(python3 tools/precedent_*)'
# ATTACHING A DECLARED PRACTICE SOURCE NEVER STOPS FOR A CLICK (Morgan,
# 2026-10-27: "This is a high priority fix"). AGENTS.md tells every session
# to attach its practice sources silently at the start; with no allow rule
# for add_repo, register_repo_root or the clone add_repo's reply prescribes,
# a session started from a phone sat at a permission prompt until he came
# back, sometimes half an hour later. The two MCP rules are in the settings
# template. Claude Code cannot filter an MCP rule by argument, so the
# add_repo one also covers attaching with push access, to any repository:
# it is limited only by the person's own GitHub access, which add_repo
# checks itself. The clone rules can be narrowed, to the GitHub owners of
# the sources declared here (attach_clone_rules), in the two shapes the
# reply prescribes: with and without GIT_LFS_SKIP_SMUDGE=1.
ATTACH_ALLOW_RULES = ('mcp__claude-code-remote__add_repo',
                      'mcp__claude-code-remote__register_repo_root')
_CLONE_RULE_RE = re.compile(
    r'^Bash\((?:GIT_LFS_SKIP_SMUDGE=1 )?git clone (?:--depth 1 )?'
    r'https://github\.com/[\w.-]+/\*\)$')


def clone_allow_rules(owners):
    """-> the Bash allow rules for cloning any repository of `owners` the
    way add_repo's reply says to, each owner's four shapes, in order."""
    out = []
    for owner in owners:
        if not re.fullmatch(r'[\w.-]+', owner or ''):
            continue
        for env in ('GIT_LFS_SKIP_SMUDGE=1 ', ''):
            for depth in ('--depth 1 ', ''):
                rule = f'Bash({env}git clone {depth}https://github.com/{owner}/*)'
                if rule not in out:
                    out.append(rule)
    return out


def source_owners(root):
    """-> the GitHub owners of the practice sources this repository and its
    person declare (precedent_hooks._attach_hints: the individual set, the
    sets it brings, PRECEDENT_SOURCE_BASE_URL), sorted. [] when none is
    known here, as in a fresh container before the individual set is
    attached: rules written by an earlier refresh stay in the file."""
    here = str(pathlib.Path(__file__).resolve().parent)
    sys.path.insert(0, here)
    try:
        import precedent_hooks
        hints = precedent_hooks._attach_hints(pathlib.Path(root))
    except Exception:                                        # noqa: BLE001
        return []
    finally:
        sys.path.remove(here)
    owners = {v.split('/')[0] for v in hints.values() if v}
    return sorted(o for o in owners if re.fullmatch(r'[\w.-]+', o))


def attach_clone_rules(root):
    """-> clone_allow_rules for source_owners(root)."""
    return clone_allow_rules(source_owners(root))


def _refresh_allow_rules(kind, template_text, root):
    """-> (allow, ask) the refresh adds to a repository of `kind`. A
    consumer gets the settings template's engine rules and the attach
    rules; a practice set (kind 'source') only the attach rules, since a
    session rooted in a set attaches the sets it brings too, and its
    settings come from precedent_bootstrap_source.py, not the template
    (2026-10-28: sessions rooted in practice sets still prompted). A
    manifest with no kind gets nothing guessed for it."""
    if kind == 'consumer':
        return (read_only_allow_rules(template_text) + attach_clone_rules(root),
                engine_ask_rules(template_text))
    if kind == 'source':
        return list(ATTACH_ALLOW_RULES) + attach_clone_rules(root), []
    return [], []


def is_attach_allow_rule(rule):
    """True for a rule that lets a session attach and clone a practice
    source without a prompt: ATTACH_ALLOW_RULES and the clone rules."""
    return isinstance(rule, str) and (rule in ATTACH_ALLOW_RULES
                                      or bool(_CLONE_RULE_RE.match(rule)))


def _is_engine_ask_rule(rule):
    """True for an ask rule the template ships: one naming an engine tool
    (tools/precedent_*.py), or the GitHub merge."""
    return isinstance(rule, str) and (
        rule == 'mcp__github__merge_pull_request'
        or bool(re.match(r'^Bash\(python3 \*?tools/precedent_[\w.-]+\.py\b', rule)))


def is_read_only_allow_rule(rule):
    """True for `Bash(python3 tools/X)` or `Bash(python3 tools/X *)` where X
    is one of READ_ONLY_ALLOW_TOOLS, for ENGINE_ALLOW_RULE, and for the
    attach rules (is_attach_allow_rule), which read a repository the person
    can already read and change nothing here."""
    if rule == ENGINE_ALLOW_RULE or is_attach_allow_rule(rule):
        return True
    m = _ALLOW_RULE_RE.match(rule) if isinstance(rule, str) else None
    return bool(m) and m.group(1) in READ_ONLY_ALLOW_TOOLS


def read_only_allow_rules(template_text):
    """-> the settings template's allow rules for an engine tool (the read-only
    ones by name, and ENGINE_ALLOW_RULE), in the template's order. [] for
    text that does not parse."""
    try:
        rules = (json.loads(template_text).get('permissions') or {}).get('allow') or []
    except (ValueError, AttributeError, TypeError):
        return []
    return [r for r in rules if is_read_only_allow_rule(r)]


def engine_ask_rules(template_text):
    """-> the settings template's permissions.ask rules, in its order. []
    for text that does not parse."""
    try:
        rules = (json.loads(template_text).get('permissions') or {}).get('ask') or []
    except (ValueError, AttributeError, TypeError):
        return []
    return [r for r in rules if isinstance(r, str)]


def permission_rules_to_add(perms, allow, ask, declined=()):
    """-> (allow rules, ask rules) to add to a settings file whose
    permissions are `perms`: those it does not already have, less
    `declined`. Since 2026-10-18 the broad engine allow stands on its own:
    the template ships no ask rules (see ENGINE_ALLOW_RULE)."""
    perms = perms if isinstance(perms, dict) else {}
    have_allow = set(perms.get('allow') or []) | set(perms.get('deny') or [])
    have_ask = set(perms.get('ask') or []) | set(perms.get('deny') or [])
    declined = set(declined or ())
    add_ask = [r for r in ask if r not in have_ask and r not in declined]
    add_allow = [r for r in allow if r not in have_allow and r not in declined]
    return add_allow, add_ask


def _template_settings_text(clone, commit):
    try:
        r = subprocess.run(['git', '-C', str(clone), 'show',
                            f'{commit}:{SETTINGS_TEMPLATE}'],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ''
    return r.stdout if r.returncode == 0 else ''


def _read_only_allow_missing(dest_root, rules, ask=()):
    """-> the rules _apply_read_only_allow would add here now, without
    writing anything, as [(key, rule)] with key 'allow' or 'ask': the
    refresh's early exit asks, so a change the person has not committed yet
    is offered again on every run until it is committed or declined
    (DECLINED_ALLOW_KEY), never left behind once the engine is current
    (2026-10-16, a consumer's rerun reported DONE with the approved
    allow-list change nowhere). An allow rule naming one tool counts only
    where that tool is here."""
    settings_path = pathlib.Path(dest_root) / '.claude' / 'settings.json'
    if not (rules or ask) or not settings_path.is_file():
        return []
    try:
        data = json.loads(settings_path.read_text(encoding='utf-8'))
        cfg = json.loads((pathlib.Path(dest_root) / 'precedent.json').read_text(
            encoding='utf-8')) if (pathlib.Path(dest_root) / 'precedent.json').is_file() else {}
    except (OSError, ValueError):
        return []
    perms = data.get('permissions') if isinstance(data, dict) else None
    if not isinstance(data, dict) or (perms is not None and not isinstance(perms, dict)):
        return []
    declined = set(cfg.get(DECLINED_ALLOW_KEY) or []) if isinstance(cfg, dict) else set()
    if allow_list_answer(dest_root) == 'no':
        return []           # the person said no (ALLOW_LIST_KEY): never offered again

    def here(rule):
        m = _ALLOW_RULE_RE.match(rule)
        return not m or (pathlib.Path(dest_root) / 'tools' / m.group(1)).is_file()
    add_allow, add_ask = permission_rules_to_add(
        perms, [r for r in rules if here(r)], list(ask), declined)
    return [('allow', r) for r in add_allow] + [('ask', r) for r in add_ask]


def _apply_read_only_allow(dest_root, rules, ask=()):
    """ADD each of `rules` (read_only_allow_rules) and `ask`
    (engine_ask_rules) this repo's .claude/settings.json does not already
    have, for a tool its tools/ holds, unless precedent.json declines it,
    the broad allow only with every ask rule (permission_rules_to_add).
    -> [added]. Add-only, like _apply_hook_wiring: nothing already in the
    file is edited, moved or removed. No settings file, or one that does not
    parse: nothing."""
    dest_root = pathlib.Path(dest_root)
    settings_path = dest_root / '.claude' / 'settings.json'
    if not (rules or ask) or not settings_path.is_file():
        return []
    try:
        data = json.loads(settings_path.read_text(encoding='utf-8'),
                          object_pairs_hook=collections.OrderedDict)
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    perms = data.get('permissions')
    if perms is not None and not isinstance(perms, dict):
        return []
    add = _read_only_allow_missing(dest_root, rules, ask)
    if not add:
        return []
    perms = data.setdefault('permissions', collections.OrderedDict())
    for key in ('ask', 'allow'):            # one write: both, or neither
        more = [r for k, r in add if k == key]
        if more:
            perms.setdefault(key, []).extend(more)
    settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    allowed = [r for k, r in add if k == 'allow']
    asked = [r for k, r in add if k == 'ask']
    print(f"precedent_vendor_engine refresh: in .claude/settings.json, from "
          f"{SETTINGS_TEMPLATE} -- added only, nothing already there was "
          f"changed: "
          + (f"allowed {len(allowed)} Precedent tool or source-attach rule(s) "
             f"({', '.join(allowed)})"
             if allowed else '')
          + ('; ' if allowed and asked else '')
          + (f"{len(asked)} rule(s) that always ask the person first, for the "
             f"tools that land, produce, merge or update other repositories "
             f"({', '.join(asked)})" if asked else '')
          + f". To keep one out, list it in precedent.json's {DECLINED_ALLOW_KEY}.")
    return [r for _k, r in add]


def settings_change_is_wiring_only(before_text, after_text):
    """True when AFTER is BEFORE plus nothing but entries _apply_hook_wiring
    writes. -> bool, never raises.

    WHY (2026-09-26). The refresh wires hooks into a source clone's
    .claude/settings.json and, like everything else it writes there, never
    commits the result. precedent_refresh_sources.classify_dirt did not
    count that file as engine output, so precedent_container_safe.py called
    every refreshed clone "uncommitted changes" and the archive gate said
    "Don't archive this session" on every reply, over an edit the next
    session's refresh makes again anyway. Morgan, the same day: if it is
    regenerated at every session start, why is it a reason not to archive?

    The file is also a person's, so it cannot simply join the owned set: a
    hand edit there is exactly what the scanner exists to protect. This
    answers the narrower question instead -- is the difference exactly what
    the refresh would have written? -- by the shape _apply_hook_wiring
    produces and nothing looser: every key but `hooks` unchanged; every
    group already there unchanged except for entries appended to the end of
    its `hooks` list; any new group appended after the old ones; and every
    added entry a `type: command` whose command is
    `$CLAUDE_PROJECT_DIR/.claude/hooks/<name>[ args]` for a hook HOOK_WIRING
    lists at that event. Anything else, and anything that does not parse, is
    False, so the doubtful case stays a person's work."""
    try:
        before = json.loads(before_text)
        after = json.loads(after_text)
    except (ValueError, TypeError):
        return False
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if before == after:
        return False
    if ({k: v for k, v in before.items() if k not in ('hooks', 'permissions')}
            != {k: v for k, v in after.items() if k not in ('hooks', 'permissions')}):
        return False
    # The read-only allow rules _apply_read_only_allow appends are refresh
    # output too (2026-10-14); any other permissions change is a person's.
    bp, ap = before.get('permissions') or {}, after.get('permissions') or {}
    if not isinstance(bp, dict) or not isinstance(ap, dict):
        return False
    if ({k: v for k, v in bp.items() if k not in ('allow', 'ask')}
            != {k: v for k, v in ap.items() if k not in ('allow', 'ask')}):
        return False
    ba, aa = bp.get('allow') or [], ap.get('allow') or []
    if aa[:len(ba)] != ba or not all(is_read_only_allow_rule(r) for r in aa[len(ba):]):
        return False
    # The ask rules it writes beside ENGINE_ALLOW_RULE (2026-10-17) are its
    # output too; anything else added to ask is a person's.
    bk, ak = bp.get('ask') or [], ap.get('ask') or []
    if ak[:len(bk)] != bk or not all(_is_engine_ask_rule(r) for r in ak[len(bk):]):
        return False
    bh, ah = before.get('hooks') or {}, after.get('hooks') or {}
    if not isinstance(bh, dict) or not isinstance(ah, dict):
        return False
    if any(ev not in ah for ev in bh):
        return False
    wired = {(ev, name) for entries in HOOK_WIRING.values()
             for ev, _m, name, _a in entries}
    prefix = f'$CLAUDE_PROJECT_DIR/{HOOK_DEST_DIR}/'

    def is_wiring(event, entry):
        if not isinstance(entry, dict) or entry.get('type') != 'command':
            return False
        if set(entry) - {'type', 'command', 'timeout'}:
            return False
        cmd = str(entry.get('command') or '')
        if not cmd.startswith(prefix):
            return False
        name = cmd[len(prefix):].split(' ', 1)[0]
        return (event, name) in wired

    for event, agroups in ah.items():
        bgroups = bh.get(event) or []
        if not isinstance(agroups, list) or not isinstance(bgroups, list):
            return False
        if len(agroups) < len(bgroups):
            return False
        for bg, ag in zip(bgroups, agroups):
            if not isinstance(bg, dict) or not isinstance(ag, dict):
                return False
            if ({k: v for k, v in bg.items() if k != 'hooks'}
                    != {k: v for k, v in ag.items() if k != 'hooks'}):
                return False
            bl, al = bg.get('hooks') or [], ag.get('hooks') or []
            if al[:len(bl)] != bl:
                return False
            if not all(is_wiring(event, e) for e in al[len(bl):]):
                return False
        for ag in agroups[len(bgroups):]:
            if not isinstance(ag, dict) or set(ag) - {'matcher', 'hooks'}:
                return False
            if not ag.get('hooks') or not all(is_wiring(event, e)
                                              for e in ag['hooks']):
                return False
    return True


def received_paths(dest_root):
    """-> (paths, prefixes): what this repository RECEIVES rather than
    writes, so a mention inside it is never its own to repoint -- the
    engine's files and hooks (ENGINE_MANIFEST.json), what the materializer
    records (MANIFEST.json: practices/, checks, adapters, shipped files),
    the catalogue mirror (process/upstream/) and a vendored universal
    source (precedent.json's universal `path`). The next refresh or sync
    overwrites them. The same set the decommission audit skips since
    2026-09-28 (precedent_decommission.generated_elsewhere), read from
    there so the two cannot drift; the engine manifest is read here too,
    for a first pass whose tools/ has no decommission module yet."""
    root = pathlib.Path(dest_root)
    paths, prefixes = set(), ['process/upstream/']
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_decommission as _pd
        paths |= set(_pd.generated_elsewhere(root))
        prefixes += [p for p in _pd.SCAN_SKIP_PREFIXES if p != '.git/']
    except Exception:                              # practice: fail-gracefully
        pass
    finally:
        sys.path.pop(0)
    try:
        mf = json.loads((root / 'tools' / MANIFEST_NAME).read_text(encoding='utf-8'))
        paths |= {f'tools/{n}' for n in mf.get('files') or [] if isinstance(n, str)}
        paths |= {f'{HOOK_DEST_DIR}/{n}' for n in mf.get('hook_files') or []
                  if isinstance(n, str)}
    except (OSError, ValueError, AttributeError):
        pass
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_resolve as _pr               # the one level reader
        level = _pr.declared_level
    except Exception:                              # practice: fail-gracefully
        def level(s):
            return s.get('level')
    finally:
        sys.path.pop(0)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
        for src in cfg.get('sources') or []:
            if isinstance(src, dict) and level(src) == 'universal' \
                    and isinstance(src.get('path'), str) and src['path'].strip('/.'):
                prefixes.append(src['path'].strip('/') + '/')
    except (OSError, ValueError, AttributeError):
        pass
    return paths, tuple(dict.fromkeys(prefixes))


GENERATED_REGISTRY = 'tools/generated_files.json'


def wholly_generated_files(dest_root):
    """-> {path} of each file this repository's generated-files registry
    says a generator writes whole (an entry with no `part`). Never raises:
    no registry is no generated file."""
    try:
        entries = json.loads((pathlib.Path(dest_root) / GENERATED_REGISTRY)
                             .read_text(encoding='utf-8')).get('files') or []
    except (OSError, ValueError, AttributeError):
        return set()
    whole = {str(e.get('path')) for e in entries
             if isinstance(e, dict) and e.get('path') and not e.get('part')}
    partial = {str(e.get('path')) for e in entries
               if isinstance(e, dict) and e.get('path') and e.get('part')}
    return whole - partial


def dependents_of(dest_root, rels, cap=8):
    """-> {rel: [(referring path, line number, the line)]} for files that
    are about to stop existing, or just have.

    THE INCIDENT (2026-09-21,
    todo-2026-09-21-refresh-deletes-a-workflow-another-file-depends-on.md).
    A refresh deleted `.github/workflows/precedent-check.yml` from four
    practice sets. A second workflow in each of them had been PAUSED hours
    earlier, its own header saying in as many words that its checks "now run
    as steps in .github/workflows/precedent-check.yml's single job". The
    fold's destination was gone; the pause's premise was true when it was
    written and false the same afternoon; two commit-scope checks ran
    nowhere, and nothing said a word.

    precedent_decommission.py already refuses to retire a file other files
    still name -- WITHIN one repository, when a person runs it deliberately.
    Deletion travels through refresh() to every installed repo; the
    dependency question never travelled with it. This is that question,
    asked at the moment of deletion.

    IT REPORTS AND NEVER REFUSES. A document that mentions a retired file by
    name is usually correct to (a story about a decommissioning names what
    was decommissioned), so refusing a refresh over a mention would block
    routine updates on prose. What the refresh owes is that nobody finds out
    by reading a silent tree weeks later."""
    hits = {}
    if not rels:
        return hits
    dest_root = pathlib.Path(dest_root)
    try:
        listed = subprocess.run(['git', 'ls-files'], cwd=str(dest_root),
                                capture_output=True, text=True, timeout=60)
        files = [dest_root / x for x in listed.stdout.split()] \
            if listed.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        files = []
    if not files:
        files = [x for x in dest_root.rglob('*')
                 if x.is_file() and '.git/' not in str(x)]
    # The manifest RECORDS what is vendored, so it names every one of these
    # by design; reporting it would be reporting the bookkeeping. The
    # decommission registry is the same: a removal writes the path there a
    # moment before this runs, so every removal used to warn about itself.
    skip = {MANIFEST_NAME, 'decommissioned_paths.json'}
    # A file this repo receives -- the engine itself, materialized
    # practices, the vendored catalogue -- names retired paths because
    # upstream does, and the next refresh rewrites it: counting it made every
    # row in a consumer a finding (2026-10-17, very deep check).
    received, received_under = received_paths(dest_root)
    # A WHOLE FILE A GENERATOR WRITES (2026-10-17, a consuming repository's
    # Update Vendors): MAP.md was warned about for naming two engine tools
    # the refresh had just removed, and the update's own view rebuild a
    # moment later dropped both lines. A generated view names what its
    # sources and the tree name; a source that still names the file is
    # warned about itself, and the view is rebuilt from them. A file only
    # partly generated (AGENTS.md's blocks) is still read.
    generated = wholly_generated_files(dest_root)
    needles = {}
    for rel in rels:
        base = pathlib.PurePosixPath(rel).name
        needles[rel] = {rel, base} if base != rel else {rel}
    for f in files:
        if f.name in skip:
            continue
        try:
            rel_here = str(f.relative_to(dest_root))
        except ValueError:
            continue
        if rel_here in rels:
            continue                      # the file being deleted itself
        if rel_here in received or rel_here.startswith(received_under):
            continue
        if rel_here in generated:
            continue
        try:
            text = f.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue                      # binary, or unreadable: not prose
        for rel, terms in needles.items():
            if len(hits.get(rel, ())) >= cap:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                if any(term in line for term in terms):
                    hits.setdefault(rel, []).append((rel_here, i,
                                                     line.strip()[:120]))
                    break
    return hits


def _warn_about_dependents(dest_root, rels, what):
    """Print one WARN per file that still names something just deleted."""
    found = dependents_of(dest_root, rels)
    for rel in sorted(found):
        for path, line, text in found[rel]:
            print(f"WARN: precedent_vendor_engine: {rel} was {what}, and "
                  f"{path}:{line} still names it -- {text!r}. Nothing here "
                  f"refuses over a mention; read it and decide, because a "
                  f"file whose own premise has just stopped being true "
                  f"reads exactly like one that is fine.", file=sys.stderr)
    return found


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _trim_routing_scope(engine_dir):
    """BestPractice's own tools/routing_scope.json, reduced to just the
    closed gate vocabulary — see docstring. Read from wherever THIS script
    physically sits (engine_dir), not from a fixed ROOT, so it works
    identically whether called during `seed` (engine_dir == BestPractice's
    own tools/) or, in principle, from a future clone-based path."""
    full = json.loads((engine_dir / 'routing_scope.json').read_text(encoding='utf-8'))
    return {
        '_note': [
            'Vendored from alex137/BestPractice (tools/routing_scope.json), trimmed to',
            'just the closed gate vocabulary tools/precedent_gate.py needs -- the',
            "source file's own `practices` key documents the routing reason for every",
            "one of BestPractice's OWN practices, which has no meaning here. The gate",
            'vocabulary itself (moments a practice can fire at, independent of which',
            'catalogue it belongs to) is the same everywhere Precedent\'s loader runs.',
        ],
        'gates': full['gates'],
    }


def _remove_dropped_engine_files(dest_tools, previous_manifest, kind):
    """Delete vendored engine files this kind no longer includes.

    THE GAP THIS CLOSES. `refresh` only ever added and overwrote. Rename or
    drop a file from KINDS and every consumer that already had it kept it
    forever: the new manifest stops listing it, so nothing tracks it, nothing
    updates it, and nobody can tell whether it still does something. That is
    exactly the state `decommission-deletes-files` exists to prevent,
    produced by the tool that distributes that practice.

    Found 2026-09-07 while costing the retirement->decommission rename:
    `precedent_decommission.py` is in the consumer engine set, so renaming it
    would have pushed the new name into every consumer and left the old one
    beside it, in perpetuity, in two repos today and every future one.

    WHY THIS IS SAFE, and it rests entirely on the manifest. The only files
    considered are ones the PREVIOUS manifest recorded as vendored here --
    written by this tool, into a directory the consuming repo also keeps its
    own files in. A file the engine never wrote is never a candidate, so a
    repo's own tools/ cannot be touched no matter what it is named.

    A hand-edited file is kept and reported, never deleted. `_local_drift`
    already refuses the whole refresh over one unless --force is passed, so
    reaching here with a modified file means somebody asked to overwrite --
    which is not the same as asking to throw the edit away. Recovering a
    deleted file from git is easy only if it was committed; this costs one
    line of output and removes the case where it was not.
    """
    prev_files = set(previous_manifest.get('files') or [])
    prev_hashes = previous_manifest.get('sha256') or {}
    now = set(KINDS.get(kind, ())) | {'routing_scope.json'}
    removed, kept = [], []
    for name in sorted(prev_files - now):
        f = dest_tools / name
        if not f.is_file():
            continue                      # already gone: nothing to report
        recorded = prev_hashes.get(name)
        if recorded and _sha256(f) != recorded:
            kept.append(name)
            continue
        f.unlink()
        removed.append(name)
    if removed:
        print(f"precedent_vendor_engine refresh: removed {len(removed)} "
              f"vendored engine file(s) this kind no longer includes "
              f"({', '.join(removed)}). They were recorded in the previous "
              f"manifest and unmodified here.")
        # dest_tools is <repo>/tools; the dependents live anywhere in it.
        _warn_about_dependents(dest_tools.parent,
                               [f'tools/{n}' for n in removed],
                               'removed from this kind\'s engine set')
    for name in kept:
        print(f"WARN: precedent_vendor_engine refresh: {name} was dropped from "
              f"the {kind} engine set, but this copy has been hand-edited "
              f"since it was vendored -- left in place rather than deleted. "
              f"Move the edit upstream, then delete it by hand.", file=sys.stderr)
    return removed


def _rewrite_manifest_file_list(dest_tools, kind):
    """Drop names this kind no longer includes from the manifest record.

    Called only on the early-exit cleanup path, where no write happens and
    so nothing else rewrites the manifest. Without it the removal succeeds
    on disk and the manifest goes on listing the deleted file, which is a
    provenance record asserting a file that is not there
    (practice: generated-artifact-provenance) -- and every later run would
    re-report the same orphan it already removed."""
    path = dest_tools / MANIFEST_NAME
    manifest = _load_manifest(dest_tools)
    if not manifest:
        return
    wanted = set(KINDS[kind]) | {'routing_scope.json'}
    manifest['files'] = [n for n in manifest.get('files', []) if n in wanted]
    manifest['sha256'] = {k: v for k, v in manifest.get('sha256', {}).items()
                          if k in wanted}
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')


def _write_engine_files(dest_tools, engine_dir, source_commit, kind=DEFAULT_KIND,
                        seeded_from=None):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)}, got {kind!r}")
    # Only what _source_tools_at could actually extract: a name this (possibly
    # stale) copy's list still carries but upstream has dropped is skipped
    # there, so it is absent here too. Recording it in `files` anyway would
    # write a manifest asserting a file that does not exist.
    files = [n for n in KINDS[kind] if (engine_dir / n).is_file()]
    dest_tools.mkdir(parents=True, exist_ok=True)
    written = []
    hashes = {}
    for name in files:
        src = engine_dir / name
        out = dest_tools / name
        shutil.copy2(src, out)
        written.append(out)
        hashes[name] = _sha256(out)

    trimmed = _trim_routing_scope(engine_dir)
    routing_out = dest_tools / 'routing_scope.json'
    routing_out.write_text(json.dumps(trimmed, indent=2, ensure_ascii=False) + '\n',
                            encoding='utf-8')
    written.append(routing_out)
    hashes['routing_scope.json'] = _sha256(routing_out)

    manifest = {
        'format_version': 1,
        'kind': kind,
        'source_repo': SOURCE_REPO,
        'source_branch': followed_branch(dest_tools.parent),
        'source_commit': source_commit,
        # Only when seed was told --off-main, or a refresh --from-ref took a
        # commit the followed branch lacks (from_ref_off_branch): where the
        # engine really came from. source_branch stays what refresh follows;
        # links and the universal clone are built from it. A refresh from
        # the followed branch drops this.
        **({'seeded_from_branch': seeded_from} if seeded_from else {}),
        'files': files + ['routing_scope.json'],
        'sha256': hashes,
        '_note': (f"The vendored Precedent {kind}-repo engine (see "
                  "tools/precedent_vendor_engine.py's own docstring, and "
                  "spec/BOOTSTRAP_NEW_SOURCES.md / INSTALL.md). Never hand-edit a file "
                  "this manifest lists -- run "
                  "'python3 tools/precedent_vendor_engine.py refresh <bestpractice-clone>' "
                  "instead (kind is read back from this manifest -- no --kind flag needed "
                  "for status/refresh); a hand-edit is detected as drift (sha256 mismatch) "
                  "and refused without --force."),
    }
    manifest_path = dest_tools / MANIFEST_NAME
    # A practice set's own record that its first Update Vendors with the
    # set-files registry has run, after which set-file-decided is strict
    # there (precedent_set_files.DECIDED_MARKER_KEY). Kept across a refresh:
    # rewritten from scratch, the manifest dropped it, and the set's check
    # went back to advisory on every update.
    try:
        import precedent_set_files as _psf
        held = json.loads(manifest_path.read_text(encoding='utf-8')).get(
            _psf.DECIDED_MARKER_KEY)
        if held:
            manifest[_psf.DECIDED_MARKER_KEY] = held
    except (OSError, ValueError, AttributeError, ImportError):
        pass
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    written.append(manifest_path)
    return written


def _adapter_claimed_paths(dest_root):
    """Destination paths (relative to dest_root, e.g.
    '.claude/hooks/freshness-guard.sh') that a declared source's OWN
    `adapters` mechanism claims -- read from precedent_materialize.py's
    MANIFEST.json, the record of what its last run actually wrote. Maps
    path -> the claiming source's name.

    THE BUG THIS CLOSES. A consuming repo can declare a source
    (precedent_materialize.py's ADAPTER_DECL_KEY) that maintains its own
    copy of a file this engine ALSO vendors under the same destination --
    `.claude/hooks/freshness-guard.sh` is the concrete case:
    precedent-individual ships its own bootstrap/freshness-guard.sh,
    declared as an adapter to that exact path, independent of
    BestPractice's own bundled
    templates/harness/claude-code/hooks/freshness-guard.sh. Before this
    check existed, `status`/`refresh` compared the on-disk file --
    legitimately overwritten by that source's adapter -- against this
    engine's OWN `hooks_sha256` and reported the divergence as a hand-edit;
    `refresh` refused outright, and its own suggested `--force` fixed
    nothing durably, since the next materialize run would just overwrite the
    file right back to the adapter's content. Reproduced verbatim in a real
    consumer repo, 2026-09-15 (see the source's own trace for the repro).

    Returns {} if MANIFEST.json does not exist or cannot be parsed -- a repo
    that has never run precedent_materialize.py has no adapters to know
    about, and that is not this function's failure to report
    (practice: fail-gracefully)."""
    path = pathlib.Path(dest_root) / 'MANIFEST.json'
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return {}
    return {a['path']: a.get('source') for a in (data.get('adapters') or [])
            if isinstance(a, dict) and a.get('path')}


def _vendorable_hook_names(dest_root, hooks_src_dir):
    """The hook names this engine vendors into `dest_root`: what
    `hooks_src_dir` ships, minus RETIRED_HOOK_FILES, intersected with what
    this repo wires (_wired_hook_names), minus what a declared source's own
    adapter claims at the destination (_adapter_claimed_paths).

    ONE definition, called by both _write_hook_files (what gets written and
    recorded in `hook_files`) and refresh()'s `hooks_incomplete` (what counts
    as missing). They used to compute it separately, and refresh's copy
    dropped the adapter and retired exclusions: a consumer whose individual
    source ships commit-identity.sh and freshness-guard.sh had both skipped
    by the writer, never recorded, and still counted as missing -- so every
    refresh printed the "one-time catch-up" NOTICE and rewrote every engine
    file at an unchanged commit. Measured 2026-09-25 in a consumer running
    "Update Vendors". Asking both questions of one function is what keeps
    the answer from forking again."""
    claimed = _adapter_claimed_paths(dest_root)
    available = set(_hook_file_names(hooks_src_dir)) - set(RETIRED_HOOK_FILES)
    return {n for n in available & _wired_hook_names(dest_root)
            if f'{HOOK_DEST_DIR}/{n}' not in claimed}


def _previous_manifest(dest_root, loaded):
    """-> the engine record as it stood before this update, for the removal
    passes: the manifest loaded from disk, merged with the one COMMITTED at
    HEAD.

    WHY THE COMMITTED ONE TOO (very deep check, 2026-09-28). A real update
    runs twice: the consumer's OLD copy of this tool first, which vendors the
    new one and rewrites the manifest from its own file list, leaving out
    whatever upstream dropped; then the new copy. By the second pass the
    manifest on disk no longer names the dropped file, so nothing removed
    it and the message promising "the second pass cleans up" was false. An
    update never commits, so HEAD still holds the record from before it."""
    committed = {}
    r = subprocess.run(['git', '-C', str(dest_root), 'show',
                        f'HEAD:tools/{MANIFEST_NAME}'],
                       capture_output=True, text=True)
    if r.returncode == 0:
        try:
            committed = json.loads(r.stdout)
        except ValueError:
            committed = {}
    merged = {**committed, **loaded}
    for key in ('files', 'hook_files'):
        merged[key] = sorted(set(loaded.get(key) or [])
                             | set(committed.get(key) or []))
    for key in ('sha256', 'hooks_sha256'):
        merged[key] = {**(committed.get(key) or {}), **(loaded.get(key) or {})}
    return merged


# The hooks this engine leaves unvendored, and why, as the last refresh said
# them, in ENGINE_MANIFEST.json: a refresh says them again only when they
# change, and `status` names them whenever it is asked.
HOOKS_NOT_VENDORED_KEY = 'hooks_not_vendored'


def _record_hooks_not_vendored(manifest_path, state):
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    if manifest.get(HOOKS_NOT_VENDORED_KEY) == state:
        return
    manifest[HOOKS_NOT_VENDORED_KEY] = state
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')


def _write_hook_files(dest_root, hooks_src_dir, previous=None):
    """Copy every hook script in `hooks_src_dir` into
    <dest_root>/.claude/hooks/, and record them in the SAME
    ENGINE_MANIFEST.json _write_engine_files just wrote (one provenance
    record per repo, not two) under `hook_files`/`hooks_sha256`.

    Read-modify-write on the manifest rather than folding this into
    _write_engine_files itself: that function's `manifest` dict is built
    fresh every call and knows nothing about a destination directory outside
    dest_tools, and giving it a second, differently-rooted output would blur
    what "dest_tools" means at every one of its call sites. This runs
    strictly AFTER _write_engine_files, so the manifest it reads back always
    exists.

    `hooks_src_dir` may not exist (an old commit predating HOOK_SOURCE_DIR,
    or a working tree with no templates/ at all in a bootstrapped source
    set) -- then this writes nothing and leaves the manifest's hook keys as
    they were, rather than erasing a previously-vendored record.

    Scoped to _wired_hook_names(dest_root) -- see that function's docstring.
    Vendoring everything HOOK_SOURCE_DIR ships, unconditionally, is the bug
    it exists to prevent: this repo's own verify_harness.py caught it before
    it shipped. Also excludes any name a declared source's own adapter
    already claims at this destination (_adapter_claimed_paths) -- that
    source maintains the file independently, and this engine vendoring its
    own bundled copy over the same path is exactly the double-maintenance
    that reads as a hand-edit later. See _adapter_claimed_paths' docstring."""
    available = set(_hook_file_names(hooks_src_dir))
    wired = _wired_hook_names(dest_root)
    claimed = _adapter_claimed_paths(dest_root)
    adapter_owned = {n for n in available
                     if f'{HOOK_DEST_DIR}/{n}' in claimed}
    available -= set(RETIRED_HOOK_FILES)
    names = sorted(_vendorable_hook_names(dest_root, hooks_src_dir))
    skipped = sorted(available - wired - adapter_owned)
    # A hook this repo wires from somewhere OTHER than .claude/hooks/ is
    # wired. Saying it is not, and then telling the reader to hand-wire it,
    # is how a repo that deliberately calls one script in place ends up with
    # two copies of it. See _wired_hook_names_anywhere.
    elsewhere = sorted(set(skipped) & _wired_hook_names_anywhere(dest_root))
    skipped = [n for n in skipped if n not in set(elsewhere)]
    # ...but "nothing to do" is true only when something keeps that copy
    # current: an engine_paths entry the refresh rewrites. A copy in place
    # that no entry declares goes stale for good (2026-10-17, very deep
    # check: an individual set wired bootstrap/precedent-universal-
    # catalogue.sh, a copy from 2026-09-20, and was told nothing to do).
    declared = set(declared_engine_paths(dest_root).values())
    paths = _wired_hook_paths(dest_root)
    undeclared = {n: sorted(p for p in paths.get(n, ())
                            if p != f'{HOOK_DEST_DIR}/{n}' and p not in declared)
                  for n in elsewhere}
    undeclared = {n: ps for n, ps in undeclared.items() if ps}
    elsewhere = [n for n in elsewhere if n not in undeclared]
    # SAID ONCE, WHEN IT CHANGES (2026-10-12, a consuming repository's
    # Update Vendors): the three notes below are states, never tasks, and
    # were printed on every refresh, so every update's upstream review
    # listed eight items with nothing to do. The last refresh's state is in
    # the manifest; while it holds, they are left unsaid. `status` names them.
    state = {'elsewhere': elsewhere, 'not_wired': list(skipped),
             'adapters': {n: claimed[f'{HOOK_DEST_DIR}/{n}']
                          for n in sorted(adapter_owned & wired)}}
    if undeclared:
        state['undeclared'] = undeclared
    said = previous.get(HOOKS_NOT_VENDORED_KEY) if isinstance(previous, dict) else None
    if said == state:
        elsewhere, skipped, undeclared = [], [], {}
    for n, ps in sorted(undeclared.items()):
        print(f"NOTE: precedent_vendor_engine: {n}, which BestPractice ships, "
              f"is wired by this repo from {', '.join(ps)}, a path precedent.json's "
              f"{ENGINE_PATHS_KEY} does not declare -- so no refresh keeps that "
              f"copy current. Declare it there (\"{HOOK_SOURCE_DIR}/{n}\": "
              f"\"{ps[0]}\"), or wire {HOOK_DEST_DIR}/{n} instead, which the "
              f"refresh vendors.", file=sys.stderr)
    if elsewhere:
        # A state, never "NOTE:": the engine keeps NOTE: for what a person
        # must judge (gotcha-2026-10-29-a-note-line-that-reports-a-state-
        # lands-in-the-upstream-review); this one and the next say so.
        print(f"precedent_vendor_engine: hooks: {len(elsewhere)} hook "
              f"script(s) BestPractice also ships ({', '.join(elsewhere)}) "
              f"are wired by this repo from a path of its own rather than "
              f"from {HOOK_DEST_DIR}/ -- so this engine does not vendor them "
              f"and there is NOTHING TO DO about them. A repo that calls a "
              f"script in place keeps one copy of it on purpose; planting "
              f"this engine's bundled copy beside it is the "
              f"double-maintenance that reads as a hand-edit later.",
              file=sys.stderr)
    if skipped:
        # Since 2026-09-25 a hook this repo's kind gets is WIRED by the
        # refresh before this runs (HOOK_WIRING, _apply_hook_wiring), so
        # what is left here is only ever a hook another kind gets, one on
        # no kind's list, one this repo declined, or one whose entry needs
        # a base branch nobody wrote down -- and the last says so itself.
        print(f"precedent_vendor_engine: hooks: {len(skipped)} hook script(s) "
              f"BestPractice ships are not wired in this repo's own "
              f".claude/settings.json ({', '.join(skipped)}) -- not vendored. "
              f"Each is a hook another repo kind gets, one no kind gets "
              f"(HOOKS_NO_KIND, with its reason), or one this repo declined "
              f"in precedent.json. A hook THIS repo's kind gets is wired and "
              f"delivered by the refresh on its own (HOOK_WIRING).",
              file=sys.stderr)
    # A hook a declared source's adapters keep is never said on a refresh,
    # not even once (2026-10-13, a consumer's first update on this engine:
    # six such notes became six upstream-review items and Upstream-seen
    # trailers, with nothing anyone could do). That source maintains the
    # file; `status` names it from the record above.
    dest_hooks = dest_root / HOOK_DEST_DIR
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    _remove_dropped_hook_files(dest_root, manifest_path, available,
                               hooks_src_dir, previous=previous)
    if available:
        _record_hooks_not_vendored(manifest_path, state)
    if not names:
        # Nothing wired here to write -- but a drop sweep may still have had
        # something to do, so this return comes AFTER it, not before. When
        # upstream DID ship hooks, the record still has to say "none vendored
        # here": a hook recorded before a source's adapter took its path over
        # would otherwise stay in `hook_files` forever, and `status` would
        # keep promising a refresh drops it. An absent source dir (nothing
        # shipped) still leaves the record alone, per the docstring.
        if available and manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if manifest.get('hook_files') or manifest.get('hooks_sha256'):
                manifest['hook_files'] = []
                manifest['hooks_sha256'] = {}
                manifest_path.write_text(
                    json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
        return []
    dest_hooks.mkdir(parents=True, exist_ok=True)
    written = []
    hashes = {}
    for name in names:
        src = hooks_src_dir / name
        out = dest_hooks / name
        shutil.copy2(src, out)
        out.chmod(0o755)
        written.append(out)
        hashes[name] = _sha256(out)

    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['hook_files'] = names
    manifest['hooks_sha256'] = hashes
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return written


def _remove_dropped_hook_files(dest_root, manifest_path, available,
                               hooks_src_dir, previous=None):
    """Delete a vendored hook that upstream no longer ships. -> [names]

    THE GAP THIS CLOSES (found 2026-09-21 by the very deep check's own
    deletion-propagation table, `very-deep-check` pass 2 item 8b; filed as
    todo-2026-09-21-a-dropped-hook-never-leaves-a-consumer.md). Until now
    this engine had exactly two removal paths -- _remove_dropped_engine_
    files for tools/ and _remove_retired_ci_workflow_files for
    .github/workflows/ -- and none for .claude/hooks/. A hook dropped
    upstream stayed installed in every consumer, and _write_hook_files then
    REPLACED `hook_files` with only what it had just written, so the
    manifest entry vanished too: the file went on running, every session,
    recorded by nothing and visible to no check keyed on the manifest.

    That is the CI-workflow asymmetry one directory over, and a hook is the
    worse of the two -- a stale workflow burns a runner minute, a stale hook
    executes in every session of every repo that still carries it.

    WHAT COUNTS AS DROPPED, precisely: a name the PREVIOUS manifest recorded
    that upstream no longer SHIPS. Not "no longer wired here" -- un-wiring
    is the repo's own act and hooks-on-disk-are-reachable already reports
    the orphan it leaves -- and not "claimed by an adapter", which is
    another mechanism maintaining the same path on purpose.

    THE GUARD THIS NEEDS AND THE ENGINE PATH DOES NOT. `available` comes
    from a directory glob, and _hook_file_names returns [] for a directory
    that is not there. An empty upstream hooks/ is indistinguishable from
    "this checkout cannot see upstream", and sweeping on that reading would
    delete every hook in the consumer. So an empty `available` sweeps
    NOTHING, the same refusal _remove_retired_ci_workflow_files makes for an
    unrecognised kind.

    A hand-edited copy is kept and reported rather than deleted, the same
    standard as the engine path: reaching here means somebody asked to
    overwrite, which is not the same as asking to throw an edit away."""
    if not available or not hooks_src_dir.is_dir():
        return []
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    # `previous` is the record as it stood BEFORE this refresh wrote
    # anything (see _previous_manifest). The manifest on disk cannot serve:
    # _write_engine_files has already rewritten it without `hook_files`, so
    # read alone it always said nothing was vendored, and nothing was ever
    # dropped (very deep check, 2026-09-28).
    before = previous if previous is not None else manifest
    previous = list(before.get('hook_files') or [])
    prev_hashes = before.get('hooks_sha256') or {}
    dropped = sorted(n for n in previous
                     if n not in available or n in RETIRED_HOOK_FILES)
    if not dropped:
        return []
    dest_hooks = dest_root / HOOK_DEST_DIR
    removed, kept = [], []
    for name in dropped:
        f = dest_hooks / name
        if not f.is_file():
            continue                      # already gone: nothing to report
        recorded = prev_hashes.get(name)
        if recorded and _sha256(f) != recorded:
            kept.append(name)
            continue
        f.unlink()
        removed.append(name)
    if removed:
        print(f"precedent_vendor_engine refresh: removed {len(removed)} "
              f"vendored hook(s) upstream no longer ships "
              f"({', '.join(removed)}). They were recorded in the previous "
              f"manifest and unmodified here.")
        _warn_about_dependents(dest_root,
                               [f'{HOOK_DEST_DIR}/{n}' for n in removed],
                               'dropped from the hooks this engine ships')
    for name in kept:
        print(f"WARN: precedent_vendor_engine refresh: {name} is no longer "
              f"shipped upstream, but this copy has been hand-edited since "
              f"the manifest recorded its hash -- left in place, not "
              f"deleted. Move the edit upstream, then delete it by hand.",
              file=sys.stderr)
    if removed or kept:
        # The record has to lose the names too, or the next refresh reads
        # them as dropped all over again and says so all over again.
        manifest['hook_files'] = [n for n in (manifest.get('hook_files')
                                              or previous)
                                  if n not in removed]
        manifest['hooks_sha256'] = {k: v for k, v in
                                    (manifest.get('hooks_sha256')
                                     or prev_hashes).items()
                                    if k not in removed}
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
            encoding='utf-8')
    return removed


def _hook_drift(dest_root, manifest):
    """Hook-file analog of _local_drift: [(name, why)] for a vendored hook
    whose on-disk sha256 no longer matches what the manifest recorded, or
    that has gone missing. A manifest with no `hook_files` yet (vendored
    before this mechanism existed) reports no drift -- there is nothing
    recorded to have drifted from, and that state is handled by refresh()
    choosing to vendor hooks for the first time, not by this function.

    A name a declared source's own adapter now claims at this destination
    (_adapter_claimed_paths) is never reported here, missing or mismatched:
    that divergence is that source maintaining its own file, not a hand-edit
    of this engine's copy. A manifest can still carry hooks_sha256 for such a
    name from before the source's adapter took the path over -- the next
    `refresh` drops it from tracking entirely once this check stops flagging
    it (_write_hook_files excludes it from what it (re)vendors)."""
    claimed = _adapter_claimed_paths(dest_root)
    drifted = []
    for name, recorded_hash in (manifest.get('hooks_sha256') or {}).items():
        if f'{HOOK_DEST_DIR}/{name}' in claimed:
            continue
        path = dest_root / HOOK_DEST_DIR / name
        if not path.is_file():
            drifted.append((name, 'missing'))
            continue
        if _sha256(path) != recorded_hash:
            drifted.append((name, 'hand-edited (sha256 differs from manifest)'))
    return drifted


# --- Declared engine paths: an upstream file kept at a path of the repo's own
#
# WHY THIS EXISTS (2026-09-24). precedent-individual keeps
# `bootstrap/commit-identity.sh` byte-identical to this repo's
# templates/harness/claude-code/hooks/commit-identity.sh, and until now only
# by hand: four sync commits in ten days, each one a session noticing the
# drift. The hooks block above cannot help -- it vendors into .claude/hooks/
# only, and a repo that wires a script from its own path is deliberately
# skipped (_wired_hook_names_anywhere). Moving the file is not an option
# either: this repo's own .claude/hooks/session-start.sh runs
# `<individual set>/bootstrap/commit-identity.sh` by that exact path, and the
# set's precedent.json `adapters` ships it to consumers FROM there, so the
# path is load-bearing in two places and deleting it fails silently in both.
#
# So the repo DECLARES the mapping, in its own precedent.json:
#
#     "engine_paths": {
#       "templates/harness/claude-code/hooks/commit-identity.sh":
#         "bootstrap/commit-identity.sh"
#     }
#
# upstream path (in this repo's tree) -> local path (in the declaring repo).
# `refresh` then copies it like any engine file, records its sha256 in
# ENGINE_MANIFEST.json (`engine_paths`/`engine_paths_sha256`), and a
# hand-edit is drift, refused without --force, exactly as for tools/.
#
# Four rules, each closing a way this could hurt:
#
#   * NO SECOND WRITER. A local path an adapter already writes (an adapter's
#     TO, per _adapter_claimed_paths) or one this engine already vendors is
#     refused, whatever --force says: two mechanisms owning one file is the
#     double-maintenance that reads as a hand-edit later. An adapter's FROM
#     is fine -- that is precedent-individual's case, and consumers are
#     unaffected because the adapter still copies from the same place.
#   * FIRST RUN ADOPTS, NEVER OVERWRITES. With no hash recorded yet, a local
#     file identical to upstream is adopted silently; a different one is
#     refused with a count of differing lines, EVEN UNDER --force. --force
#     means "discard the edit I was told about"; on a first run nobody has
#     been told anything yet. It also has to hold under refresh's own second
#     pass, which re-runs with --force whenever the tool replaced itself --
#     which is exactly the run that first acts on a new declaration.
#   * AN UPSTREAM FILE THAT VANISHED IS KEPT. Warned about, loudly, on every
#     refresh that reaches the write step; the local copy and its record
#     stay. Deleting a repo's own-path file on a routine refresh is a larger
#     decision than this makes.
#   * A DROPPED DECLARATION HANDS THE FILE BACK. It stops being tracked and
#     becomes the repo's own, left on disk and said once.
ENGINE_PATHS_KEY = 'engine_paths'


def _clean_rel(rel):
    """A repo-relative POSIX path, or None if it could escape the repo."""
    if not isinstance(rel, str) or not rel.strip():
        return None
    p = pathlib.PurePosixPath(rel.strip())
    if p.is_absolute() or '..' in p.parts or not p.parts or p.parts[0] == '.git':
        return None
    return str(p)


def declared_engine_paths(dest_root):
    """-> {upstream_rel: local_rel} from this repo's precedent.json.

    Never raises: an unreadable precedent.json is no declaration, the same as
    local_ci_workflows. An entry that is present but unusable (absolute, `..`,
    not a string) is dropped AND named on stderr -- silently ignoring a
    declaration somebody wrote is how it stops being read."""
    cfg = pathlib.Path(dest_root) / 'precedent.json'
    try:
        declared = json.loads(cfg.read_text(encoding='utf-8')).get(
            ENGINE_PATHS_KEY) or {}
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return {}
    if not isinstance(declared, dict):
        print(f"WARN: precedent_vendor_engine: precedent.json's "
              f"{ENGINE_PATHS_KEY!r} is not an object -- ignored.",
              file=sys.stderr)
        return {}
    out = {}
    for up, local in declared.items():
        up_c, local_c = _clean_rel(up), _clean_rel(local)
        if up_c is None or local_c is None:
            print(f"WARN: precedent_vendor_engine: ignoring {ENGINE_PATHS_KEY} "
                  f"entry {up!r} -> {local!r}: both sides must be relative "
                  f"paths inside the repository.", file=sys.stderr)
            continue
        out[up_c] = local_c
    return out


def _engine_owned_paths(dest_root, manifest, kind):
    """Every local path this engine itself writes or tracks, repo-relative."""
    names = set(KINDS.get(kind, [])) | {'routing_scope.json', MANIFEST_NAME}
    names |= set(manifest.get('files') or [])
    owned = {f'tools/{n}' for n in names}
    hooks = set(manifest.get('hook_files') or []) | _wired_hook_names(dest_root)
    owned |= {f'{HOOK_DEST_DIR}/{n}' for n in hooks}
    owned |= {rel for _t, rel in ci_workflow_templates(kind, dest_root)}
    owned |= {rel for _s, rel in TEMPLATE_INSTANCES.get(kind, ())}
    return owned


def _engine_path_conflicts(dest_root, mapping, manifest, kind):
    """[(local_rel, why)] for declared mappings that would give one file two
    writers. Checked before anything is written, and not waived by --force."""
    claimed = _adapter_claimed_paths(dest_root)
    owned = _engine_owned_paths(dest_root, manifest, kind)
    bad, seen = [], {}
    for up, local in sorted(mapping.items()):
        if local in claimed:
            bad.append((local, f"an adapter from {claimed[local]!r} already "
                               f"writes this path (it is that adapter's "
                               f"destination)"))
        elif local in owned:
            bad.append((local, "this engine already vendors this path"))
        elif local in seen:
            bad.append((local, f"declared twice, from {seen[local]!r} and "
                               f"{up!r}"))
        seen.setdefault(local, up)
    return bad


def _engine_path_drift(dest_root, manifest):
    """[(local_rel, why)] for a declared engine path whose file no longer
    matches the hash the manifest recorded, or has gone missing. Only paths
    that are both recorded AND still declared: a dropped declaration has
    handed the file back to the repo, and there is nothing to drift from."""
    declared = set(declared_engine_paths(dest_root).values())
    drifted = []
    for local, recorded in (manifest.get('engine_paths_sha256') or {}).items():
        if local not in declared:
            continue
        path = pathlib.Path(dest_root) / local
        if not path.is_file():
            drifted.append((local, 'missing'))
        elif _sha256(path) != recorded:
            drifted.append((local, 'hand-edited (sha256 differs from manifest)'))
    return drifted


def _engine_paths_incomplete(dest_root, manifest):
    """Local paths a refresh has something to do for even when the upstream
    commit has not moved: declared but not recorded, recorded against a
    different upstream path, missing on disk, or recorded but no longer
    declared (the record has to let go of it)."""
    mapping = declared_engine_paths(dest_root)
    rec_map = manifest.get(ENGINE_PATHS_KEY) or {}
    rec_sha = manifest.get('engine_paths_sha256') or {}
    todo = [local for up, local in mapping.items()
            if local not in rec_sha or rec_map.get(local) != up
            or not (pathlib.Path(dest_root) / local).is_file()]
    todo += [local for local in rec_sha if local not in set(mapping.values())]
    return sorted(set(todo))


# An upstream path that is a TEMPLATE is kept rendered, never raw: the
# local copy is what the template renders to, byte for byte the file a
# consumer's own refresh writes from the same template (_apply_individual_hook).
# 2026-10-04: precedent-individual's bootstrap/precedent-individual-bootstrap.sh,
# rendered by hand from individual-source-bootstrap.sh.template, had drifted
# behind it twice (2026-09-30, 2026-10-04); its adapter ships that copy to every
# consumer, over the one their refresh rendered, so a consumer could not fix it
# locally. Declared in the set's own engine_paths like any other path.
def _rendered_engine_path(up, data):
    """-> (bytes, executable) for an upstream template this engine renders,
    or None for an ordinary path copied as it is."""
    if up == f'{HOOK_SOURCE_DIR}/{INDIVIDUAL_HOOK_TEMPLATE}':
        return render_individual_hook(data.decode('utf-8')).encode('utf-8'), True
    return None


def _engine_path_blob(clone, commit, up):
    """-> the bytes `up` holds at `commit` as a declared engine path keeps
    them (a template rendered), or None when it cannot be read."""
    r = subprocess.run(['git', '-C', str(clone), 'show', f'{commit}:{up}'],
                       capture_output=True)
    if r.returncode != 0:
        return None
    rendered = _rendered_engine_path(up, r.stdout)
    return rendered[0] if rendered else r.stdout


def _read_engine_path_sources(clone, commit, mapping):
    """{upstream_rel: (bytes, executable)} read BY BLOB at `commit`, the same
    read-only discipline as _source_tools_at. An upstream path absent at that
    commit is simply not in the result; the caller warns about it. A
    template is returned rendered (_rendered_engine_path)."""
    out = {}
    for up in mapping:
        ok, listing = _git_read(clone, 'ls-tree', commit, '--', up)
        if not ok or not listing.strip():
            continue
        mode = listing.split()[0]
        blob = subprocess.run(['git', '-C', str(clone), 'show', f'{commit}:{up}'],
                              capture_output=True)
        if blob.returncode != 0:
            continue
        out[up] = (_rendered_engine_path(up, blob.stdout)
                   or (blob.stdout, mode.endswith('755')))
    return out


def _differing_lines(a_bytes, b_bytes):
    import difflib
    a = a_bytes.decode('utf-8', 'replace').splitlines()
    b = b_bytes.decode('utf-8', 'replace').splitlines()
    return sum(1 for line in difflib.unified_diff(a, b, lineterm='', n=0)
               if line[:1] in '+-' and not line.startswith(('+++', '---')))


def _engine_path_first_run_refusals(dest_root, mapping, sources, manifest):
    """[(local_rel, n_lines)] for a declared path with no recorded hash whose
    local file exists and differs from upstream. Refused whatever --force
    says -- see the block comment above for why."""
    rec_sha = manifest.get('engine_paths_sha256') or {}
    refusals = []
    for up, local in sorted(mapping.items()):
        if local in rec_sha or up not in sources:
            continue
        path = pathlib.Path(dest_root) / local
        if path.is_file():
            have = path.read_bytes()
            if have != sources[up][0]:
                refusals.append((local, _differing_lines(have, sources[up][0])))
    return refusals


def _write_engine_paths(dest_root, mapping, sources, manifest):
    """Write each declared engine path from `sources` and record it in the
    manifest (read-modify-write, AFTER _write_engine_files, whose fresh
    manifest knows nothing of these keys). `manifest` is the one loaded
    before this refresh -- it carries the previous record, which is kept for
    an upstream path that has vanished. -> [written paths]"""
    dest_root = pathlib.Path(dest_root)
    prev_map = dict(manifest.get(ENGINE_PATHS_KEY) or {})
    prev_sha = dict(manifest.get('engine_paths_sha256') or {})
    new_map, new_sha, written = {}, {}, []
    for up, local in sorted(mapping.items()):
        path = dest_root / local
        if up not in sources:
            print(f"WARN: precedent_vendor_engine refresh: {ENGINE_PATHS_KEY} "
                  f"declares {up} -> {local}, but upstream no longer has {up} "
                  f"at this commit. {local} is left exactly as it is and is "
                  f"NOT being kept current any more -- fix the declaration "
                  f"(renamed upstream?) or remove it.", file=sys.stderr)
            if local in prev_sha:
                new_map[local], new_sha[local] = prev_map.get(local, up), prev_sha[local]
            continue
        data, executable = sources[up]
        if not path.is_file() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            written.append(path)
        if executable:
            path.chmod(0o755)
        new_map[local], new_sha[local] = up, _sha256(path)
    for local in sorted(set(prev_sha) - set(mapping.values())):
        # A state the person caused by undeclaring it: plain, never NOTE:.
        print(f"precedent_vendor_engine refresh: {local} is no longer "
              f"declared in {ENGINE_PATHS_KEY} -- left on disk and no longer "
              f"tracked. It is this repo's own file now.")
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    live = json.loads(manifest_path.read_text(encoding='utf-8'))
    if new_map:
        live[ENGINE_PATHS_KEY] = new_map
        live['engine_paths_sha256'] = new_sha
    else:
        live.pop(ENGINE_PATHS_KEY, None)
        live.pop('engine_paths_sha256', None)
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return written


# --- CI workflow files: templates/github-actions/*.template ----------------
# Distinct from the tools/ engine files and the .claude/hooks/ scripts above
# in the same two ways HOOK_SOURCE_DIR's own comment names for itself: a
# different source directory (templates/github-actions/, not tools/) and a
# different destination (.github/workflows/, not tools/ or .claude/hooks/).
# Until 2026-09-18 these files were installed ONCE -- precedent_install.py's
# _bootstrap_and_ci and precedent_bootstrap_source.py's _install_workflows
# both write `if not wf.exists() or force`, never on an ordinary refresh --
# so "Update Vendors" never re-copied the template body into an
# already-installed file. Reached a real consumer this way: doc-lint.yml.
# template's `concurrency:` block (2026-09-15) reached an already-installed
# bestpractice-docs.yml only when that repo reinstalled from scratch, and
# spec/CI_MINUTES_PLAN.md's Phase C debounce-guard step (added the next day)
# never reached it at all -- the same class of gap the hooks block above
# closed for .claude/hooks/*.sh on 2026-09-15.
#
# KIND-SPECIFIC, unlike the hooks above (which vendor the SAME scripts into
# both kinds, narrowed only by what a repo's own settings.json wires). A
# consumer installs leak-gate.yml and light-check.yml; a source set installs
# none (2026-09-21: a practice set runs no CI; its own workflow template was
# retired on 2026-10-01) --
# CI_WORKFLOW_TEMPLATES is the one place that pairing is declared, so
# precedent_bootstrap_source.py's own WORKFLOW_TEMPLATES reuses it rather
# than repeating it (practice: registry-source-of-truth).
#
# Both are gated on `ci_workflows` at the point they are WRITTEN
# (precedent_install.py's / precedent_bootstrap_source.py's own
# `_ci_preference`) -- nothing below this line asks that question again. A
# file this kind's list names but that is not present on disk is simply not
# this mechanism's business: correctly absent because CI is declined, same
# as always.
#
# THE CATCH-UP IS DELIBERATELY DIFFERENT FROM THE HOOKS ONE ABOVE. A hook
# script is engine code this repo ships as an unmodified adapter -- "this
# engine has no local variance by design" -- so the hooks catch-up
# overwrites an untracked one outright. A CI workflow YAML is exactly the
# kind of file a real repo hand-tunes (an extra job, a changed schedule, a
# repo-specific secret), so the first refresh after this shipped must not
# silently discard that. `_refresh_ci_workflow_files` below records a
# baseline hash for an untracked file and leaves its content alone; only a
# LATER refresh, once that baseline exists, can tell "matches what we
# recorded" from "hand-edited" and act on it.
CI_WORKFLOWS_SOURCE_DIR = 'templates/github-actions'
# A CONSUMER'S CI CONVERGES TO UPSTREAM, AND NOBODY IS ASKED (2026-09-27).
# Since the branch-tier change (spec/BRANCH_TIERS_PLAN.md) the checks run
# locally -- the basic tier on a working branch, the full check on staging
# and main -- and a consumer's one GitHub run is upstream's light check, on a
# pull request into main. Any other workflow in a consumer, or a hand-edited
# copy of that one, is what the change exists to stop, so a refresh in a kind
# named here does not treat it as a decision to protect:
#
#   - every file CI_WORKFLOW_TEMPLATES ships to the kind is written from the
#     current template over whatever is there, tracked or not, edited or not
#     (_refresh_ci_workflow_files), and a hand edit is no longer a refusal
#     (_ci_workflow_drift);
#   - every other workflow is removed, unless the person approved it in
#     their own words in precedent.json's github_ci_approved
#     (_remove_unapproved_workflows). A local_ci_workflows declaration no
#     longer keeps one in a consumer: only the person's approval does.
#
# NOTHING NEEDED IS LOST (Morgan, 2026-09-27: "it should do a check first to
# make sure nothing needed is being lost"). Before a file is replaced or
# removed, _would_lose lists what it runs -- scripts, test runners,
# third-party actions -- that neither the local push check nor the replacing
# template runs. If anything is on that list the file is held back, LOUDLY:
# a banner at the end of the refresh and of Update Vendors, a "Left for you"
# line, and an open item in the repo's todo/ (_held_back). Morgan, the same
# day (strength: decided): "leave it alone, but flag it importantly ...
# strong language ... make it a to-do so that it's noted".
#
# Each is reported as done. Morgan, 2026-09-27 (strength: decided, relayed
# verbatim by the session that hit it): "It should definitely definitely use
# the newer version from upstream ... the point of the yml changes is to stop
# these extra needless (often hand edited) yml files from running, that's why
# we now run the checks locally etc so it shouldn't ask. Asking creates doubt
# and confusion when there isn't any."
#
# THE 2026-09-20 SWEEP, and why this is not a repeat of it. That sweep
# deleted nine live checks on a guess from their filenames, and the checks
# were lost. Two things differ now. The checks a consumer relies on run in
# the local push check, so the GitHub copy is a second run of work the push
# gate already did; where a repository's own command is NOT in its local
# gate, the fix is to run it there, not to keep a workflow billing minutes
# for it. And nothing is destroyed: only a file git tracks with no
# uncommitted edits is replaced or removed, so its content stays in history,
# and the report names every script it ran.
#
# A PRACTICE SOURCE CONVERGES TOO, since 2026-10-01, on the same terms as a
# consumer: it ships no workflow (CI_WORKFLOW_TEMPLATES['source'] is empty;
# a public one gets the branch cleanup workflow alone, from
# CI_PUBLIC_WORKFLOW_TEMPLATES since 2026-10-28), so every other workflow
# it still carries goes, unless removing it would stop
# something running that nothing local runs. ONLY THEN IS THE PERSON ASKED
# (Morgan, 2026-10-01: "Ask if genuinely in doubt"): the session says in
# plain words what the file does and what would stop, recommends, and asks
# keep or delete. A keep is recorded as their approval in
# github_ci_approved, which keeps it in either kind; nothing that loses
# nothing is ever asked about (2026-09-27: "Asking creates doubt and
# confusion when there isn't any"). Until then a
# set "ran its own on purpose", and a leftover there was never cleared:
# Morgan, 2026-10-01, on finding one still in a set: make sure "in future
# updates this is solved beforehand in the update, not just this file but
# others".
CI_CONVERGES_KINDS = frozenset({'consumer', 'source'})
CI_WORKFLOW_TEMPLATES = {
    # NO WORKFLOW EXISTS SOLELY TO LINT MARKDOWN (2026-09-21). The consumer
    # side used to ship doc-lint.yml.template as bestpractice-docs.yml, and
    # it is retired -- see RETIRED_CI_WORKFLOW_FILES below, which propagates
    # its deletion to every repo that installed it.
    #
    # THE LIGHT CHECK IS ENGINE-OWNED SINCE 2026-09-27. It was written once at
    # install and never refreshed (CI_INSTALL_ONLY_TEMPLATES, 2026-09-25),
    # because many installs ran a hand-written light-check.yml with their own
    # command. That is what kept those copies running on every push; see
    # CI_CONVERGES_KINDS above for the decision that replaced it.
    'consumer': (
        ('leak-gate.yml.template', '.github/workflows/leak-gate.yml'),
        ('light-check.yml.template', '.github/workflows/light-check.yml'),
        # THE BRANCH CLEANUP BUTTON (2026-10-16, spec/BRANCH_CLEANUP_BUTTON_PLAN.md).
        # Started only by a person, from the button on the branch cleanup
        # page; no other trigger, so it bills nothing while it sits here.
        ('branch-cleanup.yml.template', '.github/workflows/precedent-branch-cleanup.yml'),
    ),
    # A PRACTICE SOURCE RUNS NO CI AT ALL (2026-09-21, Morgan, strength:
    # decided): "the sets don't need CI; maybe we define the default to be
    # that the precedent-individual and precedent-shared-* do NOT get CI.
    # That could be the default rule, for future individual and shared
    # source repos."
    #
    # MEASURED, from his own GitHub usage export for that day. 127 of 143
    # billed minutes -- 89% -- came from four practice sets running these
    # two workflows. The twelve CONSUMING repos, all on the one-job
    # light-check, cost 16 minutes between them. The sets' share had gone
    # 2% -> 89% in eleven days while the absolute number stayed flat,
    # because every Update Vendors pass pushes a branch to four repos and
    # each push fires both workflows in each.
    #
    # WHY A SOURCE IS THE RIGHT PLACE TO STOP. Every change to a set
    # arrives through a session that runs the full gate suite before it
    # pushes -- the deep check is what gates a push (two-check-levels), and
    # the commit gate already ran doc_lint. CI there re-checks a tree that
    # was checked seconds earlier by the same tools. And most of what it
    # runs does not apply: a set carries few of the practices the registry
    # binds, so precedent-check SKIPS most of its catalogue there, which is
    # how two real sets came to report `0 passed` on an ordinary commit.
    # We were paying per-job minutes, rounded up, for a second opinion that
    # was mostly skips.
    #
    # A CONSUMER IS DIFFERENT and keeps its leak gate. A consuming repo can
    # receive a contribution from a fork, whose pushes never fire `push` in
    # the receiving repository -- so without the workflow a contributed
    # branch reaches it unscanned. A source set is single-owner and takes
    # no forks.
    #
    # The empty tuple is not an oversight and is READ as a decision:
    # _remove_retired_ci_workflow_files sweeps whatever a kind no longer
    # ships, and only for a kind it recognises, so `source` being present
    # and empty propagates the deletion to every set on its next refresh
    # while an unknown kind still triggers nothing.
    'source': (),
}

# The CI_WORKFLOW_TEMPLATES entries a refresh WRITES into a repository that
# lacks them, when the kind's other workflows are installed there
# (_refresh_ci_workflow_files). Every other template is written only at
# install and kept up to date after, never put back once removed. The branch
# cleanup workflow is here because it costs nothing until a person clicks it
# (2026-10-16, spec/BRANCH_CLEANUP_BUTTON_PLAN.md).
CI_ADDED_ON_REFRESH = frozenset({'branch-cleanup.yml.template'})

# A PUBLIC PRACTICE SOURCE GETS THE BRANCH CLEANUP WORKFLOW, AND ONLY THAT
# (Morgan, 2026-10-28, strength: decided: the branch cleanup page "should
# have that button for each public repo on the list"; he chose this over a
# hand-placed copy). The one exception to a source running no workflow
# (source-sets-run-no-ci): it runs only when a person clicks, and GitHub
# bills a public repository nothing, so it costs nothing either way. A set
# is public only when its precedent.json says "visibility": "public";
# private or undeclared, it ships nothing, and a copy left from when it was
# public goes on its next refresh. CI_WORKFLOW_TEMPLATES['source'] stays
# empty; read a repository's list through ci_workflow_templates()
# (practice: source-sets-run-no-ci).
CI_PUBLIC_WORKFLOW_TEMPLATES = {
    'source': (
        ('branch-cleanup.yml.template', '.github/workflows/precedent-branch-cleanup.yml'),
    ),
}


def _declares_public(dest_root):
    try:
        data = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and str(data.get('visibility') or '').strip().lower() == 'public'


def ci_workflow_templates(kind, dest_root=None):
    """-> ((template, installed_as), ...) the engine ships to `kind` in
    `dest_root`: CI_WORKFLOW_TEMPLATES[kind], plus CI_PUBLIC_WORKFLOW_TEMPLATES
    [kind] when the repository declares itself public. With no `dest_root`,
    every template the kind can ship anywhere (for fetching them)."""
    base = tuple(CI_WORKFLOW_TEMPLATES.get(kind, ()))
    extra = CI_PUBLIC_WORKFLOW_TEMPLATES.get(kind, ())
    if extra and (dest_root is None or _declares_public(dest_root)):
        return base + tuple(extra)
    return base

# WHAT A REPOSITORY'S GETTING_STARTED.md SAYS ABOUT A WORKFLOW A REFRESH ADDS
# (practice: github-setup-disclosed). One copy: the installer's paragraph
# (precedent_install._CI_PARAGRAPH_ON) and templates/GETTING_STARTED.md carry
# the same text, and a refresh that writes the workflow into an existing
# repository writes this bullet into its guide in the same run -- before
# 2026-10-16 it wrote the workflow alone, and the repository's own basic
# check then refused it as undisclosed.
CI_DISCLOSURES = {
    'branch-cleanup.yml.template': (
        "- **Old branches can be deleted in one go** (the GitHub Actions workflow\n"
        "  `precedent-branch-cleanup.yml`). It never runs by itself: someone opens\n"
        "  it under **Actions → Delete merged branches** and clicks **Run\n"
        "  workflow**. It deletes only branches whose work is already in `main`,\n"
        "  never `main` or `staging`. If a run fails on permissions, an\n"
        "  administrator can allow it at repository **Settings → Actions → General\n"
        "  → Workflow permissions** (\"Read and write permissions\").\n"),
}
# Where the bullet goes: before the first of these lines the guide has.
_DISCLOSURE_ANCHORS = ('- **Your writing is checked before it is saved',
                       '- **Every pull request opens with a standard template**')
# Failing those, at the end of the first section headed by one of these
# (case ignored). 2026-10-19: two consuming repos' guides predate the two
# bullets above but carry the template's own heading for the section, and
# the refresh left the bullet for a person, who never saw it; Produce then
# refused both repositories (github-setup-disclosed).
_DISCLOSURE_SECTIONS = ('automatic checks installed for this project',
                        'for the administrator')


def _disclose_added_workflow(dest_root, rel, template):
    """Write CI_DISCLOSURES[template] into dest_root's GETTING_STARTED.md
    when the guide exists and does not name the workflow yet. -> True when
    written. A guide with none of the anchors is left for the person, with
    the text to add, rather than guessed at."""
    bullet = CI_DISCLOSURES.get(template)
    guide = dest_root / 'GETTING_STARTED.md'
    if not bullet or not guide.is_file():
        return False
    text = guide.read_text(encoding='utf-8')
    name = rel.rsplit('/', 1)[-1]
    if name in text:
        return False
    for anchor in _DISCLOSURE_ANCHORS:
        at = text.find('\n' + anchor)
        if at >= 0:
            guide.write_text(text[:at + 1] + bullet + text[at + 1:], encoding='utf-8')
            return True
    at = _section_end(text, _DISCLOSURE_SECTIONS)
    if at is not None:
        head, tail = text[:at].rstrip('\n'), text[at:]
        guide.write_text(head + '\n' + bullet + ('\n' + tail if tail else ''),
                         encoding='utf-8')
        return True
    _left('GETTING_STARTED.md', f'{name} was added, and this guide has no place '
                                f'this refresh recognises to say so: add this to '
                                f'its administrator section --\n{bullet}')
    return False

def _section_end(text, titles):
    """-> the offset where the section headed by the earliest of `titles`
    the text has (a heading starting with it, case ignored) ends -- the next
    heading at its level or above, or the end of the text -- or None when
    no heading matches. `titles` runs most specific first."""
    lines = text.splitlines(keepends=True)
    for title in titles:
        offset, level = 0, None
        for line in lines:
            m = re.match(r'(#{1,6})\s+(.*)', line)
            if m and level is not None and len(m.group(1)) <= level:
                return offset
            if m and level is None and m.group(2).strip().lower().startswith(title):
                level = len(m.group(1))
            offset += len(line)
        if level is not None:
            return offset
    return None


# A REPOSITORY'S OWN NOTE ON WHAT IT NEEDS FROM GITHUB. Some consuming
# repositories keep a README section, "If this repo ever leaves GitHub",
# naming every workflow, and a check of their own fails a pull request that
# changes a workflow without touching it. 2026-10-19: Update Vendors
# changed two engine workflows in two such repositories, wrote nothing
# there, and their pull-request checks into main failed after Produce. The
# refresh now keeps one dated line at the end of that section, naming the
# workflow files it changed, whenever it changed any.
README_PLATFORM_SECTION = 'if this repo ever leaves github'
_PLATFORM_LINE = '- **Changed by Update Vendors on '


def _note_workflow_changes_in_readme(dest_root, new_commit, today=None):
    """-> True when README.md's platform section was given a fresh line
    naming the .github/workflows/ files this refresh left changed (by git's
    own reading of the working tree, so additions, rewrites and removals by
    any part of the refresh all count). A README without the section is
    left alone: the repository keeps no such note."""
    readme = dest_root / 'README.md'
    if not readme.is_file():
        return False
    ok = subprocess.run(['git', 'status', '--porcelain', '--', '.github/workflows'],
                        cwd=dest_root, capture_output=True, text=True)
    names = sorted({line[3:].strip().rsplit('/', 1)[-1]
                    for line in ok.stdout.splitlines() if line[3:].strip()}
                   ) if ok.returncode == 0 else []
    if not names:
        return False
    text = readme.read_text(encoding='utf-8')
    end = _section_end(text, (README_PLATFORM_SECTION,))
    if end is None:
        return False
    import datetime as _dt
    day = today or _dt.date.today().isoformat()
    line = (f'{_PLATFORM_LINE}{day}** (BestPractice {new_commit[:8]}): '
            + ', '.join(f'`{n}`' for n in names)
            + '. Each is described above, or in GETTING_STARTED.md if it is '
              'new since this section was last written.\n')
    head = ''.join(l for l in text[:end].splitlines(keepends=True)
                   if not l.startswith(_PLATFORM_LINE)).rstrip('\n')
    tail = text[end:]
    readme.write_text(head + '\n' + line + ('\n' + tail if tail else ''),
                      encoding='utf-8')
    return True


# CI-workflow analog of RETIRED_ENGINE_FILES above -- a relative path this
# manifest may still be tracking in ci_workflow_files/ci_workflows_sha256
# whose template CI_WORKFLOW_TEMPLATES no longer lists at all.
#
# THE GAP THIS CLOSES, found 2026-09-19 in a real individual practice set.
# views-drift.yml.template was folded into the practice-set workflow
# template (itself retired 2026-10-01) as its own job (spec/CI_MINUTES_PLAN.md item 9), and the four repos that hand-
# applied that fix the same day deleted the now-redundant views-drift.yml
# file -- but nothing told refresh() the old entry was retired, so
# ci_workflows_sha256 kept recording a hash for a file that no longer
# existed. _ci_workflow_drift reads "recorded, but missing on disk" as a
# hand-edit needing --force, so the NEXT refresh() in that repo would have
# refused entirely over a file the fix had already, correctly, removed --
# not the file-content drift that check exists to catch.
#
# WHY A TOMBSTONE, MIRRORING RETIRED_ENGINE_FILES, RATHER THAN JUST DIFFING
# CI_WORKFLOW_TEMPLATES. A name gone from the current mapping is ambiguous
# on its own: it could mean "retired, fold its job into the survivor" (safe
# to stop tracking) or "a repo's own tools/ vendored an older engine that
# still lists a file dropped since" (nothing to clean up, this repo simply
# has not refreshed yet). Naming the retirement explicitly, with the reason,
# is what makes automatic cleanup safe to do unconditionally rather than
# guessing from absence.
#
# WHY THIS DELETES THE FILE WHEN IT IS SAFE TO, as of 2026-09-20 --
# mirroring _remove_dropped_engine_files for an ordinary tools/*.py engine
# file, not this mechanism's original "never deletes" design. refresh()'s
# own comment on ci_incomplete still holds the reason a retired workflow
# file is never deleted UNCONDITIONALLY: "deleting somebody's
# .github/workflows/*.yml out from under them on a routine refresh is a
# different, larger decision than this fix makes." What changed is that
# _remove_retired_ci_workflow_files (below) now only ever deletes a copy
# whose on-disk content still matches the hash the manifest last recorded
# for it -- the untouched, stock retired template, and nothing else. A
# hand-edited copy, or one the manifest never recorded a hash for, is kept
# and reported exactly as before; only the manifest's stale tracking entry
# is ever dropped unconditionally. Raised by Morgan
# ("shouldn't we delete the files? ... it creates confusion and complexity
# and risk and cost") against a live incident: a fresh usage-report pull
# found several personal repos still billing real minutes against files
# this mechanism already knew were retired. This closes the half of that
# gap this mechanism can reach going forward -- a FUTURE rename/fold, the
# same way views-drift.yml's own retirement was. It does NOT retroactively
# clean up a file that predates this tombstone system entirely (nothing
# ever recorded a hash for it to compare against) -- see
# spec/CI_MINUTES_PLAN.md's Phase B sweep for that half.
RETIRED_CI_WORKFLOW_FILES = {
    '.github/workflows/views-drift.yml':
        'folded into the practice-set check workflow as its own job, 2026-09-19 '
        '(spec/CI_MINUTES_PLAN.md item 9)',
    # THE MARKDOWN LINT LEAVES CI ENTIRELY, 2026-09-21. Morgan: "I think we
    # should remove all markdown checks in the yml github actions check (but
    # we should use the strict markdown in our own that we do)."
    #
    # The reasoning, and it is not only cost. Under this system's founding
    # assumption -- every edit arrives through a cloud session, never a
    # local checkout and never the GitHub web UI -- doc_lint.py has already
    # run on every change before it is committed, because it IS the light
    # check that gates a commit. The CI copy re-ran it against work the
    # session in front of the person had just cleared. Measured in the
    # busiest consuming repo: 350 billed minutes over 19 days for that
    # re-run, on a workflow that was already one job with paths: filters.
    #
    # The linter is not retired -- only the workflow whose whole job was to
    # run it a second time. doc_lint.py still gates every commit, and still
    # runs inside this repo's own deep-check.yml as a step in a job billed
    # for other reasons anyway. The rule that came out of it: no workflow
    # exists solely to lint Markdown.
    '.github/workflows/bestpractice-docs.yml':
        'the Markdown lint left CI entirely, 2026-09-21 -- doc_lint.py '
        'already gates every commit as the light check, so this re-ran it '
        'on work a session had just cleared (spec/BILLING_FLOOR.md)',
}


# THE REPOSITORY'S OWN SAY OVER MAIN'S GITHUB TEST (2026-10-01,
# spec/CI_CADENCE_PLAN.md, "The repository decides"). precedent.json's
# `github_ci_main_test` is "individual" (the default), "never", "always" or a
# number of hours. Only "always" changes the workflow file, because it is
# the only one GitHub must act on with no session involved -- a push to main
# from someone who never runs Promote. Every other value leaves the file
# byte-identical to the template; Promote reads those in the session.
# precedent_branches.py carries the same marker and reads the same key.
MAIN_TEST_KEY = 'github_ci_main_test'
MAIN_TEST_MARKER = b"'main-test:individual'"
MAIN_TEST_ALWAYS = b"'main-test:always'"


def main_test_always(dest_root):
    """True when `dest_root`'s precedent.json says
    "github_ci_main_test": "always". Anything unreadable is False: the file
    then stays the template, which tests no private push to main."""
    try:
        cfg = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return isinstance(cfg, dict) and cfg.get(MAIN_TEST_KEY) == 'always'


def render_ci_workflow(dest_root, data):
    """-> the bytes to install for one CI template in `dest_root`: the
    template itself, with the main-test marker set to always where that
    repository asks for it. A template without the marker is returned as it
    came."""
    if main_test_always(dest_root):
        return data.replace(MAIN_TEST_MARKER, MAIN_TEST_ALWAYS)
    return data


def record_ci_workflow_files(dest_root, kind):
    """Read-modify-write ENGINE_MANIFEST.json's `ci_workflow_files`/
    `ci_workflows_sha256` from whichever of this kind's CI workflow files
    actually exist on disk at `dest_root` right now -- called by
    precedent_install.py and precedent_bootstrap_source.py right after they
    write .github/workflows/*.yml from templates/github-actions/*.template,
    AFTER precedent_vendor_engine.seed() has already written
    ENGINE_MANIFEST.json. Necessarily after: seed()/_write_engine_files
    build that file FRESH on every call (see its own docstring), so
    anything recorded here before seed runs would be silently wiped -- the
    same way hook_files would be if _write_hook_files ran before
    _write_engine_files instead of after.

    Does not copy anything -- by the time either caller reaches this point
    the workflow file is already on disk, written by that caller's own
    template substitution. This only computes and records its hash. A file
    this kind's CI_WORKFLOW_TEMPLATES names but that does not exist here
    (ci_workflows disabled) is simply left out -- not an error, and not
    recorded as missing; that is ci_workflows's own gate to report, not
    this one's.

    Returns [] when there is no manifest yet to write into (seed() failed,
    or was never run) -- fail-gracefully, matching _write_hook_files' own
    early-return shape."""
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    if not manifest_path.is_file():
        return []
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    names, hashes = [], {}
    for _template, rel in ci_workflow_templates(kind, dest_root):
        path = dest_root / rel
        if path.is_file():
            names.append(rel)
            hashes[rel] = _sha256(path)
    manifest['ci_workflow_files'] = sorted(names)
    manifest['ci_workflows_sha256'] = hashes
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return [manifest_path]


LOCAL_CI_WORKFLOWS_KEY = 'local_ci_workflows'


def local_ci_workflows(dest_root):
    """-> {rel: reason} for CI workflow files this repo declares as its OWN,
    read from its precedent.json. Never raises: a malformed config must not
    take a refresh down, and an unreadable declaration is treated as no
    declaration -- the refusal it would have waived is the safe direction.

    WHY THIS EXISTS, and why the two escapes that already existed are not
    escapes. A consuming repo may have a genuine reason to diverge one
    vendored workflow -- 2026-09-21's case was an identity fold plus a
    deliberate note about a flag the repo does not want. `refresh` refuses,
    correctly, because it cannot tell that edit from an accident. But both
    routes out DESTROY the divergence: `--force` overwrites it on the spot,
    and `record-ci` re-baselines the hash so the NEXT refresh overwrites it
    silently, which is worse. The session that hit it swapped the template
    in, ran the refresh, and put the file back by hand -- a manoeuvre that
    works exactly once and leaves nothing behind for the next person, who
    will meet the same wall with no hint that anyone has been here.

    So the divergence becomes a DECLARATION instead of a fight:

        "local_ci_workflows": {
          ".github/workflows/precedent-check.yml": "why this one is ours"
        }

    A REASON IS REQUIRED, not optional. A bare list would be an opt-out
    nobody has to justify, which is how an exemption stops being read; an
    entry with an empty reason is ignored, exactly as if it were absent,
    and refresh says so rather than honouring it silently.

    NOT IN A KIND WHOSE CI CONVERGES (CI_CONVERGES_KINDS): a consumer
    since 2026-09-27, a practice source since 2026-10-01. There only the
    person's approval in github_ci_approved keeps a workflow, and a
    declaration is reported as not honoured. What follows holds where a
    kind does not converge.

    A declared file is then: never overwritten, never drift, never
    "untracked" -- and PRINTED ON EVERY RUN with its reason, so the
    exemption stays visible instead of becoming invisible infrastructure.
    That last part is the whole difference between this and --force.
    """
    cfg = dest_root / 'precedent.json'
    try:
        declared = json.loads(cfg.read_text(encoding='utf-8')).get(
            LOCAL_CI_WORKFLOWS_KEY) or {}
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return {}
    if not isinstance(declared, dict):
        return {}
    return {str(rel): str(reason).strip()
            for rel, reason in declared.items()
            if isinstance(rel, str) and str(reason).strip()}


def _ci_workflow_drift(dest_root, manifest, kind=None):
    """CI-workflow analog of _hook_drift: [(rel, why)] for a vendored CI
    workflow file the manifest's `ci_workflows_sha256` already records a
    hash for, whose on-disk sha256 no longer matches it -- a hand-edit (or
    a removal) since it was last recorded. A `rel` this manifest carries no
    hash for at all is NOT drift -- see CI_WORKFLOW_TEMPLATES' catch-up
    note above; there is nothing recorded yet to have drifted from.

    A `rel` in RETIRED_CI_WORKFLOW_FILES is ALSO not drift, missing or not:
    its retirement is already known and explained, and refresh() cleans up
    the stale tracking itself (_remove_retired_ci_workflow_files, called
    before this function ever runs) rather than refusing the whole run over
    a file whose disappearance a previous, correct fix already caused."""
    # A kind whose CI converges to upstream has no CI drift to refuse over:
    # the refresh replaces a hand edit with the template and says so. See
    # CI_CONVERGES_KINDS.
    if (kind or manifest.get('kind')) in CI_CONVERGES_KINDS:
        return []
    drifted = []
    _local = local_ci_workflows(dest_root)
    for rel, recorded_hash in (manifest.get('ci_workflows_sha256') or {}).items():
        if rel in RETIRED_CI_WORKFLOW_FILES:
            continue
        # A file this repo DECLARES as its own is not drift. Its divergence
        # is the point, and it is reported every run rather than refused
        # (local_ci_workflows' own docstring has the incident).
        if rel in _local:
            continue
        path = dest_root / rel
        if not path.is_file():
            drifted.append((rel, 'missing'))
            continue
        if _sha256(path) != recorded_hash:
            drifted.append((rel, 'hand-edited (sha256 differs from manifest)'))
    return drifted


def _untracked_ci_workflow_files(dest_root, manifest):
    """-> sorted [rel, ...] for every .github/workflows/*.yml or *.yaml file
    on disk that this repo's manifest does not track under
    ci_workflow_files, and that is not a known RETIRED_CI_WORKFLOW_FILES
    entry either.

    THIS IS NOT AN ORPHAN LIST. CI_WORKFLOW_TEMPLATES names exactly one
    file per kind -- the template-installed workflow -- so almost any repo
    with more than that single file will have entries here by design: a
    workflow the person approved in their own words is untracked by this
    exact definition and is completely legitimate, intentionally never
    vendored through this mechanism. A hand-authored
    check unrelated to Precedent is equally untracked and equally
    legitimate. Reports enumerate; they do not judge -- see
    spec/CI_WORKFLOW_RETIREMENT_PLAN.md's account of the false positive
    (light-check.yml, mistaken for a retired duplicate by filename alone)
    that this function's callers exist to never repeat. A caller decides
    what these paths mean; this function only says which paths exist
    outside what the manifest already tracks.

    Returns [] where dest_root has no ENGINE_MANIFEST.json at all (this
    repo has never vendored, or is the engine's own origin -- BestPractice
    itself has no manifest to compare against)."""
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    if not manifest_path.is_file():
        return []
    tracked = set(manifest.get('ci_workflow_files') or ())
    wf_dir = dest_root / '.github' / 'workflows'
    if not wf_dir.is_dir():
        return []
    on_disk = sorted(
        f'.github/workflows/{p.name}'
        for p in wf_dir.iterdir()
        if p.is_file() and p.suffix in ('.yml', '.yaml'))
    # A file this repo DECLARES as its own is known, not stray. Reporting
    # it as untracked would be the same wall under another name.
    _local = local_ci_workflows(dest_root)
    return [rel for rel in on_disk
            if rel not in tracked and rel not in RETIRED_CI_WORKFLOW_FILES
            and rel not in _local]


def _remove_retired_ci_workflow_files(dest_root, manifest, kind=None):
    """Drop every RETIRED_CI_WORKFLOW_FILES entry from a manifest that still
    carries one, and delete a retired file still on disk -- but ONLY when
    its current on-disk sha256 still matches the hash the manifest already
    had recorded for it under ci_workflows_sha256.

    WHAT "MATCHES THE RECORDED HASH" DOES AND DOES NOT PROVE. The recorded
    hash is whatever this engine itself last wrote for this path -- from the
    original record_ci_workflow_files() call at install/refresh time, or a
    later hand-triggered `record-ci` re-baseline. A match proves the file
    has not changed since the manifest last looked, which is everything
    _ci_workflow_drift() means by "not drifted" elsewhere in this module --
    the SAME standard, not a weaker one invented for this function. It does
    NOT prove the file was never hand-edited at any point in its history:
    someone could have edited it and then run `record-ci` to accept that
    edit as correct (exactly what that subcommand exists for), which
    updates the recorded hash to match the edit. If that same file's
    workflow is later retired, this function reads it as "matches the
    recorded hash" and deletes it -- a real, known gap, not a hypothetical
    one: see spec/CI_WORKFLOW_RETIREMENT_PLAN.md's "Touched, precisely"
    section for the full tradeoff and why it was left open rather than
    closed here.

    A path this function never even considers: one ci_workflows_sha256 has
    no entry for at all (this kind never vendored it, ci_workflows was
    disabled, or the file predates this tracking system entirely, like the
    pre-2026-09-14 legacy templates spec/CI_MINUTES_PLAN.md's Phase B still
    has to sweep by hand). `dropped` below is built only from paths that ARE
    manifest keys, so an untracked file is structurally invisible here --
    this function can delete a file it was already watching, never one it
    was not.

    Idempotent and safe to call unconditionally: a manifest with no such
    entry writes nothing and returns []. Called at the very top of refresh(),
    before _ci_workflow_drift ever runs, so a retirement this old cannot
    cause the "missing" drift RETIRED_CI_WORKFLOW_FILES exists to defuse --
    see that dict's own comment for the incident.

    Returns the list of rel paths dropped from the manifest, for refresh()'s
    own reporting -- deleted or merely reported, both count as dropped from
    TRACKING; whether the file itself is gone is reported separately."""
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    if not manifest_path.is_file():
        return []
    recorded = dict(manifest.get('ci_workflows_sha256') or {})

    # TWO WAYS A TRACKED CI WORKFLOW CAN BE OVER (the second added
    # 2026-09-21, practice: cite-the-incident).
    #
    # 1. A RETIRED_CI_WORKFLOW_FILES tombstone -- an explicit, reasoned
    #    entry, which is the only way a RENAME can be expressed.
    # 2. THIS KIND NO LONGER SHIPS IT. Until today this function read the
    #    tombstone dict alone, and _remove_dropped_engine_files -- the
    #    ordinary tools/ path, six hundred lines up -- has always done the
    #    opposite: it diffs the PREVIOUS manifest against what the kind
    #    includes now, so dropping a name propagates its deletion whether
    #    or not anybody remembered a tombstone.
    #
    #    That asymmetry was the concrete hole. Dropping a template from
    #    CI_WORKFLOW_TEMPLATES without also writing a tombstone left the
    #    installed workflow in every repo, forever, tracked by a manifest
    #    entry nothing would ever clear. Found 2026-09-21 while answering
    #    "are deletions passed through to the vendored-in repos?" -- the
    #    answer was yes for engine files and no for CI workflows, and
    #    nobody had noticed the two paths disagreed.
    #
    # THE GUARD THE ENGINE PATH DOES NOT NEED. _remove_dropped_engine_files
    # is called with a `kind` its caller has already validated. Here the
    # kind comes out of the MANIFEST, which is a file on disk in somebody
    # else's repository -- and `CI_WORKFLOW_TEMPLATES.get(<unknown>, ())`
    # is an empty tuple, which would read as "this kind ships nothing, so
    # delete everything tracked". A manifest with a typo'd or future kind
    # must not trigger a sweep, so the diff is skipped entirely unless the
    # kind is a key we recognise. The tombstone half still applies, since
    # it names paths explicitly and cannot over-reach.
    # THE KIND COMES FROM THE CALLER, not from the manifest, and that
    # distinction is load-bearing. During a source->consumer CONVERSION the
    # manifest on disk still says the OLD kind, so reading it here would
    # diff against the wrong shipping list and delete the new kind's own
    # workflows. Both call sites already compute
    # `manifest.get('kind', DEFAULT_KIND)`; they pass it in.
    if kind is None:
        kind = manifest.get('kind', DEFAULT_KIND)
    superseded = set()
    if kind in CI_WORKFLOW_TEMPLATES:
        ships_now = {installed_as
                     for _tmpl, installed_as in ci_workflow_templates(kind, dest_root)}
        superseded = {rel for rel in recorded if rel not in ships_now}
    elif recorded:
        print(f"NOTE: precedent_vendor_engine: manifest kind {kind!r} is not "
              f"one of {sorted(CI_WORKFLOW_TEMPLATES)}, so tracked CI "
              f"workflow files were NOT checked against what this kind "
              f"ships. Only explicitly retired entries were considered.",
              file=sys.stderr)

    dropped = sorted({rel for rel in recorded
                      if rel in RETIRED_CI_WORKFLOW_FILES} | superseded)
    if not dropped:
        return []
    deleted, kept = [], []
    for rel in dropped:
        recorded_hash = recorded.pop(rel, None)
        f = dest_root / rel
        if not f.is_file():
            continue                      # already gone: nothing to report
        if recorded_hash and _sha256(f) == recorded_hash:
            f.unlink()
            deleted.append(rel)
        else:
            kept.append(rel)
            if rel in LEGACY_CI_WORKFLOWS and LEGACY_CI_WORKFLOWS[rel][1](
                    f.read_text(encoding='utf-8', errors='ignore')):
                # Hand-paused copies of these are the common case (two of
                # the five measured installs). The legacy sweep, which runs
                # next, recognises this one by content and deletes it, so
                # telling the reader to delete it by hand would be wrong.
                # A copy it will NOT recognise still gets the warning.
                continue
            why = RETIRED_CI_WORKFLOW_FILES.get(
                rel, f'this kind ({kind}) no longer ships it')
            print(f"WARN: precedent_vendor_engine: {rel} was retired "
                  f"({why}) and has been hand-"
                  f"edited since the manifest last recorded its hash -- left "
                  f"in place, not deleted. Move the edit upstream, then "
                  f"delete it by hand once its replacement is confirmed "
                  f"working.", file=sys.stderr)
    if deleted:
        print(f"precedent_vendor_engine refresh: deleted {len(deleted)} "
              f"retired CI workflow file(s), unmodified since the manifest "
              f"last recorded them ({', '.join(deleted)}).")
        _warn_about_dependents(dest_root, deleted,
                               'retired from this kind\'s CI workflow set')
    live = json.loads(manifest_path.read_text(encoding='utf-8'))
    live['ci_workflow_files'] = sorted(recorded)
    live['ci_workflows_sha256'] = recorded
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    manifest['ci_workflow_files'] = sorted(recorded)
    manifest['ci_workflows_sha256'] = recorded
    print(f"precedent_vendor_engine: dropped {len(dropped)} retired CI workflow "
          f"tracking entry(s) from the manifest ({', '.join(dropped)}).")
    return dropped


# --- Leftovers of the pre-Precedent install, recognised by CONTENT
#
# WHY THIS EXISTS (Morgan, 2026-09-24, strength: decided): "this needs to be
# deleted from ALL installs, the migration to the new precedent should [have]
# deleted this." Measured the same day in six of his installs: the old
# install's workflows survived in five of them, a month after migration.
#
# WHY THE TWO REMOVERS ABOVE NEVER SAW THEM. _remove_retired_ci_workflow_files
# and _remove_dropped_hook_files only consider a path the manifest recorded,
# and only while its hash still matches. An install older than that tracking
# recorded nothing, and a hand-paused copy no longer matches, so both kinds
# were structurally invisible: `bestpractice-docs.yml` had been retired for
# three days and was still in all five installs that had it -- two tracked but
# hand-paused, three never tracked at all.
#
# WHY CONTENT AND NEVER THE NAME. Every copy of these files differs (four
# installs, four different `bestpractice-upstream-sync.yml`s), so no single
# hash can recognise them. And a name alone has already deleted live checks:
# the 2026-09-20 sweep trusted a filename and took out nine
# (spec/CI_MINUTES_PLAN.md item 14), `light-check.yml` among them, which is a
# LIVE check in most installs. So a path is deleted only when its content has
# the old install's structural shape, and a file with the name but not the
# shape is kept and reported for a person to read. `light-check.yml` is on no
# list here at all.
#
# WHAT IS REUSED RATHER THAN FORKED. precedent_decommission.py's refusals
# about the file itself (untracked, uncommitted edits, a live trigger) and its
# registry, process/decommissioned_paths.json. Its reference search is NOT
# applied as a refusal, the same call dependents_of() makes for every other
# refresh deletion: a consumer's materialized practices/ names every retired
# workflow by design, so that refusal would fire every time and delete
# nothing. The references are reported instead.
# Retired 2026-09-24 (Morgan: "this needs to be deleted from ALL installs").
# Its schedule came off 2026-09-14.
LEGACY_REASON_UPSTREAM_SYNC = (
    'the pre-Precedent scheduled upstream sync, which is retired: "Update '
    'Vendors" replaced it, and the manual trigger it kept ran a job nothing '
    'uses')
LEGACY_REASON_DOCS = (
    'the Markdown-lint workflow, which is retired -- doc_lint.py already '
    'gates every commit as the light check (spec/BILLING_FLOOR.md)')
LEGACY_REASON_VIEWS_DRIFT = (
    'folded into the practice-set check workflow as its own job, 2026-09-19 '
    '(spec/CI_MINUTES_PLAN.md item 9)')

_USES_RE = re.compile(r'^\s*-?\s*uses:\s*["\']?([^@\s"\']+)', re.M)
_PY_RE = re.compile(r'([\w./-]*\w)\.py\b')
_SECRET_RE = re.compile(r'secrets\.([A-Za-z_][A-Za-z0-9_]*)')
_STOCK_ACTIONS = {'actions/checkout', 'actions/setup-python'}


def _code_lines(text):
    return '\n'.join(ln for ln in text.splitlines()
                     if not ln.lstrip().startswith('#'))


def _workflow_facts(text):
    """-> (actions used, .py basenames run or named) from the non-comment
    lines of a workflow. Comments are dropped first: a header saying what a
    file USED to run is exactly what a hand-paused copy carries."""
    code = _code_lines(text)
    uses = set(_USES_RE.findall(code))
    scripts = {pathlib.PurePosixPath(m + '.py').name for m in _PY_RE.findall(code)}
    return uses, scripts


def _is_legacy_upstream_sync(text):
    uses, scripts = _workflow_facts(text)
    return 'anthropics/claude-code-action' in uses or 'checkin.py' in scripts


def _is_legacy_docs(text):
    uses, scripts = _workflow_facts(text)
    return (scripts == {'doc_lint.py'} and uses <= _STOCK_ACTIONS)


def _is_legacy_views_drift(text):
    uses, scripts = _workflow_facts(text)
    return (bool(scripts) and scripts <= {'build_views.py', 'precedent_sync_views.py'}
            and uses <= _STOCK_ACTIONS)


# path -> (why it is retired, content recogniser). A recogniser tests the
# SHAPE only; whether the file is still live is precedent_decommission's
# refusal, applied separately so the report can say which of the two held it.
LEGACY_CI_WORKFLOWS = {
    '.github/workflows/bestpractice-upstream-sync.yml':
        (LEGACY_REASON_UPSTREAM_SYNC, _is_legacy_upstream_sync),
    '.github/workflows/bestpractice-docs.yml':
        (LEGACY_REASON_DOCS, _is_legacy_docs),
    '.github/workflows/views-drift.yml':
        (LEGACY_REASON_VIEWS_DRIFT, _is_legacy_views_drift),
}

# Pre-Precedent names with NO stock shape anyone can point at: none of them
# was ever a template in this repository, on any branch, so there is nothing
# to recognise them against. Never deleted here -- listed, so the session
# running "Update Vendors" reads each one (vendor-update-runbook's "Retire
# legacy leftovers" step). `commit-identity.yml` is a leftover in a consumer
# and, since a set runs no CI (2026-09-21), in a practice set too.
LEGACY_CI_WORKFLOWS_TO_READ = {
    '.github/workflows/practice-links-travel.yml':
        'its check now runs inside precedent-check.yml as the '
        '`practice-links-travel` case -- confirm that suite runs here, then '
        'decommission this copy',
    '.github/workflows/status-claims-check.yml': None,
    '.github/workflows/unified-prompt-check.yml': None,
    '.github/workflows/platform-docs-check.yml': None,
    '.github/workflows/commit-identity.yml': None,
}
_LEGACY_TO_READ_KINDS = {'.github/workflows/commit-identity.yml': {'consumer', 'source'}}

# Hook analog of RETIRED_CI_WORKFLOW_FILES + LEGACY_CI_WORKFLOWS: name ->
# (why, content recogniser). EMPTY ON PURPOSE, and read as a decision: no
# hook BestPractice ever shipped has been renamed or dropped (git history of
# templates/harness/claude-code/hooks/, checked 2026-09-24), and the six
# installs measured that day carry no hook of the old install -- their one
# extra hook, a Stop hook enforcing file-mention-links, is live and enforces
# a practice nothing else enforces. The mechanism exists so the FIRST drop
# propagates: _remove_dropped_hook_files honours a tombstone here for a
# tracked copy, and _retire_legacy_hooks for an untracked one.
RETIRED_HOOK_FILES = {}


# Files an ENGINE TOOL wrote into a consumer at run time (never vendored, so
# no manifest records them), whose tool BestPractice has since decommissioned.
# They are named where the tool's retirement is recorded: the source's
# process/decommissioned_paths.json entry for the tool carries
# `left_in_consumers`, which the push check requires of any change deleting
# a vendored engine file (practice: decommission-deletes-files). A consumer's
# file goes only while its text still names the retired tool.
#
# WHY (2026-10-20, Update All Vendors over 18 repositories). The others-did
# report stopped storing a mark on 2026-10-10 and left the engine on
# 2026-10-17, but consumers kept tools/others_did_watermark.json, whose
# header names the deleted tool, and each update stopped on a
# rename-updates-links finding about a file only the engine ever wrote.
# Nobody retiring the tool had been asked what it left behind.
LEFT_IN_CONSUMERS_KEY = 'left_in_consumers'


def source_retired_written(clone, ref=None, worktree=False):
    """-> [(rel, tool basename, reason)] for every file the source's
    decommission record says a retired engine tool left in consumers, read
    from `clone` at `ref` (HEAD when None), or from its working tree when
    `worktree` or when git cannot show it. [] when the record cannot be
    read: nothing is deleted on a guess."""
    clone = pathlib.Path(clone)
    rel = 'process/decommissioned_paths.json'
    text = None
    if not worktree:
        r = subprocess.run(['git', '-C', str(clone), 'show',
                            f'{ref or "HEAD"}:{rel}'], capture_output=True, text=True)
        text = r.stdout if r.returncode == 0 else None
    if text is None:
        try:
            text = (clone / rel).read_text(encoding='utf-8')
        except OSError:
            return []
    try:
        entries = json.loads(text).get('decommissioned') or []
    except (ValueError, AttributeError):
        return []
    out = []
    for e in entries:
        left = e.get(LEFT_IN_CONSUMERS_KEY) if isinstance(e, dict) else None
        if not isinstance(left, list) or not e.get('path'):
            continue
        tool = pathlib.PurePosixPath(str(e['path'])).name
        for f in left:
            if isinstance(f, str) and f and '..' not in pathlib.PurePosixPath(f).parts:
                out.append((f, tool, str(e.get('reason') or 'its tool was retired')))
    return out


def _retire_engine_written_files(dest_root, pd, written=()):
    """Delete each file `written` (source_retired_written's list) present
    here whose text still names the tool that wrote it. -> [rel deleted]. A
    file with the name but not the tool's mark is this repo's own and is
    kept, and said."""
    deleted = []
    for rel, tool, reason in sorted(set(written)):
        f = dest_root / rel
        if not f.is_file():
            continue
        if tool not in f.read_text(encoding='utf-8', errors='ignore'):
            _left(rel, f'carries the name of a file {tool} wrote before it '
                       f'was retired, but not its content -- kept; read it')
            continue
        why = f'written by {tool}, which was retired: {reason}'
        if pd is None:
            _left(rel, f'a leftover ({why}), but the vendored '
                       'precedent_decommission.py predates this sweep -- '
                       'refresh once more and it goes')
            continue
        if _retire_one(dest_root, pd, rel, why):
            deleted.append(rel)
    if deleted:
        _warn_about_dependents(dest_root, deleted,
                               'retired: written by an engine tool that is gone')
    return deleted

# Config fields nothing reads any more, deleted from these files on refresh.
RETIRED_CONFIG_FIELDS = {
    'ci_debounce_minutes':
        'retired -- the debounce job cost the minute it was '
        'deciding whether to spend (spec/BILLING_FLOOR.md)',
}
_CONFIG_FILES = ('precedent.json', 'identity.json')

# Secrets the old install's workflows read, which no current template does.
LEGACY_SECRETS = ('PERSONAL_PACK_TOKEN',)

# Filled by the sweeps below, printed once at the end of refresh() as
# "Left for you": what the code would not do, and why.
_LEFT_FOR_YOU = []
# What the first pass of a self-replacing refresh found, handed to the second
# pass (_CARRIED_LEFT_ENV) and printed there unless that pass found the same
# item itself. A finding can be one the second pass cannot find again: the
# first pass records a missing AGENTS.md section as absent, and the second
# reads "absent" as a decision already made. Until 2026-09-28 the first pass
# cleared its list before handing over, so that section was recorded as left
# out on purpose without the person ever seeing it on the list.
_CARRIED_LEFT = []


def _left(item, why):
    _LEFT_FOR_YOU.append((item, why))


def _drop_left(keep):
    """Filter both lists by keep(item) -- a finding answered in this pass is
    answered whichever pass first found it."""
    _LEFT_FOR_YOU[:] = [(i, w) for i, w in _LEFT_FOR_YOU if keep(i)]
    _CARRIED_LEFT[:] = [(i, w) for i, w in _CARRIED_LEFT if keep(i)]


def _take_carried_left():
    """In a second pass: load the first pass's list into _CARRIED_LEFT and
    -> True. -> False when this is a second pass whose first pass predates
    the hand-over (an engine older than 2026-09-28 cleared its list and
    passed nothing), so what it found is gone and the caller must find it
    again. -> None when this is not a second pass at all."""
    if not os.environ.get(_SECOND_PASS_ENV):
        return None
    raw = os.environ.pop(_CARRIED_LEFT_ENV, None)
    if raw is None:
        return False
    try:
        items = json.loads(raw)
    except ValueError:
        return False
    _CARRIED_LEFT[:] = [(str(i), str(w)) for i, w in items]
    return True


def _decommission_module():
    """precedent_decommission, vendored beside this file -- or None when the
    copy on disk predates the helpers this sweep shares with it (the first
    pass of a self-replacing refresh runs against an older one)."""
    try:
        sys.path.insert(0, str(ENGINE_DIR))
        import precedent_decommission as pd
    except Exception:                                          # noqa: BLE001
        return None
    if not all(hasattr(pd, n) for n in ('file_refusals', 'record_decommissioned',
                                         'read_registry')):
        return None
    return pd


def dead_manifest_entries(root):
    """-> [(manifest file name, entry name, local_path)] for each
    process/manifest*.json entry whose local_path does not exist, a
    declined entry aside (it has no local copy by design). practice_audit.py
    fails on every one ("INTEGRITY: ... local_path missing").

    THE ONE QUESTION, ASKED ONCE (2026-10-01). Each step that deletes a file
    had to remember its manifest entry: this module's retire path did, the
    update's rename did, and the catalogue sweep did not -- so an update
    said DONE and the audit failed the next minute, from a consumer's
    Update Vendors. Asking at the end, of the result, catches every deleting
    step, including one not written yet: the update's postcondition and the
    manifest-entries-resolve check both read this."""
    out = []
    proc = pathlib.Path(root) / 'process'
    if not proc.is_dir():
        return out
    for m in sorted(proc.glob('manifest*.json')):
        try:
            entries = json.loads(m.read_text(encoding='utf-8')).get('entries')
        except (OSError, ValueError, AttributeError):
            continue
        for e in entries if isinstance(entries, list) else ():
            if not isinstance(e, dict) or e.get('status') == 'declined':
                continue
            rel = str(e.get('local_path') or '')
            if rel and not (pathlib.Path(root) / rel).exists():
                name = str(e.get('name') or e.get('practice') or rel)
                out.append((m.name, name, rel))
    return out


def _drop_process_manifest_entries(dest_root, rel):
    """Remove every process/manifest*.json entry whose local_path is `rel`,
    which was just deleted -> [manifest names touched]. practice_audit.py
    FAILS on an entry whose local file is gone, so leaving one behind turns
    a correct deletion into a red check. Three measured installs carried a
    `diverged` entry for bestpractice-docs.yml."""
    touched = []
    proc = dest_root / 'process'
    if not proc.is_dir():
        return touched
    for m in sorted(proc.glob('manifest*.json')):
        try:
            data = json.loads(m.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        entries = data.get('entries')
        if not isinstance(entries, list):
            continue
        kept = [e for e in entries
                if not (isinstance(e, dict) and e.get('local_path') == rel)]
        if len(kept) != len(entries):
            data['entries'] = kept
            m.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                         encoding='utf-8')
            touched.append(m.name)
    return touched


def _retire_one(dest_root, pd, rel, reason, refusals=None):
    """Delete `rel` if precedent_decommission's file refusals allow it, and
    record it. -> True when deleted. A caller that has already judged the
    file passes its own `refusals` (_remove_unapproved_workflows, whose whole
    point is to stop a LIVE workflow, which file_refusals would refuse)."""
    if refusals is None:
        refusals = pd.file_refusals(dest_root, rel)
    if refusals:
        _left(rel, 'recognised as a leftover of the old install, but not '
                   'deleted: ' + '; '.join(refusals))
        return False
    # `git rm`, as precedent_decommission's own --apply does, so the
    # deletion is staged with its record: decommission-deletes-files reads
    # the TRACKED set, and an unstaged delete still counts as tracked.
    if pd._git('rm', '-q', '--', rel, cwd=dest_root).returncode != 0:
        (dest_root / rel).unlink()
    try:
        pd.record_decommissioned(dest_root, [rel], reason)
        pd._git('add', '--', pd.REGISTRY, cwd=dest_root)
    except ValueError as e:
        _left(rel, f'deleted, but not recorded: {e}')
    touched = _drop_process_manifest_entries(dest_root, rel)
    print(f"precedent_vendor_engine refresh: retired {rel} -- {reason}. "
          f"Recorded in {pd.REGISTRY}"
          + (f"; dropped its entry from {', '.join(touched)}" if touched else '')
          + '.')
    return True


def _person_approved_workflow(dest_root, rel, approval_problem=None):
    """True when precedent.json's github_ci_approved keeps `rel`: an entry
    in the person's own words (not an install's `template`), that the
    approval check finds no problem with, pinned to the file's current
    content. The one test both workflow sweeps ask. A judgment that cannot
    be made (the approval check does not import) keeps nothing."""
    if approval_problem is None:
        try:
            sys.path.insert(0, str(ENGINE_DIR))
            import precedent_check as _pc
            approval_problem = _pc._approval_problem
        except Exception:                                      # noqa: BLE001
            return False
    try:
        entry = (json.loads((dest_root / 'precedent.json').read_text(
            encoding='utf-8')).get(GITHUB_CI_APPROVED_KEY) or {}).get(rel)
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return False
    path = dest_root / rel
    return (isinstance(entry, dict) and path.is_file()
            and approval_problem(entry) is None and not entry.get('template')
            and entry.get('sha256') == _sha256(path))


def _retire_legacy_workflows(dest_root, manifest, kind, pd):
    """-> ({rel: text} deleted, [rel kept]). See the block comment above."""
    tracked = set(manifest.get('ci_workflow_files') or ())
    declared = local_ci_workflows(dest_root)
    deleted, kept = {}, []
    for rel, (reason, recognise) in sorted(LEGACY_CI_WORKFLOWS.items()):
        f = dest_root / rel
        if not f.is_file() or rel in tracked or rel in declared:
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        if not recognise(text):
            kept.append(rel)
            _left(rel, 'carries a retired name but NOT the old install\'s '
                       'shape, so it was kept -- read it. If it is this '
                       'repo\'s own check, declare it under '
                       f'`{LOCAL_CI_WORKFLOWS_KEY}` in precedent.json with a '
                       'reason; if it is a leftover, decommission it with '
                       'tools/precedent_decommission.py')
            continue
        if pd is None:
            kept.append(rel)
            _left(rel, 'recognised as a leftover, but the vendored '
                       'precedent_decommission.py predates this sweep -- '
                       'refresh once more and it goes')
            continue
        if _retire_one(dest_root, pd, rel, reason):
            deleted[rel] = text
        else:
            kept.append(rel)
    for rel, hint in sorted(LEGACY_CI_WORKFLOWS_TO_READ.items()):
        kinds = _LEGACY_TO_READ_KINDS.get(rel)
        if kinds is not None and kind not in kinds:
            continue
        if not (dest_root / rel).is_file() or rel in tracked or rel in declared:
            continue
        if _person_approved_workflow(dest_root, rel):
            # The person kept it in their own words, pinned to this content
            # (2026-10-28: a consumer's three approved checks stopped its
            # update here once the update dropped the local_ci_workflows
            # declaration a consumer does not honour). Dropped from the
            # first pass's list too: an update starts the refresh with the
            # repository's own older engine, which found it before this pass
            # replaced it (2026-10-28, measured: a rehearsal of the update on that consumer ended LEFT on all three without this, READY with it).
            _drop_left(lambda i, rel=rel: i != rel)
            continue
        _left(rel, 'a workflow name from before Precedent with no stock shape '
                   'to recognise it by, so nothing here deletes it. Read what '
                   'it runs'
                   + (f' ({hint})' if hint else '')
                   + '; decommission it if a current check covers it, or '
                   f'declare it under `{LOCAL_CI_WORKFLOWS_KEY}` if it is '
                   'this repo\'s own')
    if deleted:
        _warn_about_dependents(dest_root, sorted(deleted),
                               'retired as a leftover of the pre-Precedent install')
    return deleted, kept


# Set by refresh() around its opening sweeps: a workflow judgment that
# cannot import the engine yet is queued, and refresh() runs it again once
# the engine files are written (_judge_deferred_workflows).
_DEFER_WORKFLOW_JUDGMENT = False
_DEFERRED_WORKFLOW_JUDGMENT = []


def _judge_deferred_workflows():
    """Run the workflow judgment _remove_unapproved_workflows deferred,
    now that the engine it imports is whole. Its secrets are reported the
    way retire_legacy_leftovers() reports them."""
    global _DEFER_WORKFLOW_JUDGMENT
    _DEFER_WORKFLOW_JUDGMENT = False
    pending = list(_DEFERRED_WORKFLOW_JUDGMENT)
    _DEFERRED_WORKFLOW_JUDGMENT.clear()
    sys.modules.pop('precedent_check', None)
    for dest_root, manifest, kind, pd in pending:
        removed = _remove_unapproved_workflows(dest_root, manifest, kind, pd)
        for s in _orphaned_secrets(dest_root, removed, legacy=False):
            _left(f'secret {s}', 'no remaining workflow reads it -- if it is '
                                 'set on this repository, only you can delete '
                                 'it (Settings -> Secrets and variables -> '
                                 'Actions)')


def _remove_unapproved_workflows(dest_root, manifest, kind, pd):
    """In a kind whose CI converges (CI_CONVERGES_KINDS), remove every
    .github/workflows/*.yml or *.yaml that upstream does not ship to the
    kind, unless the person approved it in their own words in
    github_ci_approved (pinned to its current content). -> {rel: text}
    removed. A local_ci_workflows declaration keeps nothing here.

    An install-written approval (one that names a `template` instead of
    quoting anyone) is not the person's words, so it keeps nothing here.
    Only a file git holds with no uncommitted edits is removed; anything
    else is left, with the reason, for the next refresh (practice:
    repair-cannot-discard-work). Each removal is printed as done, with the
    scripts the file ran, because the answer for a repository's own
    command is to run it in the local push check, not to keep the workflow.
    See CI_CONVERGES_KINDS for the decision and for why this is not the
    2026-09-20 sweep again."""
    if kind not in CI_CONVERGES_KINDS:
        return {}
    wf_dir = dest_root / '.github' / 'workflows'
    if not wf_dir.is_dir():
        return {}
    try:
        sys.path.insert(0, str(ENGINE_DIR))
        import precedent_check as _pc
        approval_problem = _pc._approval_problem
    except Exception as e:                                     # noqa: BLE001
        # ONE RUN, NOT TWO (2026-09-30, a consumer's update from 99941178).
        # The second pass of a self-replacing refresh runs this at its top,
        # when the first pass -- the OLD file list -- has already written
        # the new precedent_check.py but not the module it now imports
        # (generated_blocks.py). So refresh() defers the judgment to after
        # its own write, where the engine is whole, instead of leaving it
        # for a second Update Vendors.
        if _DEFER_WORKFLOW_JUDGMENT:
            _DEFERRED_WORKFLOW_JUDGMENT.append((dest_root, manifest, kind, pd))
            return {}
        _left('.github/workflows/', f'no approval could be judged, because '
                                    f'the vendored precedent_check.py did not '
                                    f'import ({type(e).__name__}: {e}) -- no '
                                    f'workflow was removed. Refresh again '
                                    f'once it does')
        return {}
    shipped = {rel for _t, rel in ci_workflow_templates(kind, dest_root)}
    # A FIRST PASS JUDGES BY ITS OWN, OLDER LIST (2026-10-17, very deep
    # check). An update rerun after a failed one puts the earlier run's
    # engine back to HEAD's, so the first pass is the old engine, and it
    # called precedent-branch-cleanup.yml -- written by the earlier run's
    # new engine, so still uncommitted -- a workflow upstream does not ship,
    # left for the person. Whatever this engine ships is not that, whoever
    # said it first.
    _CARRIED_LEFT[:] = [(i, w) for i, w in _CARRIED_LEFT if i not in shipped]
    removed = {}
    for path in sorted(wf_dir.iterdir()):
        if not (path.is_file() and path.suffix in ('.yml', '.yaml')):
            continue
        rel = f'.github/workflows/{path.name}'
        # A retired name is not skipped: whatever _remove_retired_ci_
        # workflow_files and the legacy sweep left of one is still a
        # workflow upstream does not ship. Nor is a local_ci_workflows
        # declaration, in a consumer, since 2026-09-27: only the person's own
        # approval keeps a workflow, and a declared one goes through the same
        # nothing-lost check as the rest (Morgan: "I support if everything's
        # already covered, deleting it").
        if rel in shipped:
            continue
        if _person_approved_workflow(dest_root, rel, approval_problem):
            continue                  # the person asked for this one
        why = _unsafe_to_replace(dest_root, rel)
        if why:
            _left(rel, f'upstream does not ship it and nobody approved it, '
                       f'so it goes, but it was not removed: {why}')
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        # A recognised leftover of the old install (the legacy sweep kept it
        # only because a trigger was still live) is known to be retired, so
        # what it ran is not needed; anything else is checked first.
        legacy = LEGACY_CI_WORKFLOWS.get(rel)
        known_retired = bool(legacy and legacy[1](text))
        lost = [] if known_retired else _would_lose(dest_root, kind, text)
        if lost:
            _held_back(dest_root, rel, lost, 'removing')
            continue
        _uses, scripts = _workflow_facts(text)
        reason = ('upstream does not ship it, and github_ci_approved carries '
                  'no approval of it in the person\'s words -- a repo\'s CI '
                  'converges to upstream, in a consumer and in a '
                  'practice set alike. Its content stays '
                  'in git history'
                  + (f'. It ran {", ".join(sorted(scripts))}: the local push '
                     f'check runs that already' if scripts else ''))
        if pd is not None:
            done = _retire_one(dest_root, pd, rel, reason, refusals=[])
        else:
            ok, _o = _git_read(dest_root, 'rm', '-q', '--', rel)
            if not ok:
                path.unlink()
            print(f"precedent_vendor_engine refresh: retired {rel} -- {reason}.")
            done = True
        if done:
            removed[rel] = text
    if removed:
        _drop_ci_approvals(dest_root, sorted(removed))
        # Anything an earlier sweep left "for you" about a file now gone is
        # already answered.
        _drop_left(lambda i: i not in removed)
        _warn_about_dependents(dest_root, sorted(removed),
                               'removed: upstream does not ship it and '
                               'nobody approved it')
    return removed


def _retire_legacy_hooks(dest_root, manifest, pd):
    """Untracked analog of _remove_dropped_hook_files, for RETIRED_HOOK_FILES.
    A WIRED copy is never deleted: .claude/settings.json is the repo's own
    and a refresh never writes it, and deleting a script it still calls
    breaks every session start. -> [names deleted]"""
    tracked = set(manifest.get('hook_files') or ())
    wired = _wired_hook_names(dest_root)
    deleted = []
    for name, (reason, recognise) in sorted(RETIRED_HOOK_FILES.items()):
        f = dest_root / HOOK_DEST_DIR / name
        if not f.is_file() or name in tracked:
            continue
        rel = f'{HOOK_DEST_DIR}/{name}'
        if not recognise(f.read_text(encoding='utf-8', errors='ignore')):
            _left(rel, 'carries a retired hook name but not its shape -- kept; '
                       'read it')
            continue
        if name in wired:
            _left(rel, f'a retired hook ({reason}) still wired in '
                       '.claude/settings.json -- remove that entry, then '
                       'refresh again and it is deleted')
            continue
        if pd is not None and _retire_one(dest_root, pd, rel, reason):
            deleted.append(name)
    return deleted


def _without_json_key(text, key):
    """`text` with the top-level `"key": <scalar>` line removed, keeping every
    other byte -> new text, or None if that cannot be done safely. A person's
    precedent.json is hand-formatted and commented in `_comment` keys, so
    re-serialising it would rewrite the whole file to delete one line."""
    try:
        before = json.loads(text)
    except ValueError:
        return None
    if not isinstance(before, dict) or key not in before:
        return None
    expected = {k: v for k, v in before.items() if k != key}
    # A file already in a canonical json.dumps shape is rewritten in that
    # same shape -- the line surgery below cannot reach a key sharing its
    # line with a brace.
    tail = text[len(text.rstrip('\n')):]
    for fmt in ({'indent': 2, 'ensure_ascii': False}, {}):
        if json.dumps(before, **fmt) == text.rstrip('\n'):
            return json.dumps(expected, **fmt) + tail
    lines = text.splitlines(keepends=True)
    pat = re.compile(r'^\s*"' + re.escape(key) + r'"\s*:\s*[^{\[]*?,?\s*$')
    hits = [i for i, ln in enumerate(lines) if pat.match(ln)]
    if len(hits) != 1:
        return None
    i = hits[0]
    had_comma = lines[i].rstrip().endswith(',')
    del lines[i]
    if not had_comma:
        # It was the last member: the one before it loses its comma.
        for j in range(i - 1, -1, -1):
            if lines[j].strip():
                lines[j] = re.sub(r',(\s*)$', r'\1', lines[j])
                break
    out = ''.join(lines)
    try:
        after = json.loads(out)
    except ValueError:
        return None
    return out if after == expected else None


def _remove_retired_config_fields(dest_root):
    """Delete RETIRED_CONFIG_FIELDS from precedent.json / identity.json.
    -> [(file, field)] removed."""
    removed = []
    for name in _CONFIG_FILES:
        f = dest_root / name
        if not f.is_file():
            continue
        text = f.read_text(encoding='utf-8')
        for field, why in RETIRED_CONFIG_FIELDS.items():
            try:
                present = field in (json.loads(text) or {})
            except (ValueError, TypeError):
                present = False
            if not present:
                continue
            new = _without_json_key(text, field)
            if new is None:
                _left(f'{name}: {field}', f'{why}. Could not be removed '
                      'without reformatting the file -- delete the field by '
                      'hand')
                continue
            text = new
            f.write_text(text, encoding='utf-8')
            removed.append((name, field))
            print(f"precedent_vendor_engine refresh: removed `{field}` from "
                  f"{name} -- {why}.")
    return removed


def stale_source_paths(dest_root):
    """-> [(name, path, why)] for a declared source whose clone path does not
    carry its current name. The practice sets were renamed
    precedent-team-* -> precedent-shared-*; two measured installs still
    declared the old paths, and one the old names too. GitHub redirects a
    renamed repository indefinitely, so the only symptom is a second clone of
    the same set, or no clone at all where nothing clones it.

    THE ONE PAIR THAT DIFFERS ON PURPOSE. The universal source is named
    `precedent` and cloned at `../BestPractice`, the repository's real name --
    precedent_bootstrap_source.py writes exactly that pair into every set it
    creates. Comparing name to path flagged it in every install, and on
    2026-09-26 the "repoint it" advice was nearly followed: `../precedent`
    names no clone, so every universal practice would have gone silently
    absent."""
    canonical = ('precedent', '../BestPractice')
    try:
        import precedent_bootstrap_source as _pbs
        canonical = (_pbs.UNIVERSAL_SOURCE_NAME, _pbs.UNIVERSAL_SOURCE_PATH)
    except Exception:
        pass
    try:
        cfg = json.loads((dest_root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    sources = cfg.get('sources') if isinstance(cfg, dict) else None
    if isinstance(sources, dict):
        sources = list(sources.values())
    out = []
    for s in sources or []:
        if not isinstance(s, dict):
            continue
        name, path = str(s.get('name') or ''), str(s.get('path') or '')
        if not path.startswith('../') or (name, path) == canonical:
            continue
        base = pathlib.PurePosixPath(path).name
        if name.startswith('precedent-team-') or base.startswith('precedent-team-'):
            out.append((name, path, 'names a precedent-team-* set, renamed '
                        'precedent-shared-*'))
        elif base != name:
            out.append((name, path, f'the path is {base!r} but the source is '
                        f'{name!r}'))
    return out


TEAM_SET_PREFIX, SHARED_SET_PREFIX = 'precedent-team-', 'precedent-shared-'


def renamed_set_path(path):
    """`../precedent-team-x` -> `../precedent-shared-x`; any other path as
    it is."""
    p = pathlib.PurePosixPath(path)
    if not p.name.startswith(TEAM_SET_PREFIX):
        return path
    return str(p.with_name(SHARED_SET_PREFIX + p.name[len(TEAM_SET_PREFIX):]))


def repoint_renamed_sources(dest_root):
    """Rewrite each precedent.json source still declared under a
    precedent-team-* name or path to its precedent-shared-* one, level
    `team` -> `shared` with it. -> [(old_name, new_name, old_path, new_path,
    kept)], where `kept` is True when the path was left as it was.

    The rename is fixed and known, so there is nothing to ask. Listing it
    for the person was not enough: a set's own precedent-source.json
    carries its new name, the resolver refuses a clone that answers to a
    different name than the one declared, and the view sync stopped a
    consumer's update on exactly that (2026-09-28: "calls itself
    precedent-shared-repo-maintenance ... declares it as
    precedent-team-repo-maintenance").

    The PATH moves only when that is safe right now: when something is
    already at the new path, or nothing is at the old one. A clone still
    sitting at the old path with nothing at the new is left where it is --
    repointing would make the set missing, and the sync refuses to write
    from an incomplete source set -- and the caller says so.

    A clone whose own precedent-source.json still answers to the old name
    (or to any name but the new one) is left entirely alone: names are the
    author's since 2026-09-18, so a set may still be called
    precedent-team-something on purpose, and renaming its declaration would
    cause the very refusal this exists to prevent. Like stale_source_paths,
    only sibling (`../`) paths are considered. (practice:
    vendor-update-runbook, "Fix stale source paths")"""
    root = pathlib.Path(dest_root)
    path = root / 'precedent.json'
    try:
        text = path.read_text(encoding='utf-8')
        cfg = json.loads(text)
    except (OSError, ValueError):
        return []
    sources = cfg.get('sources') if isinstance(cfg, dict) else None
    if not isinstance(sources, list):
        return []
    done, swaps, relevelled = [], [], []
    for s in sources:
        if not isinstance(s, dict):
            continue
        name, where = str(s.get('name') or ''), str(s.get('path') or '')
        if not where.startswith('../'):
            continue
        base = pathlib.PurePosixPath(where).name
        if not (name.startswith(TEAM_SET_PREFIX) or base.startswith(TEAM_SET_PREFIX)):
            continue
        new_name = (SHARED_SET_PREFIX + name[len(TEAM_SET_PREFIX):]
                    if name.startswith(TEAM_SET_PREFIX) else name)
        moved = renamed_set_path(where)
        own = None                  # what the clone calls itself, if it says
        for p in dict.fromkeys((moved, where)):   # precedent_resolve.SOURCE_MANIFEST
            try:
                own = json.loads((root / p / 'precedent-source.json').read_text(
                    encoding='utf-8')).get('name')
                break
            except (OSError, ValueError, AttributeError):
                continue
        if own and own != new_name:
            continue
        new_path, kept = where, False
        if moved != where:
            if (root / moved).exists() or not (root / where).exists():
                new_path = moved
            else:
                kept = True
        for key, old, new in (('name', name, new_name), ('path', where, new_path)):
            if old != new:
                s[key] = new
                swaps.append((json.dumps(old), json.dumps(new)))
        if _declared_level(s) != s.get('level'):
            s['level'] = _declared_level(s)
            relevelled.append(new_name)
        if (new_name, new_path) != (name, where) or kept:
            done.append((name, new_name, where, new_path, kept))
    if not swaps and not relevelled:
        return done
    # Each old string swapped for the new one where it stands, so a
    # hand-kept file keeps its layout and its comments; only when that does
    # not give back exactly the intended object is the file rewritten whole.
    new_text = text
    for old, new in swaps:
        new_text = new_text.replace(old, new)
    for n in relevelled:
        # The level inside the one object that names this source.
        m = re.search(r'"name"\s*:\s*' + re.escape(json.dumps(n)), new_text)
        if not m:
            continue
        lo = new_text.rfind('{', 0, m.start())
        hi = new_text.find('}', m.end())
        if lo < 0 or hi < 0:
            continue
        new_text = (new_text[:lo] + re.sub(r'("level"\s*:\s*)"team"', r'\1"shared"',
                                           new_text[lo:hi], count=1)
                    + new_text[hi:])
    try:
        ok = json.loads(new_text) == cfg
    except ValueError:
        ok = False
    if not ok:
        new_text = json.dumps(cfg, indent=2, ensure_ascii=False) + '\n'
    if new_text != text:
        path.write_text(new_text, encoding='utf-8')
    return done


def retire_level_aliases(dest_root):
    """-> [source names] whose `"level": "team"` in `dest_root`'s
    precedent.json this rewrote to `"level": "shared"`, the word in use
    since 2026-09-18. Every source, not only a renamed set
    (repoint_renamed_sources): the old word still resolves, and every tool
    reads it through precedent_resolve.declared_level, but a file that says
    one thing while the tools mean another is how a raw comparison went
    wrong for a consumer on 2026-10-09. Idempotent; every other byte is
    kept (precedent_resolve.retire_level_aliases)."""
    import precedent_resolve as pr
    path = pathlib.Path(dest_root) / 'precedent.json'
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return []
    new_text, names = pr.retire_level_aliases(text)
    if new_text != text:
        path.write_text(new_text, encoding='utf-8')
    return names


# A practice set that has been folded away says so in its own
# precedent-source.json: {"retired": {"date": "YYYY-MM-DD", "folded_into":
# [...], "reason": "..."}}. Morgan, 2026-10-06 (strength: decided), choosing
# option C: Update Vendors and the very deep check drop a declared set that
# says it is retired, or that GitHub reports archived; a set GitHub only
# answers "Not Found" for is reported and never dropped, since that is also
# what lost access looks like. Nothing is dropped while one of the set's
# active practices is in force nowhere else: that set is kept, and the rule
# it would lose is named (practice: repair-cannot-discard-work).
RETIRED_KEY = 'retired'
_STATUS_ACTIVE_RE = re.compile(r'^status:\s*["\']?active["\']?\s*$', re.M)


def source_retirement(clone):
    """-> the retirement a set declares in its own precedent-source.json, as
    a dict (possibly empty), or None when it declares none or cannot be
    read. `"retired": true` counts, with nothing said about where it went."""
    try:
        data = json.loads((pathlib.Path(clone) / 'precedent-source.json')
                          .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    r = data.get(RETIRED_KEY) if isinstance(data, dict) else None
    if r is True:
        return {}
    return r if isinstance(r, dict) else None


def _active_practice_slugs(clone):
    """-> {slug} of practices/*.md with `status: active` in a source tree,
    or None when it has no practices/ to read."""
    d = pathlib.Path(clone) / 'practices'
    if not d.is_dir():
        return None
    out = set()
    for f in d.glob('*.md'):
        try:
            head = f.read_text(encoding='utf-8', errors='replace')[:4000]
        except OSError:
            continue
        if head.startswith('---') and _STATUS_ACTIVE_RE.search(head.split('\n---', 1)[0]):
            out.add(f.stem)
    return out


def _declared_level(s):
    """A declared source's level with its alias read, `team` -> `shared`:
    precedent_resolve.declared_level, the one reader. Comparing the raw
    field let a set declared at the older `team` level slip past the
    retired- and deleted-set drop, so Update Vendors never removed it (a
    consumer's update, 2026-10-09)."""
    import precedent_resolve as pr
    return pr.declared_level(s)


def _person_sets():
    """-> (deleted {name: info}, [carrier paths]) for the person running this:
    the sets their individual set says they deleted, and the individual set
    with every set it brings, which carry rules wherever that person works.
    Both empty when the engine's resolver or the user config is not there."""
    try:
        import precedent_resolve as pr
    except Exception:                                           # noqa: BLE001
        return {}, []
    gone = pr.deleted_sets()
    ind = pr.person_individual_path()
    carriers = []
    if ind is not None and ind.is_dir():
        carriers.append(ind)
        carriers += [pathlib.Path(b['path']) for b in pr.brought_sources(ind, warn=False)]
    return gone, carriers


def retired_sources(dest_root, archived=(), person=None):
    """-> [(name, path, why, uncarried)] for every shared or individual
    source `dest_root`'s precedent.json declares that is retired: it says so
    itself (source_retirement), or its name is in `archived` (what GitHub
    reported, which only the caller can ask), or the person running this
    deleted it (precedent_resolve.deleted_sets) -- the one case a source with
    no readable clone is listed, since its repository may be gone. `uncarried`
    is the sorted list of its active practices that no OTHER declared source
    carries as active, nor the person's own individual set or a set it
    brings (2026-10-08: a rule a repo's sets dropped while the person's own
    set carried it read as lost); empty means dropping the declaration loses
    no rule. A deleted set is dropped whatever `uncarried` says (the
    person's word), and the caller names what it held. `person` is
    _person_sets()'s answer, for a test; None asks it."""
    gone, carriers = _person_sets() if person is None else person
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    sources = cfg.get('sources') if isinstance(cfg, dict) else None
    if not isinstance(sources, list):
        return []

    def where(s):
        return (root / pathlib.Path(str(s.get('path') or '')).expanduser()).resolve()

    out = []
    for s in sources:
        if not isinstance(s, dict) or _declared_level(s) not in ('shared', 'individual'):
            continue
        name, clone = str(s.get('name') or ''), where(s)
        ret = source_retirement(clone)
        if _declared_level(s) == 'shared' and name in gone:
            info = gone[name]
            said = '; '.join(x for x in (info.get('date'), info.get('reason')) if x)
            why = (DELETED_WHY + (f' ({said})' if said else '')
                   + (' -- BestPractice\'s record of deleted sets, '
                      'tools/deleted_sets.json' if info.get('from') == 'engine'
                      else ' -- your individual set lists it in deleted_sets'))
        elif ret is not None:
            why = 'it says it is retired'
            if ret.get('date'):
                why += f' (since {ret["date"]}'
                why += (f', folded into {", ".join(map(str, ret["folded_into"]))})'
                        if ret.get('folded_into') else ')')
        elif name in set(archived):
            why = 'GitHub reports it archived'
        else:
            continue
        mine = _active_practice_slugs(clone) or set()
        elsewhere = set()
        for o in sources:
            if not (isinstance(o, dict) and o is not s and where(o) != clone):
                continue
            # A set that is itself retired or archived cannot vouch for a
            # rule: two retiring sets would otherwise carry each other's
            # rules out of force together (found 2026-10-06).
            if (source_retirement(where(o)) is not None
                    or str(o.get('name') or '') in set(archived)):
                continue
            elsewhere |= _active_practice_slugs(where(o)) or set()
        for c in carriers:
            if (c.resolve() != clone and source_retirement(c) is None
                    and c.name not in gone):
                elsewhere |= _active_practice_slugs(c) or set()
        out.append((name, str(s.get('path') or ''), why,
                    sorted(mine - elsewhere)))
    return out


# The words retired_sources gives a set the person deleted; such a set is
# dropped whether or not every rule it held is carried elsewhere. They say
# what the record says, never that the repository is gone: on 2026-10-10 a
# consumer's update printed "its repository is deleted" for two sets whose
# repositories still answered, because the record said "being deleted".
# The record's own reason follows them (retired_sources).
DELETED_WHY = 'it is on the list of deleted sets'


def drop_retired_sources(dest_root, archived=(), apply=True, person=None):
    """Remove from precedent.json each retired source (retired_sources)
    whose active practices are all carried by another declared source.
    -> (dropped, kept): dropped [(name, path, why)], kept [(name, path, why,
    uncarried)] -- a retired set still holding a rule nothing else carries
    stays declared, and the caller names that rule. With apply=False,
    nothing is written: what would happen is returned."""
    found = retired_sources(dest_root, archived, person=person)
    deleted = DELETED_WHY
    dropped = [(n, p, w) for n, p, w, u in found if not u or deleted in w]
    kept = [f for f in found if f[3] and deleted not in f[2]]
    if not dropped or not apply:
        return dropped, kept
    path = pathlib.Path(dest_root) / 'precedent.json'
    text = path.read_text(encoding='utf-8')
    cfg = json.loads(text)
    names = {n for n, _, _ in dropped}
    cfg['sources'] = [s for s in cfg['sources']
                      if not (isinstance(s, dict) and s.get('name') in names)]
    # Each object cut out where it stands, so a hand-kept file keeps its
    # layout and comments; rewritten whole only when that does not give back
    # exactly the intended object.
    new_text = text
    for n in names:
        m = re.search(r'"name"\s*:\s*' + re.escape(json.dumps(n)), new_text)
        if not m:
            continue
        lo = new_text.rfind('{', 0, m.start())
        hi = new_text.find('}', m.end())
        if lo < 0 or hi < 0:
            continue
        end = hi + 1
        tail = re.match(r'[ \t]*,[ \t]*\n?', new_text[end:])
        if tail:
            # Not the last entry: the whole line(s) and its comma go.
            start = new_text.rfind('\n', 0, lo) + 1
            end += tail.end()
        else:
            # The last entry: the comma before it goes instead.
            before = re.search(r',\s*$', new_text[:lo])
            start = before.start() if before else lo
        new_text = new_text[:start] + new_text[end:]
    try:
        ok = json.loads(new_text) == cfg
    except ValueError:
        ok = False
    if not ok:
        new_text = json.dumps(cfg, indent=2, ensure_ascii=False) + '\n'
    path.write_text(new_text, encoding='utf-8')
    return dropped, kept


def undeclared_successors(dest_root, dropped, person=None):
    """-> [(successor, [dropped names], brought)] for each shared set that a
    set in `dropped` ([(name, path, why)], drop_retired_sources' answer)
    names as where its rules went -- its deletion record's `successors` or
    its own `retired` marker's `folded_into`, one reader for both
    (precedent_resolve.successors_of) -- when `dest_root`'s precedent.json
    does not declare it. `brought` is True when the person's own individual
    set brings it (or is it), so its rules are in force for that person
    only. A successor that is itself deleted is left out. `person` is
    _person_sets()'s answer, for a test; None asks it.

    2026-10-08: Update Vendors dropped precedent-shared-working-style and
    never asked whether to declare precedent-shared-writing, where two of
    its rules went. With one member whose own set brings it, nothing is
    lost; with more, everyone else silently loses those rules."""
    try:
        import precedent_resolve as pr
    except Exception:                                           # noqa: BLE001
        return []
    gone, carriers = _person_sets() if person is None else person
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    sources = cfg.get('sources') if isinstance(cfg, dict) else None
    declared = {str(s.get('name') or '') for s in sources or []
                if isinstance(s, dict)}
    brought = {pathlib.Path(c).name for c in carriers}
    dropped_names = {n for n, _p, _w in dropped}
    found = {}
    for name, path, _why in dropped:
        clone = (root / pathlib.Path(str(path or '')).expanduser()).resolve()
        for succ in (pr.successors_of(gone.get(name))
                     + pr.successors_of(source_retirement(clone))):
            if succ in declared or succ in dropped_names or succ in gone:
                continue
            froms = found.setdefault(succ, [])
            if name not in froms:
                froms.append(name)
    return [(s, froms, s in brought) for s, froms in found.items()]


def drop_deleted_brings(dest_root, apply=True, gone=None):
    """-> [name] of each set `dest_root`'s own precedent-source.json `brings`
    that is deleted (precedent_resolve.deleted_sets), removed from `brings`
    unless apply is False. [] for a repository that brings nothing. Only an
    individual set brings anything; a brought set is never loaded once it
    is deleted, and this keeps the declaration from naming it forever."""
    path = pathlib.Path(dest_root) / 'precedent-source.json'
    try:
        text = path.read_text(encoding='utf-8')
        man = json.loads(text)
    except (OSError, ValueError):
        return []
    brings = man.get('brings') if isinstance(man, dict) else None
    if not isinstance(brings, list):
        return []
    if gone is None:
        try:
            import precedent_resolve as pr
            gone = pr.deleted_sets(dest_root)
        except Exception:                                       # noqa: BLE001
            gone = {}
    names = [b.get('name') for b in brings
             if isinstance(b, dict) and b.get('name') in gone]
    if names and apply:
        man['brings'] = [b for b in brings
                         if not (isinstance(b, dict) and b.get('name') in names)]
        path.write_text(json.dumps(man, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    return names


def person_names_deleted(repo):
    """-> [(where, name)] for each deleted set the person's OWN individual set
    still declares or brings, when that set is not `repo` itself: the person
    runs Update Vendors there to drop it (Morgan, 2026-10-08: another person's
    update should notice a deleted set in their own individual set too)."""
    try:
        import precedent_resolve as pr
    except Exception:                                           # noqa: BLE001
        return []
    ind = pr.person_individual_path()
    if ind is None or not ind.is_dir() or ind.resolve() == pathlib.Path(repo).resolve():
        return []
    gone = pr.deleted_sets(ind)
    out = []
    for f, key in (('precedent-source.json', 'brings'), ('precedent.json', 'sources')):
        try:
            data = json.loads((ind / f).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for e in (data.get(key) if isinstance(data, dict) else None) or []:
            if isinstance(e, dict) and e.get('name') in gone:
                out.append((f'{ind / f} `{key}`', e['name']))
    return out


_GH_SLUG_RE = re.compile(r'github\.com[:/]([A-Za-z0-9][\w-]*)/([\w.-]+?)(?:\.git)?/?$')


# What archived_declared_sources notes for a set this environment's proxy
# would not let it ask about; retired_sources_step folds these into one line.
PROXY_NOTE = 'not asked -- this environment\'s network proxy refuses GitHub\'s API'
# What it notes for a set this session has no GitHub API access to. Both
# are said by the drop-retired command, which is asked; Update Vendors says
# neither (precedent_update.retired_sources_step).
NO_ACCESS_NOTE = 'this session has no GitHub API access to it'


def archived_declared_sources(dest_root):
    """-> (archived {name}, notes [str]). Asks GitHub, one call per declared
    shared or individual source with a github.com origin, whether it is
    archived. Never raises. A source GitHub cannot answer for -- no
    credential, Not Found, no network -- is a note, never "archived": Not
    Found is also what lost access to a private repository looks like, so it
    is reported and never acted on (Morgan, 2026-10-06)."""
    archived, notes = set(), []
    try:
        import github_budget as _gb
    except Exception:                                           # noqa: BLE001
        return archived, ['could not ask GitHub: tools/github_budget.py did '
                          'not import']
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return archived, notes
    # A set on the deleted list is dropped without asking (drop_retired_
    # sources reads the list itself). Asking anyway reported the same set,
    # in one run, as dropped and as "could not be read ... left declared"
    # (2026-10-11: a retired set renamed on archiving, which the proxy would
    # not follow).
    try:
        import precedent_resolve as _pr
        gone = set(_pr.deleted_sets(root))
    except Exception:                                           # noqa: BLE001
        gone = set()
    for s in cfg.get('sources') or []:
        if not isinstance(s, dict) or _declared_level(s) not in ('shared', 'individual'):
            continue
        name = str(s.get('name') or '')
        if name in gone:
            continue
        clone = root / pathlib.Path(str(s.get('path') or '')).expanduser()
        url = _rev_text(clone, 'remote', 'get-url', 'origin')
        m = _GH_SLUG_RE.search(url or '')
        if not m:
            continue
        data, err = _gb.call(f'repos/{m.group(1)}/{m.group(2)}')
        if err or not isinstance(data, dict) or 'full_name' not in data:
            # A public set answers without any credential, and the session
            # proxy serves that. Asked second, so a private set still gets
            # the authenticated answer (unauthenticated, GitHub says Not
            # Found for a private repository and a deleted one alike).
            # 2026-10-10, a consumer: every run told the session to attach a
            # PUBLIC set with push access, against session start's own
            # read-only rule.
            pub, _perr = _gb.call(f'repos/{m.group(1)}/{m.group(2)}', auth=False)
            if isinstance(pub, dict) and 'full_name' in pub:
                data, err = pub, None
        if err or not isinstance(data, dict) or 'full_name' not in data:
            msg = err or str((data or {}).get('message') or 'no answer')
            if getattr(_gb, 'is_proxy_refusal', lambda _t: False)(msg):
                notes.append(f'{name}: {PROXY_NOTE}')
                continue
            # NO REMEDY HERE (2026-10-10, a second consumer). This note named
            # add_repo with access "push" for a session not attached to the
            # set -- a write grant to answer a read-only question, which even
            # failed for a public set when GitHub refused the anonymous call
            # too. Whether a set is archived is a bonus: a set that says it
            # is retired is dropped all the same (retired_sources). So the
            # note is one quiet line, the reason kept short.
            if getattr(_gb, 'attach_remedy', lambda *_a: '')(
                    msg, f'{m.group(1)}/{m.group(2)}'):
                msg = NO_ACCESS_NOTE
            notes.append(f'{name}: whether it is archived could not be read '
                         f'here ({msg[:120]}); left declared -- a set that says '
                         f'it is retired is still dropped')
            continue
        if data.get('archived'):
            archived.add(name)
    return archived, notes


def _edit_access_logins(dest_root):
    """-> (logins, None) for the people GitHub lists as able to edit the
    repository at `dest_root`'s origin -- push, maintain or admin, bots left
    out -- or (None, why) when GitHub cannot say."""
    url = _rev_text(dest_root, 'remote', 'get-url', 'origin')
    m = _GH_SLUG_RE.search(url or '')
    if not m:
        return None, 'its origin is not on GitHub'
    try:
        import github_budget as _gb
    except Exception:                                           # noqa: BLE001
        return None, 'tools/github_budget.py did not import'
    data, err = _gb.call(f'repos/{m.group(1)}/{m.group(2)}/collaborators'
                         f'?affiliation=all&per_page=100', cache=False)
    if err or not isinstance(data, list):
        msg = err or str((data or {}).get('message') if isinstance(data, dict)
                         else 'no answer')
        if getattr(_gb, 'is_proxy_refusal', lambda _t: False)(msg):
            return None, ('this environment\'s network proxy refuses GitHub\'s '
                          'API, so GitHub could not list who can edit it')
        return None, f'GitHub could not list who can edit it ({msg})'
    logins = []
    for c in data:
        if not isinstance(c, dict) or not c.get('login'):
            continue
        if c.get('type') == 'Bot' or str(c['login']).endswith('[bot]'):
            continue
        perms = c.get('permissions') or {}
        if perms.get('push') or perms.get('maintain') or perms.get('admin'):
            logins.append(str(c['login']))
    return (sorted(set(logins), key=str.lower), None) if logins else \
        (None, 'GitHub lists nobody with edit access')


def _person_name_for(root, login):
    """-> the declared name of the person running this when `login` is
    theirs, else ''. A code owner's name is how an approval names them
    ("Name, YYYY-MM-DD: ..."), and a maintainers entry with a login alone
    matched no such approval (2026-10-28: two consumers' binds_everyone,
    "Morgan, ...", failed the ladder check until the name was added by
    hand)."""
    try:
        import precedent_identity as _pid
        ident = _pid.declared_identity(root)
    except Exception:                                           # noqa: BLE001
        return ''
    gh = str(ident.get('github') or '').strip().lstrip('@')
    if not gh:
        try:
            import precedent_audience as _pa
            gh = str(_pa.viewer(root)[0] or '').strip().lstrip('@')
        except Exception:                                       # noqa: BLE001
            gh = ''
    name = str(ident.get('name') or '').strip()
    return name if gh and name and gh.lower() == str(login).lstrip('@').lower() else ''


def name_the_persons_maintainer(dest_root):
    """Write the person's declared name into their own entry in
    precedent.json's `maintainers`: an entry with their login and no name,
    or one whose name differs from the declared one. -> the login named, or
    ''. Only that one field, in that one entry: the list itself is the
    repository's, and nobody else's entry is touched.

    ONE WRITER (2026-10-29, Root issues of the 2026-10-28 Update Vendors
    run). Two consumers' entries carried a name set by hand ("Morgan")
    before this wrote names, and a third the declared one ("Morgan F"),
    because an entry that had any name was never revisited. The declared
    name (identity.json) is the record; a binds_everyone approval signs with
    the full name or its first word, both of which the ladder check reads
    (precedent_check._code_owner_logins). A rename that would leave that
    repository's approval naming nobody is not made."""
    path = pathlib.Path(dest_root) / 'precedent.json'
    try:
        text = path.read_text(encoding='utf-8')
        cfg = json.loads(text)
    except (OSError, ValueError):
        return ''
    entries = cfg.get('maintainers') if isinstance(cfg, dict) else None
    if not isinstance(entries, list):
        return ''
    for e in entries:
        if not (isinstance(e, dict) and e.get('github')):
            continue
        name = _person_name_for(dest_root, e['github'])
        if not name or e.get('name') == name:
            continue
        if e.get('name') and not _approval_still_names(cfg, e['name'], name):
            continue
        old = json.dumps(e, ensure_ascii=False)
        e['name'] = name
        new = json.dumps(e, ensure_ascii=False)
        if text.count(old) == 1:
            path.write_text(text.replace(old, new), encoding='utf-8')
        else:
            path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False)
                            + '\n', encoding='utf-8')
        return str(e['github'])
    return ''


def _approval_still_names(cfg, old, new):
    """-> False when binds_everyone's approval names its code owner by `old`
    and would name nobody once the entry reads `new`: the ladder check
    matches a maintainer's full name or its first word."""
    by = str(((cfg.get('binds_everyone') or {}) if isinstance(
        cfg.get('binds_everyone'), dict) else {}).get('approved_by') or '')
    who = by.split(',', 1)[0].strip().lstrip('@').lower()
    def ways(n):
        n = str(n).strip().lower()
        return {n, n.split()[0]} if n.split() else {n}
    return not who or who not in ways(old) or who in ways(new)


def seed_maintainers(dest_root, logins=None, today=None, fallback=None):
    """Name this repository's code owners in precedent.json's `maintainers`
    when it names none yet: the people who can edit it on GitHub right now,
    or, when GitHub cannot say, the person running this. -> (written, how):
    written is the list of logins written, [] when nothing was (how says
    why). An existing CODEOWNERS file, approvers.json or `maintainers` is
    never touched -- this is a starting default, and the repository changes
    it after.

    Morgan, 2026-10-06 (strength: decided): "when a repo is setup, vendored
    in, upgraded, migrated, etc, that it should define the CODEOWNERS as
    those who have access to edit *at that moment*. That becomes the started
    default." Written to `maintainers`, not a CODEOWNERS file, at his
    agreement: a CODEOWNERS file makes GitHub request those people's review
    on every pull request, and can hold a merge for it. Before this, a
    repository that named nobody hid every code-owner practice from
    everyone, its owner included -- all fifteen of his repos measured that
    day."""
    root = pathlib.Path(dest_root)
    try:
        import precedent_audience as _pa
        if _pa.codeowners_file(root) is not None:
            return [], 'it has a CODEOWNERS file'
        found, where = _pa._registry_owners(root)
        if found:
            return [], f'it already names them in {where}'
    except Exception:                                           # noqa: BLE001
        pass
    path = root / 'precedent.json'
    try:
        text = path.read_text(encoding='utf-8')
        cfg = json.loads(text)
    except (OSError, ValueError):
        return [], 'it has no readable precedent.json'
    if not isinstance(cfg, dict) or cfg.get('maintainers'):
        return [], 'it already names them in precedent.json\'s maintainers'
    how = 'everyone GitHub lists with edit access'
    if logins is None:
        logins, why = _edit_access_logins(root)
        if not logins and fallback:
            # The administrator the installer was told about (--admin)
            # outranks a guess at whoever happens to be running it
            # (2026-10-11: --admin was taken and then ignored here).
            logins, how = list(fallback), f'the administrator named at install ({why})'
        if not logins:
            try:
                import precedent_audience as _pa
                gh, _email = _pa.viewer(root)
            except Exception:                                   # noqa: BLE001
                gh = ''
            if not gh:
                return [], (f'{why}, and no GitHub username is declared for '
                            f'the person running this')
            logins, how = [gh], f'the person running this ({why})'
    if today is None:
        try:
            import precedent_time
            today = precedent_time.today()
        except Exception:                                       # noqa: BLE001
            today = None    # never the machine's own clock (timestamps-carry-offset)
    people = []
    for l in logins:
        name = _person_name_for(root, l)
        people.append({'github': l, **({'name': name} if name else {})})
    entry = json.dumps(people, ensure_ascii=False)
    when = f' {today}' if today else ''
    note = json.dumps([f'Written{when} at install or update: {how}. A '
                       f'starting default -- change it here; the engine never '
                       f'rewrites a list that is already set.'],
                      ensure_ascii=False)
    m = re.match(r'\s*\{', text)
    rest = text[m.end():] if m else ''
    sep = ',' if rest.strip() not in ('', '}') else ''
    new_text = (text[:m.end()] + f'\n  "maintainers": {entry},\n'
                f'  "_maintainers_comment": {note}{sep}' + rest) if m else ''
    try:
        ok = json.loads(new_text).get('maintainers') == people
    except ValueError:
        ok = False
    if not ok:
        cfg = {'maintainers': people,
               '_maintainers_comment': json.loads(note), **cfg}
        new_text = json.dumps(cfg, indent=2, ensure_ascii=False) + '\n'
    path.write_text(new_text, encoding='utf-8')
    return logins, how


# ---- copying a set in: the question, asked once per repository -----------
# spec/VENDORED_SHARED_SETS.md, "The question, asked once". Morgan,
# 2026-10-19 (strength: decided): "make sure, in this new vendoring-in
# ladders etc, it's a question with each new repo and (one time) when we
# update vendors to the new system." The answer, yes or no, is recorded in
# precedent.json under COPY_IN_KEY and never asked again there.
COPY_IN_KEY = 'copy_in'
_ANSWER_DATE = re.compile(r'\b20\d\d-\d\d-\d\d\b')
_ANSWER_QUOTE = re.compile(r'"[^"]{2,}"|\u201c[^\u201d]{2,}\u201d')


# The session proxy's form of a GitHub remote:
# http://local_proxy@127.0.0.1:PORT/git/<owner>/<repo>.
_PROXY_SLUG_RE = re.compile(
    r'^https?://[^/]+/git/([A-Za-z0-9][\w-]*)/([\w.-]+?)(?:\.git)?/?$')


def _repo_identity(url):
    """-> 'owner/repo', lowercased, for a GitHub remote in any form it takes
    here (https, ssh, the session proxy's), or '' for anything else; two
    remotes naming one repository compare equal."""
    url = str(url or '').strip()
    m = _GH_SLUG_RE.search(url) or _PROXY_SLUG_RE.match(url)
    return f'{m.group(1)}/{m.group(2)}'.lower() if m else ''


def _copy_in_candidates(user_config=None):
    """-> [(name, repo_url, clone path or None, brought)] for every set the
    person's individual set brings, then every set it only offers to copy
    in (its precedent-source.json's `offers`, a list of {name, repo_url}:
    a voice pack, say, which a person never brings everywhere)."""
    import precedent_resolve as pr
    ind = pr.person_individual_path(user_config)
    if ind is None:
        return []
    out, seen = [], set()
    for b in pr.brought_sources(ind, warn=False):
        if b['name'] not in seen:
            seen.add(b['name'])
            out.append((b['name'], b.get('repo') or '', pathlib.Path(b['path']),
                        True, ''))
    man = pr.read_source_manifest(ind) if (ind / pr.SOURCE_MANIFEST).is_file() \
        else None
    for item in ((man or {}).get('offers') or []):
        if not isinstance(item, dict):
            continue
        name, url = item.get('name'), str(item.get('repo_url') or '').strip()
        if not isinstance(name, str) or not pr.SLUG_RE.match(name) \
                or name in seen or not url:
            continue
        seen.add(name)
        clone = ind.resolve().parent / name
        root = str(item.get('set_root') or '').strip().strip('/')
        out.append((name, url, clone if clone.is_dir() else None, False, root))
    return out


COPY_IN_LEAKS_SHOWN = 10


def _copy_in_files(set_dir):
    """-> [Path relative to set_dir] for the files a copy-in would bring:
    the set's precedent-source.json, its practices/, the check and hook
    files those practices name (checkin._files_rules_name), and every set
    it carries. Read from the clone's working tree, which is what the
    person has in front of them when they answer."""
    import precedent_resolve as pr
    set_dir = pathlib.Path(set_dir)
    roots = ['practices']
    try:
        import checkin as _ci
        roots += _ci._files_rules_name(set_dir)
    except Exception:                                           # noqa: BLE001
        pass
    try:
        man = pr.read_source_manifest(set_dir)
    except Exception:                                           # noqa: BLE001
        man = None
    for item in ((man or {}).get('carries') or []):
        rel = str((item or {}).get('path') or '').strip().strip('/') \
            if isinstance(item, dict) else ''
        if rel and '..' not in pathlib.PurePosixPath(rel).parts:
            roots.append(rel)
    out = []
    if (set_dir / pr.SOURCE_MANIFEST).is_file():
        out.append(pathlib.Path(pr.SOURCE_MANIFEST))
    for rel in roots:
        base = set_dir / rel
        found = [base] if base.is_file() else sorted(base.rglob('*')) \
            if base.is_dir() else []
        for f in found:
            if f.is_file() and '.git' not in f.parts:
                r = f.relative_to(set_dir)
                if r not in out:
                    out.append(r)
    return out


def copy_in_leaks(set_dir, dest_root=None):
    """-> (hits, note). hits: ['<file>:<line>: <why> (<text>)'] for what a
    copy of the set at `set_dir` would publish, read the way the leak gate
    reads a push: its blocklists (the committed default, the person's own
    private list, its neighbours'), the owners it keeps private by default,
    the private clones it covers by name, and `dest_root`'s own scrub
    blocklist. note says what could not be checked, or ''.

    Morgan, 2026-10-19, on the question asked before copying a set into a
    public repository: "Maybe it should also run some sort of leak gate to
    review names of repos etc to make them general." A warning that a
    repository is public says what kind of thing becomes public; this says
    which lines."""
    import leak_gate as lg
    set_dir = pathlib.Path(set_dir)
    dest = pathlib.Path(dest_root) if dest_root else None
    note = ''
    try:
        blocklist, _desc, configured = lg.load_blocklist()
    except SystemExit as exc:
        blocklist, configured = lg.load_default_blocklist(), False
        note = f'the private word list could not be read ({exc})'
    if not configured and not note:
        note = ('no private word list is configured on this machine, so only '
                'the default words and repository names were checked')
    bl_path, _how = lg.resolve_blocklist_path()
    policy, auto, public = ({}, {}), [], None
    if bl_path is not None and bl_path.exists():
        try:
            if not lg.repo_policy_errors(bl_path):
                policy = lg.parse_repo_policy(bl_path)
                for where in (set_dir, dest):
                    if where is not None:
                        policy = lg.with_own_repo(policy, where)
                if policy[0] and lg.auto_cover_enabled(bl_path):
                    refs = lg.listed_private_refs(bl_path)
                    if dest is not None:
                        refs |= lg.local_clone_refs(dest)
                    auto = lg.auto_private_name_patterns(refs, policy[0],
                                                         policy[1])
            public = lg.parse_public_email_domains(bl_path)
        except Exception as exc:                                # noqa: BLE001
            note = note or f'the repository-name policy could not be read ({exc})'
    if dest is not None:
        scrub = dest / 'process' / 'scrub_blocklist.txt'
        if scrub.is_file():
            for line in scrub.read_text(encoding='utf-8').splitlines():
                line = line.strip()
                if line and not line.startswith(('#', '!')):
                    try:
                        blocklist = list(blocklist) + [re.compile(line)]
                    except re.error:
                        pass
    units = []
    for rel in _copy_in_files(set_dir):
        if not lg.is_texty(rel.as_posix()):
            continue
        try:
            text = (set_dir / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        units.append((rel.as_posix(), None, text))
    hits = lg.scan(units, blocklist, policy, auto, private_names=set(),
                   structural_exempt=(), public_email_domains=public)
    out, seen = [], set()
    for display, line_no, why, text in hits:
        key = (display, line_no, text)
        if key not in seen:
            seen.add(key)
            out.append(f'{display}:{line_no}: {why.split(" (")[0]} ({text})')
    return out, note


def copy_in_offers(dest_root, user_config=None, login=None):
    """-> one dict per set the person could copy into this repository and
    has not been asked about here: {name, repo_url, clone, brought,
    default ('yes'|'no'), why, ladder}. A set already copied in, or with an
    answer recorded under COPY_IN_KEY, is left out.

    The default offered is "yes" for a set the person brings only when the
    repository is private and its code owners are that person alone;
    "no" everywhere else, and always for a set they only offer. The
    person's answer always wins; nothing is copied in unanswered."""
    import precedent_resolve as pr
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    if not isinstance(cfg, dict):
        return []
    # A practice set copies nothing in: it is a set, and its sessions read
    # the others from their own repositories. Asking anyway offered each set
    # a copy of itself (2026-10-19, Update Vendors in four sets).
    if (root / 'precedent-source.json').is_file():
        return []
    answered = cfg.get(COPY_IN_KEY) if isinstance(cfg.get(COPY_IN_KEY), dict) \
        else {}
    copied = {e.get('name') for e in cfg.get('sources') or []
              if pr.is_vendored(e)}
    declared = {e.get('name') for e in cfg.get('sources') or []
                if isinstance(e, dict)}
    private = cfg.get('visibility') == 'private'
    try:
        import precedent_audience as _pa
        found, _where = _pa.owners(root)
        owners = {str(o).lstrip('@').lower() for o in (found or ())}
        me = (login or _pa.viewer(root)[0] or '').lstrip('@').lower()
    except Exception:                                           # noqa: BLE001
        owners, me = set(), (login or '').lower()
    alone = bool(me) and owners == {me}
    here = _repo_identity(_rev_text(root, 'remote', 'get-url', 'origin'))
    out = []
    import precedent_resolve as _pr_
    _ind = _pr_.person_individual_path(user_config)
    for name, url, clone, brought, set_root in _copy_in_candidates(user_config):
        if name in answered or name in copied:
            continue
        clone_path = clone or (_ind.resolve().parent / name if _ind else None)
        # A set this repository itself holds (a voice pack in a folder of
        # it, named by set_root) is not offered to it: that copies the
        # repository into itself. Offered on 2026-10-19 to the voice
        # repository that holds the pack.
        if (here and _repo_identity(url) == here) or (
                clone and pr._same_repository(clone, root)):
            continue
        ladder = bool(clone) and pr.LADDER_CAPABILITY in pr.source_provides(
            clone / set_root if set_root else clone)
        if brought and private and alone:
            default, why = 'yes', ('this repository is private and you are its '
                                   'only code owner')
        elif not brought:
            default, why = 'no', ('you offer it per repository; copying it in '
                                  'makes everyone here use it')
        elif not private:
            default, why = 'no', 'this repository is not private'
        else:
            default, why = 'no', 'others are code owners here too'
        leaks, leak_note = [], ''
        if not private and clone:
            try:
                leaks, leak_note = copy_in_leaks(
                    clone / set_root if set_root else clone, root)
            except Exception as exc:                            # noqa: BLE001
                leak_note = f'the leak check could not run ({exc})'
        out.append({'name': name, 'repo_url': url, 'clone': clone,
                    'clone_path': str(clone_path) if clone_path else '',
                    'brought': brought, 'default': default, 'why': why,
                    'loaded_here': brought or name in declared,
                    'ladder': ladder, 'set_root': set_root,
                    'public': not private, 'leaks': leaks,
                    'leak_note': leak_note})
    return out


def copy_in_unchecked(offer):
    """-> '' when a yes to `offer` may be recorded, else why not: in a
    public repository, a set whose files the leak check never read. A no is
    always accepted.

    WHY (2026-10-20, Update All Vendors over 18 repositories). In a public
    repository the question said "The leak check could not run: there is no
    clone of the set on this machine" and still offered the copy, so a yes
    would have published rules nobody scanned. The check needs the set's
    files; until they are on this machine there is nothing a yes can rest on."""
    if not offer.get('public'):
        return ''
    clone = offer.get('clone')
    if not clone or not pathlib.Path(clone).is_dir():
        return 'there is no clone of the set on this machine'
    note = str(offer.get('leak_note') or '')
    if note.startswith('the leak check could not run'):
        return note
    return ''


def copy_in_question(offer, flag='--copy-in', by_flag='--answered-by'):
    """The question for one offer, in words the person answers, with how
    the answer comes back to the tool."""
    # Morgan, 2026-10-19, relayed from the session that first met this
    # question in his practice sets: warn before copying into a public
    # repository, and name "no" as the choice to keep loading the set at
    # session start.
    q = ''
    if offer.get('public'):
        q += ('WARNING: this repository is PUBLIC. Everything copied in -- '
              'the set\'s rules and every detail in them -- becomes public '
              'with it. ')
        leaks = offer.get('leaks') or []
        if leaks:
            shown = leaks[:COPY_IN_LEAKS_SHOWN]
            more = len(leaks) - len(shown)
            q += (f'The leak check found {len(leaks)} line(s) in the set that '
                  f'would be published: ' + '; '.join(shown)
                  + (f'; and {more} more' if more > 0 else '')
                  + '. Make them general in the set\'s own repository before '
                  'a yes. ')
        elif offer.get('clone') and not copy_in_unchecked(offer):
            q += 'The leak check found nothing in the set\'s files. '
        blocked = copy_in_unchecked(offer)
        if blocked:
            # practice: reach-or-ask -- the session can take read access to
            # the set; nothing here may stand in for the check.
            where = (f' Attach {offer["repo_url"]} for read and clone it to '
                     f'{offer["clone_path"]}, then run this again.'
                     if offer.get('repo_url') and offer.get('clone_path') else
                     ' Put a clone of it on this machine, then run this again.')
            return (q + f'{offer["name"]} cannot be copied in yet: the leak '
                    f'check could not read it ({blocked}), and a yes would '
                    f'publish rules nobody scanned.{where} A no can be '
                    f'recorded now with {flag} {offer["name"]}=no {by_flag} '
                    f'"Name, YYYY-MM-DD: \\"their words\\"".')
        if offer.get('leak_note'):
            q += f'(Not fully checked: {offer["leak_note"]}.) '
    # A set the person only offers is not loaded here unless this repository
    # declares it, so "keep loading it" was false for one it does not
    # (2026-10-20, Update All Vendors: asked in repositories unrelated to it).
    no = ('keep loading it at session start, as now'
          if offer.get('loaded_here', True) else
          'it stays out of this repository, as now')
    q += (f'Copy {offer["name"]} into this repository? Yes: it is in force '
          f'for everyone who works here, refreshed by Update Vendors, and it '
          f'can never fail to load. No: {no}. '
          f'Suggested: {offer["default"]} ({offer["why"]}).')
    if offer.get('ladder'):
        q += (' It provides the ladder, so a yes makes the ladder bind '
              'everyone here; if this repository has other code owners, '
              'each of them should agree first.')
    return (q + f' Answer with {flag} {offer["name"]}=yes|no {by_flag} '
            f'"Name, YYYY-MM-DD: \\"their words\\""; the answer is recorded '
            f'in precedent.json and not asked again.')


def copy_in_waits_on(clone, set_root=''):
    """-> '' when the set can be copied from `clone` now, else why not: the
    copy reads the set from its origin's main (checkin.py --source), so a
    set whose folder has not reached that main yet cannot be copied, and
    neither can one with no clone on this machine."""
    if not clone or not pathlib.Path(clone).is_dir():
        return 'there is no clone of the set on this machine'
    want = f'{set_root.strip("/")}/' if set_root else ''
    for ref in ('origin/main', 'main'):
        r = subprocess.run(['git', '-C', str(clone), 'cat-file', '-e',
                            f'{ref}:{want}precedent-source.json'],
                           capture_output=True)
        if r.returncode == 0:
            return ''
    where = f'its {set_root} folder' if set_root else 'the set'
    return f'{where} has not reached its own main yet'


def fetch_offered_clones(dest_root, names=(), user_config=None):
    """Clone each OFFERED set `dest_root` has said yes to -- a waiting yes
    in its precedent.json, or one of `names` answered yes on this run --
    that has no clone on this machine, beside the individual source, where
    _copy_in_candidates looks. -> [what happened], one line per set tried.

    WHY (2026-10-28, Update Vendors over seven repositories). A brought set
    is cloned at session start (sources_from_brings); an offered one never
    was, so a yes to a voice pack sat as "not copied in yet, because there
    is no clone of the set on this machine" on every run, though the session
    could reach the repository. The update now makes the clone itself, by
    the same funnel a brought set takes, and when it cannot, names the
    attach and the path (practice: reach-or-ask)."""
    import precedent_resolve as pr
    import precedent_source_bootstrap as psb
    try:
        cfg = json.loads((pathlib.Path(dest_root) / 'precedent.json')
                         .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        cfg = {}
    record = cfg.get(COPY_IN_KEY) if isinstance(cfg.get(COPY_IN_KEY), dict) \
        else {}
    wanted = set(names) | {n for n, r in record.items() if isinstance(r, dict)
                           and r.get('answer') == 'yes' and r.get('waits_on')}
    ind = pr.person_individual_path(user_config)
    if not wanted or ind is None:
        return []
    out = []
    for name, url, clone, brought, _root in _copy_in_candidates(user_config):
        if brought or clone or name not in wanted or not url:
            continue
        target = ind.resolve().parent / name
        if target.exists() and not (target / '.git').exists():
            out.append(f'{name}: {target} is in the way and is not a clone; '
                       f'move it aside and run again')
            continue
        ok, msg = psb._try_sync(url, target)
        if ok:
            out.append(f'{name}: cloned {url} to {target}, so it can be '
                       f'copied in')
            continue
        slug = _repo_identity(url) or url
        last = (str(msg).strip().splitlines() or ['no output'])[-1]
        out.append(f'{name}: no clone on this machine, and cloning {url} to '
                   f'{target} failed ({last}). Attach {slug} for read '
                   f'(add_repo), clone it to {target}, then run Update '
                   f'Vendors again')
    return out


def record_copy_in(dest_root, name, answer, answered_by, repo_url='',
                   ladder=False, set_root='', waits_on=''):
    """Record the person's answer for `name` under COPY_IN_KEY. On yes, also
    declare the set copied in at process/<name> (replacing a live
    declaration of it), start its manifest for Update Vendors' first copy,
    and, for a set that provides the ladder, add it to binds_everyone with
    the same quote. -> (changed: bool, what happened or why not).

    A yes given while the set cannot be copied yet (`waits_on` says why) is
    recorded with that reason and declares nothing: a declared copy with
    nothing behind it made the view sync refuse the whole update (Morgan,
    2026-10-19, saying yes to a voice pack before its owner had Produced
    it). Update Vendors declares it on the first run that can copy it
    (copy_in_pending)."""
    import precedent_resolve as pr
    answer = str(answer).strip().lower()
    if answer not in ('yes', 'no'):
        return False, f'{name}: the answer must be yes or no, not {answer!r}'
    if not _ANSWER_DATE.search(answered_by or '') \
            or not _ANSWER_QUOTE.search(answered_by or ''):
        return False, (f'{name}: the answer needs who gave it, a date and '
                       f'their words in quotes ("Name, YYYY-MM-DD: \\"...\\"")')
    root = pathlib.Path(dest_root)
    path = root / 'precedent.json'
    try:
        cfg = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False, 'there is no readable precedent.json'
    record = cfg.setdefault(COPY_IN_KEY, {})
    if not isinstance(record, dict):
        return False, f'precedent.json\'s {COPY_IN_KEY} is not an object'
    record[name] = {'answer': answer, 'answered_by': answered_by}
    what = f'{name}: recorded "{answer}"'
    if answer == 'yes' and waits_on:
        record[name]['waits_on'] = waits_on
        path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
        return True, (f'{what}; not copied in yet, because {waits_on}. Update '
                      f'Vendors copies it in on the first run after that changes')
    if answer == 'yes':
        if cfg.get('visibility') != 'private':
            repo_url = ''      # a public tree names no account
        entry = {'level': 'shared', 'name': name, 'path': f'process/{name}',
                 'vendored': True}
        if repo_url:
            entry['repo'] = repo_url
        if set_root:
            entry['set_root'] = set_root
        cfg['sources'] = [e for e in cfg.get('sources') or []
                          if not (isinstance(e, dict) and e.get('name') == name)]
        cfg['sources'].append(entry)
        manifest = root / 'process' / f'manifest_{name}.json'
        if not manifest.exists():
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(json.dumps({'upstream': {}}, indent=2) + '\n',
                                encoding='utf-8')
        copy_skips_scrub(root, name)
        what += f', declared copied in at process/{name}'
        if ladder:
            be = cfg.get('binds_everyone')
            be = be if isinstance(be, dict) else {}
            sets = [x for x in (be.get('sets') or []) if x != name] + [name]
            prior = str(be.get('approved_by') or '')
            cfg['binds_everyone'] = {
                'sets': sets,
                'approved_by': answered_by if not prior or prior == answered_by
                else f'{answered_by}; {prior}'}
            what += ', and added to binds_everyone'
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True, what


COPY_SCRUB_NOTE = (
    'null on purpose, written by copy-in: this is a byte-identical copy of a '
    'shared set, changed only in the set\'s own repository, so nothing in it '
    'is ever sent up from here -- the outbound scrub has nothing to guard. A '
    'public repository\'s copy is read by the leak check at the copy-in '
    'question instead.')


def copy_skips_scrub(dest_root, name):
    """Give a copied-in set's process/manifest_<name>.json the scrub opt-out
    copy-in owes it, unless the manifest already says something about the
    scrub. -> True when it wrote one.

    WHY (2026-10-20, copy-in's first real use). practice_audit.py scrubs
    each manifest's tree for what a repository sends UP to a pack, and reads
    a manifest with no scrub_blocklist key as "use process/scrub_blocklist.
    txt". A copied set's manifest had no key, so the update FAILED in every
    consumer with no list of its own ("blocklist configured ... does not
    exist") and passed by luck where one existed. A copy comes DOWN and is
    never edited here (the hand-edit guard), so it opts out, with why."""
    path = pathlib.Path(dest_root) / 'process' / f'manifest_{name}.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    up = data.setdefault('upstream', {})
    if not isinstance(up, dict) or 'scrub_blocklist' in up:
        return False
    up['scrub_blocklist'] = None
    up['_scrub_blocklist_note'] = COPY_SCRUB_NOTE
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True


def copy_in_pending(dest_root, user_config=None):
    """-> [(changed, what)] for each yes recorded with `waits_on`: declared
    now when the set can be copied, else reported as still waiting."""
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    record = cfg.get(COPY_IN_KEY) if isinstance(cfg.get(COPY_IN_KEY), dict) \
        else {}
    waiting = {n: r for n, r in record.items() if isinstance(r, dict)
               and r.get('answer') == 'yes' and r.get('waits_on')}
    if not waiting:
        return []
    import precedent_resolve as pr
    cands = {c[0]: c for c in _copy_in_candidates(user_config)}
    out = []
    for name, r in sorted(waiting.items()):
        cand = cands.get(name)
        if cand is None:
            out.append((False, f'{name}: yes recorded, still waiting; it is no '
                               f'longer a set you bring or offer'))
            continue
        _n, url, clone, _brought, set_root = cand
        why = copy_in_waits_on(clone, set_root)
        if why:
            out.append((False, f'{name}: yes recorded, still waiting: {why}'))
            continue
        # A yes recorded before the set could be read is checked for leaks
        # here, the first time it can be, before anything is declared.
        if cfg.get('visibility') != 'private':
            try:
                leaks, note = copy_in_leaks(clone / set_root if set_root
                                            else clone, root)
            except Exception as exc:                            # noqa: BLE001
                leaks, note = [], f'the leak check could not run ({exc})'
            if leaks or note.startswith('the leak check could not run'):
                out.append((False, f'{name}: yes recorded, still waiting: this '
                                   f'repository is public and '
                                   + (f'the leak check found {len(leaks)} '
                                      f'line(s) that would be published: '
                                      + '; '.join(leaks[:COPY_IN_LEAKS_SHOWN])
                                      if leaks else note)))
                continue
        ladder = pr.LADDER_CAPABILITY in pr.source_provides(
            clone / set_root if set_root else clone)
        out.append(record_copy_in(root, name, 'yes', r.get('answered_by', ''),
                                  repo_url=url, ladder=ladder,
                                  set_root=set_root))
    return out


def parse_copy_in_answers(values):
    """--copy-in NAME=yes|no, repeated -> ({name: answer}, [problems])."""
    out, bad = {}, []
    for v in values or []:
        name, sep, ans = str(v).partition('=')
        if not sep or ans.strip().lower() not in ('yes', 'no') or not name.strip():
            bad.append(f'--copy-in {v!r}: expected NAME=yes or NAME=no')
            continue
        out[name.strip()] = ans.strip().lower()
    return out, bad


def owner_timezone(dest_root, user_config=None):
    """-> (login, zone) when precedent.json should carry the owner's own zone
    as its `fallback_timezone`, or None.

    Only when all of it holds: precedent.json declares no fallback_timezone;
    it names exactly one maintainer; the person running this is that
    maintainer (their declared GitHub username); and their identity.json
    declares a zone that loads.

    WHY (2026-10-08, from a consumer). A single person's repository never
    declared fallback_timezone, so its GitHub Actions job -- where no
    person's identity.json reaches -- dated its failure records and issue
    stamps in the engine's last resort, New York, the right default for a
    team, instead of its one owner's zone (precedent_time.py, rungs 5-6)."""
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(cfg, dict) or 'fallback_timezone' in cfg:
        return None
    people = [m for m in cfg.get('maintainers') or [] if isinstance(m, dict)]
    if len(people) != 1:
        return None
    login = str(people[0].get('github') or '').lstrip('@').lower()
    try:
        import precedent_identity as _pid
        ident = _pid.declared_identity(root, user_config)
    except Exception:                                           # noqa: BLE001
        return None
    me = (os.environ.get('PRECEDENT_GITHUB_USER', '').strip()
          or str(ident.get('github') or '')).lstrip('@').lower()
    zone = str(ident.get('timezone') or '').strip()
    if not login or me != login or not zone:
        return None
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(zone)
    except Exception:                                           # noqa: BLE001
        return None
    return login, zone


def apply_owner_timezone(dest_root, user_config=None):
    """Write the owner's own zone as precedent.json's `fallback_timezone`
    when owner_timezone says it belongs there. -> (login, zone) written, or
    None. Never touches a precedent.json that already has the key, whatever
    its value: a team's or a shared set's zone is its own decision.

    WHY WRITTEN, NOT OFFERED (Morgan, 2026-10-28, strength: decided: "Go,
    fix it in the engine; leave the shared sets"). Until then this was a
    question every update asked the only maintainer, whose identity already
    declares the zone -- asking for what the person has declared is the
    failure declared-default-is-applied names. The report says what was
    written, and the line is the repository's to change."""
    got = owner_timezone(dest_root, user_config)
    if not got:
        return None
    path = pathlib.Path(dest_root) / 'precedent.json'
    try:
        text = path.read_text(encoding='utf-8')
        cfg = json.loads(text)
    except (OSError, ValueError):
        return None
    line = '  "fallback_timezone": ' + json.dumps(got[1]) + ','
    if text.startswith('{\n') and len(cfg) > 0:
        path.write_text('{\n' + line + '\n' + text[2:], encoding='utf-8')
    else:
        cfg = dict({'fallback_timezone': got[1]}, **cfg)
        path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    try:
        if json.loads(path.read_text(encoding='utf-8')).get(
                'fallback_timezone') != got[1]:
            path.write_text(text, encoding='utf-8')
            return None
    except (OSError, ValueError):
        path.write_text(text, encoding='utf-8')
        return None
    return got


def _rev_text(repo_dir, *args):
    """-> stdout of `git -C repo_dir <args>`, stripped, or '' on failure."""
    try:
        r = subprocess.run(['git', '-C', str(repo_dir), *args],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ''
    return r.stdout.strip() if r.returncode == 0 else ''


# What a kept entry records as its decision when the session re-pinned it
# under the standing rule rather than on the person's answer to a close call
# (repin_kept_section's by_rule; vendor-update-runbook, "Upstream's version
# is the default").
# record-not-instruction: the record -- the decision a kept entry records.
STANDING_KEEP_RULE = ('standing rule, Morgan 2026-10-14 (decided): "the '
                      'default action you take is to always take the upstream '
                      'version and keep only what is unique or necessary or '
                      'essential for this repo"')


def repin_kept_section(clone, item, confirmed, dest_root=None, reason=None,
                       by_rule=False):
    """Re-record one kept AGENTS.md section against today's template text,
    with who confirmed it, when, and why it still differs. -> (ok, message).

    WHY A COMMAND (2026-10-07). The only way to say "still kept" was to
    paste two SHA-256 values into precedent.json by hand, and a session's
    own safety checks rightly read that as editing an audit record: a
    consuming repository's update stalled on it. This computes both pins
    the way refresh does, from the template the engine was vendored from,
    and records the person's words beside them.

    WHY --reason IS REQUIRED (2026-10-13, a consuming repository's Update
    Vendors). A re-pin follows a fresh decision about the section -- the
    person took upstream's wording for most of it -- and the reason written
    before that decision stayed on the entry, describing a section that no
    longer existed in that form; the session rewrote it by hand. The reason
    is part of the decision, so it is given with it.

    WHY --by-rule (2026-10-14, a consuming repository's Update Vendors).
    Every local difference in the section was the repository's own -- its
    audit scripts in the template's `<your own audits>` placeholder, its
    own light-check tool, a link to its own runbook step -- and the update
    still could not finish without asking the person, because this command
    took only their words. Morgan, the same day (strength: decided): "the
    default action you take is to always take the upstream version and keep
    only what is unique or necessary or essential for this repo", "not just
    for these but the general principle", and "Let repin-kept re-pin
    repo-specific differences without asking me". So a session that judges
    a difference repository-specific re-pins it itself, and the entry
    records the rule instead of words nobody was asked for. --confirmed
    stays for the close call the person was asked about. Exactly one."""
    dest_root = dest_root or ROOT
    confirmed = (confirmed or '').strip()
    if by_rule and confirmed:
        return False, ('--by-rule and --confirmed are two different '
                       'decisions -- the session\'s own call under the '
                       'standing rule, or the person\'s answer to a close '
                       'call: give one')
    if by_rule:
        confirmed = STANDING_KEEP_RULE
    if not confirmed:
        return False, ('a kept section needs who decided it: --by-rule when '
                       'the difference is plainly this repository\'s own (its '
                       'names in a placeholder, links to its own files, a rule '
                       'it keeps on purpose), or --confirmed "<the person\'s '
                       'words>" for a close call you asked them about')
    reason = (reason or '').strip()
    if not reason:
        return False, ('--reason needs why this repository\'s section still '
                       'differs from the template, as of this decision: the '
                       'reason recorded before it may describe text that is '
                       'gone')
    key = item[len(AGENTS_MD) + 1:] if item.startswith(AGENTS_MD + ' ') else item
    item = f'{AGENTS_MD} {key}'
    path = dest_root / 'precedent.json'
    # A section not recorded yet is recorded here, with the reason and the
    # decision this command already requires -- once the template is found
    # to have the section, below. WHY (2026-11-18, a consuming repository's
    # Update Vendors): the update said "kept on purpose? record it", and
    # this command refused because the section was not recorded yet, so the
    # session wrote a stub entry into precedent.json by hand to re-pin it.
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        kept = data.setdefault(KEPT_DIVERGENCES_KEY, {})
    except (OSError, ValueError, AttributeError):              # noqa: BLE001
        return False, f'precedent.json could not be read to record {item}'
    if not isinstance(data, dict) or not isinstance(kept, dict):
        return False, (f'precedent.json\'s {KEPT_DIVERGENCES_KEY} is not a '
                       f'mapping, so {item} cannot be recorded in it')
    entry = kept.get(item, {})
    if not isinstance(entry, dict):
        return False, f'{item} is not a kept entry precedent.json can re-pin'
    new_entry = item not in kept
    manifest = _load_manifest(dest_root / 'tools')
    kind = manifest.get('kind', DEFAULT_KIND)
    commit = (_rev(clone, manifest.get('source_commit') or '')
              or _rev(clone, f'origin/{FOLLOWED_BRANCH}')
              or _rev(clone, FOLLOWED_BRANCH))
    if not commit:
        return False, f'{clone} has no commit to read the template from'
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='precedent-repin-'))
    try:
        _read_agents_md_sources(clone, commit, kind, tmp)
        plan = _agents_md_plan(dest_root, kind, tmp, manifest)
        row = next((r for r in plan if r[0] == key), None)
        if row is None or row[4] is None:
            return False, (f'{AGENTS_MD} has no single "{key}" section the '
                           f'template also has, so there is nothing to pin')
        _key, src_rel, _n, _action, span = row
        raw = _template_sections((tmp / src_rel).read_text(encoding='utf-8'))[key][1]
        section = _instantiate(raw, _agents_md_subs(dest_root))
        lines = (dest_root / AGENTS_MD).read_text(encoding='utf-8').split('\n')
        lacks = missing_markdown_blocks(_section_text(lines, *span), section)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        import precedent_time
        today = precedent_time.today()
    except Exception:                                           # noqa: BLE001
        today = None
    kept[item] = entry
    entry.update({'reason': reason,
                  'template_sha256': _sha_text(section),
                  'carried_sha256': _carried_sha(section, lacks),
                  'confirmed': confirmed})
    if by_rule:
        entry['decided_by'] = 'rule'
    else:
        entry.pop('decided_by', None)
    if today:
        entry['confirmed_on'] = str(today)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    said = ('by the standing rule (upstream is the default; this '
            'repository keeps only what is its own)' if by_rule
            else f'confirmed: "{confirmed}"')
    return True, (f'{"RECORDED AND PINNED" if new_entry else "PIN UPDATED"}: '
                  f'{item} {"recorded as kept and pinned" if new_entry else "re-pinned"} '
                  f'to the template at {commit[:12]}, {said}'
                  + (f' ({today})' if today else '')
                  + (f'. Each block it lacks still needs its own verdict '
                     f'(judge-kept), as the next run lists' if lacks else ''))


def _cli_repin_kept(args):
    """`repin-kept CLONE "AGENTS.md SECTION" (--by-rule | --confirmed
    "WORDS") --reason "WHY"`."""
    by_rule = '--by-rule' in args
    args = [a for a in args if a != '--by-rule']
    opts = {}
    for flag in ('--confirmed', '--reason'):
        if flag in args:
            i = args.index(flag)
            opts[flag] = args[i + 1] if i + 1 < len(args) else ''
            args = args[:i] + args[i + 2:]
    if len(args) != 2:
        sys.exit('usage: precedent_vendor_engine.py repin-kept CLONE '
                 '"AGENTS.md SECTION" (--by-rule | --confirmed "the '
                 'person\'s words") --reason "why the section still differs"')
    ok, msg = repin_kept_section(_clone_or_die(args[0]), args[1],
                                 opts.get('--confirmed'),
                                 reason=opts.get('--reason'), by_rule=by_rule)
    print(msg)
    return 0 if ok else 1


def judge_kept_block(dest_root, item, bid, verdict, quote=None, detail=None,
                     practice=None):
    """Record one block's verdict on a kept item (ONE VERDICT PER BLOCK,
    above). -> (ok, message). The item must already be recorded as kept,
    with its own reason; `bid` is the id the update printed for the block."""
    if verdict not in BLOCK_VERDICTS:
        return False, f'verdict must be one of {", ".join(BLOCK_VERDICTS)}'
    if verdict == 'standardize':
        return False, ('standardize is a fix, not a verdict: copy upstream\'s '
                       'block into the local text, and the item stops lacking it')
    need = {'covered': ('quote', quote), 'send-upstream': ('detail', detail),
            'local-add-on': ('practice', practice)}[verdict]
    if not (need[1] or '').strip():
        return False, f'{verdict} needs --{need[0]}'
    path = dest_root / 'precedent.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        entry = data[KEPT_DIVERGENCES_KEY][item]
    except (OSError, ValueError, KeyError, TypeError):         # noqa: BLE001
        return False, (f'{item} is not in precedent.json\'s {KEPT_DIVERGENCES_KEY}: '
                       f'record it with its own reason first')
    if not isinstance(entry, dict):
        return False, f'{item} is not a kept entry'
    entry.setdefault(BLOCKS_KEY, {})[bid] = {'verdict': verdict, need[0]: need[1].strip()}
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True, f'BLOCK JUDGED: {item} block {bid} -- {verdict}'


def _cli_judge_kept(args):
    """`judge-kept "ITEM" BLOCK_ID VERDICT (--quote Q | --detail URL |
    --practice PATH)`, run from the consuming repository."""
    opts = {}
    for flag in ('--quote', '--detail', '--practice'):
        if flag in args:
            i = args.index(flag)
            opts[flag[2:]] = args[i + 1] if i + 1 < len(args) else ''
            args = args[:i] + args[i + 2:]
    if len(args) != 3:
        sys.exit('usage: precedent_vendor_engine.py judge-kept "ITEM" BLOCK_ID '
                 'VERDICT (--quote "local words" | --detail URL | --practice PATH)')
    ok, msg = judge_kept_block(ROOT, args[0], args[1], args[2], **opts)
    print(msg)
    return 0 if ok else 1


def _cli_drop_retired(args):
    """`drop-retired [REPO] [--dry-run] [--offline]`: drop every declared set
    that says it is retired, or that GitHub reports archived, when no rule it
    holds would be lost. --offline skips GitHub; --dry-run writes nothing."""
    dry = '--dry-run' in args
    offline = '--offline' in args
    rest = [a for a in args if a not in ('--dry-run', '--offline')]
    repo = pathlib.Path(rest[0] if rest else '.').resolve()
    archived, notes = (set(), []) if offline else archived_declared_sources(repo)
    dropped, kept = drop_retired_sources(repo, archived, apply=not dry)
    verb = 'would drop' if dry else 'dropped'
    for n, p, why in dropped:
        print(f'{verb} {n} ({p}): {why}; every active rule it held is in force '
              f'in another declared source')
    for n, p, why, lost in kept:
        print(f'KEPT {n} ({p}): {why}, but these active practices are in force '
              f'nowhere else, so dropping it would lose them: {", ".join(lost)}')
    for note in notes:
        print(f'note: {note}')
    if not (dropped or kept):
        print('no declared set says it is retired'
              + ('' if offline else
                 ', and GitHub reports none archived' if not notes else
                 f', and GitHub reports none archived of those it could '
                 f'answer for ({len(notes)} it could not, above)'))
    return 0


_IDENTITY_RE = re.compile(
    r'git\s+config\s+(?:--(?:global|local)\s+)?user\.(?:name|email)\s+'
    r'["\']?[^"\'$\s-]')


def hardcoded_identities(dest_root):
    """-> ['path:line'] where a tracked wiring file sets a literal git
    identity. A shared template must never name a person
    (no-hardcoded-git-identity); commit-identity.sh resolves whoever is
    running the session. Four of five measured installs carried an old
    tools/bootstrap.sh doing exactly this."""
    hits = []
    for rel in ('tools/bootstrap.sh', '.claude/settings.json'):
        try:
            lines = (dest_root / rel).read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, ln in enumerate(lines, 1):
            s = ln.strip()
            if s.startswith('#') or s.startswith('echo') or 'echo ' in s:
                continue
            if _IDENTITY_RE.search(s):
                hits.append(f'{rel}:{n}')
    return hits


def _orphaned_secrets(dest_root, deleted_texts, legacy=True):
    """Secrets a just-deleted legacy workflow read that no remaining workflow
    reads, plus the known legacy names when nothing reads them. Only the
    person can delete a repository secret, and a credential with no reader
    is a live key nobody is watching."""
    remaining = set()
    wf = dest_root / '.github' / 'workflows'
    if wf.is_dir():
        for p in wf.iterdir():
            if p.suffix in ('.yml', '.yaml') and p.is_file():
                remaining |= set(_SECRET_RE.findall(
                    p.read_text(encoding='utf-8', errors='ignore')))
    read_before = set()
    for text in deleted_texts.values():
        read_before |= set(_SECRET_RE.findall(text))
    orphaned = (read_before - remaining) - {'GITHUB_TOKEN'}
    if deleted_texts and legacy:
        # Only a legacy name this repository ever carried: until 2026-10-17
        # every consumer whose update deleted a legacy workflow was told to
        # delete PERSONAL_PACK_TOKEN, a secret most of them never had
        # (very deep check). Its history is the evidence.
        orphaned |= {s for s in set(LEGACY_SECRETS) - remaining
                     if _repo_ever_named(dest_root, s)}
    return sorted(orphaned)


def _repo_ever_named(dest_root, word):
    """True when any commit of `dest_root`, on any branch, added or removed
    `word` -- the evidence a legacy secret was ever this repository's.
    Unreadable history counts as no evidence."""
    try:
        r = subprocess.run(['git', '-C', str(dest_root), 'log', '--all',
                            '--format=%H', '-1', '-S', word],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and bool(r.stdout.strip())


def retire_legacy_leftovers(dest_root, manifest, kind, written=()):
    """Run every legacy sweep; called at the top of refresh(), after
    _remove_retired_ci_workflow_files (which clears a hand-paused tracked
    entry first, so the untracked sweep then sees it). -> {'deleted': [...],
    'secrets': [...]}. Everything it declined lands in _LEFT_FOR_YOU."""
    pd = _decommission_module()
    deleted_wf, _kept = _retire_legacy_workflows(dest_root, manifest, kind, pd)
    removed_wf = _remove_unapproved_workflows(dest_root, manifest, kind, pd)
    deleted_hooks = _retire_legacy_hooks(dest_root, manifest, pd)
    deleted_written = _retire_engine_written_files(dest_root, pd, written)
    _remove_retired_config_fields(dest_root)
    _settle_local_declarations(dest_root, kind)
    handled = set()
    for old, new, old_path, new_path, kept in repoint_renamed_sources(dest_root):
        handled.add(new)
        if (old, old_path) != (new, new_path):
            print(f"precedent_vendor_engine refresh: repointed precedent.json "
                  f"source {old!r} to {new!r} (path {new_path}, level shared) "
                  f"-- the precedent-team-* sets were renamed "
                  f"precedent-shared-*, so there is nothing to decide.")
        if kept:
            _left(f'precedent.json source {new!r} at {old_path}',
                  f'its clone is still at {old_path} and nothing is at '
                  f'{renamed_set_path(old_path)} yet, so the path was left '
                  f'alone -- clone the set there (or rename the directory), '
                  f'then run this again')
    for name, path, why in stale_source_paths(dest_root):
        if name in handled:
            continue
        _left(f'precedent.json source {name!r} at {path}',
              f'{why} -- repoint it to the current name (vendor-update-runbook, '
              f'"Retire legacy leftovers")')
    # A fallback branch is not exempt, and the message says so, because the
    # first session to see this on a diverged bootstrap.sh read "only runs
    # when the individual source is missing" as a reason to keep it.
    # Measured 2026-09-25 on a scratch consumer with no individual source:
    # commit-identity.sh set the right author from the environment override
    # or the authenticated GitHub account; with neither, its backstop
    # refused the bot-authored commit; and under a second person's declared
    # identity the fallback overwrote theirs with the named one
    # (practice: vendor-update-runbook, step 10(d)).
    for where in hardcoded_identities(dest_root):
        _left(where, 'sets a literal git identity; delete it, even in a '
                     'fallback branch, keeping the rest of the file -- '
                     'commit-identity.sh resolves who is committing, and a '
                     'name written here credits anyone else to that person')
    # The old install's own secret names are raised only when an old-install
    # workflow went; any removed workflow still names the secrets it alone
    # read.
    secrets = sorted(set(_orphaned_secrets(dest_root, deleted_wf))
                     | set(_orphaned_secrets(dest_root, removed_wf, legacy=False)))
    deleted_wf = {**deleted_wf, **removed_wf}
    for s in secrets:
        _left(f'secret {s}', 'no remaining workflow reads it -- if it is set '
                             'on this repository, only you can delete it '
                             '(Settings -> Secrets and variables -> Actions)')
    return {'deleted': sorted(deleted_wf) + [f'{HOOK_DEST_DIR}/{n}'
                                             for n in deleted_hooks]
                       + deleted_written,
            'secrets': secrets}


def print_left_for_you():
    """The closing list: what this refresh would not do by itself. Printed
    even when the refresh had nothing else to do, because that is the run a
    session reads as "all clean"."""
    if _KEPT_LOUD:
        bar = '!' * 72
        print(f"\n{bar}\n{KEPT_LOUD_HEADER}\n{bar}")
        for rel, lost, done, todo in _KEPT_LOUD:
            print(f"  LEFT ALONE: {rel} still runs in GitHub. It runs "
                  f"{', '.join(lost)}, which NOTHING in the local push check "
                  f"runs, so it was NOT {done}. ASK THE PERSON whether to keep "
                  f"it or delete it: describe what it does, and recommend."
                  + (f" Recorded as {todo}." if todo else ''))
        print(bar)
        _KEPT_LOUD.clear()
    # The first pass's findings, where this pass did not find the item
    # itself: this pass's wording is the current engine's, so it wins.
    fresh = {i for i, _w in _LEFT_FOR_YOU}
    items = _LEFT_FOR_YOU + [(i, w) for i, w in _CARRIED_LEFT if i not in fresh]
    _CARRIED_LEFT.clear()
    if not items:
        return
    print("\nLeft for you -- this refresh would not do these by itself "
          "(vendor-update-runbook, \"Retire legacy leftovers\"):")
    seen = set()
    for item, why in items:
        if (item, why) in seen:
            continue
        seen.add((item, why))
        print(f"  - {item}: {why}")
    _LEFT_FOR_YOU.clear()


def _ci_workflow_incomplete(dest_root, kind, ci_workflows_dir, manifest):
    """-> [rel, ...] every CI workflow file refresh() actually has safe
    work to do for right now: present on disk, its template fetched for the
    commit being vendored, and EITHER not yet recorded in the manifest at
    all (a catch-up baseline to write) OR recorded, unchanged since, and
    different from the current template.

    Used only to decide refresh()'s early-exit ("already current -- nothing
    to do"). A hand-edited file (recorded, but no longer matching) is
    deliberately excluded: reaching this function at all means the upfront
    _ci_workflow_drift refusal already let this run proceed, which happens
    only when there was no such mismatch, or --force overrode it -- and
    --force alone is why refresh() never reaches its early exit at all (see
    the `not force` in that check)."""
    recorded = manifest.get('ci_workflows_sha256') or {}
    out = []
    for template, rel in ci_workflow_templates(kind, dest_root):
        path = dest_root / rel
        if not path.is_file():
            continue
        src = ci_workflows_dir / template
        if not src.is_file():
            continue
        if rel not in recorded:
            out.append(rel)
            continue
        if _sha256(path) != _sha256(src) and (
                kind in CI_CONVERGES_KINDS or _sha256(path) == recorded[rel]):
            out.append(rel)
    return out


GITHUB_CI_APPROVED_KEY = 'github_ci_approved'
CI_OUTSIDE_VENDORING_EXEMPT_KEY = 'ci_workflow_outside_vendoring_exempt'


def _unsafe_to_replace(dest_root, rel):
    """-> None when git holds `rel` with no uncommitted edits, so replacing or
    deleting it destroys nothing -- its content stays in history. Otherwise
    the reason it is left alone (practice: repair-cannot-discard-work)."""
    ok, _out = _git_read(dest_root, 'ls-files', '--error-unmatch', '--', rel)
    if not ok:
        return ('git does not track it, so this is the only copy -- commit it '
                'and the next refresh will do it')
    ok, out = _git_read(dest_root, 'status', '--porcelain', '--', rel)
    if not ok or out.strip():
        return ('it has uncommitted edits, which exist nowhere else -- commit '
                'or discard them and the next refresh will do it')
    return None


# What a workflow can do that nothing local repeats: a test runner, or a
# third-party action. Scripts are judged by name against the push check.
_RUNNER_RE = re.compile(
    r'(?:^|[\s;&|(])(npm|npx|yarn|pnpm|make|pytest|tox|nox|cargo|go|bundle|'
    r'rake|gradle|gradlew|mvn|dotnet|deno|bun|php|composer|ruby|node)(?=\s|$)',
    re.M)
_SH_RE = re.compile(r'([\w./-]*\w)\.sh\b')
_HARMLESS_ACTIONS = {'actions/checkout', 'actions/setup-python',
                     'actions/setup-node', 'actions/cache'}


def _local_coverage(dest_root, kind):
    """-> {script basename} the local push check runs in this repo, or None
    when that cannot be read (then nothing counts as covered). A script an
    OPTIONAL entry names counts only where this repo has it."""
    try:
        sys.path.insert(0, str(ENGINE_DIR))
        import precedent_push_check as _ppc
        checks = _ppc.PUSH_CHECKS.get(kind, ())
    except Exception:                                          # noqa: BLE001
        return None
    covered = set()
    for entry in checks:
        for tok in entry[1]:
            tok = str(tok).replace('{engine}', 'tools')
            name = pathlib.PurePosixPath(tok).name
            if not name.endswith(('.py', '.sh')):
                continue
            if entry[0] in getattr(_ppc, 'OPTIONAL', ()) \
                    and not (dest_root / tok).is_file():
                continue
            covered.add(name)
    return covered


def _would_lose(dest_root, kind, text, also_covered=()):
    """-> [what `text`, a workflow, runs that neither the local push check
    nor `also_covered` (the scripts the replacing template runs) does] --
    empty when replacing or removing it loses nothing. Comments are ignored.
    Unreadable coverage means every script is reported: holding a file back
    is the safe mistake (practice: repair-cannot-discard-work)."""
    code = _code_lines(text)
    uses, scripts = _workflow_facts(text)
    scripts |= {pathlib.PurePosixPath(m + '.sh').name for m in _SH_RE.findall(code)}
    covered = (_local_coverage(dest_root, kind) or set()) | set(also_covered)
    lost = sorted(s for s in scripts if s not in covered)
    lost += sorted({f'`{m}`' for m in _RUNNER_RE.findall(code)})
    lost += sorted(f'the action {u}' for u in uses
                   if u not in _HARMLESS_ACTIONS)
    return lost


# Workflows a converging refresh left alone this run, for the loud banner
# print_left_for_you() opens with: [(rel, what it runs that nothing local
# does, verb, todo path or None)].
_KEPT_LOUD = []
KEPT_LOUD_HEADER = 'IMPORTANT -- GITHUB WORKFLOW LEFT ALONE, NOT CONVERGED TO UPSTREAM'


def _today(dest_root):
    """The person's date, from precedent_time (vendored beside this file), or
    None when it cannot be read -- never the container's own clock, which is
    UTC (practice: timestamps-carry-offset)."""
    try:
        sys.path.insert(0, str(ENGINE_DIR))
        import precedent_time as _pt
        return _pt.today(dest_root)
    except Exception:                                          # noqa: BLE001
        return None


def _record_kept_workflow_todo(dest_root, rel, lost, verb):
    """-> the repo-relative path of the open item recording that `rel` was
    left alone, written now unless an open one for the same file exists.
    Morgan, 2026-09-27: "make it a to-do so that it's noted. For the future,
    that that one was left alone." One item per file, however many updates
    see it; the repo's own session closes it once the command runs locally
    and the next update finishes the job."""
    todo = dest_root / 'todo'
    stem = pathlib.PurePosixPath(rel).stem
    tail = 'ci-workflow-left-alone-' + re.sub(r'[^a-z0-9]+', '-', stem.lower()).strip('-')
    if todo.is_dir():
        for f in sorted(todo.glob(f'todo-*-{tail}.md')):
            text = f.read_text(encoding='utf-8', errors='ignore')
            if re.search(r'^status:\s*open\b', text, re.M):
                return f'todo/{f.name}'
    day = _today(dest_root)
    if not day:
        return None       # no trustworthy date; the banner still says it
    slug = f'todo-{day}-{tail}'
    done = 'replaced' if verb == 'replacing' else 'removed'
    # record-not-instruction: the record -- the item's Story.
    body = f"""---
slug:              {slug}
kind:              manual
domain:            ci
severity:          notable
status:            open
disposition:       ask
remind_on:         {day}
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             {day}
closed:            null
---
## What

**`{rel}` was left alone by Update Vendors, and it still runs in GitHub.**
This repo's workflows converge to upstream: the ones upstream ships are
replaced with its templates, and every other one is removed. This one was
not {done}, because it runs {', '.join(lost)}, which the local push check
does not run. Taking it away would have stopped that running anywhere.

**Ask the person, once:** say in plain words what it does and what would
stop, give your recommendation, and ask whether to keep it or delete it.
**Keep:** record their own words in `precedent.json`'s `github_ci_approved`,
pinned by sha256 (practice: ci-workflow-approved), and no update asks again.
**Delete:** if what it runs is still wanted, run it locally -- in
`tools/light_check.py`, or as a test under `tools/checks/tests/` -- and the
next Update Vendors removes the file. Close this item when either is done.

## Story

Written by Update Vendors on {day}. Morgan, 2026-09-27: "If there is
something that is not covered, leave it alone, but flag it importantly ...
Also, make it a to-do so that it's noted." And 2026-10-01: "Ask if
genuinely in doubt."
"""
    try:
        todo.mkdir(exist_ok=True)
        out = todo / f'{slug}.md'
        out.write_text(body, encoding='utf-8')
        index = dest_root / 'tools' / 'build_todo_index.py'
        if index.is_file():
            subprocess.run([sys.executable, str(index)], cwd=str(dest_root),
                           capture_output=True, text=True)
        return f'todo/{out.name}'
    except OSError:
        return None


def _held_back(dest_root, rel, lost, verb):
    """Leave `rel` alone, loudly: a banner at the end of the refresh, a line
    under "Left for you", and an open item in the repo's todo/. Replaces any
    quieter message an earlier sweep left about the same file."""
    _drop_left(lambda i: i != rel)
    todo =_record_kept_workflow_todo(dest_root, rel, lost, verb)
    done = 'replaced' if verb == 'replacing' else 'removed'
    _KEPT_LOUD.append((rel, lost, done, todo))
    _left(rel, f'LEFT ALONE, not {done}: it runs {", ".join(lost)}, which the '
               f'local push check does not run, so {verb} it would stop that '
               f'running anywhere. ASK THE PERSON: say in plain words what it '
               f'does and what would stop, give your recommendation, and ask '
               f'keep or delete. Keep: record their words in '
               f'github_ci_approved, pinned by sha256. Delete: move what it '
               f'runs into the local push check if it is still wanted, then '
               f'the next update removes it'
               + (f'. Recorded as {todo}' if todo else ''))


KEEP_WORKFLOW_ASK = 'ASK KEEP WORKFLOW: '


def record_ci_keep(dest_root, rel, answered_by):
    """Record the person's yes to keeping `rel`, a workflow upstream does not
    ship, in github_ci_approved pinned to its content, and drop any
    local_ci_workflows declaration of it. -> (changed, what happened or why
    not).

    WHY (2026-10-20, Update All Vendors over 18 repositories). Three private
    consumers declare their own workflows under local_ci_workflows, which a
    converging kind does not honour; every update printed "the declaration
    was not honoured; remove it from precedent.json" and nothing ever asked
    the one question that settles it. Their words, recorded here, are what
    keeps a workflow (practice: ci-workflow-approved)."""
    rel = str(rel).strip()
    if not _ANSWER_DATE.search(answered_by or '') \
            or not _ANSWER_QUOTE.search(answered_by or ''):
        return False, (f'{rel}: the answer needs who gave it, a date and their '
                       f'words in quotes ("Name, YYYY-MM-DD: \\"...\\"")')
    root = pathlib.Path(dest_root)
    f = root / rel
    if not rel.startswith('.github/workflows/') or not f.is_file():
        return False, f'{rel}: there is no such workflow in this repository'
    path = root / 'precedent.json'
    try:
        cfg = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False, 'there is no readable precedent.json'
    approved = cfg.setdefault(GITHUB_CI_APPROVED_KEY, {})
    if not isinstance(approved, dict):
        return False, f'precedent.json\'s {GITHUB_CI_APPROVED_KEY} is not an object'
    approved[rel] = {'sha256': _sha256(f), 'approved_by': answered_by}
    _without_local_declaration(cfg, rel)
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True, (f'{rel}: kept, recorded in {GITHUB_CI_APPROVED_KEY} pinned to '
                  f'its content; its {LOCAL_CI_WORKFLOWS_KEY} declaration, if '
                  f'any, is gone')


def _without_local_declaration(cfg, rel):
    """Drop `rel` from cfg's local_ci_workflows, and the key once empty."""
    declared = cfg.get(LOCAL_CI_WORKFLOWS_KEY)
    if isinstance(declared, dict) and rel in declared:
        del declared[rel]
        if not declared:
            del cfg[LOCAL_CI_WORKFLOWS_KEY]


def _settle_local_declarations(dest_root, kind):
    """In a converging kind, one line per local_ci_workflows declaration:
    dropped when github_ci_approved already keeps the file, else the
    keep-or-delete question for the person (KEEP_WORKFLOW_ASK), asked once
    with the flag that records the answer."""
    if kind not in CI_CONVERGES_KINDS:
        return
    declared = local_ci_workflows(dest_root)
    if not declared:
        return
    path = dest_root / 'precedent.json'
    try:
        cfg = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    approved = cfg.get(GITHUB_CI_APPROVED_KEY)
    approved = approved if isinstance(approved, dict) else {}
    dropped = []
    for rel, why in sorted(declared.items()):
        entry = approved.get(rel)
        f = dest_root / rel
        if (isinstance(entry, dict) and f.is_file()
                and entry.get('sha256') == _sha256(f)
                and _ANSWER_DATE.search(str(entry.get('approved_by') or ''))
                and _ANSWER_QUOTE.search(str(entry.get('approved_by') or ''))):
            _without_local_declaration(cfg, rel)
            dropped.append(rel)
            continue
        if not f.is_file():
            _without_local_declaration(cfg, rel)
            dropped.append(rel)
            continue
        print(f"{KEEP_WORKFLOW_ASK}{rel} is this repository's own workflow "
              f"({LOCAL_CI_WORKFLOWS_KEY} says: {why}), and here only the "
              f"person's approval keeps one. Ask once, keep or delete, saying "
              f"what it runs. Keep: run the update again with --keep-workflow "
              f"{rel} --answered-by 'Name, YYYY-MM-DD: \"their words\"', which "
              f"records it in {GITHUB_CI_APPROVED_KEY} and ends this question. "
              f"Delete: remove its {LOCAL_CI_WORKFLOWS_KEY} entry, and the next "
              f"update removes it once the local push check covers what it runs.")
    if dropped:
        path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
        print(f"precedent_vendor_engine refresh: removed the "
              f"{LOCAL_CI_WORKFLOWS_KEY} declaration of {', '.join(dropped)} "
              f"-- {GITHUB_CI_APPROVED_KEY} keeps each, or it is gone, so the "
              f"declaration said nothing.")


def _drop_ci_approvals(dest_root, rels):
    """Remove precedent.json github_ci_approved entries for `rels` -> [rel
    dropped]. For an engine-owned workflow the manifest's hash is what the
    ci-workflow-approved check reads, so an approval left beside it is stale
    text a reader would take for a live decision. For a removed file it is an
    approval that outlived its file, which that check reports."""
    path = dest_root / 'precedent.json'
    try:
        cfg = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    approved = cfg.get(GITHUB_CI_APPROVED_KEY)
    dropped = ([r for r in rels if r in approved]
               if isinstance(approved, dict) else [])
    for r in dropped:
        del approved[r]
    if isinstance(approved, dict) and not approved:
        del cfg[GITHUB_CI_APPROVED_KEY]
    # Its outside-vendoring exemption goes in the same step. That entry's
    # reason says the file is this repo's own ("runs tools/light_check.py"),
    # which stops being true the moment the engine owns or removes it; left
    # behind, it is a false statement a reader takes for a live one
    # (2026-09-28, a consumer whose light-check.yml converged to the
    # template kept exactly that).
    exempt = cfg.get(CI_OUTSIDE_VENDORING_EXEMPT_KEY)
    gone = []
    if isinstance(exempt, list):
        keep = [e for e in exempt
                if not (isinstance(e, dict) and e.get('path') in rels)]
        gone = [e.get('path') for e in exempt
                if isinstance(e, dict) and e.get('path') in rels]
        if gone:
            if keep:
                cfg[CI_OUTSIDE_VENDORING_EXEMPT_KEY] = keep
            else:
                del cfg[CI_OUTSIDE_VENDORING_EXEMPT_KEY]
    if not dropped and not gone:
        return []
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    for r in gone:
        print(f"precedent_vendor_engine refresh: removed {r}'s "
              f"{CI_OUTSIDE_VENDORING_EXEMPT_KEY} entry -- the file is no "
              f"longer this repo's own, so its reason no longer holds.")
    return dropped


def _refresh_ci_workflow_files(dest_root, kind, ci_workflows_dir, manifest):
    """Bring each installed CI workflow file that is safe to touch up to
    the current template, and read-modify-write ENGINE_MANIFEST.json's
    ci_workflow_files/ci_workflows_sha256 -- same shape as
    _write_hook_files, run strictly AFTER _write_engine_files (and
    _write_hook_files, when it ran), whose own manifest write knows nothing
    about these keys and would otherwise silently drop them.

    `manifest` is the manifest as loaded BEFORE this refresh -- the same
    one refresh() already keeps for _remove_dropped_engine_files -- and the
    one whose ci_workflows_sha256 is being compared against.

    Per file: not on disk (ci_workflows disabled, or genuinely absent) ->
    left alone. Not yet recorded -> baseline recorded, content UNTOUCHED
    (see CI_WORKFLOW_TEMPLATES' catch-up note above). Recorded, and its
    on-disk hash differs from the CURRENT template -> rewritten to that
    template, hash updated. This one rule covers both an ordinary refresh
    (where, by the time this runs, an on-disk mismatch against the recorded
    hash can only mean --force accepted a hand-edit, since the upfront
    drift check already refused otherwise) and --force overwriting a
    hand-edited file outright, the same way --force already treats every
    other drifted file in this tool.

    IN A KIND WHOSE CI CONVERGES (CI_CONVERGES_KINDS) none of that caution
    applies: a file that differs from the template is replaced whether or
    not it was ever recorded, and any github_ci_approved entry for it is
    dropped, because the manifest now vouches for it. The one thing still
    refused is destroying content git does not hold (_unsafe_to_replace).

    Returns (refreshed, catchup, replaced): rel paths rewritten to the
    current template, rel paths whose hash was recorded for the first time,
    and rel paths a converging refresh replaced although they were untracked
    or hand-edited."""
    # A public source has no other workflow to signal "GitHub workflows
    # on": its declared visibility is that signal, so its list is walked
    # with nothing on disk (CI_PUBLIC_WORKFLOW_TEMPLATES).
    ships = ci_workflow_templates(kind, dest_root)
    if not any((dest_root / rel).is_file() for _t, rel in ships) and \
            len(ships) == len(CI_WORKFLOW_TEMPLATES.get(kind, ())):
        return [], [], []
    converges = kind in CI_CONVERGES_KINDS
    recorded = dict(manifest.get('ci_workflows_sha256') or {})
    _local = local_ci_workflows(dest_root)
    refreshed, catchup, replaced, owned = [], [], [], []
    for template, rel in ships:
        # DECLARED LOCAL: not written, and its recorded hash is DROPPED
        # rather than updated. Leaving a hash behind would re-arm the
        # refusal the declaration exists to retire; updating one would
        # quietly bless whatever the file says today, which is exactly what
        # `record-ci` does and exactly why it is not an escape.
        if rel in _local and not converges:
            recorded.pop(rel, None)
            continue
        path = dest_root / rel
        src = ci_workflows_dir / template
        if not path.is_file():
            # A TEMPLATE THE KIND GAINED SINCE THIS REPO'S INSTALL is written
            # where the kind's other workflows already are: their presence is
            # the install's "GitHub workflows on" (ci_workflows), and without
            # this a new engine workflow reached only fresh installs. Only
            # the ones named in CI_ADDED_ON_REFRESH, so a workflow a person
            # removed on purpose is not put back.
            if not (converges and template in CI_ADDED_ON_REFRESH and src.is_file()):
                continue
            rendered = render_ci_workflow(dest_root, src.read_bytes())
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(rendered)
            recorded[rel] = hashlib.sha256(rendered).hexdigest()
            owned.append(rel)
            refreshed.append(rel)
            continue
        if not src.is_file():
            continue                  # this commit predates the template
        rendered = render_ci_workflow(dest_root, src.read_bytes())
        template_hash = hashlib.sha256(rendered).hexdigest()
        if converges:
            if _sha256(path) != template_hash:
                was = ('hand-edited since it was recorded'
                       if rel in recorded and _sha256(path) != recorded[rel]
                       else 'never tracked' if rel not in recorded else None)
                if was:
                    why = _unsafe_to_replace(dest_root, rel)
                    if why:
                        _left(rel, f'differs from upstream\'s {template} and '
                                   f'was not replaced: {why}')
                        continue
                    # A hand-made copy may run something nothing else does;
                    # check before it goes (Morgan, 2026-09-27: "it should
                    # do a check first to make sure nothing needed is being
                    # lost").
                    lost = _would_lose(
                        dest_root, kind,
                        path.read_text(encoding='utf-8', errors='ignore'),
                        _workflow_facts(src.read_text(encoding='utf-8',
                                                      errors='ignore'))[1])
                    if lost:
                        _held_back(dest_root, rel, lost, 'replacing')
                        continue
                    replaced.append(rel)
                else:
                    refreshed.append(rel)
                path.write_bytes(rendered)
            recorded[rel] = template_hash
            owned.append(rel)
            continue
        if rel not in recorded:
            recorded[rel] = _sha256(path)
            catchup.append(rel)
            continue
        if _sha256(path) != template_hash:
            path.write_bytes(rendered)
            recorded[rel] = template_hash
            refreshed.append(rel)
    # EVERY REFRESH SAYS IT, NOT ONLY THE ONE THAT ADDS THE WORKFLOW
    # (2026-10-19). A repository whose guide had no place for the bullet
    # when the workflow arrived kept the workflow and never got the words:
    # the next refresh found the file present and moved on. Asking again
    # each time while the guide does not name it closes that for every
    # repository already in that state.
    for template, rel in ships:
        if (template in CI_DISCLOSURES and (dest_root / rel).is_file()
                and _disclose_added_workflow(dest_root, rel, template)
                and 'GETTING_STARTED.md' not in refreshed):
            refreshed.append('GETTING_STARTED.md')
    if owned:
        _drop_ci_approvals(dest_root, owned)
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    live = json.loads(manifest_path.read_text(encoding='utf-8'))
    live['ci_workflow_files'] = sorted(recorded)
    live['ci_workflows_sha256'] = recorded
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return refreshed, catchup, replaced


# --- Repo-owned files instantiated from a template: tools/bootstrap.sh -----
# The third mechanism of the same family as the hooks and CI workflows
# above, added 2026-09-25, and the only one of the three that NEVER
# overwrites a file carrying local edits, --force included.
#
# THE GAP. precedent_install.py copies templates/bootstrap.sh to a
# consumer's tools/bootstrap.sh once, verbatim, and until this block nothing
# ever looked at it again: this module's own docstring called it repo-owned,
# so refresh left it alone and nothing compared it to the template. Measured
# 2026-09-25 in a real consumer taking an update: its bootstrap.sh was the
# template minus the two blocks added around 2026-09-23 (the practice_audit
# `--loader-notice` call and `precedent_engine_freshness.py --quiet`), so
# the session-start freshness check that
# todo/todo-2026-09-21-nothing-checks-a-consumer-against-upstream.md
# describes as running "for every consumer" had never once run there. The
# fix that came in the same update only arrived because a session copied it
# by hand. Reproduced on a scratch consumer holding the pre-2026-09-23
# template: `refresh` said "already current -- nothing to do" and `status`
# said nothing at all.
#
# WHY IT NEVER OVERWRITES AN EDITED COPY, unlike the CI workflows. The
# template tells every repo to add entries to this file ("every entry here
# should exist because its absence cost a real session"), so local lines
# are the file working as designed, not drift to refuse or discard. An
# edited copy is reported DIVERGED, with the template blocks it lacks named
# by line, and the refresh carries on.
#
# WHAT COUNTS AS UNEDITED. Either the manifest recorded a hash for it and
# the file still matches, or -- the catch-up for every install that predates
# this block, which recorded nothing -- the file is byte-identical to SOME
# past version of the template in the upstream clone's history. Either way
# it is stock content nobody touched, so it is rewritten to the current
# template. Anything else is diverged. A shallow upstream clone hides the
# matching past version, so complete_history() fetches the rest first; where
# it cannot, the report says it could not tell.
TEMPLATE_INSTANCES = {
    'consumer': (('templates/bootstrap.sh', 'tools/bootstrap.sh'),),
    # A practice set has no tools/bootstrap.sh; precedent_bootstrap_source.py
    # never writes one.
    'source': (),
}
TEMPLATE_INSTANCES_KEY = 'template_instances_sha256'
_TEMPLATE_HISTORY_NAME = 'template-history.json'
# Closers and keywords that appear in every block, so their presence says
# nothing about whether a particular block is there.
_TRIVIAL_SHELL_LINES = {'fi', 'else', 'then', 'do', 'done', '}', 'esac', ';;'}
# THE LEGACY SHIM. A pre-Precedent install wrote tools/bootstrap.sh as a
# thin wrapper that ran process/upstream/tools/bootstrap.sh -- which is
# BestPractice's OWN session bootstrap, vendored along with the rest of the
# repo, not templates/bootstrap.sh. So the wrapper runs the wrong script, and
# until 2026-09-28 the refresh reported it as a diverged copy lacking every
# block of the template, while step 10(d) said to copy blocks in and never
# replace the whole file. Replacing it was the only correct result. A file
# whose every line is the call, generic shell boilerplate, or a line the
# template already has loses nothing by being replaced, so the refresh does
# it and says so; one with lines of its own is still reported, with a note.
_LEGACY_SHIM_TARGET = 'process/upstream/tools/bootstrap.sh'
_SHIM_BOILERPLATE_RE = re.compile(r'(set\s+-|cd\s|exit(\s|$)|[A-Za-z_][A-Za-z0-9_]*=)')


def _legacy_shim_lines(text, template_text):
    """-> None when `text` never runs _LEGACY_SHIM_TARGET, else the code
    lines it carries beyond the call, boilerplate and the template's own
    lines -- [] for a pure shim, which is safe to replace."""
    code = [ln.strip() for ln in text.splitlines()
            if ln.strip() and not ln.strip().startswith('#')]
    if not any(_LEGACY_SHIM_TARGET in c for c in code):
        return None
    have = {ln.strip() for ln in template_text.splitlines()}
    return [c for c in code
            if _LEGACY_SHIM_TARGET not in c and c not in have
            and c not in _TRIVIAL_SHELL_LINES and not _SHIM_BOILERPLATE_RE.match(c)]


# --- A difference kept on purpose -------------------------------------------
# Added 2026-09-28. A diverged tools/bootstrap.sh or AGENTS.md section went
# on the Left-for-you list on every refresh, and precedent_update.py exits 1
# while that list has anything on it -- so a repo that words a section its
# own way ON PURPOSE could never finish an update. Measured in three
# consumers the same day: one listed the same six sections across five
# updates with the template unchanged since; one listed nine every run after
# its session had recorded a `diverged` entry in process/manifest.json,
# which the runbook pointed at and nothing here ever read; one's
# bootstrap.sh was the template plus one pip package. A MISSING section was
# already remembered; a diverged one had no way to be.
#
# THE DECLARATION, in precedent.json, one entry per kept item, keyed by the
# item exactly as the report names it ("tools/bootstrap.sh", or "AGENTS.md"
# then a space then the section's heading line):
#
#     "kept_template_divergences": {
#       "tools/bootstrap.sh": {
#         "reason": "adds pyyaml; our scripts import it",
#         "template_sha256": "<printed by the refresh>"
#       }
#     }
#
# A REASON IS REQUIRED, for local_ci_workflows' reason: an entry without
# one is not honoured, and the refresh says so. THE HASH PINS THE DECISION
# to the template text it was made against -- the whole template file for
# bootstrap.sh, the instantiated section for AGENTS.md -- the way
# practice_audit.py pins a decline. While it matches, the item prints one
# line with its reason and stays off the list; once upstream changes that
# text, the decision no longer covers what is in force and the item is
# listed again in full, with the new hash to record if it is still kept.
KEPT_DIVERGENCES_KEY = 'kept_template_divergences'


def kept_template_divergences(dest_root):
    """-> {item: {'reason': str, 'template_sha256': str}} from precedent.json.
    Never raises, for local_ci_workflows' reason: an unreadable declaration
    is no declaration, and the item is listed as it would have been."""
    try:
        declared = json.loads((dest_root / 'precedent.json').read_text(
            encoding='utf-8')).get(KEPT_DIVERGENCES_KEY) or {}
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return {}
    if not isinstance(declared, dict):
        return {}
    return {str(k): {'reason': str(v.get('reason') or '').strip(),
                     'template_sha256': str(v.get('template_sha256') or '').strip(),
                     'carried_sha256': str(v.get('carried_sha256') or '').strip()}
            for k, v in declared.items() if isinstance(v, dict)}


def _kept_divergence(dest_root, item, template_sha, carried_sha=None,
                     lacks=None, local_text=None):
    """-> (verdict, reason) for one diverged item: 'kept' when precedent.json
    records it with a reason against this template text, 'stale' when it
    was recorded against older text, 'unreasoned' when it has no reason,
    'stock' when the same reason is recorded for another item too,
    'unjudged' when a block it lacks has no valid verdict of its own
    (block_problems), None when it is not recorded at all.

    `carried_sha` (an AGENTS.md section's _carried_sha) is a second way to
    match: the decision also holds while the blocks the section carries are
    unchanged upstream. Either match is enough, so a stale verdict means the
    template text itself changed -- never only the consumer's own.

    `lacks` (the titles of the upstream blocks the item lacks) and
    `local_text` turn on the block-by-block judgment; a caller that passes
    neither gets the pin's answer alone."""
    entry = kept_template_divergences(dest_root).get(item)
    if entry is None:
        return None, ''
    if not entry['reason']:
        return 'unreasoned', ''
    if item in stock_reason_items(dest_root):
        return 'stock', entry['reason']
    if not _pin_matches(entry, template_sha, carried_sha):
        return 'stale', entry['reason']
    if lacks is not None and block_problems(dest_root, item, lacks, local_text or ''):
        return 'unjudged', entry['reason']
    return 'kept', entry['reason']


# --- ONE VERDICT PER BLOCK (2026-10-31) --------------------------------------
# A kept divergence was a whole-section waiver: any non-empty reason, and
# every upstream sentence the local copy lacked went silent ("Not listed
# again until upstream changes that text"). Measured that day in a
# consuming repository: six sections waived on 2026-10-01 with ONE identical
# stock reason, and its copies lacked lines the template had carried all
# along -- nobody had judged them, the waiver recorded an accident as a
# decision. Morgan, 2026-10-31 (strength: decided): judge each block. So an
# entry now carries "blocks", one verdict per upstream block the local text
# lacks, keyed by block_id(title):
#
#   covered       -- the local text says it already. "quote" is the local
#                    words that say it, and they must be found there.
#   send-upstream -- the local wording is better: carry it to BestPractice.
#                    "detail" links the pull request or issue that does.
#   local-add-on  -- true only here. "practice" is the repository's own
#                    add-on practice file that now carries the local text.
#   standardize   -- the difference was accidental: take upstream's block.
#                    Never a resting verdict -- copy the block in, and the
#                    item no longer lacks it.
#
# A reason recorded word for word for two or more items is refused as a
# stock reason: it is the shape the 2026-10-01 waiver had.
BLOCKS_KEY = 'blocks'
BLOCK_VERDICTS = ('covered', 'send-upstream', 'local-add-on', 'standardize')
_URL_IN_DETAIL_RE = re.compile(r'https?://\S+')


def block_id(title):
    """The id a block verdict is recorded under: the block's title (its
    first words, as the report prints them), whitespace collapsed, hashed."""
    return hashlib.sha256(' '.join(str(title).split()).encode('utf-8')).hexdigest()[:12]


def _norm_words(text):
    return ' '.join(re.sub(r'[`*_>]', ' ', str(text)).split()).casefold()


def stock_reason_items(dest_root):
    """-> the items whose reason is recorded word for word on another item
    too. Whitespace and case are ignored; a reason under 40 characters is
    too short to be a copied paragraph and never counts."""
    try:
        declared = json.loads((dest_root / 'precedent.json').read_text(
            encoding='utf-8')).get(KEPT_DIVERGENCES_KEY) or {}
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return set()
    seen = collections.defaultdict(list)
    for item, e in declared.items() if isinstance(declared, dict) else ():
        r = _norm_words((e or {}).get('reason') or '') if isinstance(e, dict) else ''
        if len(r) >= 40:
            seen[r].append(item)
    return {i for items in seen.values() if len(items) > 1 for i in items}


def _raw_kept_entry(dest_root, item):
    try:
        e = json.loads((dest_root / 'precedent.json').read_text(
            encoding='utf-8')).get(KEPT_DIVERGENCES_KEY, {}).get(item)
    except (OSError, ValueError, AttributeError):             # noqa: BLE001
        return {}
    return e if isinstance(e, dict) else {}


def _send_upstream_holds(dest_root, detail, item):
    """doc_lint.handoff_reference_holds, or a URL where doc_lint is absent."""
    try:
        import doc_lint
    except ImportError:
        return bool(_URL_IN_DETAIL_RE.search(detail))
    return doc_lint.handoff_reference_holds(dest_root, detail, names=(str(item),))


def block_problems(dest_root, item, lacks, local_text):
    """-> [(id, title, problem)] for each lacked block whose verdict is
    missing or does not hold. `lacks` is the block titles; `local_text` is
    where a "covered" quote must be found (the section, wherever it lives)."""
    verdicts = _raw_kept_entry(dest_root, item).get(BLOCKS_KEY) or {}
    if not isinstance(verdicts, dict):
        verdicts = {}
    have = _norm_words(local_text)
    out = []
    for title in lacks:
        bid = block_id(title)
        v = verdicts.get(bid)
        if not isinstance(v, dict) or v.get('verdict') not in BLOCK_VERDICTS:
            out.append((bid, title, 'no verdict'))
            continue
        kind = v['verdict']
        if kind == 'covered':
            q = _norm_words(v.get('quote') or '')
            if not q:
                out.append((bid, title, 'covered, but no "quote" of the local words that say it'))
            elif q not in have:
                out.append((bid, title, 'covered, but its "quote" is not in the local text any more'))
        elif kind == 'send-upstream':
            if not _send_upstream_holds(dest_root, str(v.get('detail') or ''), item):
                out.append((bid, title, 'send-upstream needs "detail": the link to the '
                            'pull request or issue that carries it to BestPractice, '
                            'or the path of an open todo/ item naming it with a '
                            '`## Prompt Please` block -- the route that needs read '
                            'access only'))
        elif kind == 'local-add-on':
            p = str(v.get('practice') or '')
            if not p or not (dest_root / p).is_file():
                out.append((bid, title, 'local-add-on needs "practice": the path of the '
                            'add-on practice that carries the local text, and it must exist'))
        else:
            out.append((bid, title, 'standardize: copy upstream\'s block in -- it is a '
                        'fix to make, not a verdict to keep'))
    return out


def _print_block_problems(dest_root, item, lacks, local_text):
    probs = block_problems(dest_root, item, lacks, local_text)
    if not probs:
        return
    print(f"    {len(probs)} block(s) need a verdict of their own -- covered (quote "
          f"the local words), send-upstream (link), local-add-on (practice "
          f"path) or standardize (copy it in). Record each with "
          f"`python3 tools/precedent_vendor_engine.py judge-kept \"{item}\" "
          f"BLOCK_ID VERDICT ...`:")
    for bid, title, why in probs:
        print(f"      {bid} \"{title}\" -- {why}")


def _pin_matches(entry, template_sha, carried_sha):
    if entry['template_sha256'] == template_sha:
        return True
    return bool(carried_sha) and carried_sha in (entry['template_sha256'],
                                                 entry['carried_sha256'])


def _report_kept(dest_root, item, what, template_sha, carried_sha=None,
                 lacks=None, local_text=None):
    """Print the kept-divergence line for a diverged `item` that lacks
    template blocks, and -> True when the declaration covers it, so the
    caller lists nothing. Otherwise prints, under the DIVERGED listing the
    caller has just printed, what recording it would take (indented, so
    precedent_update.py carries it under the item), and -> False.
    `lacks` and `local_text` as _kept_divergence takes them."""
    verdict, reason = _kept_divergence(dest_root, item, template_sha, carried_sha,
                                       lacks, local_text)
    if verdict == 'kept':
        print(f"KEPT ON PURPOSE: {item} differs from {what} as precedent.json's "
              f"{KEPT_DIVERGENCES_KEY} records -- \"{reason}\", with a verdict "
              f"for every block it lacks. Not listed again until upstream "
              f"changes one of those blocks.")
        return True
    if verdict == 'stock':
        print(f"    recorded in precedent.json's {KEPT_DIVERGENCES_KEY} with a "
              f"reason recorded word for word on another item too, so not "
              f"honoured: a stock reason waives every block without judging "
              f"one. Say why THIS item differs, and judge its blocks")
    elif verdict == 'unjudged':
        print(f"    recorded in precedent.json's {KEPT_DIVERGENCES_KEY} as kept "
              f"(\"{reason}\"), but a whole-section waiver no longer holds: "
              f"each block it lacks needs its own verdict")
        _print_block_problems(dest_root, item, lacks or [], local_text or '')
        return False
    if verdict == 'stale':
        print(f"    recorded in precedent.json's {KEPT_DIVERGENCES_KEY} as kept "
              f"on purpose (\"{reason}\"), but upstream's {what} has changed "
              f"since -- read it again; if it is still kept, set its "
              f"template_sha256 to {template_sha}")
    elif verdict == 'unreasoned':
        print(f"    recorded in precedent.json's {KEPT_DIVERGENCES_KEY} with no "
              f"reason, so not honoured -- give it one")
    pin = {'reason': '<why this repo keeps it>', 'template_sha256': template_sha}
    if carried_sha and carried_sha != template_sha:
        pin['carried_sha256'] = carried_sha
    snippet = json.dumps({KEPT_DIVERGENCES_KEY: {item: pin}}, ensure_ascii=False)
    print(f"    kept on purpose? record it in precedent.json, then run again: "
          f"{snippet[1:-1]}")
    return False


def _git_blob_id(data):
    """The id git gives these bytes as a blob -- so an on-disk file can be
    looked up among a path's historical blobs without a repository."""
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def _read_template_sources(clone, commit, kind, out_dir):
    """Write this kind's TEMPLATE_INSTANCES sources at `commit` into
    out_dir/<src_rel>, and every blob id each one has had in the history
    reachable from `commit` into out_dir/template-history.json. Read-only
    against `clone`, like the rest of _source_tools_at. A template this
    commit lacks is skipped: nothing to compare against, nothing done."""
    complete_history(clone, commit)
    history = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    for src_rel, _rel in TEMPLATE_INSTANCES.get(kind, ()):
        blob = subprocess.run(['git', '-C', str(clone), 'show',
                               f'{commit}:{src_rel}'], capture_output=True)
        if blob.returncode != 0:
            continue
        out = out_dir / src_rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob.stdout)
        # `-m`: a template edit made inside a merge commit (a conflict
        # resolution, or a fix committed with the merge) is a real past
        # version too, and plain `--raw` shows merges no diff at all -- so a
        # consumer holding exactly that version read as edited (very deep
        # check, 2026-09-28, caught by this repo's own harness).
        ok, log = _git_read(clone, 'log', '--format=', '--raw', '-m',
                            '--no-abbrev', commit, '--', src_rel)
        blobs = set()
        if ok:
            for line in log.splitlines():
                parts = line.split()
                if line.startswith(':') and len(parts) >= 4:
                    blobs.add(parts[3])
        history[src_rel] = sorted(blobs)
    (out_dir / _TEMPLATE_HISTORY_NAME).write_text(json.dumps(history),
                                                   encoding='utf-8')


def _shell_blocks(text):
    """-> [(line_no, title, code_lines)] for each blank-line-separated block
    of a shell template that carries code. The title is the block's first
    comment line (its heading, by this template's convention), or its first
    code line when it has none."""
    out, start, cur = [], 0, []
    for n, line in enumerate(text.splitlines() + [''], 1):
        if line.strip():
            if not cur:
                start = n
            cur.append(line.strip())
            continue
        if cur:
            comments = [c.lstrip('#').strip() for c in cur if c.startswith('#')]
            code = [c for c in cur
                    if not c.startswith('#') and c not in _TRIVIAL_SHELL_LINES]
            if code:
                title = next((c for c in comments if c and not c.startswith('!')),
                             code[0])
                if len(title) > 72:
                    title = title[:69].rstrip() + '...'
                out.append((start, title, code))
            cur = []
    return out


def missing_template_blocks(local_text, template_text):
    """-> [(line_no, title, how)] for each template block whose code is not
    all present in `local_text`: 'missing' when none of it is and nothing
    local stands in its place, else 'changed (N of M lines)'. Compared line
    by line after stripping, so local re-indentation or local lines added
    around a block do not count against it.

    A local block stands in the template's place when it carries the same
    heading comment, or most of the same words. Until 2026-09-28 one small
    local edit -- `pip install --quiet cmarkgfm pyyaml` where the template
    says `cmarkgfm` -- made the whole block read 'missing', and copying it
    in as told would have run the install twice."""
    have = {ln.strip() for ln in local_text.splitlines()}
    local_blocks = _shell_blocks(local_text)

    def words(lines):
        return {w for ln in lines for w in ln.split()
                if len(w) > 2 and w not in _TRIVIAL_SHELL_LINES}

    def stands_in(title, code, local):
        _n, l_title, l_code = local
        if title not in code and l_title not in l_code and title == l_title:
            return True
        want, got = words(code), words(l_code)
        return bool(want) and len(want & got) * 2 > max(len(want), len(got))

    out = []
    for line_no, title, code in _shell_blocks(template_text):
        absent = [c for c in code if c not in have]
        if not absent:
            continue
        if len(absent) < len(code) or any(stands_in(title, code, b)
                                           for b in local_blocks):
            how = f'changed ({len(absent)} of {len(code)} lines)'
        else:
            how = 'missing'
        out.append((line_no, title, how))
    return out


def _template_instance_plan(dest_root, kind, templates_dir, manifest):
    """-> [(src_rel, rel, action)], one per TEMPLATE_INSTANCES entry whose
    template `templates_dir` holds. Actions:

      'absent'   -- not on disk. Never recreated: a repo that deleted its
                    bootstrap.sh decided something.
      'current'  -- byte-identical to the template.
      'refresh'  -- matches the recorded hash (unedited), template moved.
      'adopt'    -- identical to a past version of the template, recorded
                    or not (unedited), and not kept on purpose.
      'legacy-shim' -- the pre-Precedent wrapper that runs upstream's own
                    bootstrap, and nothing of its own (_LEGACY_SHIM_TARGET).
                    Replaced with the template, and said so.
      'diverged' -- carries local edits. Reported, never written."""
    recorded = manifest.get(TEMPLATE_INSTANCES_KEY) or {}
    kept = kept_template_divergences(dest_root)
    try:
        history = json.loads((templates_dir / _TEMPLATE_HISTORY_NAME)
                             .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        history = {}
    plan = []
    for src_rel, rel in TEMPLATE_INSTANCES.get(kind, ()):
        src = templates_dir / src_rel
        if not src.is_file():
            continue
        path = dest_root / rel
        if not path.is_file():
            plan.append((src_rel, rel, 'absent'))
            continue
        on_disk = _sha256(path)
        if on_disk == _sha256(src):
            action = 'current'
        elif rel in recorded and on_disk == recorded[rel]:
            action = 'refresh'
        elif (_git_blob_id(path.read_bytes()) in set(history.get(src_rel) or ())
              and rel not in kept):
            # Recorded or not: a past template version carries nothing of
            # this repo's own (_agents_md_plan says why).
            action = 'adopt'
        elif rel in recorded:
            action = 'diverged'
        elif _legacy_shim_lines(path.read_text(encoding='utf-8', errors='replace'),
                                src.read_text(encoding='utf-8')) == []:
            action = 'legacy-shim'
        else:
            action = 'diverged'
        plan.append((src_rel, rel, action))
    return plan


def _template_instances_pending(plan, manifest):
    """True when applying `plan` would change a file or the manifest -- what
    refresh()'s early exit has to ask, like ci_incomplete."""
    recorded = manifest.get(TEMPLATE_INSTANCES_KEY) or {}
    return any(action in ('refresh', 'adopt', 'legacy-shim')
               or (action == 'current' and rel not in recorded)
               or (action == 'absent' and rel in recorded)
               for _s, rel, action in plan)


_TOP_LEVEL_EXIT = re.compile(r'^exit(?:\s+\d+)?\s*(?:#.*)?$')
BOOTSTRAP_LOCAL = 'tools/bootstrap.local.sh'


def dead_after_exit(text):
    """-> (line of the top-level `exit`, [line numbers after it that hold a
    command]) for a shell script, or (None, []) when nothing follows one.

    A top-level, unconditional `exit` -- at column 0, outside any function --
    ends the script, so every command after it is dead. 2026-09-30, a real
    consumer: its own session-start steps sat at the end of tools/bootstrap.sh,
    a session copied the template's new blocks in by hand, and they landed
    after the template's final `exit 0`. They never ran again, and nothing
    said so: the DIVERGED report listed only the blocks the copy lacked."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _TOP_LEVEL_EXIT.match(line):
            after = [n for n, l in enumerate(lines[i + 1:], i + 2)
                     if l.strip() and not l.lstrip().startswith('#')]
            if after:
                return i + 1, after
    return None, []


def _report_dead_after_exit(rel, local):
    """Print and list, under a DIVERGED block, the commands after a top-level
    exit; -> True when there were any."""
    at, dead = dead_after_exit(local)
    if not dead:
        return False
    print(f"    {rel}:{at} is a top-level `exit`, and the {len(dead)} line(s) "
          f"with commands after it never run (lines {dead[0]}-{dead[-1]}): "
          f"move this repo's own steps into {BOOTSTRAP_LOCAL}, which the "
          f"template runs before its exit and refresh never touches")
    _left(rel, f'{len(dead)} line(s) after its top-level `exit` on line {at} '
               f'never run -- move them into {BOOTSTRAP_LOCAL} '
               f'(vendor-update-runbook step 10(d))')
    return True


_HTML_COMMENT_RE = re.compile(r'<!--.*?-->', re.S)


def template_text_at(clone, rev, path, pinned_sha, limit=200):
    """-> the text `path` had in `clone` at the version whose sha256 (of its
    UTF-8 text) is `pinned_sha`, searched newest first through the history
    of `rev` (at most `limit` versions), or None when none hashes to it.
    How a kept_template_divergences pin, which records only a hash, gets
    back the template text its decision was made on."""
    if not clone or not rev or not pinned_sha:
        return None
    complete_history(clone, rev)
    specs = [f'{sha}:{path}' for sha in _rev_text(
        clone, 'log', f'-{limit}', '--format=%H', rev, '--', path).split()]
    try:
        blobs = _read_blobs(clone, specs)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    for spec in specs:
        b = blobs.get(spec)
        if b is not None and hashlib.sha256(b).hexdigest() == pinned_sha:
            return b.decode('utf-8', errors='replace')
    return None


def without_comments(text):
    """`text` as a reader of the rendered Markdown sees it: HTML comments
    out, whitespace collapsed."""
    return ' '.join(_HTML_COMMENT_RE.sub(' ', text).split())


def _report_diverged_template_instances(dest_root, templates_dir, plan):
    """Print, for every diverged instance, which template blocks it lacks,
    and put it on the Left-for-you list when it lacks any. Every run, the
    early exit included: a divergence that is only said once stops being
    seen."""
    for src_rel, rel, action in plan:
        if action != 'diverged':
            continue
        local = (dest_root / rel).read_text(encoding='utf-8', errors='replace')
        template = (templates_dir / src_rel).read_text(encoding='utf-8')
        lacks = missing_template_blocks(local, template)
        if not lacks:
            print(f"DIVERGED: {rel} has {_local_edits()} and carries every block "
                  f"of upstream's {src_rel} -- left as it is, nothing to "
                  f"copy in.")
            _report_dead_after_exit(rel, local)
            continue
        template_sha = _sha256(templates_dir / src_rel)
        titles = [t for _n, t, _h in lacks]
        if _kept_divergence(dest_root, rel, template_sha, None, titles,
                            local)[0] == 'kept':
            _report_kept(dest_root, rel, src_rel, template_sha, None, titles, local)
            continue
        shim_own = _legacy_shim_lines(local, template)
        print(f"DIVERGED: {rel} has {_local_edits()}, so refresh leaves it "
              f"alone (it never overwrites a line of it, --force included). "
              f"It lacks {len(lacks)} block(s) upstream's {src_rel} carries:")
        for line_no, title, how in lacks:
            print(f"    {src_rel}:{line_no} \"{title}\" -- {how}")
        _report_dead_after_exit(rel, local)
        if shim_own:
            print(f"    it is the old install's wrapper, which runs "
                  f"{_LEGACY_SHIM_TARGET} -- upstream's own bootstrap, not "
                  f"the template -- plus {len(shim_own)} line(s) of its own: "
                  f"replace it with {src_rel} and carry those lines in")
        _report_kept(dest_root, rel, src_rel, template_sha, None, titles, local)
        _left(rel, f'diverged from {src_rel} and lacks {len(lacks)} of its '
                   f'blocks (listed above) -- copy each in from the template '
                   f'by hand, keeping this repo\'s own lines, or record it '
                   f'as kept on purpose (vendor-update-runbook step 10(d))')


def _refresh_template_instances(dest_root, kind, templates_dir, manifest, plan):
    """Apply `plan`: rewrite each 'refresh'/'adopt' instance to the current
    template, and read-modify-write ENGINE_MANIFEST.json's
    TEMPLATE_INSTANCES_KEY -- AFTER _write_engine_files, whose fresh manifest
    knows nothing about this key, from `manifest` as it was before the
    refresh. A diverged instance keeps whatever was recorded for it: a
    baseline is never moved onto an edited file, or the next refresh would
    take the edit for stock content and overwrite it.

    Returns the rel paths rewritten."""
    recorded = dict(manifest.get(TEMPLATE_INSTANCES_KEY) or {})
    rewritten = []
    for src_rel, rel, action in plan:
        src = templates_dir / src_rel
        if action in ('refresh', 'adopt', 'legacy-shim'):
            path = dest_root / rel
            shutil.copyfile(src, path)
            path.chmod(0o755)
            rewritten.append(rel)
        if action == 'legacy-shim':
            print(f"precedent_vendor_engine refresh: REPLACED {rel}: it was the "
                  f"old install's wrapper, which ran {_LEGACY_SHIM_TARGET} -- "
                  f"upstream's own session bootstrap, not {src_rel} -- and "
                  f"carried nothing of its own. It is {src_rel} now; the "
                  f"wrapper stays in git history.")
        if action in ('refresh', 'adopt', 'current', 'legacy-shim'):
            recorded[rel] = _sha256(src)
        elif action == 'absent' and recorded.pop(rel, None):
            print(f"NOTE: precedent_vendor_engine refresh: {rel} is gone from "
                  f"disk -- no longer tracked, and not recreated.")
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    live = json.loads(manifest_path.read_text(encoding='utf-8'))
    if recorded:
        live[TEMPLATE_INSTANCES_KEY] = recorded
    else:
        live.pop(TEMPLATE_INSTANCES_KEY, None)
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return rewritten


def record_template_instances(dest_root, kind, source_root):
    """Record a baseline for each template instance an installer just wrote,
    when it is byte-identical to `source_root`'s template -- called by
    precedent_install.py after seed(), for the same reason
    record_ci_workflow_files is. One that differs is left unrecorded: the
    next refresh decides from history whether it is stock or edited."""
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    if not manifest_path.is_file():
        return []
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    recorded = dict(manifest.get(TEMPLATE_INSTANCES_KEY) or {})
    for src_rel, rel in TEMPLATE_INSTANCES.get(kind, ()):
        src, path = source_root / src_rel, dest_root / rel
        if src.is_file() and path.is_file() and _sha256(src) == _sha256(path):
            recorded[rel] = _sha256(path)
    if recorded:
        manifest[TEMPLATE_INSTANCES_KEY] = recorded
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return [manifest_path]


# --- AGENTS.md's template-written sections ----------------------------------
# The same gap as TEMPLATE_INSTANCES above, one file over, closed the same
# way on 2026-09-25. precedent_install.py writes AGENTS.md from
# templates/AGENTS.md.loader.template once, and from then on the only part
# of it anything rewrites is the generated loader block, which
# precedent_sync_views.py owns. Every other section the template wrote --
# "### Session start", "### Two check levels", "## Git / workflow" and the
# rest -- was frozen at install, so no fix to the template ever reached an
# installed repo, and nothing said so. Measured the same day in a real
# consumer: the template's session-start bullet told a session to attach the
# individual practice set but not where its clone lives, the attach tool
# said /home/user/<name>, the session-start hook had already cloned it to
# ~/precedent-individual (the only copy anything reads), and within the
# hour the two copies had diverged. The consumer fixed its own copy by hand;
# no template fix could have reached it.
#
# THE UNIT IS A SECTION, NOT THE FILE. AGENTS.md is the one file every repo
# is told to fill in, so the file as a whole is always edited; comparing it
# whole would call every install diverged and deliver nothing. A section is
# a `##` or `###` heading and everything up to the next one (or the
# generated block's marker), keyed by the heading line. A template heading
# that is itself a placeholder (`## <Deliverable build workflow>`) is the
# repo's to name and is never tracked; its fixed-heading subsections are.
#
# WHAT HAPPENS TO EACH, per refresh -- never a local edit overwritten:
#   current  -- already the template's text (placeholders substituted the
#               way install substitutes them). Recorded.
#   refresh  -- matches the hash recorded for it, so nobody edited it, and
#               the template moved. Rewritten; the new text recorded.
#   adopt    -- identical to the section in SOME past version of either
#               AGENTS.md template, whether or not a hash is recorded (a
#               recorded hash it does not match only says the text changed
#               since; 2026-10-17). Stock, so rewritten and recorded. Not
#               when precedent.json records it as kept on purpose.
#   diverged -- anything else. Left alone, --force included, and reported
#               with every block (bullet, paragraph, table row) of the
#               current template's section it lacks, down to the sentences
#               where it has part of one. On the Left-for-you list.
#   missing  -- the template has the section, this AGENTS.md does not, and
#               no refresh has seen that before. Reported and put on the
#               list, never written in: where it belongs in a file this
#               repo has rearranged is a judgment. Recorded as absent, so
#               the next refresh says it in one line rather than again in
#               full -- a section a repo chose not to have is a decision.
#               It is only a decision once the person has been asked, so a
#               self-replacing refresh hands this item to its second pass,
#               which reads "absent" (_CARRIED_LEFT).
#   absent   -- that, on a later refresh.
# A heading that appears twice in AGENTS.md is diverged: no write can know
# which of the two was meant.
AGENTS_MD = 'AGENTS.md'
AGENTS_MD_TEMPLATES = {
    # First is the template a refresh writes from. The classic one is
    # history only: a repo migrated onto the loader may still carry a
    # section exactly as the classic template wrote it, which is stock too.
    'consumer': ('templates/AGENTS.md.loader.template',
                 'templates/AGENTS.md.template'),
    'source': (),
}
# A DOCUMENT PROJECT IS ITS OWN KIND OF AGENTS.md (2026-10-17, issue #1172).
# A repo made from templates/document-project/AGENTS.md was compared with
# the loader template: seven of its sections read as DIVERGED and four
# loader-only ones as MISSING, while real drift from its own template (its
# Contributor access rewrite) was never reported. agents_md_templates() picks
# this family when precedent.json declares `"agents_md_template":
# "document-project"`, or when AGENTS.md carries the headings only that
# template has.
DOCUMENT_PROJECT_AGENTS_MD = ('templates/document-project/AGENTS.md',)
_DOCUMENT_PROJECT_HEADINGS = ('Document workflow', 'Contributor access')
AGENTS_MD_SECTIONS_KEY = 'agents_md_sections_sha256'
_AGENTS_MD_HISTORY_NAME = 'agents-md-history.json'
_GENERATED_BEGIN = '<!-- BEGIN GENERATED'
_GENERATED_END = '<!-- END GENERATED'
_MD_HEADING_RE = re.compile(r'^(#{1,3})\s+\S')
_MD_PLACEHOLDER_RE = re.compile(r'<[A-Za-z][^<>\n]{0,70}>')
# A placeholder WITH the code span, quotes or emphasis wrapped round it, for
# matching: a repo that filled `<your own audits>` with a plain sentence, or
# `<upstream URL>` with a Markdown link, dropped the backticks along with the
# placeholder, and every such section was reported as diverging -- five of a
# consumer's seven LEFT FOR YOU items on 2026-10-04 were filled placeholders,
# each needing a two-hash kept entry that goes stale on the next upstream edit.
_MD_WRAPPED_PLACEHOLDER_RE = re.compile(r'[`"*_]?<[A-Za-z][^<>\n]{0,70}>[`"*_]?')
_MD_ITEM_RE = re.compile(r'^\s*(?:[-*+]|\d+\.)\s')
# A block whose own words, placeholders aside, are fewer than this is an
# example row for the repo to replace ("| <key deliverable> and its
# builder | `<path>` |"), not text it can be said to lack.
_MIN_LITERAL_WORDS = 4


def _agents_md_subs(dest_root):
    """The substitutions precedent_install.py makes in AGENTS.md, as far as
    any section can carry them: `<default-branch>` from precedent.json's
    base_branch, and the upstream URL. The rest of install's map never
    appears in this template, and a template placeholder not listed here
    stays for the person to fill in, as install leaves it."""
    try:
        branch = json.loads((dest_root / 'precedent.json')
                            .read_text(encoding='utf-8')).get('base_branch')
    except (OSError, ValueError):
        branch = None
    return {'<precedent upstream URL>': SOURCE_REPO,
            '<default-branch>': branch if isinstance(branch, str) and branch.strip()
            else 'main'}


def _instantiate(text, subs):
    for old, new in subs.items():
        text = text.replace(old, new)
    return text


def _generated_lines(lines):
    """-> (first lines of each generated block, one bool per line: inside
    a block). generated_blocks.py when it can be imported, else the loader
    style alone, as this parser read it before."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import generated_blocks
        spans = generated_blocks.spans(lines)
        inside = generated_blocks.mask(lines)
        return {a for a, _b in spans}, inside
    except ImportError:
        starts, inside, on = set(), [False] * len(lines), False
        for i, line in enumerate(lines):
            t = line.strip()
            if on:
                inside[i] = True
                on = not t.startswith(_GENERATED_END)
            elif t.startswith(_GENERATED_BEGIN):
                starts.add(i)
                inside[i] = on = True
        return starts, inside


def _md_sections(text):
    """-> [(key, first, end)] for each `##`/`###` section of a markdown
    file, as 0-based line indexes into text.split('\\n'), `end` exclusive
    and short of any trailing blank lines. Headings inside a fenced block,
    an HTML comment or the generated loader block do not count; the
    generated block and a `#` heading both end the section before them."""
    lines = text.split('\n')
    out, cur = [], None
    fence = comment = False
    # Generated text is found by generated_blocks.py, both marker styles and
    # a closing marker required, like every other reader here: this parser
    # knew only the loader style, and an opener with no closer hid the rest
    # of the file (2026-09-30). An older engine without the module falls
    # back to that old reading rather than failing.
    starts, inside = _generated_lines(lines)

    def close(end):
        if cur is None:
            return
        while end > cur[1] + 1 and not lines[end - 1].strip():
            end -= 1
        out.append((cur[0], cur[1], end))

    for i, line in enumerate(lines):
        s = line.strip()
        if i in starts:
            close(i)
            cur = None
            continue
        if inside[i]:
            continue
        if comment:
            if '-->' in s:
                comment = False
            continue
        if s.startswith('```') or s.startswith('~~~'):
            fence = not fence
            continue
        if fence:
            continue
        if s.startswith('<!--') and '-->' not in s[4:]:
            comment = True
            continue
        m = _MD_HEADING_RE.match(line)
        if m:
            close(i)
            cur = (line.rstrip(), i) if len(m.group(1)) > 1 else None
    close(len(lines))
    return out


def _section_text(lines, first, end):
    return '\n'.join(ln.rstrip() for ln in lines[first:end])


def _heading_key(key):
    """A section heading as the matcher compares it: whitespace collapsed,
    case folded. A consumer following universal's headline-capitalization
    writes "## Git / Workflow" where the template has "## Git / workflow";
    matched exactly, eight sections a real consumer has were reported MISSING
    and its real text was never compared again (very deep check,
    2026-09-28)."""
    return re.sub(r'\s+', ' ', key.strip()).casefold()


def _same_section(local, template):
    """True when two section texts differ at most in their heading's case."""
    a, _, rest_a = local.partition('\n')
    b, _, rest_b = template.partition('\n')
    return rest_a == rest_b and _heading_key(a) == _heading_key(b)


def _template_sections(text):
    """-> {key: (line_no, raw_text)} for every trackable section of a
    template: fixed heading, first occurrence."""
    lines = text.split('\n')
    out = {}
    for key, first, end in _md_sections(text):
        if _MD_PLACEHOLDER_RE.search(key) or key in out:
            continue
        out[key] = (first + 1, _section_text(lines, first, end))
    return out


def _sha_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def is_document_project(dest_root):
    """True when this repository's AGENTS.md comes from the document-project
    template: declared in precedent.json (`agents_md_template`), else read
    from AGENTS.md's own headings."""
    root = pathlib.Path(dest_root)
    try:
        cfg = json.loads((root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        cfg = {}
    declared = cfg.get('agents_md_template') if isinstance(cfg, dict) else None
    if isinstance(declared, str) and declared.strip():
        return declared.strip() in ('document-project', DOCUMENT_PROJECT_AGENTS_MD[0])
    try:
        text = (root / AGENTS_MD).read_text(encoding='utf-8')
    except OSError:
        return False
    heads = {re.sub(r'^#+\s*', '', l).strip() for l in text.splitlines()
             if _MD_HEADING_RE.match(l)}
    return all(h in heads for h in _DOCUMENT_PROJECT_HEADINGS)


def agents_md_templates(dest_root, kind):
    """-> the AGENTS.md templates `dest_root` is compared with, first the one
    a refresh writes from: AGENTS_MD_TEMPLATES[kind], or the document-project
    template for a document project."""
    if kind == 'consumer' and is_document_project(dest_root):
        return DOCUMENT_PROJECT_AGENTS_MD
    return AGENTS_MD_TEMPLATES.get(kind, ())


def _read_agents_md_sources(clone, commit, kind, out_dir):
    """Write the current AGENTS.md template at `commit` into
    out_dir/<its path>, and every section text either template has ever
    carried, keyed by heading, into out_dir/agents-md-history.json -- the
    catch-up's evidence of what stock looked like. Read-only against
    `clone`. `--follow`, because the classic template began as
    templates/CLAUDE.md.template."""
    complete_history(clone, commit)
    history = {}
    # Each family's head is written, so the plan can compare a document
    # project with its own template (agents_md_templates).
    families = [AGENTS_MD_TEMPLATES.get(kind, ())]
    if kind == 'consumer':
        families.append(DOCUMENT_PROJECT_AGENTS_MD)
    reads = [(n == 0, src) for fam in families for n, src in enumerate(fam)]
    for head, src_rel in reads:
        if head:
            blob = subprocess.run(['git', '-C', str(clone), 'show',
                                   f'{commit}:{src_rel}'], capture_output=True)
            if blob.returncode == 0:
                out = out_dir / src_rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(blob.stdout)
        # `-m`, so a version a merge commit introduced is not skipped.
        ok, log = _git_read(clone, 'log', '--follow', '-m', '--format=@%H',
                            '--name-only', commit, '--', src_rel)
        if not ok:
            continue
        sha, specs = None, []
        for line in log.splitlines():
            line = line.strip()
            if line.startswith('@'):
                sha = line[1:]
            elif line and sha:
                specs.append(f'{sha}:{line}')
        blobs = _read_blobs(clone, specs)
        for spec in specs:
            if blobs.get(spec) is None:
                continue
            text = blobs[spec].decode('utf-8', errors='replace')
            for key, (_n, sec) in _template_sections(text).items():
                seen = history.setdefault(key, [])
                if sec not in seen:
                    seen.append(sec)
    (out_dir / _AGENTS_MD_HISTORY_NAME).write_text(json.dumps(history),
                                                   encoding='utf-8')


# A SECTION MOVED OUT OF AGENTS.md IS STILL COMPARED (2026-10-31). A
# reduction pass in a consuming repository moved four template sections to
# a side file word for word, left a one-line index for each, and recorded
# them as kept; from then on the refresh found no such section in AGENTS.md,
# called it left out on purpose, and never compared the text again -- so it
# never learned the copies already lacked lines the template carried.
# _moved_section finds where the section lives now: the file a kept entry
# names in "moved_to", else any Markdown file of the repository's own (the
# top level and docs/) with the same heading. _agents_md_plan records the
# find here for _report_agents_md, which compares the text there as it
# would in AGENTS.md. Filled afresh by each plan.
_MOVED_SECTIONS = {}
_MOVED_SEARCH_DIRS = ('docs', 'documentation', 'spec')
_MOVED_MAX_BYTES = 400_000


def _moved_section(dest_root, key, parent=None):
    """-> (repo-relative path, section text) for a template section this
    AGENTS.md lacks but another file of the repository carries, or None."""
    declared = []
    for k in (key, parent):
        if not k:
            continue
        rel = str(_raw_kept_entry(dest_root, f'{AGENTS_MD} {k}').get('moved_to') or '')
        if rel and (dest_root / rel).is_file():
            declared.append(dest_root / rel)
    files = list(declared)
    files += sorted(p for p in dest_root.glob('*.md') if p.name not in (AGENTS_MD, 'CLAUDE.md'))
    for d in _MOVED_SEARCH_DIRS:
        if (dest_root / d).is_dir():
            files += sorted((dest_root / d).rglob('*.md'))
    seen = set()
    for path in files:
        if path in seen or not path.is_file() or path.stat().st_size > _MOVED_MAX_BYTES:
            continue
        seen.add(path)
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        lines = text.split('\n')
        for k, first, end in _md_sections(text):
            if _heading_key(k) == _heading_key(key):
                return path.relative_to(dest_root).as_posix(), _section_text(lines, first, end)
        if path in declared:
            # Declared, but under another heading: the whole file is where
            # the text went.
            return (path.relative_to(dest_root).as_posix(),
                    key + '\n' + text)
    return None


def _agents_md_plan(dest_root, kind, templates_dir, manifest):
    """-> [(key, src_rel, line_no, action, span)], one per trackable section
    of the current template, in template order -- see the block comment
    above for the actions. `span` is (first, end) in AGENTS.md, or None.
    Empty when there is no AGENTS.md or no template to compare with."""
    srcs = agents_md_templates(dest_root, kind)
    path = dest_root / AGENTS_MD
    if not srcs or not (templates_dir / srcs[0]).is_file() or not path.is_file():
        return []
    subs = _agents_md_subs(dest_root)
    template = _template_sections((templates_dir / srcs[0]).read_text(encoding='utf-8'))
    try:
        history = json.loads((templates_dir / _AGENTS_MD_HISTORY_NAME)
                             .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        history = {}
    recorded = manifest.get(AGENTS_MD_SECTIONS_KEY) or {}
    kept = kept_template_divergences(dest_root)
    local = path.read_text(encoding='utf-8')
    lines = local.split('\n')
    spans = collections.defaultdict(list)
    for key, first, end in _md_sections(local):
        spans[_heading_key(key)].append((first, end))
    parents, top = {}, None
    for k, _f, _e in _md_sections((templates_dir / srcs[0]).read_text(encoding='utf-8')):
        top = k if k.startswith('## ') else top
        parents.setdefault(k, top if k.startswith('### ') else None)
    plan = []
    for key, (line_no, raw) in template.items():
        parent = parents.get(key)
        found = spans.get(_heading_key(key)) or []
        if not found:
            moved = _moved_section(dest_root, key, parent)
            if moved:
                _MOVED_SECTIONS[key] = moved
                plan.append((key, srcs[0], line_no, 'moved', None))
                continue
            # Left out on purpose is also what precedent.json says, for the
            # section or the `##` section it sat in: a repository that moved
            # a section out of AGENTS.md (a reduction pass) records that
            # there. The manifest's own record is staged engine output, and
            # a pinned rerun's put-back resets it, so read alone the answer
            # flipped on alternate runs (2026-10-30, a consumer's
            # "### Review sensitivities (accumulated)").
            said = any((kept.get(f'{AGENTS_MD} {k}') or {}).get('reason')
                       for k in (key, parent) if k)
            plan.append((key, srcs[0], line_no,
                         'absent' if key in recorded or said else 'missing',
                         None))
            continue
        if len(found) > 1:
            plan.append((key, srcs[0], line_no, 'diverged', None))
            continue
        span = found[0]
        text = _section_text(lines, *span)
        if _same_section(text, _instantiate(raw, subs)):
            action = 'current'
        elif recorded.get(key) and _sha_text(text) == recorded[key]:
            action = 'refresh'
        elif (any(_same_section(text, past)
                  or _same_section(text, _instantiate(past, subs))
                  for past in history.get(key) or ())
              and f'{AGENTS_MD} {key}' not in kept):
            # Identical to a past version of the template: stock, whatever
            # the record says. Until 2026-10-17 a recorded hash that did not
            # match sent the section straight to 'diverged', and a consuming
            # repo's Update Vendors stopped LEFT FOR YOU on "### Merging a
            # thread branch" carrying the template's own pre-974ec8d01 text
            # word for word -- nothing in it was the repo's, and the person's
            # standing default is to take upstream's. A section recorded as
            # kept on purpose stays the person's call.
            action = 'adopt'
        else:
            action = 'diverged'
        plan.append((key, srcs[0], line_no, action, span))
    return plan


# --- Template sections that became practices (2026-10-31) -------------------
# A reduction pass in a consuming repository measured its AGENTS.md at
# about 8,730 tokens, almost none of it its own: the loader template's
# sections were copied into every repository, and a repository that
# trimmed them locally made a fork nobody decided (a second consuming
# repository's trimmed copies already lacked template lines). Morgan,
# 2026-10-31 (strength: decided): template sections a practice can carry
# move into the practice, and the updater migrates existing repositories.
# Each key below left the template that day, for the practice named.
#
# WHAT A REFRESH DOES WITH ONE STILL IN AGENTS.md -- never a line lost:
#   remove -- every block is template text (some past version of it), so
#             the practice carries all of it: the section is deleted.
#   addon  -- it has lines of its own. They are written word for word into
#             a local add-on practice (`adds_to:` the practice) in the
#             repository's repo-local source, then the section is deleted.
#   own    -- the same, with no repo-local source declared to write the
#             add-on into: left in place, on the Left-for-you list.
#   keep   -- "### Review sensitivities (accumulated)" with real entries,
#             or a Conventions section with lines of its own: the
#             repository's own text now. Left in place, said once.
#   side   -- not in AGENTS.md but in another of the repository's files
#             (_moved_section): reported, never edited, so the person
#             folds it back.
RETIRED_AGENTS_MD_SECTIONS = {
    '### Merging a thread branch (runbook — follow, don\'t improvise)': 'merge-runbook',
    '## Conventions': 'commits-credit-the-driver',
    '## Working in parallel (multi-member repos)': 'working-in-parallel',
    '### Review sensitivities (accumulated)': 'working-in-parallel',
    '## Administrator requests you must know how to handle': 'administrator-requests',
}
# A section that is the repository's own once its template blocks are
# gone stays where it is: its own review-sensitivities entries, or a
# Conventions section of its own (a consuming repository's measured
# ~1,825 tokens against the template's 314).
_RETIRED_KEEP_IF_OWN = {'### Review sensitivities (accumulated)', '## Conventions'}
# The 'keep' note is said once, not on every run: ENGINE_MANIFEST.json
# records each section it has been said for, and it is said again only
# while precedent.json's kept_template_divergences still names the
# section (its companion note asks for that entry's removal). 2026-11-02:
# a consumer's Update Vendors surfaced "## Conventions ... stays where it
# is" as an UPSTREAM REVIEW item on every run, with nothing to do.
RETIRED_KEPT_NOTED_KEY = 'agents_md_retired_kept_noted'


def retired_kept_noted(dest_root):
    """-> the retired AGENTS.md sections the 'keep' note has been said
    for, as ENGINE_MANIFEST.json records them (empty when none)."""
    try:
        manifest = json.loads((dest_root / 'tools' / MANIFEST_NAME)
                              .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return set()
    return set(manifest.get(RETIRED_KEPT_NOTED_KEY) or ())


def _retired_keep_unnoted(plan, noted):
    """-> the 'keep' sections of `plan` the note has not been said for."""
    return [k for k, _s, a, _sp, _o, _w in plan if a == 'keep' and k not in noted]


def _record_retired_kept(dest_root, plan, noted):
    """Record in ENGINE_MANIFEST.json the sections `plan` keeps, after
    _write_engine_files has rewritten the manifest from scratch; a section
    no longer kept drops out, so it is said again if it ever comes back.
    -> [manifest path] when it changed the record, else []."""
    now = sorted(k for k, _s, a, _sp, _o, _w in plan if a == 'keep')
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    try:
        live = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    if live.get(RETIRED_KEPT_NOTED_KEY) == now or (not now and not noted
                                                    and RETIRED_KEPT_NOTED_KEY not in live):
        return []
    if now:
        live[RETIRED_KEPT_NOTED_KEY] = now
    else:
        live.pop(RETIRED_KEPT_NOTED_KEY, None)
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return [manifest_path]
_LOADER_TEMPLATE = 'templates/AGENTS.md.loader.template'


def _own_blocks(local_section, versions):
    """-> the blocks of `local_section` that no template version carries."""
    known = [rx for v in versions for _o, b in _md_blocks(v)
             for rx in [_wildcard(b)] if rx is not None]
    known_text = {' '.join(b.split()) for v in versions for _o, b in _md_blocks(v)}
    out = []
    for _o, block in _md_blocks(local_section):
        flat = ' '.join(block.split())
        if flat in known_text or any(rx.fullmatch(flat) for rx in known):
            continue
        out.append(block)
    return out


def _repo_local_practices_dir(dest_root):
    try:
        cfg = json.loads((dest_root / 'precedent.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    for src in cfg.get('sources') or []:
        if isinstance(src, dict) and src.get('level') == 'repo-local' \
                and isinstance(src.get('path'), str):
            path = (dest_root / src['path']).resolve()
            if dest_root.resolve() in path.parents or path == dest_root.resolve():
                return path / 'practices'
    return None


_MOVED_STUB_RE = re.compile(
    r'Moved word for word to \[[^\]]*\]\(([^)#\s]+)(?:#[^)\s]*)?\)')


def _moved_word_for_word(dest_root, section_text, key):
    """-> (repo-relative path, first, end, text) of the section a stub
    points at, or None. A reduction pass leaves a retired AGENTS.md section
    as a stub, "**Moved word for word to [docs/x.md](docs/x.md#anchor)**"
    and an index of its entries, with the full text in that file under the
    same heading at any level.

    WHY (2026-11-01, a voice repository's update). The retirement took the
    stub for the section: it moved the one-line index into the add-on
    practice and left the full text in docs/, reported but never moved, so
    the add-on carried an index of entries that were no longer anywhere it
    pointed. It now follows the stub."""
    m = _MOVED_STUB_RE.search(section_text)
    if not m:
        return None
    rel = m.group(1)
    target = (dest_root / rel).resolve()
    if dest_root.resolve() not in target.parents or not target.is_file():
        return None
    try:
        text = target.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    want = _heading_key(key.lstrip('#'))
    lines = text.split('\n')
    for k, first, end in _md_sections(text):
        if _heading_key(k.lstrip('#')) == want:
            return (target.relative_to(dest_root.resolve()).as_posix(), first, end,
                    _section_text(lines, first, end))
    return None


def _retired_agents_md_plan(dest_root, kind, templates_dir):
    """-> [(key, slug, action, span, own_blocks, where)] for each retired
    template section this repository still carries; see the block above."""
    srcs = agents_md_templates(dest_root, kind)
    path = dest_root / AGENTS_MD
    if not srcs or srcs[0] != _LOADER_TEMPLATE or not path.is_file():
        return []
    try:
        history = json.loads((templates_dir / _AGENTS_MD_HISTORY_NAME)
                             .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        history = {}
    subs = _agents_md_subs(dest_root)
    text = path.read_text(encoding='utf-8')
    lines = text.split('\n')
    found = collections.defaultdict(list)
    for key, first, end in _md_sections(text):
        found[_heading_key(key)].append((first, end))
    addon_dir = _repo_local_practices_dir(dest_root)
    plan = []
    for key, slug in RETIRED_AGENTS_MD_SECTIONS.items():
        versions = [_instantiate(v, subs) for v in history.get(key) or ()]
        versions += list(history.get(key) or ())
        spans = found.get(_heading_key(key)) or []
        if not spans:
            moved = _moved_section(dest_root, key)
            if moved:
                plan.append((key, slug, 'side', None,
                             _own_blocks(moved[1], versions), moved[0]))
            continue
        if len(spans) > 1:
            continue
        span = spans[0]
        moved = _moved_word_for_word(dest_root, _section_text(lines, *span), key)
        # A stub's index lines summarize the moved text; the text itself is
        # what the repository wrote (_moved_word_for_word).
        own = _own_blocks(moved[3] if moved else _section_text(lines, *span),
                          versions)
        if not own:
            action = 'remove'
        elif key in _RETIRED_KEEP_IF_OWN:
            action = 'keep'
        else:
            action = 'addon' if addon_dir is not None else 'own'
        plan.append((key, slug, action, span, own, AGENTS_MD))
    return plan


def _retired_pending(plan, noted=()):
    """True when applying `plan` would change AGENTS.md, or record a
    'keep' note said for the first time (so a run with nothing else to do
    still records it, and the next run is quiet)."""
    return (any(a in ('remove', 'addon') for _k, _s, a, _sp, _o, _w in plan)
            or bool(_retired_keep_unnoted(plan, noted)))


def _report_retired_agents_md(dest_root, plan, applying=False, noted=None):
    """Print what the retirement does or would do; put 'own' and 'side' on
    the Left-for-you list. The 'keep' note is printed only for a section
    not yet in `noted` (default: what ENGINE_MANIFEST.json records), or
    while kept_template_divergences still names it."""
    if noted is None:
        noted = retired_kept_noted(dest_root)
    kept = kept_template_divergences(dest_root)
    for key, slug, action, _span, own, where in plan:
        carrier = (f'the practices its bullets named, and {slug}, do'
                   if key == '## Conventions' else f'practice {slug} does')
        if action == 'remove':
            print(f"RETIRED: {AGENTS_MD} \"{key}\" is template text the "
                  f"template no longer carries -- {carrier}, and loads "
                  f"when it applies. {'Removed' if applying else 'Removed by refresh'}; "
                  f"nothing in it was this repository's own.")
        elif action == 'addon':
            print(f"RETIRED: {AGENTS_MD} \"{key}\" moved upstream into practice "
                  f"{slug}. Its {len(own)} line(s) of this repository's own "
                  f"{'were' if applying else 'are'} moved word for word into "
                  f"a local add-on practice ({_addon_rel(dest_root, slug)}), and the "
                  f"section removed.")
        elif action == 'keep' and (key not in noted
                                   or f'{AGENTS_MD} {key}' in kept):
            print(f"  NOTE: {AGENTS_MD} \"{key}\" holds this repository's own "
                  f"entries, so it stays where it is: practice {slug} reads it "
                  f"there. The template no longer ships it.")
        elif action == 'own':
            print(f"RETIRED: {AGENTS_MD} \"{key}\" moved upstream into practice "
                  f"{slug}, and {len(own)} line(s) of it are this repository's "
                  f"own. No repo-local source is declared to hold an add-on, so "
                  f"it is left in place:")
            for b in own:
                print(f"    own: \"{b if len(b) <= 160 else b[:157] + '...'}\"")
            _left(f'{AGENTS_MD} "{key}"', f'retired upstream into practice {slug}: '
                  f'move its own lines (listed above) into a local add-on '
                  f'practice (adds_to: {slug}), then delete the section')
        elif action == 'side':
            print(f"RETIRED: {AGENTS_MD} \"{key}\" moved upstream into practice "
                  f"{slug}, and this repository carries a copy in {where}, which "
                  f"refresh never edits. {len(own)} line(s) of it are its own:")
            for b in own:
                print(f"    own: \"{b if len(b) <= 160 else b[:157] + '...'}\"")
            _left(f'{where} "{key}"', f'retired upstream into practice {slug}: '
                  f'keep any of its own lines (listed above) as a local add-on '
                  f'practice (adds_to: {slug}), and delete the copy')
        if f'{AGENTS_MD} {key}' in kept:
            print(f"  NOTE: precedent.json's {KEPT_DIVERGENCES_KEY} entry for "
                  f"{AGENTS_MD} {key} decides nothing now: the template no "
                  f"longer has that section. Remove it.")


def _addon_rel(dest_root, slug):
    d = _repo_local_practices_dir(dest_root)
    if d is None:
        return f'{slug}-in-this-repo.md'
    return (d / f'{slug}-in-this-repo.md').relative_to(dest_root.resolve()).as_posix()


def _rebase_links(text, from_dir, to_dir):
    """-> `text` with every relative Markdown link target rewritten from
    `from_dir` (where the text was) to `to_dir` (where it now lives).
    Links with a scheme, an absolute path or only a fragment are left as
    they are. 2026-11-01: a voice repository's retired merge runbook moved
    word for word from AGENTS.md into local/practices/, and all 22 of its
    links, written from the repository root, pointed at nothing there."""
    from_dir, to_dir = pathlib.Path(from_dir), pathlib.Path(to_dir)

    def fix(m):
        label, target = m.group(1), m.group(2)
        if re.match(r'([a-z][a-z0-9+.-]*:|#|/)', target, re.I):
            return m.group(0)
        path, sep, frag = target.partition('#')
        if not path:
            return m.group(0)
        new = pathlib.PurePath(os.path.relpath(
            os.path.normpath(from_dir / path), to_dir)).as_posix()
        if path.endswith('/') and not new.endswith('/'):
            new += '/'
        return f'{label}({new}{sep}{frag})'
    return re.sub(r'(!?\[[^\]]*\])\(([^)\s]+)\)', fix, text)


def _addon_story(key, slug, today):
    """-> the ## Story a written add-on carries: where its lines came from,
    never an incident nobody recorded. 2026-11-01: an add-on with a Rule and
    no Story was refused by cite-the-incident at the Produce's check against
    main, in the first repository the move ran in."""
    when = f' on {today}' if today else ''
    return (f"These lines were this repository's own in its AGENTS.md section "
            f"\"{key.lstrip('# ')}\". When that section moved upstream into "
            f"practice `{slug}`, Update Vendors moved them here{when}, word for "
            f"word, so that nothing of this repository's was lost. No incident "
            f"was recorded with them there; each guards against the failure "
            f"its own words name.")


def _insert_at_end_of_rule(text, body):
    """-> `text` with `body` added as the last paragraphs of its ## Rule,
    ahead of any section after it, so an appended line never lands inside
    the Story."""
    m = re.search(r'^## Rule\n', text, re.M)
    if not m:
        return text.rstrip('\n') + '\n\n' + body + '\n'
    nxt = re.search(r'^## ', text[m.end():], re.M)
    cut = m.end() + nxt.start() if nxt else len(text)
    head, tail = text[:cut].rstrip('\n'), text[cut:]
    return head + '\n\n' + body + '\n' + ('\n' + tail if tail else '')


def _apply_retired_agents_md(dest_root, plan):
    """Write the add-ons and delete the retired sections, bottom-up.
    -> the paths written."""
    rows = [r for r in plan if r[2] in ('remove', 'addon') and r[3]]
    if not rows:
        return []
    path = dest_root / AGENTS_MD
    lines = path.read_text(encoding='utf-8').split('\n')
    written = []
    try:
        import precedent_time
        today = str(precedent_time.today())
    except Exception:                                           # noqa: BLE001
        today = None
    moved_copies = []
    for key, slug, action, (first, end), own, _w in sorted(rows, key=lambda r: -r[3][0]):
        moved = _moved_word_for_word(dest_root, _section_text(lines, first, end), key)
        if moved:
            moved_copies.append(moved)
        if action == 'addon':
            d = _repo_local_practices_dir(dest_root)
            target = d / f'{slug}-in-this-repo.md'
            # The lines were written from AGENTS.md's folder, the repository
            # root, or from the file a stub points at; the add-on sits in the
            # repo-local source's practices/.
            src_dir = (dest_root / moved[0]).parent if moved else dest_root
            body = _rebase_links('\n\n'.join(own), src_dir.resolve(),
                                 target.parent.resolve())
            if target.is_file():
                prior = target.read_text(encoding='utf-8')
                target.write_text(_insert_at_end_of_rule(prior, body),
                                  encoding='utf-8')
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                # record-not-instruction: the record -- an approval line.
                target.write_text(
                    '---\n'
                    f'slug:        {slug}-in-this-repo\n'
                    f'title:       "{slug}, as this repository adds to it"\n'
                    'tier:        on-demand\n'
                    'severity:    default\n'
                    'applies_to:  ["**"]\n'
                    'applies_to_why: "Loads with the practice it adds to."\n'
                    f'occasion:    "whenever {slug} applies here"\n'
                    'gates:       []\n'
                    f'index_clause: "this repository\'s own additions to {slug}"\n'
                    'checked_by:  null\n'
                    'defines:     []\n'
                    'status:      active\n'
                    'in_force_at: null\n'
                    'supersedes:  []\n'
                    'overrides:   null\n'
                    f'adds_to:     {slug}\n'
                    f'added:       {json.dumps(today)}\n'
                    f'approved_by: "Moved word for word by Update Vendors from this '
                    f'repository\'s own lines in AGENTS.md {key.lstrip("# ")}, when that '
                    f'section moved upstream into practice {slug} (Morgan, 2026-10-31, '
                    f'strength: decided)"\n'
                    '---\n## Rule\n' + body + '\n\n## Story\n'
                    + _addon_story(key, slug, today) + '\n', encoding='utf-8')
            written.append(target)
        while end < len(lines) and not lines[end].strip():
            end += 1
        del lines[first:end]
    path.write_text('\n'.join(lines), encoding='utf-8')
    # The full text a stub pointed at is in the add-on now, or was all
    # template text: its copy goes too, bottom-up within each file.
    by_file = collections.defaultdict(list)
    for rel, first, end, _t in moved_copies:
        by_file[rel].append((first, end))
    for rel, spans in by_file.items():
        other = dest_root / rel
        olines = other.read_text(encoding='utf-8').split('\n')
        for first, end in sorted(spans, reverse=True):
            while end < len(olines) and not olines[end].strip():
                end += 1
            del olines[first:end]
        other.write_text('\n'.join(olines).rstrip('\n') + '\n', encoding='utf-8')
        written.append(other)
    return [path] + written


def _agents_md_pending(plan, manifest):
    """True when applying `plan` would change AGENTS.md or the manifest."""
    recorded = manifest.get(AGENTS_MD_SECTIONS_KEY) or {}
    for key, _s, _n, action, _span in plan:
        if action in ('refresh', 'adopt', 'missing'):
            return True
        if action == 'current' and not recorded.get(key):
            return True
        if action == 'absent' and recorded.get(key) is not None:
            return True
    return False


def _md_blocks(section_text):
    """-> [(offset, text)] for each block of a section body: a list item, a
    table row, a fenced block or a paragraph, whitespace-collapsed, `offset`
    its first line's index within the section. HTML comments and the
    heading are skipped: a comment is guidance to whoever fills the
    template in, and a repo deleting it has lost nothing."""
    lines = section_text.split('\n')
    out, cur, start = [], [], 0
    comment = fence = False

    def flush():
        if cur:
            out.append((start, ' '.join(' '.join(cur).split())))
        cur.clear()

    for i, line in enumerate(lines[1:], 1):
        s = line.strip()
        if comment:
            if '-->' in s:
                comment = False
            continue
        if fence:
            cur.append(s)
            if s.startswith('```') or s.startswith('~~~'):
                fence = False
                flush()
            continue
        if s.startswith('<!--'):
            flush()
            comment = '-->' not in s[4:]
            continue
        if s.startswith('```') or s.startswith('~~~'):
            flush()
            start, fence = i, True
            cur.append(s)
            continue
        if not s:
            flush()
            continue
        if s.startswith('|'):
            flush()
            if not re.fullmatch(r'[|:\-\s]+', s):
                out.append((i, s))
            continue
        if _MD_ITEM_RE.match(line) or not cur:
            flush()
            start = i
        cur.append(s)
    flush()
    return out


def _sentences(text):
    """Split whitespace-collapsed text after `.`, `!` or `?` and a space --
    never inside a `code span`, where `--repo .` is not a sentence end."""
    out, cur, code = [], [], False
    for i, ch in enumerate(text):
        cur.append(ch)
        if ch == '`':
            code = not code
        elif ch == ' ' and not code and i and text[i - 1] in '.!?':
            out.append(''.join(cur).strip())
            cur = []
    if ''.join(cur).strip():
        out.append(''.join(cur).strip())
    return out


# A placeholder joined on by ", plus", "and", "or" or a comma is an
# addition the repo may not have: "run bare, plus `<your own audits>`". A
# repo with none to add drops the placeholder and its joining words, and
# until 2026-10-13 that read as a section diverging from the template -- a
# kept entry every consumer without audits of its own needed, and every
# later upstream edit to the section brought back to the person (a
# consuming repository's Update Vendors).
_DROPPABLE_JOIN_RE = re.compile(r'(?:,? (?:plus|and|or)|,) $')


def _wildcard(text):
    """A regex for `text` in which each remaining template placeholder
    matches whatever a repo filled it in with, or nothing at all, joining
    words included, where it is joined on as an addition
    (_DROPPABLE_JOIN_RE) -- or None when the text carries too few words of
    its own to be lacked (_MIN_LITERAL_WORDS)."""
    pieces = _MD_WRAPPED_PLACEHOLDER_RE.split(text)
    if len(re.findall(r'[A-Za-z]{2,}', ' '.join(pieces))) < _MIN_LITERAL_WORDS:
        return None
    out = re.escape(pieces[0])
    for before, after in zip(pieces, pieces[1:]):
        join = _DROPPABLE_JOIN_RE.search(before)
        if join:
            out = out[:len(out) - len(re.escape(join.group(0)))]
            out += f'(?:{re.escape(join.group(0))}.+?)?'
        else:
            out += '.+?'
        out += re.escape(after)
    return re.compile(out)


def missing_markdown_blocks(local_section, template_section):
    """-> [(offset, title, how, absent_sentences)] for each block of
    `template_section` that `local_section` does not carry. Compared on
    whitespace-collapsed text, so rewrapping and local lines added around a
    block never count against it; a placeholder the repo filled in matches
    whatever it was filled with. `how` is 'missing' when not one of the
    block's sentences is there, else how many are absent or changed."""
    have_lines = [ln for ln in local_section.split('\n')[1:]]
    have = ' '.join(' '.join(have_lines).split())
    out = []
    for offset, block in _md_blocks(template_section):
        whole = _wildcard(block)
        if whole is None or whole.search(have):
            continue
        sentences = _sentences(block)
        absent = []
        for s in sentences:
            rx = _wildcard(s)
            if rx is not None and not rx.search(have):
                absent.append(s)
        if not absent:
            # Every sentence is there, just not as one run -- reordered or
            # split by a local line. Nothing to copy in.
            continue
        title = block if len(block) <= 72 else block[:69].rstrip() + '...'
        how = ('missing' if len(absent) == len(sentences)
               else f'{len(absent)} of its {len(sentences)} sentences absent or changed')
        out.append((offset, title, how, absent if absent != sentences else []))
    return out


# A KEPT SECTION IS PINNED TO WHAT IT CARRIES (2026-09-30). The pin was the
# whole template section, so a consumer that recorded "we word this our own
# way" was asked again when upstream reworded a block the section does not
# carry at all: a placeholder rename inside one bullet the report itself
# listed as missing brought a kept section back, and the consumer re-pinned
# by hand for a change that could not touch its decision. Each block the
# section lacks entirely now stands in the pin as one fixed line, so its
# wording drops out and its presence stays in: a block upstream ADDS, which
# the section does not carry yet, still changes the pin and is asked about.
_NOT_CARRIED = '<a block this section does not carry>'


def _carried_sha(section, lacks):
    """The kept-divergence pin for one AGENTS.md section: its heading and
    blocks, each block `lacks` reports wholly missing replaced by
    _NOT_CARRIED. A block partly carried stays in whole."""
    gone = {offset for offset, _t, how, _a in lacks if how == 'missing'}
    parts = [section.split('\n', 1)[0].strip()]
    parts += [_NOT_CARRIED if offset in gone else text
              for offset, text in _md_blocks(section)]
    return _sha_text('\n'.join(parts))


def _repin_kept(dest_root, item, template_sha, carried_sha):
    """A kept AGENTS.md section is pinned two ways: `template_sha256`, the
    template's section alone, and `carried_sha256`, the blocks the section
    carries (_carried_sha). Either still matching keeps the decision; this
    then re-records both against today's text, so the other one follows.

    Until 2026-10-01 there was one pin, and the update offered the carried
    one. It hashes which blocks the CONSUMER'S section lacks, so adding one
    local sentence from a missing block moved it, and removing the sentence
    moved it back, while upstream never changed -- and the report said
    "upstream's section has changed since" (from a consumer's Update
    Vendors). The template pin never moves with local text; the carried pin
    keeps the 2026-09-30 narrowing, so rewording a block the section leaves
    out does not ask again either. An entry with one pin, of either kind,
    is upgraded here the first time it matches."""
    path = dest_root / 'precedent.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        entry = data[KEPT_DIVERGENCES_KEY][item]
    except (OSError, ValueError, KeyError, TypeError):         # noqa: BLE001
        return
    if not isinstance(entry, dict) or not str(entry.get('reason') or '').strip():
        return
    have = {'template_sha256': str(entry.get('template_sha256') or '').strip(),
            'carried_sha256': str(entry.get('carried_sha256') or '').strip()}
    if not _pin_matches(have, template_sha, carried_sha):
        return
    want = {'template_sha256': template_sha, 'carried_sha256': carried_sha}
    if all(have[k] == v for k, v in want.items()):
        return
    entry.update(want)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    print(f"PIN UPDATED: precedent.json's {KEPT_DIVERGENCES_KEY} entry for "
          f"{item} still matches, and now records both the template's text "
          f"and the blocks the section carries, so neither a local edit nor "
          f"a change to a block it leaves out asks again.")


# A link written round the same words, or a code span taken off them, is
# formatting: the words a reader is given did not change.
_MD_LINK_RE = re.compile(r'\[([^\]\n]*)\]\([^)\s]*\)')


def _plain_words(text):
    """`text` as the words it shows a reader: links become their text, code
    spans and bold lose their marks, whitespace collapses."""
    text = _MD_LINK_RE.sub(r'\1', text)
    text = text.replace('`', '').replace('**', '')
    return ' '.join(text.split())


def _pinned_section_text(templates_dir, key, pinned_sha, subs):
    """-> the template's text of section `key` that a kept entry's
    template_sha256 was recorded against, from every version the template
    has carried (_read_agents_md_sources' history); None when no version
    hashes to it."""
    try:
        history = json.loads((templates_dir / _AGENTS_MD_HISTORY_NAME)
                             .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    for raw in history.get(key) or []:
        text = _instantiate(raw, subs)
        if _sha_text(text) == pinned_sha:
            return text
    return None


def _template_change(old, new):
    """-> the lines upstream changed in a section, unified-diff style
    without the file headers."""
    import difflib
    return [l for l in difflib.unified_diff(old.split('\n'), new.split('\n'),
                                            lineterm='', n=0)
            if not l.startswith(('---', '+++'))]


def _repin_after_formatting(dest_root, item, template_sha, carried_sha):
    """Re-record a kept entry against today's template text. Only called
    when upstream's change to the section was formatting alone."""
    path = dest_root / 'precedent.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        entry = data[KEPT_DIVERGENCES_KEY][item]
    except (OSError, ValueError, KeyError, TypeError):         # noqa: BLE001
        return False
    if not isinstance(entry, dict):
        return False
    entry['template_sha256'] = template_sha
    entry['carried_sha256'] = carried_sha
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return True


def _change_already_here(change, local):
    """True when a template change (_template_change) is already in the
    consumer's section: every line upstream added reads, as plain words,
    somewhere in it, and no line upstream took out does (unless the same
    words are part of what it added)."""
    added = [l[1:] for l in change if l.startswith('+') and l[1:].strip()]
    removed = [l[1:] for l in change if l.startswith('-') and l[1:].strip()]
    if not added and not removed:
        return False
    here = _plain_words(local)
    added_words = ' '.join(_plain_words(a) for a in added)
    return (all(_plain_words(a) in here for a in added)
            and not any(_plain_words(r) in here and _plain_words(r) not in added_words
                        for r in removed))


def _hunks(old, new):
    """-> [(i1, i2)]: the line ranges of `old` that changed on the way to
    `new` (difflib opcodes other than 'equal'; i1 == i2 is an insertion
    before line i1), each widened over the blank lines either side of it,
    so where the matcher happens to place an insertion among blank lines
    cannot decide whether it sits beside another change. Lines compare
    exactly, trailing whitespace aside."""
    import difflib
    a = [l.rstrip() for l in old.split('\n')]
    b = [l.rstrip() for l in new.split('\n')]
    out = []
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(
            None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        while i1 > 0 and not a[i1 - 1]:
            i1 -= 1
        while i2 < len(a) and not a[i2]:
            i2 += 1
        out.append((i1, i2))
    return out


def _change_touches_local(old, new, local):
    """True when upstream's change to a kept section could touch what the
    consumer kept differently -- a three-way read with the pinned template
    text `old` as the base: the hunks old -> `new` (upstream's change) and
    the hunks old -> `local` (the consumer's own section).

    They intersect when two hunks' line ranges of `old` overlap OR TOUCH
    (closed ranges, a.i1 <= b.i2 and b.i1 <= a.i2, after _hunks widens each
    over the blank lines around it), so a change to the line or paragraph
    right beside one the consumer changed asks, as a merge would call it a
    conflict. Any doubt answers True: no pinned or local text, or a
    consumer hunk spanning the whole section (nothing lines up). False
    means every line upstream changed is one the consumer carries exactly
    as the pinned template had it, and so are its neighbours."""
    if local is None or old is None:
        return True
    theirs, mine = _hunks(old, new), _hunks(old, local)
    if not theirs:
        return False
    n = len(old.split('\n'))
    if any(i1 == 0 and i2 >= n for i1, i2 in mine):
        return True
    return any(a1 <= b2 and b1 <= a2 for a1, a2 in theirs for b1, b2 in mine)


# The clone a command was run against, as typed, so a hint can name it.
_CLONE_ARG = '../BestPractice'


def _repin_command(item):
    return (f'python3 tools/precedent_vendor_engine.py repin-kept {_CLONE_ARG} '
            f'"{item}" --by-rule --reason "<why this section still differs>"')


def _report_stale_kept(dest_root, templates_dir, key, item, what, section,
                       template_sha, carried_sha, subs, local=None):
    """A section kept on purpose whose template text changed since it was
    recorded: -> True when handled here, False to fall back to the full
    report.

    2026-10-07, a consuming repository's Update Vendors: two kept sections
    came back as long "lacks" lists -- every block each section has always
    left out on purpose -- when upstream's only change to them was file
    names in code spans becoming links. Finding that out took a git diff of
    the template by hand. The question a stale pin asks is "what did
    upstream change?", so that is what is shown: the template's own change
    since the pinned text. When the change is formatting alone, the words
    the decision was made on are the same, so the pin moves by itself."""
    entry = kept_template_divergences(dest_root).get(item) or {}
    old = _pinned_section_text(templates_dir, key, entry.get('template_sha256', ''), subs)
    if old is None:
        return False
    reason = entry.get('reason', '')
    if _plain_words(old) == _plain_words(section):
        if _repin_after_formatting(dest_root, item, template_sha, carried_sha):
            print(f"PIN UPDATED: {item} is kept on purpose (\"{reason}\"), and "
                  f"upstream's only change to {what} since it was recorded is "
                  f"formatting -- links and code spans round the same words -- "
                  f"so the kept entry now records today's text.")
            return True
        return False
    change = _template_change(old, section)
    # 2026-10-07, a consuming repository: upstream changed one phrase in a
    # kept section ("AGENTS.md's" to "this file's"), the section already
    # said "this file's", and the update still stopped for a person. With
    # the change already here there is nothing to decide.
    if local is not None and _change_already_here(change, local):
        if _repin_after_formatting(dest_root, item, template_sha, carried_sha):
            print(f"PIN UPDATED: {item} is kept on purpose (\"{reason}\"), and "
                  f"upstream's change to {what} since it was recorded is "
                  f"already in this repository's section, so the kept entry "
                  f"now records today's text.")
            return True
        return False
    # 2026-10-08, a consuming repository: a template rewording elsewhere in
    # a kept section -- lines the consumer carries exactly as upstream wrote
    # them -- stopped the update for the person's yes to a re-pin, though
    # nothing the consumer kept differently was touched. Read three ways
    # (_change_touches_local); only a change that could touch the kept
    # difference asks. The section itself is never rewritten either way.
    if not _change_touches_local(old, section, local):
        if _repin_after_formatting(dest_root, item, template_sha, carried_sha):
            n = sum(1 for l in change if l[:1] in '+-')
            print(f"PIN UPDATED: {item} is kept on purpose (\"{reason}\"), and "
                  f"upstream's change to {what} since it was recorded "
                  f"({n} line(s)) touches no line this repository's section "
                  f"changes, so the kept entry now records today's text. The "
                  f"section is left as it is; that change is not copied in.")
            return True
        return False
    # 2026-10-08, Morgan (strength: decided): "replace our wording or
    # version with the upstream version when we have it *EXCEPT* in cases
    # where there is a substantive difference, in which case you should ASK
    # THE SESSION USER or use your judgment". Upstream's change reaching the
    # lines this repository kept differently is that case, so the default
    # said here is upstream's section, not a copy-in on top of ours.
    print(f"DIVERGED: {AGENTS_MD} \"{key}\" is kept on purpose (\"{reason}\"), "
          f"and upstream has changed {what} since that was recorded, on or "
          f"beside the lines this repository words its own way. Upstream's "
          f"change, from the recorded text to today's:")
    for line in change[:60]:
        print(f"    {line if len(line) <= 200 else line[:197] + '...'}")
    if len(change) > 60:
        print(f"    ... and {len(change) - 60} more line(s)")
    print(f"    the default is upstream's wording: replace this section with "
          f"{what} and remove its {KEPT_DIVERGENCES_KEY} entry. Keep this "
          f"repository's wording only where it does something different and "
          f"important -- this repository's own names in a placeholder, links "
          f"to its own files, a rule it keeps on purpose, a fix upstream does "
          f"not have yet -- then copy in the rest of upstream's change and re-pin it "
          f"yourself, saying why: {_repin_command(item)}. Only a real close "
          f"call -- local substance that is neither upstream's nor plainly "
          f"this repository's -- goes to the person, with your pick, and is "
          f"re-pinned with --confirmed \"<their words>\" in place of --by-rule.")
    _left(f'{AGENTS_MD} "{key}"', f'kept on purpose, and upstream changed '
          f'{what} where this repository words it differently (listed above) '
          f'-- the default is upstream\'s: replace the section with it and '
          f'remove the {KEPT_DIVERGENCES_KEY} entry. Keep yours only where it '
          f'is this repository\'s own (its names, its files, a rule it keeps '
          f'on purpose); then copy in the rest of upstream\'s change and '
          f're-pin it yourself: {_repin_command(item)}. Ask the person only on '
          f'a real close call, and re-pin with --confirmed "<their words>"')
    return True


# WHAT A SECOND PASS ALREADY ASKED AGAIN, KEPT ACROSS RE-RUNS OF ONE UPDATE
# (2026-10-17, a document project's Update Vendors). A second pass whose
# first pass ran an engine older than the hand-over asks again about every
# section recorded as left out (reask_absent). The first pass runs the
# repository's own committed engine, which an unfinished update has not
# committed yet, so every re-run asked the same sections again and the run
# never reached DONE until the engine was committed mid-update. A section
# asked again once in this update, and still left out on the next run, is
# the person's answer: it is not asked a third time for the same source
# commit. Kept in the git directory, never committed; another source commit
# starts a fresh record.
REASKED_FILE = 'precedent-refresh-reasked.json'


def _reasked_path(dest_root):
    out = _git(dest_root, 'rev-parse', '--git-path', REASKED_FILE)
    if not out:
        return None
    path = pathlib.Path(out)
    return path if path.is_absolute() else pathlib.Path(dest_root) / path


def reasked_sections(dest_root, commit):
    """-> {section key} a second pass of this same update (`commit`)
    already asked about again."""
    path = _reasked_path(dest_root)
    try:
        data = json.loads(path.read_text(encoding='utf-8')) if path else {}
    except (OSError, ValueError):
        return set()
    if not isinstance(data, dict) or data.get('commit') != commit:
        return set()
    return {str(k) for k in data.get('sections') or []}


def record_reasked(dest_root, commit, keys):
    path = _reasked_path(dest_root)
    if not path or not commit:
        return
    keys = set(keys) | reasked_sections(dest_root, commit)
    try:
        path.write_text(json.dumps({'commit': commit, 'sections': sorted(keys)},
                                   indent=1) + '\n', encoding='utf-8')
    except OSError:
        pass


def _report_agents_md(dest_root, templates_dir, plan, reask_absent=False,
                      name_absent=False, commit=None):
    """Print what refresh (or status) found in AGENTS.md's template
    sections, and put what needs a person on the Left-for-you list. Every
    run, the early exit included, for the reason
    _report_diverged_template_instances gives.

    `reask_absent`: report an 'absent' section as 'missing' again. Set in the
    second pass of a self-replacing refresh whose first pass, an engine older
    than 2026-09-28, recorded sections as absent and handed nothing over --
    this pass cannot tell which of them that pass recorded a moment ago, and
    asking once more about a section left out on purpose costs a re-run,
    where staying quiet about one nobody was asked about costs the section.

    `name_absent`: still name a section recorded as left out, in one NOTE.
    Set by `status`, which is asked what the file lacks; refresh leaves it
    unsaid. The person was told once, as MISSING on the Left-for-you list,
    and the record is what that told them; repeating it on every update
    after is noise a session relays (a consuming repository's Update
    Vendors, 2026-10-12: "Once a consumer has recorded the section as left
    out, stop printing it")."""
    if not plan:
        return
    subs = _agents_md_subs(dest_root)
    lines = (dest_root / AGENTS_MD).read_text(encoding='utf-8').split('\n')
    template_text = None
    complete = []
    asked_before = reasked_sections(dest_root, commit) if reask_absent and commit else set()
    asked_now = []
    for key, src_rel, line_no, action, span in plan:
        # This pass judges the section on today's state, so what the first
        # pass of a self-replacing refresh said about it no longer stands:
        # anything still needing the person is put back below, in this
        # pass's words. Only 'absent' keeps the first pass's finding, since
        # that is the one this pass cannot find again (_CARRIED_LEFT).
        # 2026-10-08, a consuming repository's Update Vendors: the second
        # pass re-pinned a kept section ("PIN UPDATED") while the first
        # pass's "lacks N blocks" for the same section was still printed
        # under Left for you; the next run was clean.
        if action != 'absent':
            _CARRIED_LEFT[:] = [(i, w) for i, w in _CARRIED_LEFT
                                if i != f'{AGENTS_MD} "{key}"']
        if action == 'absent' and reask_absent:
            if key in asked_before:
                print(f"  NOTE: {AGENTS_MD} \"{key}\" is recorded as left out, "
                      f"and an earlier run of this same update already asked "
                      f"about it again -- not asked a third time.")
                continue
            print(f"  NOTE: {AGENTS_MD} \"{key}\" is recorded as left out, but "
                  f"possibly only by the first pass of this refresh, whose "
                  f"older engine did not hand its list over -- asking again.")
            asked_now.append(key)
            action = 'missing'
        if action == 'missing':
            print(f"MISSING: {AGENTS_MD} has no \"{key}\" section; upstream's "
                  f"{src_rel}:{line_no} has one. Not written in: where it goes "
                  f"in this file is a judgment. It is recorded as left out, so "
                  f"the next refresh does not raise it again; `status` still "
                  f"names it.")
            _left(f'{AGENTS_MD} "{key}"', f'the template has this section and '
                  f'this file does not -- copy it in from {src_rel}:{line_no} '
                  f'if it applies here, or leave it out on purpose '
                  f'(vendor-update-runbook step 10(d))')
            continue
        if action == 'absent':
            if name_absent:
                print(f"  NOTE: {AGENTS_MD} has no \"{key}\" section "
                      f"({src_rel}:{line_no}) -- recorded as left out on "
                      f"purpose, so refresh does not raise it.")
            continue
        moved = _MOVED_SECTIONS.get(key) if action == 'moved' else None
        if action != 'diverged' and moved is None:
            continue
        if span is None and moved is None:
            print(f"DIVERGED: {AGENTS_MD} has \"{key}\" more than once, so "
                  f"refresh cannot tell which is the template's and leaves "
                  f"both alone. Merge them into one.")
            _left(f'{AGENTS_MD} "{key}"', 'appears more than once -- merge '
                  'them, then refresh again')
            continue
        if template_text is None:
            template_text = _template_sections(
                (templates_dir / src_rel).read_text(encoding='utf-8'))
        t_line, raw = template_text[key]
        # Text moved out of AGENTS.md is compared wherever it now lives
        # (2026-10-31): until then a section a reduction pass moved to a
        # side file was recorded as left out and never compared again.
        local_text = moved[1] if moved else _section_text(lines, *span)
        lacks = missing_markdown_blocks(local_text, _instantiate(raw, subs))
        if not lacks:
            if moved:
                print(f"  NOTE: {AGENTS_MD} \"{key}\" lives in {moved[0]} now, "
                      f"and carries every block of the template's -- compared "
                      f"there.")
            else:
                complete.append(key)
            continue
        if moved:
            print(f"MOVED: {AGENTS_MD} \"{key}\" lives in {moved[0]} now, and is "
                  f"compared there.")
        item = f'{AGENTS_MD} {key}'
        what = f'{src_rel} section "{key}"'
        section = _instantiate(raw, subs)
        template_sha = _sha_text(section)
        carried_sha = _carried_sha(section, lacks)
        _repin_kept(dest_root, item, template_sha, carried_sha)
        titles = [t for _o, t, _h, _a in lacks]
        verdict = _kept_divergence(dest_root, item, template_sha, carried_sha,
                                   titles, local_text)[0]
        if verdict == 'kept':
            _report_kept(dest_root, item, what, template_sha, carried_sha,
                         titles, local_text)
            continue
        if verdict == 'stale' and _report_stale_kept(
                dest_root, templates_dir, key, item, what, section,
                template_sha, carried_sha, subs,
                local=_section_text(lines, *span)):
            continue
        where = f'in {moved[0]}' if moved else f'line {span[0] + 1}'
        print(f"DIVERGED: {AGENTS_MD} \"{key}\" ({where}) has "
              f"{_local_edits()}, so refresh leaves it alone (it never overwrites a line "
              f"of it, --force included). It lacks {len(lacks)} block(s) the "
              f"current template's section carries:")
        for offset, title, how, absent in lacks:
            print(f"    {src_rel}:{t_line + offset} \"{title}\" -- {how}")
            for s in absent:
                print(f"        lacks: \"{s if len(s) <= 160 else s[:157] + '...'}\"")
        _report_kept(dest_root, item, what, template_sha, carried_sha,
                     titles, local_text)
        _left(f'{AGENTS_MD} "{key}"', f'diverged from {src_rel} and lacks '
              f'{len(lacks)} of its blocks (listed above) -- copy each in by '
              f'hand, keeping this repo\'s own text, or record it as kept on '
              f'purpose (vendor-update-runbook step 10(d))')
    if asked_now:
        record_reasked(dest_root, commit, asked_now)
    if complete:
        print(f"DIVERGED, nothing to copy in: {AGENTS_MD} "
              f"{', '.join(repr(k) for k in complete)} carr"
              f"{'ies' if len(complete) == 1 else 'y'} {_local_edits()} and every "
              f"block of the template's version -- left as they are.")
        # A kept entry for a section that lacks nothing decides nothing, and
        # its reason goes on describing a difference that is gone.
        kept = kept_template_divergences(dest_root)
        for key in complete:
            if f'{AGENTS_MD} {key}' in kept:
                print(f"  NOTE: precedent.json's {KEPT_DIVERGENCES_KEY} entry "
                      f"for {AGENTS_MD} {key} is no longer needed: the "
                      f"section carries every block of the template's. "
                      f"Remove it.")


def _refresh_agents_md(dest_root, templates_dir, manifest, plan):
    """Apply `plan`: rewrite each 'refresh'/'adopt' section to the current
    template, bottom-up so earlier spans stay valid, and read-modify-write
    ENGINE_MANIFEST.json's AGENTS_MD_SECTIONS_KEY -- after
    _write_engine_files, like _refresh_template_instances, and for the
    same reason a diverged section keeps whatever was recorded for it.

    Returns the section keys rewritten. With no plan (no AGENTS.md, or a
    ref whose template is gone) what was recorded is carried over as it
    was: _write_engine_files has just dropped it, and a baseline lost is
    an unedited section the next refresh can only judge from history."""
    recorded = dict(manifest.get(AGENTS_MD_SECTIONS_KEY) or {})
    rewritten = []
    if plan:
        rewritten = _apply_agents_md_plan(dest_root, templates_dir, plan, recorded)
    if not plan and not recorded:
        return []
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    live = json.loads(manifest_path.read_text(encoding='utf-8'))
    live[AGENTS_MD_SECTIONS_KEY] = recorded
    manifest_path.write_text(json.dumps(live, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return rewritten


def _apply_agents_md_plan(dest_root, templates_dir, plan, recorded):
    """_refresh_agents_md's write to AGENTS.md itself; updates `recorded`
    in place and returns the section keys rewritten, in file order."""
    subs = _agents_md_subs(dest_root)
    path = dest_root / AGENTS_MD
    lines = path.read_text(encoding='utf-8').split('\n')
    template = _template_sections(
        (templates_dir / plan[0][1]).read_text(encoding='utf-8'))
    rewritten = []
    for key, _src, _n, action, span in sorted(
            plan, key=lambda p: p[4][0] if p[4] else -1, reverse=True):
        new = _instantiate(template[key][1], subs)
        if span:
            # The repo's own heading line stays: only its case can differ
            # from the template's (see _heading_key), and that difference is
            # the repo following headline-capitalization, not drift.
            head, sep, body = new.partition('\n')
            new = lines[span[0]].rstrip() + sep + body
        if action in ('refresh', 'adopt'):
            lines[span[0]:span[1]] = new.split('\n')
            rewritten.append(key)
        if action in ('refresh', 'adopt'):
            recorded[key] = _sha_text(new)
        elif action == 'current':
            recorded[key] = _sha_text(_section_text(lines, *span))
        elif action in ('missing', 'absent'):
            recorded[key] = None
    if rewritten:
        path.write_text('\n'.join(lines), encoding='utf-8')
    return list(reversed(rewritten))


def agents_md_recorded(dest_root):
    """-> the AGENTS.md section record ENGINE_MANIFEST.json holds now, as a
    dict (empty when there is none). Read before a refresh, it says which
    sections were already left out on purpose and which the refresh is
    about to report as missing for the first time."""
    try:
        manifest = json.loads((dest_root / 'tools' / MANIFEST_NAME)
                              .read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return dict(manifest.get(AGENTS_MD_SECTIONS_KEY) or {})


def record_agents_md_sections(dest_root, kind, source_root):
    """Record a baseline for each AGENTS.md section an installer just wrote
    from the template -- called by precedent_install.py after seed(), as
    record_template_instances is. A section that already differs (an
    AGENTS.md kept from before the install) is left unrecorded, for the next
    refresh to judge from history."""
    manifest_path = dest_root / 'tools' / MANIFEST_NAME
    srcs = agents_md_templates(dest_root, kind)
    if not srcs or not manifest_path.is_file() \
            or not (source_root / srcs[0]).is_file() \
            or not (dest_root / AGENTS_MD).is_file():
        return []
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    recorded = dict(manifest.get(AGENTS_MD_SECTIONS_KEY) or {})
    subs = _agents_md_subs(dest_root)
    template = _template_sections((source_root / srcs[0]).read_text(encoding='utf-8'))
    local = (dest_root / AGENTS_MD).read_text(encoding='utf-8')
    lines = local.split('\n')
    for key, first, end in _md_sections(local):
        if key in template and _section_text(lines, first, end) == \
                _instantiate(template[key][1], subs):
            recorded[key] = _sha_text(_section_text(lines, first, end))
    manifest[AGENTS_MD_SECTIONS_KEY] = recorded
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return [manifest_path]


# --- A renamed branch, still named in a repo's own text --------------------
# 525e90a (2026-09-25) renamed precedent-beta-v01 to staging. The engine's
# own pin moved with the refresh that carried it; the text a repo wrote
# itself did not: a real consumer measured that day named the old branch on
# six lines of AGENTS.md and three of tools/bootstrap.sh, in links, in a
# `git clone --branch` line and in a session-start warning.
#
# TWO WAYS THAT TEXT COULD CATCH UP, and why this is the second. (1) Keep
# the old name as an alias until consumers catch up. It already is one --
# every Promote fast-forwards precedent-beta-v01 to staging -- and that is
# what keeps the stale lines working today. But an alias alone never tells
# anyone the text is stale, so "until consumers catch up" has no event to
# end on, and the alias has to live forever. (2) Report every mention, on
# every refresh and status. That is the half that actually reaches the
# text, and it gives the alias its retirement condition: it goes once no
# consumer's refresh reports one. So both, with the report as the
# mechanism and the alias as the bridge.
#
# What is left out: a line inside the generated block (the next sync
# rewrites it from the catalogue; a hand edit there is refused), and a line
# that also names the new branch, which is recording the rename rather than
# using the old name ("`staging` (named `precedent-beta-v01` until ...)").
#
# The generated block is only cleared by a sync if the catalogue itself is
# clean, and on 2026-09-26 it was not: a shared set's name-the-branch
# index_clause named precedent-beta-v01, so every sync wrote it back into
# the same consumer. precedent_check's retired-branch-name-ships reads this
# table and reports that text in the set that publishes it, which is the
# only place it can be fixed.
RETIRED_BRANCH_NAMES = {
    # old name: (new name, date renamed)
    'precedent-beta-v01': ('staging', '2026-09-25'),
}
# A renamed name PREFIX, matched where a name starts rather than as a whole
# word: the precedent-team-* practice sets became precedent-shared-* on
# 2026-09-18. The update repoints precedent.json itself
# (precedent_update.renamed_sources_step); the text a repo wrote naming the
# old sets is reported here with the branch names.
RETIRED_NAME_PREFIXES = {
    # old prefix: (new prefix, date renamed)
    'precedent-team-': ('precedent-shared-', '2026-09-18'),
}
# MAP.md and GLOSSARY.md are a consumer's own index and word list, and name
# branches and sets as readily as AGENTS.md does. A copy that is generated
# whole (a practice set's, headed "<!-- GENERATED by") is skipped: its text
# comes from the catalogue, and a hand edit there is discarded.
RETIRED_NAME_FILES = ('AGENTS.md', 'CLAUDE.md', 'tools/bootstrap.sh',
                      'MAP.md', 'GLOSSARY.md')


def retired_branch_mentions(dest_root):
    """-> [(rel, line_no, old, new)] for each line of RETIRED_NAME_FILES
    that names a retired branch or a name under a retired prefix -- see the
    block comments above for what is left out."""
    out = []
    names = [(rf'(?<![\w-]){re.escape(old)}(?![\w-])',
              rf'(?<![\w-]){re.escape(new)}(?![\w-])', old, new)
             for old, (new, _d) in RETIRED_BRANCH_NAMES.items()]
    names += [(rf'(?<![\w-]){re.escape(old)}(?=\w)',
               rf'(?<![\w-]){re.escape(new)}(?=\w)', old, new)
              for old, (new, _d) in RETIRED_NAME_PREFIXES.items()]
    for rel in RETIRED_NAME_FILES:
        path = dest_root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        if text.startswith('<!-- GENERATED by'):
            continue
        # Imported here, not at the top: this file is the one that brings
        # generated_blocks.py into a repo, so it must still load in a repo
        # whose engine predates it.
        sys.path.insert(0, str(ENGINE_DIR))
        import generated_blocks
        lines = text.splitlines()
        hidden = generated_blocks.mask(lines)
        for block in _prose_blocks(lines):
            joined = '\n'.join(lines[i] for i in block)
            starts, at = [], 0
            for i in block:
                starts.append(at)
                at += len(lines[i]) + 1
            for old_re, new_re, old, new in names:
                for m in re.finditer(old_re, joined):
                    k = max(j for j, st in enumerate(starts) if st <= m.start())
                    n = block[k]
                    if hidden[n]:
                        continue
                    said = _sentence_at(joined, m.start())
                    if re.search(new_re, said) or _HISTORY_WORDS.search(said):
                        continue
                    if (rel, n + 1, old, new) not in out:
                        out.append((rel, n + 1, old, new))
    return out


# A MENTION IS JUDGED WITH ITS SENTENCE (2026-09-30). The check exempted a
# line only when the new name was on that same line, so history that
# wrapped -- "pinned to `precedent-beta-v01`, since renamed" with
# "`staging`" on the next line -- was flagged, and a consumer reworded its
# AGENTS.md to stop naming the old branch at all. So each mention is read
# in its sentence, which may wrap; a list item and a table row each stand
# alone. A sentence is history when it names the new name, or says so:
# renamed, formerly, or a status like deduplicated or retired (a set's
# MAP.md lists its withdrawn practices in rows that way).
_HISTORY_WORDS = re.compile(
    r'\b(?:since renamed|renamed|formerly|previously called|old name|'
    r'retired|deduplicated|withdrawn|superseded)\b', re.I)
_ITEM_START = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s|^\s*#|^\s*\|')


def _prose_blocks(lines):
    """-> [[line index, ...]]: runs of non-blank lines, where a list item,
    a heading or a table row starts a block of its own."""
    blocks, cur = [], []
    for i, line in enumerate(lines):
        if not line.strip():
            if cur:
                blocks.append(cur)
            cur = []
            continue
        if cur and (_ITEM_START.match(line) or lines[cur[-1]].lstrip().startswith('|')):
            blocks.append(cur)
            cur = []
        cur.append(i)
    if cur:
        blocks.append(cur)
    return blocks


def _sentence_at(text, pos):
    """The sentence of `text` around position `pos`."""
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s|$)', text)]
    before = max([e for e in ends if e <= pos], default=0)
    after = min([e for e in ends if e > pos], default=len(text))
    return text[before:after]


def _report_retired_branch_names(dest_root):
    hits = retired_branch_mentions(dest_root)
    by_old = collections.defaultdict(list)
    for rel, n, old, new in hits:
        by_old[(old, new)].append(f'{rel}:{n}')
    for (old, new), where in by_old.items():
        branch = old in RETIRED_BRANCH_NAMES
        date = (RETIRED_BRANCH_NAMES if branch else RETIRED_NAME_PREFIXES)[old][1]
        print(f"RETIRED {'BRANCH ' if branch else ''}NAME: {len(where)} line(s) "
              f"of this repo's own text still name {old}"
              f"{'' if branch else '*'}, renamed {new}{'' if branch else '*'} "
              f"on {date}: {', '.join(where)}. "
              + ("The old name still works for now -- upstream keeps it as an "
                 "alias until no refresh reports a mention -- so change each to "
                 f"{new} rather than waiting for it to break." if branch else
                 f"Change each to the {new}* name."))
        _left(f'{len(where)} mention(s) of {old}',
              f'renamed {new} on {date} -- change each line listed above '
              f'(vendor-update-runbook step 10(d))')
    return hits


def _git(cwd, *args):
    """Run git and return stdout, DISCARDING the exit code.

    Only for commands whose failure is genuinely acceptable, and then only
    where the discard is commented at the call site. Never for resolving a
    ref: `git rev-parse <missing-ref>` fails AND prints the ref name, so this
    returns a truthy non-commit -- use _rev() instead. Never to decide whether
    something worked: a failure here is indistinguishable from success with no
    output. `fresh()` below is the model for a command that may legitimately
    fail -- it checks returncode and says "COULD NOT VERIFY" rather than
    letting silence read as confirmation."""
    return subprocess.run(['git', '-C', str(cwd)] + list(args),
                          capture_output=True, text=True).stdout.strip()


def tracking_refspec(branch):
    """The refspec that fetches `branch` INTO origin/<branch>, whatever the
    clone's configured refspec says. A single-branch clone's covers only the
    branch it was cloned at, so `fetch origin main` there updates FETCH_HEAD
    and nothing a later `origin/main` lookup can find."""
    return f'+refs/heads/{branch}:refs/remotes/origin/{branch}'


def _read_blobs(repo_dir, specs):
    """-> {spec: bytes or None} for each 'REV:PATH' in `specs`, read through
    one `git cat-file --batch` process; None where git has no such blob.

    WHY (2026-10-29). Walking a template's history ran one `git show` per
    past version: about 440 processes in one Update Vendors seed, the
    largest share of an Update Vendors test's 4,710 git calls."""
    specs = list(dict.fromkeys(specs))
    if not specs:
        return {}
    if any('\n' in s for s in specs):
        raise ValueError('a REV:PATH spec holds a newline')
    r = subprocess.run(['git', '-C', str(repo_dir), 'cat-file', '--batch'],
                       input=''.join(s + '\n' for s in specs).encode('utf-8'),
                       capture_output=True)
    out, data, i = {}, r.stdout, 0
    for spec in specs:
        nl = data.find(b'\n', i)
        if r.returncode != 0 or nl < 0:
            out[spec] = None
            continue
        head = data[i:nl].split()
        i = nl + 1
        if len(head) == 3 and head[1] in (b'blob', b'commit', b'tree', b'tag') \
                and head[2].isdigit():
            size = int(head[2])
            out[spec] = data[i:i + size] if head[1] == b'blob' else None
            i += size + 1
        else:
            out[spec] = None     # "<spec> missing" or "ambiguous"
    return out


def _git_read(cwd, *args):
    """Run git and return (ok, stdout) so a caller can tell empty output apart
    from a failed command."""
    r = subprocess.run(['git', '-C', str(cwd)] + list(args),
                       capture_output=True, text=True)
    return r.returncode == 0, r.stdout


# Clones whose history could not be completed in this run, by path.
_HISTORY_CUT = set()


def _history_is_whole(clone, commit):
    """Whether `clone` holds every ancestor of `commit`. Asked of the commit,
    not of --is-shallow-repository: .git/shallow can go on naming commits of
    deleted branches after every live branch is whole (gotchas/
    gotcha-2026-09-28-stale-shallow-entries-for-deleted-branches-survive-unshallow.md)."""
    ok, name = _git_read(clone, 'rev-parse', '--git-path', 'shallow')
    if not ok:
        return False
    try:
        cut = set((pathlib.Path(clone) / name.strip()).read_text().split())
    except FileNotFoundError:
        return True
    except OSError:
        return False
    ok, shas = _git_read(clone, 'rev-list', commit)
    return ok and cut.isdisjoint(shas.split())


def complete_history(clone, commit):
    """-> True when `clone` holds the whole history of `commit`, fetching it
    first if it does not; False, said once, when it cannot be had.

    WHY (2026-12-25). "Unedited" is decided here by finding a file among the
    past versions of its template in the source clone's history. Cloud
    sessions clone BestPractice with --depth 1, where only the newest version
    is visible, so a consumer's untouched hook was reported as edited by hand
    and left on the old version. Every reader of template history asks this
    first, and says it could not tell when the answer is False
    (practice: check-says-what-it-could-not-read)."""
    if _history_is_whole(clone, commit):
        return True
    key = str(pathlib.Path(clone).resolve())
    if key in _HISTORY_CUT:
        return False
    try:
        import precedent_clone_lock
        lock = precedent_clone_lock.held(clone)
    except ImportError:             # an older vendored set without the lock
        lock = contextlib.nullcontext()
    try:
        with lock:
            # By commit first: a single-branch clone's own refspec may not
            # cover the branch `commit` is on. Then as configured, for a
            # remote that will not serve a bare commit; then bounded, for a
            # git policy hook that refuses --unshallow.
            for args in (('--unshallow', 'origin', commit),
                         ('--unshallow', 'origin'),
                         ('--depth=100000', 'origin', commit)):
                if _history_is_whole(clone, commit):
                    break
                subprocess.run(['git', '-C', str(clone), 'fetch', '--quiet',
                                *args], capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError):    # TimeoutError is an OSError
        pass
    if _history_is_whole(clone, commit):
        return True
    _HISTORY_CUT.add(key)
    print(f"NOTICE: precedent_vendor_engine: {clone} holds only part of "
          f"BestPractice's history and the rest could not be fetched, so a "
          f"file that matches no version seen here may be an old copy nobody "
          f"edited. `git -C {clone} fetch --unshallow origin`, then run this "
          f"again.")
    return False


def _local_edits():
    """What a file matching no past version of its template is said to have:
    local edits, or only maybe, when part of the history was out of reach."""
    return ('local edits, or is an old copy nobody edited (could not tell: '
            'part of the history is missing)' if _HISTORY_CUT else 'local edits')


def _rev(repo_dir, ref):
    """Resolve `ref` to a commit, or '' if it does not exist.

    `--verify --quiet` matters: plain `git rev-parse <missing-ref>` exits
    non-zero but ECHOES THE REF NAME on stdout, and _git() below returns
    stdout while discarding the exit code. A caller doing
    `_git(..., 'rev-parse', ref) or <fallback>` therefore gets the truthy
    string 'origin/precedent-beta-v01' instead of falling back, and carries
    that non-commit forward as if it were a hash. Caught in CI (2026-09-06):
    a clone whose origin lacked SOURCE_BRANCH failed downstream with
    "precedent-beta-v01 @ origin/prece has no tools/build_views.py" -- the
    12-char truncation of the ref name being printed where a commit belonged.
    """
    r = subprocess.run(['git', '-C', str(repo_dir), 'rev-parse', '--verify',
                        '--quiet', ref], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ''


def _blob_exists(repo_dir, commit, rel):
    """Does `rel` exist at `commit` in `repo_dir`? Used by seed() to tell
    "this engine file is new and not committed yet" from "this checkout is
    broken", which are the same `git show` failure otherwise."""
    r = subprocess.run(['git', '-C', str(repo_dir), 'cat-file', '-e',
                        f'{commit}:{rel}'], capture_output=True)
    return r.returncode == 0


def _head_commit(repo_dir):
    # _rev, not _git: a failed `rev-parse HEAD` prints 'HEAD' back, which is
    # truthy, so seed()'s `_head_commit(ROOT) or 'unknown'` silently recorded
    # source_commit: "HEAD" in ENGINE_MANIFEST.json instead of 'unknown' --
    # and every later status()/refresh() then compared a real hash against the
    # string "HEAD" and reported upstream as moved, forever.
    return _rev(repo_dir, 'HEAD')


def _seed_write(dest_tools, engine_dir, stamp, kind, hooks_dir=None,
                seeded_from=None):
    """_write_engine_files, plus the cleanup seed never did, plus the hook
    scripts when `hooks_dir` is given -- seed()'s two branches source hooks
    from different places (the working tree vs. an extracted commit), so the
    directory is resolved by the caller rather than derived from `engine_dir`
    here.

    RESEEDING IS THE DOCUMENTED RECOVERY from a bricked refresh -- a
    consumer whose vendored copy predates the removed-file fix cannot
    refresh at all, and reseeding from BestPractice's own checkout is the
    only way forward. So reseed is exactly the path a repo takes when
    upstream has RENAMED an engine file, and it was the one path that never
    removed the old name: seed wrote the new set and a manifest that no
    longer mentions the old file, leaving it on disk with nothing tracking
    it. Measured 2026-09-08 recovering three real practice sets from the
    `precedent_retire_path.py` -> `precedent_decommission.py` rename: all
    three came out of the documented recovery carrying the dead file.

    It compounded with refresh's early exit (see refresh()): once the
    manifest commit matched, nothing ran the cleanup again, so the orphan
    was permanent. Cleaning here is the half that belongs to seed -- the
    previous manifest is read BEFORE the write, because the write replaces
    it with one that no longer remembers the dropped name."""
    # Read the manifest DIRECTLY, not through _load_manifest: that helper
    # sys.exit()s when there is none, which is right for status/refresh
    # (they have nothing to work from) and fatally wrong here -- seeding a
    # repo that has never been vendored is seed's whole primary case, and
    # routing it through _load_manifest killed it outright. Caught by
    # verify_harness's own consumer-seed check on the first full run after
    # the change; a seed into a fresh directory is the one path the
    # narrower fixtures here never exercised.
    path = dest_tools / MANIFEST_NAME
    previous = None
    if path.is_file():
        try:
            previous = json.loads(path.read_text(encoding='utf-8'))
        except (ValueError, OSError):
            # An unreadable manifest is not a reason to refuse to seed --
            # seeding is what repairs it. Nothing to clean up from, so say
            # so rather than guessing at a file list (practice:
            # fail-gracefully).
            print(f"WARN: precedent_vendor_engine seed: {path} could not be "
                  f"read, so files dropped from this kind since the last "
                  f"vendoring cannot be identified and are left in place.",
                  file=sys.stderr)
    written = _write_engine_files(dest_tools, engine_dir, stamp, kind,
                                  seeded_from=seeded_from)
    if previous:
        _remove_dropped_engine_files(dest_tools, previous, kind)
    if hooks_dir is not None:
        written += _write_hook_files(dest_tools.parent, hooks_dir,
                                     previous=previous)
    return written


def off_source_branch(repo_dir, commit):
    """-> what `repo_dir` is on (a branch name, or 'a detached HEAD') when
    SOURCE_BRANCH, as this checkout knows it, does not contain `commit`;
    None when it does, or when that cannot be told (no SOURCE_BRANCH ref,
    or no commit).

    2026-10-02: a practice set was created from a working branch, and its
    manifest said source_branch "main" over a commit main did not have.
    Nothing could tell, so every session start "refreshed" it backwards
    (practice: generated-artifact-provenance)."""
    tip = _rev(repo_dir, f'origin/{SOURCE_BRANCH}') or _rev(repo_dir, SOURCE_BRANCH)
    if not tip or not commit or commit == 'unknown':
        return None
    if not engine_is_ahead(repo_dir, commit, tip):
        return None
    r = subprocess.run(['git', '-C', str(repo_dir), 'symbolic-ref', '--short',
                        '-q', 'HEAD'], capture_output=True, text=True)
    return r.stdout.strip() or 'a detached HEAD'


def from_ref_off_branch(clone, commit):
    """-> what the manifest's seeded_from_branch says for a refresh
    --from-ref of `commit` that FOLLOWED_BRANCH, as `clone` knows it, does
    not contain; None when it does, or when that cannot be told.

    WHY (2026-10-17, a practice set). A refresh --from-ref of a BestPractice
    feature-branch commit recorded source_branch main over a commit main did
    not have -- the same false provenance off_source_branch already stops at
    seed (practice: generated-artifact-provenance)."""
    tip = _rev(clone, f'origin/{FOLLOWED_BRANCH}') or _rev(clone, FOLLOWED_BRANCH)
    if not tip or not commit or commit == 'unknown':
        return None
    if not engine_is_ahead(clone, commit, tip):
        return None
    return f'--from-ref {commit[:12]}, a commit {FOLLOWED_BRANCH} lacks'


def seed_off_main_allowed():
    """The test harness seeds from the commit under test by the dozen, which
    is the on-purpose case, so it sets PRECEDENT_SEED_OFF_MAIN=1 once
    rather than passing --off-main at every fixture (the same pattern as
    PRECEDENT_ALLOW_ANY_AUTHOR). Nothing outside the harness sets it."""
    return os.environ.get('PRECEDENT_SEED_OFF_MAIN') == '1'


def off_main_refusal(where, commit):
    """The one sentence seed and the bootstrap refuse with."""
    return (f"this BestPractice checkout is on {where} at {commit[:12]}, which "
            f"{SOURCE_BRANCH} does not contain, so the engine it would copy is "
            f"one {SOURCE_BRANCH} has never had. Every refresh leaves such a "
            f"repo as it is until that work reaches {SOURCE_BRANCH}, and if it "
            f"never does, nothing brings it current. Copy from {SOURCE_BRANCH} "
            f"(`git switch {SOURCE_BRANCH} && git pull`), or pass --off-main to "
            f"do this on purpose: the manifest then records {where} as "
            f"seeded_from_branch.")


def seed(dest, kind=DEFAULT_KIND, off_main=False):
    """Run from BestPractice's own checkout: dest is a NEW source-set or
    consumer repo's root (tools/precedent_bootstrap_source.py's own --dest,
    for kind='source' only -- a consumer has no bootstrap tool of its own,
    it is vendored directly into an existing repo, per INSTALL.md). No clone
    needed -- the source IS this checkout.

    kind defaults to 'source' so every existing caller (precedent_bootstrap_
    source.py calls `seed(dest)` with no kind argument at all) keeps getting
    exactly the file set it always has -- this default is what makes the
    consumer kind purely additive rather than a breaking change to the
    source-repo case."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)}, got {kind!r}")
    dest = pathlib.Path(dest).resolve()
    commit = _head_commit(ROOT) or 'unknown'
    # Refused before anything is written, never recorded as main: see
    # off_source_branch(). With off_main, the record names the real branch.
    seeded_from = off_source_branch(ROOT, commit)
    if seeded_from and not (off_main or seed_off_main_allowed()):
        sys.exit(f"precedent_vendor_engine seed REFUSED: "
                 f"{off_main_refusal(seeded_from, commit)}")
    # From the COMMIT, not the working tree. This used to copy whatever
    # was on disk in ENGINE_DIR while stamping HEAD's hash into
    # ENGINE_MANIFEST.json, so seeding from a checkout with any
    # uncommitted engine change wrote a manifest that named a commit the
    # vendored bytes did not come from. `status` and `refresh` in the
    # adopter's repo then compared those bytes against that commit's real
    # content and reported drift forever, with nothing in the adopter's
    # repo to explain it -- the provenance record silently made false,
    # which is the one thing a provenance record must not do (practice:
    # generated-artifact-provenance). An uncommitted change is also not
    # something an adopter should be shipped: it is, by definition, not
    # yet part of the engine.
    wanted = KINDS[kind] + ['routing_scope.json']
    missing_at_head = [n for n in wanted
                       if commit != 'unknown'
                       and not _blob_exists(ROOT, commit, f'tools/{n}')]
    if commit == 'unknown' or missing_at_head:
        # Either there is no commit to read from (an unborn HEAD, or not a
        # git checkout), or a file this kind needs does not exist at HEAD
        # yet -- the ordinary state while an engine file is being ADDED.
        # Vendor the working tree, and mark the recorded commit `+dirty` so
        # the manifest never claims bytes came from a commit they did not:
        # status() and refresh() both compare against source_commit, and a
        # `+dirty` value can never equal a real hash, so they correctly
        # report the copy as not-current until a clean re-seed.
        if missing_at_head:
            print(f"precedent_vendor_engine seed: NOTE -- "
                  f"{', '.join(missing_at_head)} is not in {commit[:12]} yet, "
                  f"so this seeds from the WORKING TREE and records "
                  f"{commit[:12]}+dirty. Commit and re-seed for a clean "
                  f"provenance record.", file=sys.stderr)
        stamp = commit if commit == 'unknown' else f'{commit}+dirty'
        return _seed_write(dest / 'tools', ENGINE_DIR, stamp, kind,
                           hooks_dir=ROOT / HOOK_SOURCE_DIR,
                           seeded_from=seeded_from)
    _c, engine_dir = _source_tools_at(ROOT, kind=kind, ref=commit, fetch=False)
    try:
        dirty = [n for n in wanted
                 if (ENGINE_DIR / n).is_file()
                 and (ENGINE_DIR / n).read_bytes() != (engine_dir / n).read_bytes()]
        if dirty:
            print(f"precedent_vendor_engine seed: NOTE -- vendoring "
                  f"{commit[:12]}, not this working tree. Uncommitted "
                  f"changes to {', '.join(dirty)} are NOT in what was "
                  f"written; commit them and re-run to ship them.",
                  file=sys.stderr)
        return _seed_write(dest / 'tools', engine_dir, commit, kind,
                           hooks_dir=engine_dir / 'hooks',
                           seeded_from=seeded_from)
    finally:
        shutil.rmtree(engine_dir, ignore_errors=True)


def _load_manifest(dest_tools):
    path = dest_tools / MANIFEST_NAME
    if not path.is_file():
        sys.exit(f"precedent_vendor_engine FAIL: {path} does not exist -- this repo has "
                 f"no vendored engine yet (run `seed`, or bootstrap a fresh set instead "
                 f"of migrating this one by hand)")
    return json.loads(path.read_text(encoding='utf-8'))


def _local_drift(dest_tools, manifest):
    """Files whose on-disk sha256 no longer matches what the manifest
    recorded -- a hand-edit since the last seed/refresh."""
    drifted = []
    for name, recorded_hash in manifest.get('sha256', {}).items():
        path = dest_tools / name
        if not path.is_file():
            drifted.append((name, 'missing'))
            continue
        actual = _sha256(path)
        if actual != recorded_hash:
            drifted.append((name, 'hand-edited (sha256 differs from manifest)'))
    return drifted


def _retired_engine_files_present(dest_tools):
    """-> [(name, why)] for tombstoned engine files still sitting on disk.

    REPORTS, never deletes on its own. A tombstoned file that the manifest
    still records is removed by _remove_dropped_engine_files, which can
    check the hash first. One the manifest has already forgotten cannot be
    verified as untouched, and `decommission-deletes-files` is explicit that
    a deletion is audited rather than taken on a hunch -- so this says
    exactly what the file is and why it should go, and leaves the deleting
    to a person who can look at it."""
    return [(n, why) for n, why in sorted(RETIRED_ENGINE_FILES.items())
            if (dest_tools / n).is_file()]


def _untracked_engine_files(dest_tools, manifest):
    """Engine files present on disk that the manifest does not record -- a
    hand-copy dropped in beside a properly vendored engine.

    _local_drift() above walks the manifest and asks "is each recorded file
    still what we wrote?" That direction is blind to a file nobody recorded,
    and the blind spot is not hypothetical. 2026-09-06, in
    precedent-team-repo-maintenance: its engine was a faithful, internally
    consistent vendoring of one upstream commit -- seven files, every hash
    matching -- and beside it sat a hand-copied `build_codeowners.py` from a
    LATER upstream commit. build_views.py scans `tools/*.py` and requires a
    description for each, so the newer stray broke the older engine outright:
    `build_views.py` failed, and that repo could not regenerate its own
    AGENTS.md at all. Every mechanism reported healthy -- `status` compared
    only recorded files and saw no drift -- because the one file causing it
    was invisible to all of them.

    Deliberately keyed on the engine's OWN file lists rather than on "any
    .py we did not vendor": a repo's own tools/ legitimately holds its own
    scripts, and flagging those would make this noise. A name that appears
    in ENGINE_FILES or CONSUMER_ENGINE_FILES but not in this repo's manifest
    is the precise signature of a hand-drop -- and `refresh` is its fix,
    since vendoring the file properly is exactly what records it."""
    recorded = set(manifest.get('files', []))
    known = set(ENGINE_FILES) | set(CONSUMER_ENGINE_FILES)
    return sorted(n for n in (known - recorded) if (dest_tools / n).is_file())


def _clone_or_die(arg):
    clone = pathlib.Path(arg).resolve()
    if not (clone / '.git').exists():
        sys.exit(f"precedent_vendor_engine FAIL: {clone} is not a git clone")
    return clone


def status(clone):
    dest_tools = ROOT / 'tools'
    manifest = _load_manifest(dest_tools)
    kind = manifest.get('kind', DEFAULT_KIND)  # older manifests predate 'kind' -- 'source'
    drift = _local_drift(dest_tools, manifest)
    for name, why in drift:
        print(f"  LOCAL DRIFT: {name} -- {why}")
    hook_drift = _hook_drift(ROOT, manifest)
    for name, why in hook_drift:
        print(f"  LOCAL DRIFT: {HOOK_DEST_DIR}/{name} -- {why}")
    claimed = _adapter_claimed_paths(ROOT)
    adapter_owned = sorted(n for n in (manifest.get('hook_files') or [])
                           if f'{HOOK_DEST_DIR}/{n}' in claimed)
    for name in adapter_owned:
        print(f"  NOTE: {HOOK_DEST_DIR}/{name} is now owned by "
              f"{claimed[f'{HOOK_DEST_DIR}/{name}']!r}'s own adapters "
              f"mechanism, not this engine -- expected divergence, not a "
              f"hand-edit; `refresh` will stop vendoring and tracking it.")
    left = manifest.get(HOOKS_NOT_VENDORED_KEY) or {}
    if isinstance(left, dict) and any(left.values()):
        # What a refresh says only when it changes, said whenever asked.
        print("  hooks this engine leaves unvendored, as the last refresh "
              "found them (nothing to do):")
        if left.get('elsewhere'):
            print(f"    wired from a path of this repo's own: "
                  f"{', '.join(left['elsewhere'])}")
        if left.get('not_wired'):
            print(f"    not wired here (another kind's, no kind's, or declined): "
                  f"{', '.join(left['not_wired'])}")
        for n, src in sorted((left.get('adapters') or {}).items()):
            print(f"    {HOOK_DEST_DIR}/{n}: kept by {src!r}'s own adapters")
    for n, ps in sorted(((left.get('undeclared') or {}) if isinstance(left, dict)
                         else {}).items()):
        print(f"  NOTE: {n} is wired from {', '.join(ps)}, which {ENGINE_PATHS_KEY} "
              f"does not declare, so no refresh keeps it current: declare it "
              f"there, or wire {HOOK_DEST_DIR}/{n} instead.")
    if 'hook_files' not in manifest:
        print(f"  NOTE: this manifest has no hook_files recorded yet -- vendored before hook "
              f"scripts were tracked. `refresh` will pick them up on the next run.")
    ci_drift = _ci_workflow_drift(ROOT, manifest, kind)
    for rel, why in ci_drift:
        print(f"  LOCAL DRIFT: {rel} -- {why}")
    ep_drift = _engine_path_drift(ROOT, manifest)
    for rel, why in ep_drift:
        print(f"  LOCAL DRIFT: {rel} -- {why}")
    ep_declared = declared_engine_paths(ROOT)
    for rel, why in _engine_path_conflicts(ROOT, ep_declared, manifest, kind):
        print(f"  CONFLICT: {ENGINE_PATHS_KEY} maps onto {rel} -- {why}. "
              f"`refresh` will refuse until the entry is fixed.")
    for rel in _engine_paths_incomplete(ROOT, manifest):
        print(f"  NOTE: {ENGINE_PATHS_KEY} entry for {rel} is not recorded "
              f"yet (or changed) -- `refresh` will adopt it if identical to "
              f"upstream, and refuse if not.")
    # Declared-local workflows are reported here too, for the same reason
    # refresh prints them: an exemption that stops being visible stops
    # being reviewed, and `status` is where somebody looks to find out what
    # this repo's relationship to upstream actually is.
    for rel, why in sorted(local_ci_workflows(ROOT).items()):
        print(f"  LOCAL BY DECLARATION (never refreshed): {rel} -- {why}")
    if not manifest.get('ci_workflows_sha256'):
        print(f"  NOTE: this manifest has no ci_workflows_sha256 recorded yet -- vendored "
              f"before CI workflow files were tracked. `refresh` will record a baseline "
              f"for them (not rewrite them) on the next run.")
    drift = drift + hook_drift + ci_drift + ep_drift
    untracked = _untracked_engine_files(dest_tools, manifest)
    for name in untracked:
        print(f"  UNTRACKED ENGINE FILE: {name} is an engine file this "
              f"manifest does not record -- a hand-copy dropped in beside "
              f"the vendored engine. It can be from a different upstream "
              f"commit than the rest, which is how a correctly vendored "
              f"engine ends up unable to run at all. `refresh` vendors it "
              f"properly and records it.")
    retired = _retired_engine_files_present(dest_tools)
    for name, why in retired:
        print(f"  RETIRED ENGINE FILE: {name} was vendored by this engine "
              f"once and no longer is -- {why}. Nothing updates it and "
              f"nothing else can find it: it is in no current file list, so "
              f"LOCAL DRIFT and UNTRACKED ENGINE FILE are both blind to it. "
              f"Delete it once you have checked nothing in this repo still "
              f"calls it.")

    # _rev, not _git: plain rev-parse of a missing ref prints the REF NAME, so
    # this used to bind clone_head='origin/precedent-beta-v01' -- truthy, and
    # != recorded -- and then told the reader upstream had moved and to run
    # refresh, when the truth was that this clone has no such ref at all.
    clone_head = (_rev(clone, f'origin/{FOLLOWED_BRANCH}')
                  or _rev(clone, FOLLOWED_BRANCH))
    recorded = manifest.get('source_commit')
    print(f"kind: {kind}")
    print(f"manifest source_commit: {recorded}")
    if clone_head:
        _status_template_instances(clone, clone_head, kind, manifest)
    if not clone_head:
        # Not "fresh" and not "moved" -- unknown. Same discipline as fresh().
        print(f"COULD NOT VERIFY: {clone} has no {FOLLOWED_BRANCH} "
              f"(neither origin/{FOLLOWED_BRANCH} nor a local branch of that name), so "
              f"whether this vendored engine is current is UNKNOWN -- this is not "
              f"'confirmed current'. Fetch that branch in the clone, or point at a "
              f"clone of {SOURCE_REPO}.")
        return 1 if (drift or untracked or retired) else 0
    print(f"clone origin/{FOLLOWED_BRANCH}: {clone_head}"
          + ("  (== recorded)" if clone_head == recorded else "  (!= recorded)"))
    if clone_head != recorded:
        print(f"NOTICE: BestPractice's {FOLLOWED_BRANCH} has moved since this engine was "
              f"last vendored -- run `refresh` to pick it up.")
    return 1 if (drift or untracked or retired) else 0


def _status_template_instances(clone, commit, kind, manifest):
    """status()'s view of TEMPLATE_INSTANCES against `commit`: what refresh
    would do to each, and what a diverged one lacks. Informational -- a
    diverged bootstrap.sh is expected variance, so it never sets the exit
    code."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='precedent-templates-'))
    try:
        _read_template_sources(clone, commit, kind, tmp)
        plan = _template_instance_plan(ROOT, kind, tmp, manifest)
        says = {'refresh': 'unedited and behind the template -- `refresh` '
                           'brings it up to date',
                'adopt': 'an unedited past version of the template, not yet '
                         'tracked -- `refresh` brings it up to date',
                'legacy-shim': f"the old install's wrapper around "
                               f"{_LEGACY_SHIM_TARGET}, which is upstream's "
                               f"own bootstrap -- `refresh` replaces it with "
                               f"the template",
                'absent': 'not on disk -- never recreated'}
        for _src, rel, action in plan:
            if action in says:
                print(f"  NOTE: {rel} is {says[action]}.")
        _report_diverged_template_instances(ROOT, tmp, plan)
        _read_agents_md_sources(clone, commit, kind, tmp)
        agents_plan = _agents_md_plan(ROOT, kind, tmp, manifest)
        for key, _src, _n, action, _span in agents_plan:
            if action in ('refresh', 'adopt'):
                print(f"  NOTE: {AGENTS_MD} \"{key}\" is unedited and behind "
                      f"the template -- `refresh` brings it up to date.")
        _report_agents_md(ROOT, tmp, agents_plan, name_absent=True)
        _report_retired_agents_md(ROOT, _retired_agents_md_plan(ROOT, kind, tmp))
        _report_retired_branch_names(ROOT)
        _LEFT_FOR_YOU.clear()   # status only reports; the list is refresh's
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _source_tools_at(clone, kind=DEFAULT_KIND, ref=None, fetch=True):
    """Materialize FOLLOWED_BRANCH's tools/ out of `clone` into a throwaway
    directory, and return (commit, that directory).

    READ-ONLY with respect to `clone`, deliberately and load-bearingly so.
    This used to run `git checkout SOURCE_BRANCH` and `git pull` in `clone`
    to get the files off disk, which moved the caller's repository:

      * for a person, it silently switched their own BestPractice checkout
        onto SOURCE_BRANCH, abandoning whatever branch they were on;
      * in CI, `clone` is the job's own workspace, so the checkout moved the
        workspace mid-job and every LATER step in that job silently ran
        against SOURCE_BRANCH instead of the commit under test. That cost
        several sessions of investigation on PR #110, where the step after
        this one reported a violation that was true of SOURCE_BRANCH and
        false of the commit being tested, with `git status` clean throughout
        (a branch checkout leaves no dirty file to notice).

    Blobs, not the working tree -- the same discipline tools/leak_gate.py
    holds, for the same reason: reading history must not disturb the tree
    the caller is standing in. A vendoring read needs file CONTENT at a
    commit, which `git show` gives without touching HEAD or the index.

    `kind` selects which file list to materialize -- the consumer kind
    vendors precedent_materialize/resolve/sync_views on top of the source
    kind's list, and _write_engine_files() will look for every one of them
    in the directory returned here."""
    # Exit code deliberately discarded: an offline clone, or one whose origin
    # has no FOLLOWED_BRANCH, is a supported case -- the _rev fallback below
    # handles it, and a hard failure here would break vendoring from a local
    # clone that is already up to date.
    # The refspec is explicit because a bare `fetch origin <branch>` writes
    # only FETCH_HEAD in a single-branch clone (`clone --branch X
    # --depth 1`), whose configured refspec covers X alone -- so
    # origin/<branch> never appeared and the second pass failed "has no
    # main" on a clone that had just fetched it (2026-09-28).
    if fetch:
        _git(clone, 'fetch', '--quiet', 'origin', tracking_refspec(FOLLOWED_BRANCH))
    # `ref`, when given, names the exact commit to read (seed() passes this
    # checkout's own HEAD -- it is not vendoring from a branch at all).
    # Otherwise: origin/<branch> first, then a local branch of that name --
    # a CI workspace carries only the ref under test, so a clone taken from
    # it legitimately has no origin/<FOLLOWED_BRANCH> at all.
    commit = ref or (_rev(clone, f'origin/{FOLLOWED_BRANCH}')
                     or _rev(clone, FOLLOWED_BRANCH))
    if not commit:
        sys.exit(f"precedent_vendor_engine FAIL: {clone} has no {FOLLOWED_BRANCH} "
                 f"(neither origin/{FOLLOWED_BRANCH} nor a local branch of that name) "
                 f"-- is it a clone of {SOURCE_REPO}?")

    # file mode per entry, so a vendored file keeps the executable bit it has
    # upstream (shutil.copy2 used to carry it over from the checked-out tree).
    modes = {}
    ok, tree = _git_read(clone, 'ls-tree', f'{commit}:tools')
    if not ok:
        # No tempdir yet at this point -- nothing to clean up.
        sys.exit(f"precedent_vendor_engine FAIL: could not list tools/ at "
                 f"{FOLLOWED_BRANCH} @ {commit[:12]} in {clone}. Refusing rather than "
                 f"vendoring with every executable bit silently dropped.")
    for line in tree.splitlines():
        meta, _tab, name = line.partition('\t')
        if meta and name:
            modes[name] = meta.split()[0]

    tmp = pathlib.Path(tempfile.mkdtemp(prefix='precedent-engine-source-'))
    names = KINDS[kind] + ['routing_scope.json']
    # One cat-file process for every file, not a `git show` each (about 300
    # processes a refresh, 2026-10-29); one that reads as missing is asked
    # again the old way before it counts as gone.
    batch = _read_blobs(clone, [f'{commit}:tools/{n}' for n in names])
    for name in names:
        data = batch.get(f'{commit}:tools/{name}')
        blob = (subprocess.CompletedProcess([], 0, data, b'') if data is not None
                else subprocess.run(['git', '-C', str(clone), 'show',
                                     f'{commit}:tools/{name}'], capture_output=True))
        if blob.returncode != 0:
            # A FILE UPSTREAM NO LONGER HAS IS A REMOVAL, NOT A BROKEN CLONE.
            # KINDS here is the list in the RUNNING copy of this tool, and in a
            # consumer that copy is the vendored, stale one. So the first
            # refresh after upstream renames or drops an engine file asks for a
            # path that is genuinely gone -- and this used to be a hard exit,
            # which meant a rename upstream BRICKED every consumer's refresh
            # with no way forward but a manual reseed. Reproduced 2026-09-07
            # renaming precedent_retire_path.py -> precedent_decommission.py:
            # the consumer refused with "has no tools/precedent_retire_path.py"
            # and could not have acquired the new name by any documented route.
            #
            # Skipping converges instead. This pass writes what still exists
            # (including this tool itself), the self-replacement triggers the
            # second pass, and that pass runs the NEW list -- which does not
            # ask for the dropped file at all, and whose
            # _remove_dropped_engine_files then deletes the local leftover.
            #
            # This tool itself is the one file that must never be skipped: it
            # is what carries the corrected list, so without it there is no
            # second pass and no convergence, and a missing one really does
            # mean a broken ref rather than a removal.
            if name == HERE.name:
                shutil.rmtree(tmp, ignore_errors=True)
                sys.exit(f"precedent_vendor_engine FAIL: {FOLLOWED_BRANCH} @ "
                         f"{commit[:12]} has no tools/{name} -- that is the "
                         f"vendoring tool itself, so there is no corrected "
                         f"file list to converge on. This is a broken ref, "
                         f"not a removal.")
            print(f"precedent_vendor_engine: {FOLLOWED_BRANCH} @ {commit[:12]} no "
                  f"longer carries tools/{name} -- it was removed or renamed "
                  f"upstream. Skipping it; the second pass runs the new file "
                  f"list and cleans up the local copy.", file=sys.stderr)
            continue
        out = tmp / name
        out.write_bytes(blob.stdout)          # bytes, not text: no newline munging
        if modes.get(name, '').endswith('755'):
            out.chmod(0o755)

    # Hook scripts, into tmp/hooks/ -- same commit, same read-only blob
    # discipline, listed from THIS commit's tree rather than from disk so a
    # hook added or removed upstream is picked up without a code change here
    # (practice: upstream-fix -- see _hook_file_names). No skip-and-converge
    # dance for a missing one: hooks have no self-reference problem the way
    # this tool's own file does, so a hook name from this commit's own tree
    # listing cannot fail to `git show` from the same commit.
    hook_ok, hook_tree = _git_read(clone, 'ls-tree', f'{commit}:{HOOK_SOURCE_DIR}')
    if hook_ok:
        hook_modes = {}
        hook_names = []
        for line in hook_tree.splitlines():
            meta, _tab, name = line.partition('\t')
            if meta and name and name.endswith('.sh'):
                hook_modes[name] = meta.split()[0]
                hook_names.append(name)
        hooks_tmp = tmp / 'hooks'
        hooks_tmp.mkdir(exist_ok=True)
        hook_batch = _read_blobs(
            clone, [f'{commit}:{HOOK_SOURCE_DIR}/{n}' for n in hook_names])
        for name in hook_names:
            data = hook_batch.get(f'{commit}:{HOOK_SOURCE_DIR}/{name}')
            if data is None:
                blob = subprocess.run(
                    ['git', '-C', str(clone), 'show', f'{commit}:{HOOK_SOURCE_DIR}/{name}'],
                    capture_output=True)
                if blob.returncode != 0:
                    continue  # listed but unreadable -- treat like any other transient git failure
                data = blob.stdout
            out = hooks_tmp / name
            out.write_bytes(data)
            if hook_modes.get(name, '').endswith('755'):
                out.chmod(0o755)
    # else: this commit predates HOOK_SOURCE_DIR, or the clone cannot list it
    # -- tmp/hooks/ is simply absent, and callers treat "no hooks dir" as
    # "nothing to vendor" rather than an error (fail-gracefully: a repo
    # vendoring from an old commit should not lose its tools/ refresh over a
    # directory that commit never had).

    # CI workflow templates, into tmp/ci-workflows/ -- same commit, same
    # read-only blob discipline as the hooks block above, but kind-specific:
    # there is no destination-wiring signal for a CI workflow file the way
    # _wired_hook_names gives one for a hook, so what's fetched is exactly
    # this kind's own declared CI_WORKFLOW_TEMPLATES list. A missing blob
    # (this commit predates the template) is skipped, not fatal -- the same
    # fail-gracefully discipline as the hooks block: a repo vendoring from
    # an old commit should not lose its tools/ refresh over a template that
    # commit never had.
    ci_tmp = tmp / 'ci-workflows'
    ci_tmp.mkdir(exist_ok=True)
    for template, _rel in ci_workflow_templates(kind):
        blob = subprocess.run(
            ['git', '-C', str(clone), 'show',
             f'{commit}:{CI_WORKFLOWS_SOURCE_DIR}/{template}'],
            capture_output=True)
        if blob.returncode != 0:
            continue
        (ci_tmp / template).write_bytes(blob.stdout)

    # Template-instanced files (tools/bootstrap.sh), into tmp/templates/,
    # with the history of blob ids the catch-up needs -- see
    # TEMPLATE_INSTANCES.
    _read_template_sources(clone, commit, kind, tmp / 'templates')
    # AGENTS.md's template and the section texts it has ever carried -- see
    # AGENTS_MD_TEMPLATES.
    _read_agents_md_sources(clone, commit, kind, tmp / 'templates')
    return commit, tmp


def _warn_legacy_status_records(dest):
    """Say when this repo still holds practices written under the OLD status
    vocabulary, at the moment the new one arrives.

    A refresh is exactly when the vocabulary changes underneath a set, and
    the set has no other way to find out: verify_harness.py is not vendored,
    so check_status_contract never runs here. Without this the new engine
    simply starts treating `retired` records differently -- correctly, but
    silently -- and the one thing a legacy record cannot tell anyone is
    whether its rule survives somewhere. Same principle build_views already
    applies when it drops a practice from the generated views: the drop is
    announced rather than silently skipped.

    A notice, never a gate. Refreshing the engine must not fail because the
    CATALOGUE needs a separate, human-decided migration -- that is the same
    separation _warn_catalogue_skew exists to respect."""
    try:
        sys.path.insert(0, str(ROOT / 'tools'))
        import precedent_migrate_status as pms
        records = pms.legacy_records(pathlib.Path(dest) / 'practices')
    except Exception:                                        # noqa: BLE001
        return                                               # never break a refresh
    if not records:
        return
    slugs = ', '.join(fm.get('slug', f.stem) for f, fm, _s in records)
    print(f"\nNOTICE: {len(records)} practice(s) here still carry the pre-2026-09-06 "
          f"status vocabulary, where `retired` meant BOTH 'the copy here is "
          f"redundant, the rule is in force elsewhere' AND 'nobody wants this "
          f"rule anywhere': {slugs}.")
    print("  The engine you just vendored treats them as not in force -- which is "
          "correct either way -- but they carry no `in_force_at:`, so nothing can "
          "say which kind they are, and precedent_show.py will decline to guess.")
    print("  Classify them:  python3 tools/precedent_migrate_status.py "
          "--repo . --against <sibling-source-dirs>")


# The catalogue pins the 2026-09-25 move to SOURCE_BRANCH retired. Only
# these are rewritten: a pin to any other branch is somebody's deliberate
# choice, and this is not the place to overturn it.
RETIRED_CATALOGUE_PINS = ('precedent-beta-v01', 'staging')


def repoint_catalogue_pin(root):
    """Rewrite process/manifest.json's `upstream.branch` from a retired pin
    to SOURCE_BRANCH, and say so. Returns the manifest's path when it wrote.

    Runbook step 1 has said since 2026-09-25 that an install pinned to
    `staging` or `precedent-beta-v01` is repointed to main "in this same
    update" -- Morgan, 2026-09-25, strength: decided. The engine half did
    that by itself (_write_engine_files stamps SOURCE_BRANCH into
    ENGINE_MANIFEST.json); the catalogue half was left as a hand edit. So
    every install stopped at the same place: a session had to edit the file
    that says which upstream branch the repo tracks, Claude Code's own
    permission check held that edit for a human, and the person was asked
    to re-make a decision already made. First seen 2026-09-27 in a consumer
    update, which stopped with the engine on main and the catalogue on
    precedent-beta-v01.

    WHY HERE AND NOT IN checkin.py: checkin.py reaches a consumer through
    the vendored catalogue (process/upstream/tools/), the very tree this pin
    holds back -- a fix there never runs in the repos that need it. This
    file is refreshed first, on every update, from upstream.

    A manifest whose `upstream.repo` names something other than BestPractice
    is left alone: `staging` is BestPractice's branch name, not a general
    one. (practice: vendor-update-runbook)"""
    path = root / 'process' / 'manifest.json'
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None
    up = data.get('upstream')
    target = followed_branch(root)
    # The pins a repoint may rewrite: the retired ones, and either followable
    # branch when the repo now declares the other (2026-10-05) -- so naming
    # `upstream_branch` moves the catalogue with the engine, and removing it
    # moves both back to SOURCE_BRANCH.
    rewritable = set(RETIRED_CATALOGUE_PINS) | set(FOLLOWABLE_BRANCHES)
    if not isinstance(up, dict) or up.get('branch') not in rewritable \
            or up.get('branch') == target:
        return None
    repo = str(up.get('repo') or '').rstrip('/')
    if repo and re.sub(r'\.git$', '', repo.rsplit('/', 1)[-1]).lower() != 'bestpractice':
        return None
    old = up['branch']
    up['branch'] = target
    # checkin.py's own write shape, so the diff is the one line.
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    why = (f"this repo's precedent.json declares {UPSTREAM_BRANCH_KEY} "
           f"{target!r}" if declared_upstream_branch(root) == target
           else f"every install follows {SOURCE_BRANCH} unless its "
                f"precedent.json names {UPSTREAM_BRANCH_KEY} "
                f"(vendor-update-runbook step 1)")
    print(f"precedent_vendor_engine refresh: repointed the practice catalogue "
          f"(process/manifest.json upstream.branch) from {old!r} to "
          f"{target!r} -- {why}. Nothing to decide: "
          f"`checkin.py update` now takes the catalogue from {target}.")
    return path


def _warn_catalogue_skew(dest, engine_commit):
    """Say when the engine just moved past the catalogue it runs against.

    `refresh` updates the ENGINE and nothing else, by design -- taking the
    practice catalogue is a separate, deliberate step (INSTALL.md section 2),
    because installs are adapted and an unattended mirror is the mechanism
    class that loses content. The cost of that separation is a skew nobody
    was told about: engine code that cites a practice slug the vendored
    catalogue predates.

    THE REMEDY THIS NOTICE NAMES IS DELIBERATELY NOT `checkin.py update`.
    Its first version suggested exactly that, and the suggestion was worse
    than silence: checkin.py's `_default_branch()` resolves
    `refs/remotes/origin/HEAD` unconditionally, so on every consumer pinned
    to `precedent-beta-v01` -- which is all of them, until the phase-7
    fold-in -- following the advice mirrors `main` over the vendored tree
    and DELETES the very practices this notice says are missing. Caught
    2026-09-06 by the consumer session that read the notice, recognized the
    trap, and did the manual mirror instead; spec/MIGRATING_EXISTING_INSTALLS.md's
    "The default-branch gotcha" is the same finding from the other side.
    UPDATE, later the same day: checkin.py HAS since been taught the pin.
    All four of its commands -- `fresh`, `update`, `record`, `push` -- now
    read `upstream.branch` from the consuming repo's own
    `process/manifest.json` and fall back to the clone's default only when
    no pin is recorded, and `record` no longer checks the clone out either.
    Seven harness cases assert it, each with a negative control.

    The remedy named below still points at the manual mirror anyway, and
    that is a deliberate hold rather than an oversight. What these two
    documents guard against is an UNATTENDED job overwriting a repo's
    vendored tree; the fix that would let them relax is hours old at the
    time of writing, and the two error directions are not symmetric --
    telling people the automation is safe when it is not costs a silent
    overnight wipe, while staying cautious costs a stale sentence. Morgan's
    call, 2026-09-06: record that the pin works, keep the manual remedy,
    and revisit once the fix has survived real sync cycles. So this is now
    a "not yet", not a "cannot" -- do not read it as the latter and do not
    quietly flip it either; that flip is a decision, and it has an owner.

    2026-09-27: the notice now names `checkin.py update` for a repo pinned
    to SOURCE_BRANCH, which is not that flip. The hold covers a pin OTHER
    than the clone's default, and checkin.py's own `_pinned_branch_hold`
    stops firing by itself once the pin is the default -- which it is for
    every install since the 2026-09-25 move to main. Sending those installs
    to the manual mirror sent a consumer session hunting for a route it did
    not need (2026-09-27). A non-default pin still gets the manual mirror.

    Reached a real consumer on 2026-09-06. A refresh took the engine to a
    commit whose `precedent_resolve.py` cites `source-naming` three times,
    while `process/upstream/` still sat 5 commits back and had no
    `practices/source-naming.md` -- so the repo's own `code-cites-practice`
    check reported three violations for a slug that does exist upstream, in
    code the consumer is not allowed to edit. Nothing in the refresh had
    said the two halves were now different ages.

    Reports, never fails: the skew is legitimate between an engine refresh
    and the catalogue update that follows it, and this runs at the moment
    the person is right there to act on it. Practice fail-gracefully: keep
    going, and tell the human.
    """
    manifest = dest / 'process' / 'manifest.json'
    if not manifest.is_file():
        return                              # not the classic vendoring layout
    try:
        recorded = json.loads(manifest.read_text(
            encoding='utf-8'))['upstream']['commit']
    except (ValueError, KeyError, OSError):
        return                              # nothing reliable to compare
    if not recorded or recorded.startswith(engine_commit[:len(recorded)]) \
            or engine_commit.startswith(recorded[:len(engine_commit)]):
        return                              # same commit, however abbreviated
    print(f"NOTICE: the engine is now at {engine_commit[:12]}, but this "
          f"repo's vendored practice catalogue (process/upstream/) is still "
          f"at {recorded[:12]}. Engine code can cite practices that "
          f"catalogue does not carry yet -- if a check reports a slug as "
          f"'not a real practice', this skew is why. Take the catalogue "
          f"update too: `checkin.py update` (INSTALL.md section 2). Only a "
          f"repo pinned to a branch other than {FOLLOWED_BRANCH} needs the "
          f"manual mirror instead, and refresh repoints the retired pins "
          f"itself.")


# templates/gitignore.template's lines, merged into a consumer's .gitignore
# by the refresh itself (2026-10-02). INSTALL.md section 0's installer and
# precedent_update.py's gitignore_step both merge it, but a classic install
# migrated onto the loader by MIGRATING_EXISTING_INSTALLS.md runs neither: it
# seeds the engine and refreshes. commit-identity.sh, which that refresh
# wires, then writes .claude/settings.local.json at the next session start,
# and the migration's own `git add -A` committed that per-machine file in a
# real public consumer. The same gap leaves `.precedent/` unignored -- the
# untracked file that carries a session's PRIVATE practices. Additive only,
# like precedent_install.merge_gitignore, whose rule this restates because
# that module is not vendored into a consumer.
GITIGNORE_TEMPLATE = 'templates/gitignore.template'
GITIGNORE_KINDS = ('consumer',)


def _gitignore_template_text(clone, commit):
    ok, text = _git_read(clone, 'show', f'{commit}:{GITIGNORE_TEMPLATE}')
    return text if ok and text.strip() else None


def _gitignore_missing(dest_root, tmpl):
    """-> the template's non-comment lines .gitignore lacks, in order; every
    one of them when there is no .gitignore at all."""
    if not tmpl:
        return []
    target = pathlib.Path(dest_root) / '.gitignore'
    have = set(target.read_text(encoding='utf-8').splitlines()) \
        if target.is_file() else set()
    return list(dict.fromkeys(l for l in tmpl.splitlines()
                              if l.strip() and not l.startswith('#')
                              and l not in have))


def _merge_gitignore(dest_root, tmpl):
    """Write the template whole when there is no .gitignore, else append the
    lines it lacks under one comment. -> [lines added] ([] when complete)."""
    missing = _gitignore_missing(dest_root, tmpl)
    if not missing:
        return []
    target = pathlib.Path(dest_root) / '.gitignore'
    if not target.is_file():
        target.write_text(tmpl, encoding='utf-8')
    else:
        have = target.read_text(encoding='utf-8')
        target.write_text(have.rstrip('\n') + '\n\n# Added by the Precedent '
                          'engine refresh, from ' + GITIGNORE_TEMPLATE + '\n'
                          + '\n'.join(missing) + '\n', encoding='utf-8')
    print(f"precedent_vendor_engine refresh: .gitignore now carries "
          f"{len(missing)} line(s) from {GITIGNORE_TEMPLATE} it lacked "
          f"({', '.join(missing)}) -- added only, nothing there was changed.")
    return missing


# The individual-set bootstrap hook, written and wired by the refresh for a
# consumer whose person has an individual set (2026-10-02). It is a
# TEMPLATE, rendered per person rather than copied, so HOOK_WIRING and the
# verbatim hook vendoring above never reach it -- and the only route left
# was MIGRATING_EXISTING_INSTALLS.md step 4's manual run of
# precedent_bootstrap_source.py --write-session-hook, which a real
# consumer's session was refused exactly as it is refused hand-editing
# .claude/settings.json. Rendered with NO repository URL: the hook finds the
# set from the person's own token, base URL or user config at run time, so
# nothing about the person is baked into the repo -- which may be public.
INDIVIDUAL_HOOK = 'precedent-individual-bootstrap.sh'
INDIVIDUAL_HOOK_TEMPLATE = 'individual-source-bootstrap.sh.template'
INDIVIDUAL_HOOK_NAME = 'precedent-individual'
INDIVIDUAL_HOOK_KINDS = ('consumer',)


def render_individual_hook(template_text):
    """The individual-set hook rendered from its template: the set's name,
    and NO repository URL (the hook finds the set from the person's token,
    base URL or user config at run time). The one rendering, shared by a
    consumer's refresh and by the individual set's own declared copy."""
    for key, value in (('SOURCE_NAME', INDIVIDUAL_HOOK_NAME),
                       ('SOURCE_REPO_URL', ''),
                       ('SOURCE_REPO_URL_SUBSTITUTED', 'yes')):
        template_text = template_text.replace('{{' + key + '}}', value)
    return template_text


def _person_has_individual_set():
    """True when the person running this has an individual set: their
    user-level config declares one, or their environment carries a signal
    precedent_source_credentials.individual_signals counts (a token, a base
    URL, an individual repo, or a clone already on disk). False when that
    module cannot be imported -- nothing is written on a guess."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_source_credentials as psc
        _path, code = psc.individual_config_state()
        return code == 'declared' or bool(psc.individual_signals())
    except Exception:                              # practice: fail-gracefully
        return False


def _individual_hook_plan(dest_root, kind):
    """-> (write_file, wire_entry): what the refresh still has to do for the
    individual-set hook. Both False for any kind but a consumer, a repo with
    no settings.json, one that declines the hook in declined_adapters, or a
    person with no individual set."""
    root = pathlib.Path(dest_root)
    settings = root / '.claude' / 'settings.json'
    if kind not in INDIVIDUAL_HOOK_KINDS or not settings.is_file() \
            or INDIVIDUAL_HOOK in _declined_hook_names(root):
        return False, False
    try:
        data = json.loads(settings.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return False, False
    wired = any(INDIVIDUAL_HOOK in str((h or {}).get('command') or '')
                for g in ((data.get('hooks') or {}).get('SessionStart') or [])
                if isinstance(g, dict) for h in (g.get('hooks') or []))
    present = (root / HOOK_DEST_DIR / INDIVIDUAL_HOOK).is_file()
    if wired and present:
        return False, False
    if not _person_has_individual_set():
        return False, False
    return not present, not wired


_HOOK_VALUE_RE = re.compile(r'(\{\{[A-Z_]+\}\})')


def is_past_rendering(template_text, text):
    """True when `text` is `template_text` with each `{{VALUE}}` filled in
    (the same value wherever one name recurs) and nothing else changed --
    a rendering of that version nobody edited afterwards."""
    pat, seen = '', set()
    for part in _HOOK_VALUE_RE.split(template_text):
        m = re.fullmatch(r'\{\{([A-Z_]+)\}\}', part)
        if not m:
            pat += re.escape(part)
        elif m.group(1) in seen:
            pat += f'(?P={m.group(1)})'
        else:
            seen.add(m.group(1))
            pat += f'(?P<{m.group(1)}>[^\n]*?)'
    return re.fullmatch(pat, text, re.S) is not None


def individual_hook_copy_state(dest_root, clone, commit):
    """-> (state, current rendering) for the individual-set hook a repo
    carries at .claude/hooks/: 'current', 'past' (a rendering of an older
    version of the template, nobody's edit in it), 'edited', 'unknown' (it
    matches no version seen, but part of the history is out of reach), or
    None when there is no copy, it is declined, or the template cannot be
    read.

    WHY (2026-10-17, very deep check). A copy rendered before 2026-10-07,
    when the template became a stub, never became the stub: the refresh
    wrote the file only when it was missing, and only in a consumer, while
    two practice sets and BestPractice itself carried a copy of their own
    rendered from the old template. Any kind of repo is read here."""
    root = pathlib.Path(dest_root)
    path = root / HOOK_DEST_DIR / INDIVIDUAL_HOOK
    if not path.is_file() or INDIVIDUAL_HOOK in _declined_hook_names(root):
        return None, None
    rel = f'{HOOK_SOURCE_DIR}/{INDIVIDUAL_HOOK_TEMPLATE}'
    ok, tmpl = _git_read(clone, 'show', f'{commit}:{rel}')
    if not ok or not tmpl.strip():
        return None, None
    current = render_individual_hook(tmpl)
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None, None
    if text == current:
        return 'current', current
    whole = complete_history(clone, commit)
    ok, shas = _git_read(clone, 'log', '--format=%H', commit, '--', rel)
    whole = whole and ok
    for sha in (shas.split() if ok else []):
        ok, old = _git_read(clone, 'show', f'{sha}:{rel}')
        if ok and old.strip() and is_past_rendering(old, text):
            return 'past', current
    return ('edited' if whole else 'unknown'), current


def _replace_past_individual_hook(dest_root, clone, commit):
    """Bring a past rendering of the individual-set hook onto the current
    stub; leave an edited one where it is, for the person (practice:
    repair-cannot-discard-work). -> [paths written]"""
    state, current = individual_hook_copy_state(dest_root, clone, commit)
    dest = pathlib.Path(dest_root) / HOOK_DEST_DIR / INDIVIDUAL_HOOK
    rel = f'{HOOK_DEST_DIR}/{INDIVIDUAL_HOOK}'
    if state == 'past':
        dest.write_text(current, encoding='utf-8')
        dest.chmod(0o755)
        print(f"precedent_vendor_engine refresh: {rel} was a rendering of an "
              f"older {HOOK_SOURCE_DIR}/{INDIVIDUAL_HOOK_TEMPLATE} with no edit "
              f"of this repository's own, so it now carries the current stub "
              f"(its logic is in tools/individual-source-bootstrap.sh).")
        return [dest]
    if state == 'edited':
        _left(rel, f'differs from every rendering of {HOOK_SOURCE_DIR}/'
                   f'{INDIVIDUAL_HOOK_TEMPLATE} -- edited here, so it is left as '
                   f'it is. Its logic now lives in tools/individual-source-'
                   f'bootstrap.sh; to take the stub, replace the file with '
                   f'the template rendered (precedent_bootstrap_source.py '
                   f'--write-session-hook), or decline it in precedent.json\'s '
                   f'declined_adapters with the reason')
    if state == 'unknown':
        _left(rel, f'could not tell whether it was edited here: it matches no '
                   f'version of {HOOK_SOURCE_DIR}/{INDIVIDUAL_HOOK_TEMPLATE} '
                   f'in {clone}, which holds only part of the history. Left as '
                   f'it is; `git -C {clone} fetch --unshallow origin` and a '
                   f'second run settle it')
    return []


def _apply_individual_hook(dest_root, kind, clone, commit):
    """Write the hook from the template at `commit` when it is missing and
    wire it FIRST in SessionStart when it is not wired: it writes the user
    config every later SessionStart hook resolves the individual set
    against. Add-only, like _apply_hook_wiring. -> [paths written]"""
    write_file, wire_entry = _individual_hook_plan(dest_root, kind)
    root = pathlib.Path(dest_root)
    written = []
    if write_file:
        ok, text = _git_read(clone, 'show',
                             f'{commit}:{HOOK_SOURCE_DIR}/{INDIVIDUAL_HOOK_TEMPLATE}')
        if not ok or not text.strip():
            return []
        text = render_individual_hook(text)
        dest = root / HOOK_DEST_DIR / INDIVIDUAL_HOOK
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding='utf-8')
        dest.chmod(0o755)
        written.append(dest)
    if wire_entry:
        settings = root / '.claude' / 'settings.json'
        data = json.loads(settings.read_text(encoding='utf-8'),
                          object_pairs_hook=collections.OrderedDict)
        groups = data.setdefault('hooks', collections.OrderedDict()) \
                     .setdefault('SessionStart', [])
        home = next((g for g in groups if isinstance(g, dict)
                     and isinstance(g.get('hooks'), list)), None)
        if home is None:
            home = collections.OrderedDict([('hooks', [])])
            groups.insert(0, home)
        home['hooks'].insert(0, collections.OrderedDict([
            ('type', 'command'),
            ('command', f'$CLAUDE_PROJECT_DIR/{HOOK_DEST_DIR}/{INDIVIDUAL_HOOK}')]))
        settings.write_text(json.dumps(data, indent=2, ensure_ascii=False)
                            + '\n', encoding='utf-8')
        written.append(settings)
    if written:
        print(f"precedent_vendor_engine refresh: the individual-set bootstrap "
              f"hook ({HOOK_DEST_DIR}/{INDIVIDUAL_HOOK}) was "
              f"{'written and ' if write_file else ''}"
              f"{'wired first in SessionStart' if wire_entry else 'restored'}, "
              f"because the person running this has an individual set. It "
              f"carries no repository URL: it finds the set from that "
              f"person's token, base URL or user config when a session "
              f"starts. To opt out, remove the entry and declare "
              f"{HOOK_DEST_DIR}/{INDIVIDUAL_HOOK} in precedent.json's "
              f"declined_adapters with the reason.")
    return written


def engine_is_ahead(clone, recorded, tip):
    """True when the engine a repo records (`recorded`) came from a
    BestPractice commit that `tip` does not contain: newer work, from a
    branch that has not reached FOLLOWED_BRANCH, so a refresh to `tip` would
    roll it back. False when `tip` contains it (an ordinary stale engine).

    2026-10-02: a practice set made from a working branch recorded that
    branch's commit, and every session start "refreshed" it to main's older
    engine in the working tree -- deleting files the set had committed --
    because refresh compared the two commits only for equality. The tip is
    asked about its history, never only compared. A recorded commit the
    clone does not have cannot be placed, and is treated as stale, as
    before."""
    try:
        known = subprocess.run(['git', '-C', str(clone), 'cat-file', '-e',
                                f'{recorded}^{{commit}}'],
                               capture_output=True).returncode == 0
        if not known:
            return False
        return subprocess.run(['git', '-C', str(clone), 'merge-base',
                               '--is-ancestor', recorded, tip],
                              capture_output=True).returncode == 1
    except OSError:
        return False


def _drift_upstream_already_has(tools_drift, path_drift, dest_tools, clone,
                                ref, engine_paths):
    """-> (drift still to refuse on, [names already identical to upstream]).

    A file that differs from its recorded hash but is byte-for-byte
    upstream's copy holds no edit to lose: the usual way in is a hand-carried
    upstream fix, committed before the refresh that would have brought it.
    Refusing on it left a set stale at every session start until someone
    forced it (precedent-individual, found rehearsing a Produce, 2026-10-03).

    Upstream is read as the clone already has it -- `ref`, else
    origin/FOLLOWED_BRANCH, else FOLLOWED_BRANCH -- with no fetch, so a refusal
    still comes before anything is fetched. Engine files in tools/
    (`tools_drift`) and declared engine paths (`path_drift`) are judged this
    way; hooks and CI workflows keep their own review. A missing file, or
    one upstream's copy cannot be read for, still counts as drift."""
    commit = ref or _rev(clone, f'origin/{FOLLOWED_BRANCH}') or _rev(clone, FOLLOWED_BRANCH)
    by_local = {local: up for up, local in engine_paths.items()}
    keep, same = [], []
    for name, why, here, up in (
            [(n, w, dest_tools / n, f'tools/{n}') for n, w in tools_drift]
            + [(n, w, ROOT / n, by_local.get(n)) for n, w in path_drift]):
        blob = None
        if commit and up and why != 'missing' and here.is_file():
            blob = _engine_path_blob(clone, commit, up)
        if blob is not None and here.read_bytes() == blob:
            same.append(name)
        else:
            keep.append((name, why))
    return keep, same


# A bare refresh resolves the tip of main and vendored it whatever its
# GitHub test said, while Update Vendors takes only a main whose test passed
# (precedent_update.source_commit). 2026-10-18: Update Vendors kept the last
# tested main and said "already current"; a session read that as a bug, ran
# refresh by hand and vendored a main whose test was still running. The
# refresh now asks the same question of the tip, through the source clone's
# own precedent_branches.py (a consumer's engine carries no copy of it), and
# refuses an untested tip unless --take-anyway names it as the person's word.
TAKE_ANYWAY_FLAG = '--take-anyway'


def _source_branches_module(clone):
    """-> the source clone's precedent_branches module, or None."""
    path = pathlib.Path(clone) / 'tools' / 'precedent_branches.py'
    if not path.is_file():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location('_source_precedent_branches', path)
    try:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        return None
    return mod


def untested_tip_refusal(clone, commit, pb=None):
    """-> why `commit`, the tip of main a bare refresh resolved, is not
    taken, or None to take it.

    None off main, where the source has no GitHub test, when the tip carries
    a passed marker or GitHub verifies an actual passing run for its tree.
    An unread verdict refuses the tip, just like a running or failed test."""
    if FOLLOWED_BRANCH != SOURCE_BRANCH or not commit:
        return None
    pb = pb or _source_branches_module(clone)
    if pb is None:
        return None
    try:
        tests = pb.github_tests(clone, commit)
        if not tests:
            return None
        marked = pb.passed_markers(clone) or set()
        if marked and _rev(clone, f'{commit}^{{tree}}') in marked:
            return None
        state, detail = pb.github_test_state(clone, commit, tests, exact_tree=True)
    except Exception as e:  # never let the question itself break a refresh
        state, detail = 'unknown', str(e)
    if state == 'passed':
        return None
    return (f"the newest {SOURCE_BRANCH}, {commit[:12]}, has no passing GitHub "
            f"test yet ({state}: {detail}), and a refresh takes only a "
            f"{SOURCE_BRANCH} whose test passed, as Update Vendors does. Run "
            f"Update Vendors (python3 ../BestPractice/tools/precedent_update.py "
            f"--repo .), which takes the newest {SOURCE_BRANCH} that passed; or "
            f"take this one anyway, in the person's own words, with "
            f"refresh <clone> {TAKE_ANYWAY_FLAG}.")


# How far back a refresh looks for a main that passed, as Update Vendors
# does (precedent_update.GREEN_WINDOW).
PASSED_WINDOW = 10


def newest_passed_main(clone, tip, pb=None, window=PASSED_WINDOW):
    """-> (commit, passed_over): the newest first-parent commit of main at or
    behind `tip` whose GitHub test passed (its passed marker, or GitHub's
    answer), and how many newer ones were passed over; (None, n) when none
    did within `window`.

    2026-10-20: a session-start refresh found main's newest commit with no
    finished test and refused, for every source, leaving all four stale. A
    refresh never takes an untested main (untested_tip_refusal); it now
    takes the newest one that passed instead, as Update Vendors does, and
    says which."""
    pb = pb or _source_branches_module(clone)
    if pb is None or not tip:
        return None, 0
    try:
        out = subprocess.run(['git', '-C', str(clone), 'rev-list', '--first-parent',
                              f'--max-count={window}', tip],
                             capture_output=True, text=True)
        commits = out.stdout.split() if out.returncode == 0 else []
        tests = pb.github_tests(clone, tip)
        marked = pb.passed_markers(clone) or set()
    except Exception:  # noqa: BLE001 -- the question must not break a refresh
        return None, 0
    for n, sha in enumerate(commits):
        try:
            if marked and _rev(clone, f'{sha}^{{tree}}') in marked:
                return sha, n
            if tests and pb.github_test_state(clone, sha, tests, exact_tree=True)[0] == 'passed':
                return sha, n
        except Exception:  # noqa: BLE001
            return None, n
    return None, len(commits)


def _write_missing_engine_files(clone, kind, ref, dest_tools):
    """Write each file of `kind`'s list that `dest_tools` lacks, from the
    commit this refresh takes, and -> their names. Only a file that is not
    there: one on disk is the later write's to judge (drift, a hand edit),
    so nothing here can overwrite work."""
    missing = [n for n in KINDS.get(kind, ()) if not (dest_tools / n).exists()]
    if not missing:
        return []
    try:
        _c, engine_dir = _source_tools_at(clone, kind, ref=ref, fetch=False)
    except SystemExit:
        return []
    written = []
    try:
        for name in missing:
            if (engine_dir / name).is_file():
                shutil.copy2(engine_dir / name, dest_tools / name)
                written.append(name)
    finally:
        shutil.rmtree(engine_dir, ignore_errors=True)
    return written


def refresh(clone, force=False, ref=None, take_anyway=False):
    """`ref`, when given, names the exact commit or ref inside `clone` to
    vendor from, instead of resolving FOLLOWED_BRANCH there.

    Two callers need it. A verification fixture must vendor from the tree
    it is testing, not from whatever `origin/precedent-beta-v01` happens
    to hold -- without that, adding a file to the engine turns the harness
    red until the addition is published, and a stale local branch in a
    contributor's checkout produces a failure message about a missing
    engine file that has nothing to do with the property under test (both
    reproduced, 2026-09-06). And a person can legitimately want to vendor
    a specific commit -- pinning to a known-good one, or picking up a fix
    before it lands on the branch."""
    dest_tools = ROOT / 'tools'
    manifest = _load_manifest(dest_tools)
    kind = manifest.get('kind', DEFAULT_KIND)  # older manifests predate 'kind' -- 'source'
    # False only in a second pass whose first pass handed nothing over.
    handed_over = _take_carried_left() is not False
    # In a second pass, what the new file list adds is written first: the
    # first pass ran the older list, so a module the new engine imports may
    # not be on disk yet, and the sweeps below import the engine's own
    # modules (precedent_check, for an approved workflow). Rehearsed
    # 2026-11-01: with tools/precedent_set_files.py new, precedent_check
    # did not import there, every approved workflow read as unapproved, and
    # a voice repository's update stopped on three it had approved.
    if os.environ.get(_SECOND_PASS_ENV):
        _write_missing_engine_files(clone, kind, ref, dest_tools)

    # Before anything else, including the drift check below: a retired CI
    # workflow entry is cleaned up unconditionally, --force or not, so its
    # own retirement can never be the reason refresh refuses. See
    # RETIRED_CI_WORKFLOW_FILES' own comment for the incident this closes.
    _remove_retired_ci_workflow_files(ROOT, manifest, kind)
    # Then what no manifest ever recorded: the old install's own leftovers,
    # recognised by content. Also before the drift check, so a hand-paused
    # copy that _remove_retired_ci_workflow_files just stopped tracking is
    # judged here rather than refused there. See LEGACY_CI_WORKFLOWS.
    global _DEFER_WORKFLOW_JUDGMENT
    _DEFER_WORKFLOW_JUDGMENT = True
    try:
        retire_legacy_leftovers(ROOT, manifest, kind,
                                written=source_retired_written(clone, ref))
    finally:
        _DEFER_WORKFLOW_JUDGMENT = False

    # A declared engine path that would give one file two writers is refused
    # before anything else, --force or not: force discards an edit, it does
    # not settle which mechanism owns a file. See ENGINE_PATHS_KEY's comment.
    engine_paths = declared_engine_paths(ROOT)
    conflicts = _engine_path_conflicts(ROOT, engine_paths, manifest, kind)
    if conflicts:
        for local, why in conflicts:
            print(f"  {local}: {why}")
        sys.exit(f"precedent_vendor_engine FAIL: precedent.json's "
                 f"{ENGINE_PATHS_KEY} maps an upstream file onto a path "
                 f"something else already writes. Map it to a path of its "
                 f"own, or drop the entry. Not waived by --force.")

    if not force:
        drift, same = _drift_upstream_already_has(
            _local_drift(dest_tools, manifest), _engine_path_drift(ROOT, manifest),
            dest_tools, clone, ref, engine_paths)
        drift += (_hook_drift(ROOT, manifest)
                  + _ci_workflow_drift(ROOT, manifest, kind))
        for name in same:
            print(f"  {name}: differs from the recorded hash, but is already "
                  f"identical to upstream's copy -- nothing to lose, so it "
                  f"does not hold the refresh up")
        if drift:
            for name, why in drift:
                print(f"  {name}: {why}")
            sys.exit("precedent_vendor_engine FAIL: a vendored engine, hook or CI "
                     "workflow file was hand-edited since the last seed/refresh -- "
                     "refreshing would silently discard that edit. Run Update "
                     "Vendors instead (python3 ../BestPractice/tools/"
                     "precedent_update.py --repo .), which resolves a committed "
                     "edit to an engine file in tools/ itself and says what it "
                     "did; send the edit upstream with python3 ../BestPractice/"
                     "tools/precedent_local_edits.py send --repo . --why \"...\"; "
                     "or pass --force to overwrite anyway -- "
                     "after reviewing each file above per vendor-update-runbook's "
                     "conflicted-file review, since --force keeps none of it.\n"
                     "       A CI WORKFLOW THIS REPO MEANS TO KEEP is a third "
                     "option, and the right one when the divergence is "
                     "deliberate: declare it in this repo's precedent.json as\n"
                     '         "' + LOCAL_CI_WORKFLOWS_KEY + '": '
                     '{".github/workflows/<name>.yml": "why it is ours"}\n'
                     "       and refresh will leave it alone and say so on every "
                     "run. A reason is required. Do NOT reach for `record-ci` "
                     "here: it re-baselines the hash, so the NEXT refresh "
                     "overwrites the file silently.")

    new_commit, engine_dir = _source_tools_at(clone, kind, ref=ref,
                                              fetch=ref is None)
    off_branch = from_ref_off_branch(clone, new_commit) if ref is not None else None
    if off_branch:
        print(f"NOTICE: precedent_vendor_engine refresh: {new_commit[:12]} is not "
              f"on {FOLLOWED_BRANCH}; the manifest records that "
              f"(seeded_from_branch), so it never claims {FOLLOWED_BRANCH} for a "
              f"commit {FOLLOWED_BRANCH} lacks.")
    recorded = str(manifest.get('source_commit') or '')
    if (ref is None and not force and recorded and recorded != new_commit
            and engine_is_ahead(clone, recorded, new_commit)):
        shutil.rmtree(engine_dir, ignore_errors=True)
        print(f"precedent_vendor_engine refresh: this repo's engine came from "
              f"BestPractice {recorded[:12]}, which {FOLLOWED_BRANCH} "
              f"({new_commit[:12]}) does not contain -- newer work, not older. "
              f"Refreshing would roll it back, so it is left as it is. Once "
              f"that work reaches {FOLLOWED_BRANCH}, a refresh takes it from "
              f"there; to vendor a particular commit, pass --ref; to roll it "
              f"back on purpose, --force.")
        return
    untested = (None if ref is not None or take_anyway
                or os.environ.get(_SECOND_PASS_ENV)
                else untested_tip_refusal(clone, new_commit))
    if untested:
        shutil.rmtree(engine_dir, ignore_errors=True)
        older, over = newest_passed_main(clone, new_commit)
        if not older:
            sys.exit(f"precedent_vendor_engine FAIL: {untested} No "
                     f"{SOURCE_BRANCH} in the last {over} commits has a "
                     f"passing test either, so nothing is taken.")
        print(f"NOTICE: precedent_vendor_engine refresh: took {SOURCE_BRANCH} @ "
              f"{older[:12]}, the newest whose GitHub test passed, {over} "
              f"commit{'s' if over != 1 else ''} behind {new_commit[:12]}, "
              f"which has none yet. A refresh after its test passes takes it.")
        if recorded and recorded != older and engine_is_ahead(clone, recorded, older):
            print(f"precedent_vendor_engine refresh: this repo's engine came "
                  f"from BestPractice {recorded[:12]}, newer than {older[:12]}, "
                  f"so it is left as it is.")
            return
        new_commit, engine_dir = _source_tools_at(clone, kind, ref=older,
                                                  fetch=False)
    try:
        # Read now, compared now, BEFORE any write: a first-run refusal
        # after the engine files were already rewritten would leave a
        # half-refreshed tree behind it.
        engine_path_sources = _read_engine_path_sources(clone, new_commit,
                                                        engine_paths)
        first_run = _engine_path_first_run_refusals(
            ROOT, engine_paths, engine_path_sources, manifest)
        if first_run:
            for local, n in first_run:
                print(f"  {local}: differs from upstream by {n} line(s), and "
                      f"no hash is recorded for it yet")
            sys.exit(f"precedent_vendor_engine FAIL: a file newly declared in "
                     f"{ENGINE_PATHS_KEY} is not identical to the upstream "
                     f"file it maps, so adopting it would discard whatever "
                     f"makes it different. Move that difference upstream (or "
                     f"make the file identical), then refresh again. Not "
                     f"waived by --force: on a first run nothing has told "
                     f"anyone what would be lost.")
        engine_paths_incomplete = _engine_paths_incomplete(ROOT, manifest)
        # `and not force`: found reproduced while testing this against the consumer
        # kind -- without it, `refresh --force` on a repo with a hand-edited
        # vendored file silently did NOTHING when BestPractice's FOLLOWED_BRANCH
        # hadn't moved, because this short-circuit ran before --force ever got a
        # chance to matter. --force exists specifically to repair a hand-edited
        # file; "the upstream commit is unchanged" must not override that.
        # An equal commit is not enough to call this current: the vendored
        # FILE SET has to match this kind's list too. Without that second
        # half, a repo whose engine predates a newly-added engine file could
        # never acquire it -- and would be told it was current forever.
        #
        # THE TRAP, reproduced end to end 2026-09-06 across all three of this
        # account's practice sets. `refresh` runs the VENDOREE's own copy of
        # this tool, which carries the file list it was vendored with. A
        # first run therefore writes the OLD set, replaces this file with the
        # new one, and stamps the NEW commit into the manifest. A second run
        # -- now executing the newer tool, which does know about the added
        # file -- hit this short-circuit on the matching commit and reported
        # "nothing to do", so the file never arrived and the manifest
        # asserted current the whole time. build_codeowners.py joined the
        # engine on 2026-09-06 for a stated reason (a shared set with declared
        # approvers and no way to enforce them); none of the three sets ever
        # received it, and someone hand-copied it into one of them, which is
        # what broke that repo's build_views.py. The hand-copy was a symptom.
        # Refresh still takes two passes when the tool must replace itself
        # first -- that is inherent to a self-updating tool -- but the second
        # pass now converges instead of lying.
        wanted_set = set(KINDS[kind]) | {'routing_scope.json'}
        set_incomplete = sorted(
            n for n in wanted_set
            if n not in set(manifest.get('files', []))
            or not (dest_tools / n).is_file())
        # A file this kind NO LONGER includes, still sitting on disk and
        # still recorded by the manifest, is the mirror of set_incomplete --
        # and it was not checked here, so the early exit below reported
        # "nothing to do" over a tree carrying a dead engine file. That made
        # the orphan PERMANENT: _remove_dropped_engine_files runs only after
        # a write, and once the commit matched there was never another write.
        # Found 2026-09-08 in three real practice sets, each carrying
        # `precedent_retire_path.py` after upstream renamed it to
        # `precedent_decommission.py` -- exactly the state
        # `decommission-deletes-files` exists to prevent, left behind by the
        # tool that distributes that practice.
        set_orphaned = sorted(
            n for n in manifest.get('files', [])
            if n not in wanted_set and (dest_tools / n).is_file())
        orphans_removed = False
        if set_orphaned and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but this "
                  f"repo's vendored engine still carries {len(set_orphaned)} "
                  f"file(s) this kind no longer includes "
                  f"({', '.join(set_orphaned)}) -- removing them.")
            _remove_dropped_engine_files(
                dest_tools, _previous_manifest(ROOT, manifest), kind)
            _rewrite_manifest_file_list(dest_tools, kind)
            orphans_removed = True

        # Hook analog of set_incomplete, above -- but the "wanted" hook names
        # are read from THIS commit's own listing at HOOK_SOURCE_DIR,
        # intersected with what THIS repo's own settings.json actually wires
        # (_wired_hook_names) -- never the full glob. Vendoring a hook this
        # repo never wired is the orphan hooks-on-disk-are-reachable exists
        # to catch; see _wired_hook_names's docstring for the incident.
        # No hook analog of set_orphaned here: a hook upstream stops shipping
        # is removed by _remove_dropped_hook_files inside _write_hook_files,
        # and an untracked retired one by retire_legacy_leftovers at the top.
        # Asked of _vendorable_hook_names, the same function _write_hook_files
        # uses to decide what to write -- see its docstring for the loop a
        # separate computation here caused.
        new_hook_names = _vendorable_hook_names(ROOT, engine_dir / 'hooks')
        # A hook this kind gets and this repo does not run yet -- see
        # HOOK_WIRING. Asked before the early exit for the same reason
        # hooks_incomplete is: a new hook upstream at an unchanged recorded
        # commit is exactly the case the early exit used to swallow.
        wiring_pending, _unresolved = _hook_wiring_plan(
            ROOT, kind if 'kind' in manifest else None, engine_dir / 'hooks')
        hooks_incomplete = sorted(
            n for n in new_hook_names
            if n not in set(manifest.get('hook_files') or [])
            or not (ROOT / HOOK_DEST_DIR / n).is_file())

        # CI-workflow analog of set_incomplete/hooks_incomplete, above --
        # see _ci_workflow_incomplete's own docstring for exactly what
        # counts. No analog of set_orphaned/set_incomplete's REMOVAL side
        # here: in a practice source a CI workflow this repo no longer
        # vendors is left alone, and in a consumer the removal already ran at
        # the top of this function (_remove_unapproved_workflows, via
        # retire_legacy_leftovers -- see CI_CONVERGES_KINDS).
        ci_incomplete = _ci_workflow_incomplete(ROOT, kind, engine_dir / 'ci-workflows', manifest)

        # tools/bootstrap.sh and anything else TEMPLATE_INSTANCES names. Not
        # waived or widened by --force: a diverged copy is reported and left
        # alone whatever the flags, which is why it is not in the drift
        # refusal above either. Reported before the early exit so a re-run
        # that has nothing else to do still says what the file lacks.
        template_plan = _template_instance_plan(ROOT, kind, engine_dir / 'templates',
                                                manifest)
        template_pending = _template_instances_pending(template_plan, manifest)
        _report_diverged_template_instances(ROOT, engine_dir / 'templates',
                                            template_plan)
        # AGENTS.md's template-written sections, on the same terms: an
        # unedited one is brought up to the template, an edited one is only
        # reported. See AGENTS_MD_TEMPLATES.
        agents_plan = _agents_md_plan(ROOT, kind, engine_dir / 'templates', manifest)
        agents_pending = _agents_md_pending(agents_plan, manifest)
        _report_agents_md(ROOT, engine_dir / 'templates', agents_plan,
                          reask_absent=not handed_over, commit=new_commit)
        retired_plan = _retired_agents_md_plan(ROOT, kind, engine_dir / 'templates')
        retired_noted = set(manifest.get(RETIRED_KEPT_NOTED_KEY) or ())
        _report_retired_agents_md(ROOT, retired_plan, noted=retired_noted)
        agents_pending = agents_pending or _retired_pending(retired_plan,
                                                            retired_noted)

        # Before the early exit, so a repo whose engine is already current
        # but whose catalogue pin is not -- the state a half-finished update
        # leaves -- is repointed by a plain re-run.
        catalogue_repointed = repoint_catalogue_pin(ROOT)

        gitignore_tmpl = (_gitignore_template_text(clone, new_commit)
                          if kind in GITIGNORE_KINDS else None)
        gitignore_pending = _gitignore_missing(ROOT, gitignore_tmpl)
        individual_pending = (any(_individual_hook_plan(ROOT, kind))
                              or individual_hook_copy_state(
                                  ROOT, clone, new_commit)[0] == 'past')
        _tmpl = _template_settings_text(clone, new_commit)
        _allow, _ask = _refresh_allow_rules(manifest.get('kind'), _tmpl, ROOT)
        allow_pending = bool(_read_only_allow_missing(ROOT, _allow, _ask))

        if new_commit == manifest.get('source_commit') and not force \
                and not set_incomplete and not hooks_incomplete and not ci_incomplete \
                and not engine_paths_incomplete and not template_pending \
                and not wiring_pending and not agents_pending \
                and not gitignore_pending and not individual_pending \
                and not allow_pending:
            # "Nothing to do" only when nothing was done: the orphan removal
            # just above runs in this same pass, and the line said "nothing
            # to do" right under the one reporting the deletion (very deep
            # check, 2026-10-05, pass 1).
            done = ((['removed the engine file(s) it no longer includes (above)']
                     if orphans_removed else [])
                    + (['repointed the catalogue pin (above)']
                       if catalogue_repointed else []))
            print(f"precedent_vendor_engine refresh: engine already current with "
                  f"{FOLLOWED_BRANCH} @ {new_commit[:12]} -- "
                  + (('only ' + ' and '.join(done) + '.') if done
                     else "nothing to do."))
            # Reported here too, and this is the case that matters MOST: a
            # session re-running refresh and being told "nothing to do" is
            # exactly the session that would otherwise conclude both halves
            # are current. Missed on the first version of this notice, which
            # only reported after a write -- so the second pass of a
            # self-replacing refresh, and every later re-run, stayed silent.
            _warn_catalogue_skew(ROOT, new_commit)  # ROOT, not `dest` -- see below
            _warn_legacy_status_records(ROOT)
            _report_retired_branch_names(ROOT)
            _judge_deferred_workflows()
            # An edited copy of the individual-set hook is said on every run,
            # this one included (a past rendering made this pass not early).
            _replace_past_individual_hook(ROOT, clone, new_commit)
            print_left_for_you()
            return 0

        if set_incomplete and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but this "
                  f"repo's vendored engine is missing {len(set_incomplete)} "
                  f"file(s) this kind now includes "
                  f"({', '.join(set_incomplete)}) -- refreshing anyway.")
        if hooks_incomplete and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but this "
                  f"repo's vendored hooks are missing {len(hooks_incomplete)} "
                  f"file(s) BestPractice now ships "
                  f"({', '.join(hooks_incomplete)}) -- refreshing anyway. "
                  + ("This is the one-time catch-up for a repo vendored before hooks "
                     "were tracked at all (manifest has no 'hook_files' yet)."
                     if 'hook_files' not in manifest else
                     "Each is wired in this repo's settings.json but missing from "
                     "disk or from the manifest's 'hook_files'; this refresh writes "
                     "and records it, so the next run at this commit is a no-op."))
        if wiring_pending and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but this "
                  f"repo does not yet run {len(wiring_pending)} hook "
                  f"entr{'y' if len(wiring_pending) == 1 else 'ies'} its kind "
                  f"gets ({', '.join(sorted({n for _e, _m, n, _a in wiring_pending}))}) "
                  f"-- refreshing anyway.")
        if ci_incomplete and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but this "
                  f"repo's CI workflow file(s) need attention "
                  f"({', '.join(ci_incomplete)}) -- refreshing anyway.")
        if template_pending and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but a "
                  f"template-instanced file needs bringing up to date or "
                  f"recording ({', '.join(r for _s, r, a in template_plan if a != 'diverged')}) "
                  f"-- refreshing anyway.")
        if agents_pending and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but "
                  f"{AGENTS_MD}'s template sections need bringing up to date "
                  f"or recording -- refreshing anyway.")
        if engine_paths_incomplete and new_commit == manifest.get('source_commit'):
            print(f"NOTICE: the recorded commit already matches, but "
                  f"{ENGINE_PATHS_KEY} has changed or is not yet recorded "
                  f"({', '.join(engine_paths_incomplete)}) -- refreshing anyway.")

        self_before = _sha256(HERE) if HERE.is_file() else None
        before = _previous_manifest(ROOT, manifest)
        written = _write_engine_files(dest_tools, engine_dir, new_commit, kind,
                                      seeded_from=off_branch)
        if catalogue_repointed:
            written.append(catalogue_repointed)
        # AFTER the write, and using the manifest as it was BEFORE it:
        # _write_engine_files rewrites `files` from the current KINDS list, so
        # by then the dropped name is already gone from the record and there
        # is nothing left to find it by. `manifest` is the copy loaded at the
        # top of this function, which is the one that still remembers.
        _remove_dropped_engine_files(dest_tools, before, kind)
        # Wire first, then vendor: _write_hook_files is still gated on what
        # settings.json wires, so the entries it needs have to be there
        # before it looks. Never the other way round -- a file written
        # before its entry is an orphan if the wiring step then stops.
        if _apply_hook_wiring(ROOT, kind if 'kind' in manifest else None,
                              engine_dir / 'hooks'):
            written.append(ROOT / '.claude' / 'settings.json')
        written += _write_hook_files(ROOT, engine_dir / 'hooks',
                                     previous=before)
        # A consumer's only: SETTINGS_TEMPLATE is the consumer adapter, and a
        # manifest with no kind gets nothing guessed for it, exactly as
        # _apply_hook_wiring leaves it (check_vendor_engine_wires_a_new_hook_
        # into_an_installed_repo's control, which main's test failed on
        # 2026-10-14 when this ran for every repo).
        _tmpl = _template_settings_text(clone, new_commit)
        if _apply_read_only_allow(
                ROOT, *_refresh_allow_rules(manifest.get('kind'), _tmpl, ROOT)):
            if ROOT / '.claude' / 'settings.json' not in written:
                written.append(ROOT / '.claude' / 'settings.json')
        # Before the next session start, when a hook just wired may write a
        # per-machine file this line keeps out of history.
        if _merge_gitignore(ROOT, gitignore_tmpl):
            written.append(ROOT / '.gitignore')
        written += _apply_individual_hook(ROOT, kind, clone, new_commit)
        written += _replace_past_individual_hook(ROOT, clone, new_commit)
        ci_refreshed, ci_catchup, ci_replaced = _refresh_ci_workflow_files(
            ROOT, kind, engine_dir / 'ci-workflows', manifest)
        written += [ROOT / rel for rel in ci_refreshed + ci_replaced]
        template_rewritten = _refresh_template_instances(
            ROOT, kind, engine_dir / 'templates', manifest, template_plan)
        written += [ROOT / rel for rel in template_rewritten]
        agents_rewritten = _refresh_agents_md(ROOT, engine_dir / 'templates',
                                              manifest, agents_plan)
        if agents_rewritten:
            written.append(ROOT / AGENTS_MD)
        # Planned again here: the refresh above may have rewritten sections,
        # which moves every span below them.
        retired_plan = _retired_agents_md_plan(ROOT, kind, engine_dir / 'templates')
        for f in (_apply_retired_agents_md(ROOT, retired_plan)
                  + _record_retired_kept(ROOT, retired_plan, retired_noted)):
            if f not in written:
                written.append(f)
        if engine_paths or manifest.get('engine_paths_sha256'):
            written += _write_engine_paths(ROOT, engine_paths,
                                           engine_path_sources, manifest)
    finally:
        shutil.rmtree(engine_dir, ignore_errors=True)
    if _note_workflow_changes_in_readme(ROOT, new_commit):
        written.append(ROOT / 'README.md')
    # The engine is whole now, so a judgment that could not import it at the
    # top of this pass runs here.
    _judge_deferred_workflows()
    # The commit this repo was on BEFORE the refresh. A second pass reads a
    # manifest the first pass already rewrote, so it is handed the first
    # pass's answer: "(was e8a2bc67cc8d)" on a repo that had been at
    # 37fc3b55 until a moment earlier, 2026-09-28.
    was = os.environ.get(_WAS_COMMIT_ENV) or manifest.get('source_commit') or '?'
    print(f"precedent_vendor_engine refresh OK ({kind}): {len(written)} file(s) refreshed "
          f"from {ref if ref else FOLLOWED_BRANCH} @ {new_commit[:12]} (was {was[:12]})")
    if ci_refreshed:
        print(f"precedent_vendor_engine refresh: refreshed {len(ci_refreshed)} CI "
              f"workflow file(s) to the current template ({', '.join(ci_refreshed)}).")
    for rel in ci_replaced:
        print(f"precedent_vendor_engine refresh: CI workflow replaced: {rel} "
              f"was a hand-made or hand-edited copy, and is now upstream's "
              f"template, unmodified. Its old content stays in git history.")
    if template_rewritten:
        print(f"precedent_vendor_engine refresh: brought {', '.join(template_rewritten)} "
              f"up to the current template -- it carried no local edits.")
    if agents_rewritten:
        print(f"precedent_vendor_engine refresh: brought {len(agents_rewritten)} "
              f"{AGENTS_MD} section(s) up to the current template -- none carried "
              f"local edits: {', '.join(repr(k) for k in agents_rewritten)}.")
    # EVERY RUN, with the reason. This is the whole difference between a
    # declared local workflow and `--force`: force is a decision taken once
    # and never seen again, while a declaration announces itself for as long
    # as it stands, so nobody inherits an exemption they cannot see.
    # A converging kind's declarations were settled at the top of the run
    # (retire_legacy_leftovers -> _settle_local_declarations).
    for rel, why in sorted(local_ci_workflows(ROOT).items()):
        if kind in CI_CONVERGES_KINDS:
            continue
        print(f"LOCAL (not refreshed, by declaration): {rel} -- {why}")
    if ci_catchup:
        print(f"NOTICE: precedent_vendor_engine refresh: recording a baseline hash "
              f"for {len(ci_catchup)} CI workflow file(s) this manifest never tracked "
              f"before ({', '.join(ci_catchup)}) -- vendored before this feature "
              f"existed. Not rewritten this run, so a hand customization is never "
              f"silently discarded -- run `refresh` again to pick up template "
              f"changes now that a baseline is recorded.")
    # ROOT, not `dest`: refresh()'s local for the repo being refreshed is
    # `dest_tools` (ROOT / 'tools'), and there has never been a `dest` here.
    # Landed 2026-09-06 as a NameError that crashed EVERY refresh, after the
    # files were already written and "refresh OK" already printed -- so the
    # run looked half-successful and its exit code was the only tell. Fixed
    # concurrently and identically by two sessions; the harness case for the
    # already-current branch came from this one.
    _warn_catalogue_skew(ROOT, new_commit)
    _warn_legacy_status_records(ROOT)

    # THE SECOND PASS, and why it is not optional. The file list for a kind
    # lives in THIS module, and a refresh runs the copy that is already
    # vendored -- the stale one. So the run that first brings a newly added
    # engine file's name into the repo is also the run that cannot copy it:
    # it works from the old list, writes the new tool, and stops one file
    # short, silently. Seen twice in one day (2026-09-06): `kind` stayed
    # absent from three sets' manifests for a whole cycle, and
    # build_codeowners.py reached none of them. Re-running once, with the
    # just-written tool, closes it. Guarded by an environment variable so
    # the second pass cannot start a third.
    if (self_before is not None and _sha256(HERE) != self_before
            and not os.environ.get(_SECOND_PASS_ENV)):
        print("precedent_vendor_engine refresh: this refresh replaced the "
              "vendoring tool itself, so its own file list may have changed "
              "-- running once more with the new copy.")
        # The second pass runs every sweep again and prints the one list, so
        # this pass hands its findings over rather than printing them: what
        # the second pass finds again it says in its own words, and what it
        # cannot find again (a section this pass just recorded as absent) it
        # prints from here. Clearing without handing over lost exactly those
        # until 2026-09-28 -- see _CARRIED_LEFT.
        carried = json.dumps(_LEFT_FOR_YOU + _CARRIED_LEFT)
        _LEFT_FOR_YOU.clear()
        _CARRIED_LEFT.clear()
        r = subprocess.run(
            [sys.executable, str(HERE), 'refresh', str(clone), '--force']
            + (['--from-ref', ref] if ref else []),
            env={**os.environ, _SECOND_PASS_ENV: '1', _CARRIED_LEFT_ENV: carried,
                 _WAS_COMMIT_ENV: (os.environ.get(_WAS_COMMIT_ENV)
                                   or manifest.get('source_commit') or '')})
        if r.returncode != 0:
            return r.returncode

    _warn_bare_sync_invocations(ROOT)
    _report_retired_branch_names(ROOT)
    print_left_for_you()
    print("next: review the diff, then `python3 tools/precedent_sync_views.py "
          "--repo .` (a refresh changes what the loader renders, so `--check` "
          "is expected to FAIL until the sync has run), review that diff too, "
          "run this repo's own light check, then commit the two together.")
    return 0


_BARE_SYNC_RE = re.compile(r'\bpython3\s+\S*precedent_sync_views\.py(?![^\n]*--repo)')


def _warn_bare_sync_invocations(root):
    """Name every wiring file that still invokes precedent_sync_views.py
    without `--repo`, which the engine has refused since 2026-09-10.

    The engine's manifest does not cover tools/bootstrap.sh, the harness
    hooks or the instructions file -- those are instantiated from templates
    and adapted, so a refresh cannot rewrite them. Measured 2026-09-14 on a
    consumer vendored six days earlier: its refreshed engine refused the
    bare `--check` its own bootstrap.sh runs at every session start, so
    every session opened with a WARN naming a fix that failed the same way.
    Nothing in the refresh had told it (practice: change-updates-its-docs --
    the mechanism moved, the wiring that calls it did not).

    Since 2026-09-25 an UNEDITED tools/bootstrap.sh is brought up to the
    template by refresh itself (TEMPLATE_INSTANCES), so a hit there now
    means a copy with local edits, which refresh reports as DIVERGED and
    never rewrites.
    """
    candidates = [root / 'tools' / 'bootstrap.sh', root / 'AGENTS.md',
                  root / 'CLAUDE.md']
    hooks = root / '.claude' / 'hooks'
    if hooks.is_dir():
        candidates += sorted(hooks.glob('*.sh'))
    hits = []
    for path in candidates:
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if 'precedent_sync_views.py' in line and _BARE_SYNC_RE.search(line) \
                    and not line.lstrip().startswith('#'):
                hits.append(f'{path.relative_to(root)}:{n}')
    if hits:
        print("NOTICE: precedent_sync_views.py is invoked WITHOUT --repo in "
              + ', '.join(hits)
              + " -- the refreshed engine refuses that call, so a session-start "
                "check there will WARN on every session and name a fix that "
                "fails the same way. Re-instantiate tools/bootstrap.sh and the "
                "harness hooks from upstream's templates/, or add `--repo .` "
                "to each line; a refresh never rewrites a file carrying local "
                "edits, nor an instructions-file section that carries any.")


def fresh():
    try:
        manifest_path = ROOT / 'tools' / MANIFEST_NAME
        if not manifest_path.is_file():
            return 0
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        repo, recorded = manifest.get('source_repo'), manifest.get('source_commit')
        if not repo or not recorded:
            return 0
        try:
            out = subprocess.run(['git', 'ls-remote', repo, FOLLOWED_BRANCH],
                                 capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return 0  # genuinely unreachable -- stays silent, same as checkin.py's fresh()
        head = out.stdout.split()[0] if out.returncode == 0 and out.stdout else ''
        if head and head != recorded:
            print(f"NOTICE: BestPractice's vendored engine has moved ({head[:12]}; your base "
                  f"{recorded[:12]}) -- refresh with "
                  f"`python3 tools/precedent_vendor_engine.py refresh <bestpractice-clone>`.")
        elif not head and out.returncode != 0:
            err = (out.stderr or '').strip().splitlines()
            err = err[-1] if err else 'no output'
            print(f"COULD NOT VERIFY: couldn't reach {repo} to check the vendored engine's "
                  f"freshness -- `git ls-remote` failed ({err}). This is NOT the same as "
                  f"'confirmed fresh': if you need to know, verify directly instead of "
                  f"trusting this silence.")
    except Exception:
        pass
    return 0


def _credential_reminder(where):
    """Print, at the vendor-update moment, whether this environment can
    reach its private practice sources at all.

    WHY HERE (asked for by Morgan, 2026-09-09). An update to the vendored
    engine is the one moment somebody is deliberately looking at how a repo
    gets its practices -- and it is also when a new engine file arrives that
    the environment may not be configured for. A credential that was never
    set produces no error at any other time: the sources simply are not
    there, and a session reads the universal catalogue believing it has
    them all. See tools/precedent_source_credentials.py for what that costs
    and what was measured about the fix.

    Never gates. A vendor update is not the place to refuse work over an
    environment setting (practice: fail-gracefully)."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_source_credentials as psc
    except ImportError:
        return
    line = psc.remind(where, prefix='precedent_vendor_engine')
    if line:
        print(f"\n{line}")


def _cli_record_ci(rest):
    """CLI body of `record-ci`. Clone-free, like `fresh` -- unlike `status`/
    `refresh`, it never reads BestPractice at all, only this repo's own
    manifest and its own CI workflow file(s) on disk, exactly what
    record_ci_workflow_files() needs.

    THE GAP THIS CLOSES. record_ci_workflow_files() already does the right
    thing -- record what's on disk now, touch no content -- but before this
    it was reachable only from inside precedent_install.py/precedent_
    bootstrap_source.py at initial install, or by importing the module and
    calling it directly (which is what fixing two real consumer repos'
    stale post-hand-fix hashes took, 2026-09-19, since neither repo's
    session could run a full `refresh` against a live BestPractice clone
    mid-incident without either leaving the hash stale -- refused by the
    next refresh -- or accepting `refresh --force`
    overwriting the hand-authored fix with the generic template). A session
    in that position needs a supported way to say "this content is correct
    now, just re-baseline" without a clone and without risking an overwrite;
    this is that command.

    Also runs _remove_retired_ci_workflow_files first, so a `record-ci` run
    on a manifest with a stale retired entry does not leave it stranded."""
    if rest:
        sys.exit(f"precedent_vendor_engine FAIL: unknown argument(s) to "
                 f"record-ci: {', '.join(rest)}.")
    dest_tools = ROOT / 'tools'
    manifest = _load_manifest(dest_tools)
    kind = manifest.get('kind', DEFAULT_KIND)
    _remove_retired_ci_workflow_files(ROOT, manifest, kind)
    before = dict(_load_manifest(dest_tools).get('ci_workflows_sha256') or {})
    written = record_ci_workflow_files(ROOT, kind)
    if not written:
        sys.exit(f"precedent_vendor_engine FAIL: no {MANIFEST_NAME} at "
                 f"{dest_tools} to record into -- run `seed` first.")
    after = dict(_load_manifest(dest_tools).get('ci_workflows_sha256') or {})
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    if changed:
        print(f"precedent_vendor_engine record-ci OK ({kind}): re-recorded "
              f"{len(changed)} CI workflow file hash(es) from what's on disk "
              f"right now ({', '.join(changed)}). Content was not touched -- "
              f"this only updates {MANIFEST_NAME}.")
    else:
        print(f"precedent_vendor_engine record-ci ({kind}): already matches "
              f"what's on disk -- nothing to do.")
    return 0


def main():
    args = sys.argv[1:]
    if args and args[0] == 'fresh':
        return fresh()
    if args and args[0] == 'record-ci':
        return _cli_record_ci(args[1:])
    if args and args[0] == 'drop-retired':
        return _cli_drop_retired(args[1:])
    if args and args[0] == 'repin-kept':
        return _cli_repin_kept(args[1:])
    if args and args[0] == 'judge-kept':
        return _cli_judge_kept(args[1:])
    if len(args) < 2 or args[0] not in ('seed', 'status', 'refresh'):
        sys.exit(__doc__)
    if args[0] == 'seed':
        rest = args[2:]
        kind = DEFAULT_KIND
        if '--kind' in rest:
            i = rest.index('--kind')
            if i + 1 >= len(rest):
                sys.exit("precedent_vendor_engine FAIL: --kind needs a value "
                         f"({', '.join(sorted(KINDS))}).")
            kind = rest[i + 1]
            rest = rest[:i] + rest[i + 2:]
        if kind not in KINDS:
            sys.exit(f"precedent_vendor_engine FAIL: --kind must be one of "
                     f"{', '.join(sorted(KINDS))}, got {kind!r}.")
        off_main = '--off-main' in rest
        rest = [a for a in rest if a != '--off-main']
        if rest:
            sys.exit(f"precedent_vendor_engine FAIL: unknown argument(s) to seed: "
                     f"{', '.join(rest)}.")
        written = seed(args[1], kind=kind, off_main=off_main)
        print(f"SEEDED ({kind}): {len(written)} engine file(s) into "
              f"{pathlib.Path(args[1]).resolve() / 'tools'}")
        for f in written:
            print(f"  wrote {f}")
        return 0
    clone = _clone_or_die(args[1])
    global _CLONE_ARG
    _CLONE_ARG = args[1]
    if args[0] == 'status':
        rc = status(clone)
        _credential_reminder(ROOT)
        return rc
    rest = args[2:]
    ref = None
    if '--from-ref' in rest:
        i = rest.index('--from-ref')
        if i + 1 >= len(rest):
            sys.exit("precedent_vendor_engine FAIL: --from-ref needs a value "
                     "(a commit or ref inside the clone).")
        ref = rest[i + 1]
        rest = rest[:i] + rest[i + 2:]
    unknown = [a for a in rest if a not in ('--force', TAKE_ANYWAY_FLAG)]
    if unknown:
        sys.exit(f"precedent_vendor_engine FAIL: unknown argument(s) to "
                 f"refresh: {', '.join(unknown)}.")
    if ref is not None:
        resolved = _rev(clone, ref)
        if not resolved:
            sys.exit(f"precedent_vendor_engine FAIL: --from-ref {ref!r} does "
                     f"not resolve in {clone}.")
        ref = resolved
    rc = refresh(clone, force='--force' in args, ref=ref,
                 take_anyway=TAKE_ANYWAY_FLAG in rest)
    _credential_reminder(ROOT)
    return rc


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
