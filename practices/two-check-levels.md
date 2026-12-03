---
slug:        two-check-levels
title:       "Two named check levels: a fast one for every commit, a full one before merge"
tier:        on-demand
severity:    default
applies_to:  ["AGENTS.md", "CLAUDE.md", "GLOSSARY.md", "**/GLOSSARY.md"]
applies_to_why: "The files its check reads: the instructions file (AGENTS.md, or CLAUDE.md where there is none) that names the two levels, and the glossary that defines them. Naming the levels happens in those files, so the path channel fires at that moment. Decided: phase 4 routing pass; real paths, Morgan, 2026-10-01 (\"Booked, attach both shared sets, and do both Tier 2 items (and note as a possibility for the future in a Todo the other tier 2 items to consider)\", strength: assented -- one yes over a batch; corrected 2026-10-05)."
occasion:    "naming what \"run the checks\" means in a repo"
gates:       []
index_clause: "name a fast check and a full check; say which gates what"
checked_by:  "tools/precedent_check.py"
defines:     ["light check", "deep check"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork); real paths, index line dropped: Morgan, 2026-10-01 (\"Booked, attach both shared sets, and do both Tier 2 items (and note as a possibility for the future in a Todo the other tier 2 items to consider)\", strength: assented -- one yes over a batch; corrected 2026-10-05); the two uses of \"deep check\" separated: Morgan, 2026-10-06 (strength: assented -- he delegated the wording)"
source_practice_number: 44
---
## Rule
A repo of any size ends up wanting two different things when it
says "check this": a fast, cheap sanity pass a session runs constantly
without thinking about it, and a slower, complete audit that gates a merge.
Give the two levels fixed, distinct names in the repo's own
[GLOSSARY.md](https://github.com/alex137/BestPractice/blob/staging/templates/GLOSSARY.md.template) — a plain pair like *light
check* and *deep check* reads well, but any repo-chosen pair is fine — so a
person or a session can ask for one or the other unambiguously ("run the
light check before you commit that" vs. "this needs a deep check before we
merge") instead of re-describing what "check" means every time.
Where the full level is called the deep check, it is the check before a
push; a person asking for a "deep check" by name additionally gets the
whole-repo read [deep-check](deep-check.md) describes.

## Detail
**The fast level holds one cheap, mechanical audit, and it runs on every
commit path.** At minimum: conflict markers, invalid JSON or YAML syntax
(a practice file's own frontmatter included), secret-shaped strings (an
Amazon Web Services (AWS)-style key ID, a Privacy-Enhanced Mail (PEM)
private-key header, a token), and broken relative doc links. Run it before
every commit, and wire it into the repo's commit or push gate (a local
hook) so it binds even when a session forgets. Add a CI job only where
changes arrive that no session checked, such as a consuming repo taking
contributions from forks; a practice source runs none
([source-sets-run-no-ci](source-sets-run-no-ci.md)). A style linter
(accidental strikethrough, unlinked references, unglossed acronyms) is a
complementary tool, not a substitute: this is the broader, cheaper net for
"something obviously went wrong" that is not a style question.

**Where a repo installs a vendored practice layer, the fast level also
checks the install is real**, not a plain copy: the tracking manifest
exists, parses, has at least one entry, and every recorded path exists on
disk. Where materialization writes per-source check scripts, it can also
confirm each one traces back to a declared source, which catches a script
hand-dropped into the output directory, where the next sync silently
deletes it. **Attribute through the committed provenance record** (the
consumer's `MANIFEST.json`), never by re-resolving sources at check time: a
private source resolves only through a sibling clone or a person's own
config, neither of which a bare CI checkout has. So a file with no manifest
record is the real orphan and fails; a recorded file whose source is not
reachable here is unverifiable, not orphaned, and is skipped; only a
recorded file whose source *is* reachable gets its bytes checked.

**The deep check must run each gate in the SHAPE continuous integration (CI)
runs it.** Naming the commands is not enough if CI runs one of them
differently — sharded across jobs, behind a flag, with an environment
variable set. A definition that names the bare command certifies a shape
nobody ships, and the session gets a green answer with authority behind it.

**Deliver it as one command, not as an instruction to remember.** Where CI
splits a gate, the repo's own tool grows a mode that runs every shape in
sequence — the shards partition the work, so the pair costs about what one
run costs rather than double. A sentence telling sessions to run two extra
commands is a sentence that gets skipped exactly when time is short, which
is the drift this practice's own **Why** already names.

**Say what that mode does not prove.** Running CI's command shape locally is
not running CI: the environments differ, and a check keyed to something only
one of them has will disagree. Green on the local shape means the shape is
not what breaks. It does not mean CI is green, and a mode that implies
otherwise repeats the failure it was built to fix.

**A failing test in the deep check belongs to whoever shipped it, and "it
fails on the base branch too" is never where that ends.** In a repository
that resolves practice sources, most of the tests its deep check runs were
written somewhere else and materialized in, and the generated driver
(`tools/checks/tests/run_all.sh`) names each failing test's source. A
failing one is a bug in that source: fix it there and report it there, from
a session rooted in that source's repository or with a hand-off to one.
Noting it as pre-existing is true and changes nothing, because nothing else
routes it home — it stays red in every repository that carries it, and a red
suite everyone has learned to read past no longer gates anything.

**The source's half: its own push check runs its tests a second time shaped
like a consumer**, with git ignoring what consuming repositories commonly
ignore ([tools/precedent_consumer_shape.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_consumer_shape.py)),
so a test that only works in its home layout fails before it ships. A test
that plants a fixture file stages it with `git add -f`, never a plain
`git add`.

**A run that only reads pushes no receipt.** A reader, a dry run or a
session working in a scratch copy sets `PRECEDENT_NO_SHARED_PASS=1` before
the deep check, because the receipt is a write to origin that the session
was never given. Whether the default should turn round is an open item
([todo-2026-12-02-read-only-runs-push-no-receipt](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-12-02-read-only-runs-push-no-receipt.md)).

**A branch that adds many files runs the landing's full check itself**,
before its reader does, rather than leaving the first full run to the
landing.

## Why
Without named levels, "run the checks" is ambiguous between two
very different costs, and the drift goes one of two ways: sessions run the
expensive audit so often that it gets skipped when time is short, or they
run only the cheap pass and the expensive one quietly stops happening
before merges. Naming the two levels separately keeps both cadences
legible: the fast one stays cheap enough to run on every commit path with
no friction, the full one stays a deliberate, named gate that is obviously
missing if it's skipped.

## Story
No dated incident was recorded for the rule itself. The rule identifies a drift with two
directions, and naming both is what makes the case.

Without named levels, "run the checks" is ambiguous between two very
different costs, and the ambiguity resolves itself badly one of two ways.
**Either sessions run the expensive audit so often that it gets skipped
when time is short** -- the gate is dropped precisely when the work is most
rushed -- **or they run only the cheap pass, and the expensive one quietly
stops happening before merges**, with nothing marking its absence.

Both endpoints look locally reasonable while they are happening, which is
why the fix is naming rather than discipline.

Named levels keep both cadences legible. The fast one stays cheap enough to
run on every commit path without friction, and the full one stays a
deliberate, named gate that is obviously missing when it is skipped -- and
"obviously missing" is the whole property being bought.

The rule deliberately does not mandate the words. Any repo-chosen pair is
fine, provided the pair is fixed and written in the repo's own glossary,
because the value is in the distinction being nameable, not in the names.

**What the fast level holds was folded in on 2026-09-28**, from the shared
set for repository maintenance, whose `light-check` practice said it: the
minimum audit list, the CI wiring, the install-is-real extension and the
committed-manifest lesson above. Morgan approved folding the overlap in, on
a session's recommendation (strength: assented). The set's copy stays there
for now because it also carries that set's own implementation of the audit,
a check script that did not move.

**Real paths from 2026-10-01.** The reduction pass for precedent-individual's session-start file ([the session-file open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-09-30-session-file-cut-to-4000.md)) gave this rule the files its check reads -- the instructions file and the glossary -- in place of `**`, so it leaves the occasion index and fires where the levels are named. Morgan approved (strength: decided): *"Booked, attach both shared sets, and do both Tier 2 items (and note as a possibility for the future in a Todo the other tier 2 items to consider)"*

**2026-10-06: the asked-for deep check separated from the push suite.** The
2026-10-05 very deep check found "deep check" meaning two things in
universal once [deep-check](deep-check.md) was folded in: this rule's push
suite, and a whole-repo read started by asking for one by name. The Rule now
says the check before a push is the deep check, and asking for one by name
adds the read. Morgan, 2026-10-06 (strength: assented -- he delegated the
wording).

**2026-10-17: the receipt the deep check pushes is said.** The very deep
check that day found that a pass of the push check pushes a receipt to
origin and no document said a check does; a helper running it bare in a
scratch worktree had pushed one. The Install now says it, and so does the
run's own line. Chosen by the session under Morgan's delegation of
2026-10-17: "Fix the other issues you found including the checks that
never run. Tell me what you decide. I will be offline so don't wait for
me. Approved, act, and Booked."

**2026-09-05: the committed manifest.** Behind the Detail's paragraph on
attributing a vendored file through the committed manifest. In a repository
that installs a shared set, a first attempt at the provenance check resolved
sources live and failed fourteen files on the next push, every one
legitimately sourced from a private set a GitHub Actions checkout cannot
reach. Fixed the same day by attributing through the committed manifest
instead.

**2026-09-21: the shape CI runs.** Behind the Detail's "The deep check must
run each gate in the SHAPE continuous integration (CI) runs it." In the
repository that wrote this practice, the deep check's definition named five
commands, and CI split one of them across two jobs using variables no local
run sets. The filter path those variables select was therefore code **no
local run ever executed** — and it held a crash. The full local suite
reported `244 passed, 0 failed` while both sharded CI jobs died before their
first verdict. The session had run the whole deep check, seen it green, and
opened a pull request on that basis.

**2026-09-25: a fixture under an ignored path.** Behind the Detail's
`git add -f` for a test that plants a fixture file. A test staged a fixture
under `vendor/` with a plain `git add`. It passed on every run in its
source, where nothing ignores `vendor/`, and failed for days in a consuming
repository whose dependency manager's `vendor/` was ignored — each session
there calling it pre-existing and moving on, since the test was not theirs
and nothing said whose it was.

**2026-12-02: two read-only runs wrote anyway.** A reader running the deep
check, and later a worker told to touch no branch but its own, each found
that the check had pushed a pass receipt to the receipt branch.

**2026-12-02: the full check ran first at the landing.** A branch adding
many files went to its reader after the light check only; the landing's
full check was the first to run, and it refused.

## Install
**In a repository on the Precedent loader the two levels are fixed**
(this was the AGENTS.md template's "Two check levels" section in full until
2026-10-31; the template now keeps the two commands and points here):

- **Light check** -- `python3 tools/doc_lint.py` on the markdown you
  touched. Fast, run before every commit without thinking about it. Gates
  a commit.
- **Deep check** -- `python3 tools/precedent_push_check.py`, run bare, plus
  the repository's own audits. It is what the push hook runs, at the tier
  the branch gets: a quick basic tier for a working branch, and for
  `staging` and `main` the full list -- the practice sweep, the drift
  check of the generated views, the leak gate, the Markdown lint and
  `bash tools/checks/tests/run_all.sh` (`--list` says what runs). Gates a
  push and a merge. For the practice sweep alone, `python3
  tools/precedent_check.py --full-sweep`; the bare command runs only a
  slice. `run_all.sh` runs the tests materialized from the repository's
  sources and names each failing test's source: a failing one is that
  source's bug, fixed and reported there -- never noted as pre-existing.

This repo's own [tools/doc_lint.py](https://github.com/alex137/BestPractice/blob/staging/tools/doc_lint.py) is
already the fast pass — it scans only the markdown a session touched — and
[tools/practice_audit.py](https://github.com/alex137/BestPractice/blob/staging/tools/practice_audit.py) is already the full one
— the public-safe scrub, baseline-hash checks, and everything else that
needs the whole repo. Naming them is the only step this practice adds: pick
the repo's own pair of names, add both to `GLOSSARY.md` with what each one
actually runs, and reference the names (not just the script paths) in the
merge runbook ([merge-runbook](merge-runbook.md)) and in any CI wiring ([convention-to-audit](convention-to-audit.md)). A repo that
adds its own extra fast checks (secret-shaped strings, conflict markers,
JSON/YAML syntax) folds them into the "light" name rather than inventing a
third gate — two named gate levels is the right number for almost every repo.
Those four are already run everywhere by the engine's own `light-check` check
in [tools/precedent_check.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_check.py) (since 2026-10-05,
ported from the repository-maintenance set), so a repo gets the minimum audit
without writing one.

**This engine's deep check writes to origin.** A pass of
[tools/precedent_push_check.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_push_check.py)
is recorded against the tree and also pushed as a small receipt -- the
files named by hash, none of their content -- to a receipt branch on
origin, so another checkout of the same files skips the run; the run's
own line says it pushed, and to which branch. `PRECEDENT_NO_SHARED_PASS=1`
turns both the push and the reading of receipts off, which a helper in a
scratch worktree sets.

**A rare, on-request audit is not a third level, and does not count against
that.** The test is whether a session has to run it to land work. Something
that gates a commit, a push, or a merge is one of these two levels and must
fold into one of the two names; something a person asks for by name, that no
gate ever waits on, is a separate mechanism and gets its own name — this
repo's own [very-deep-check](https://github.com/alex137/BestPractice/blob/staging/practices/very-deep-check.md) is exactly that, and is
named separately for exactly that reason. What this rule forbids is a third
*gate*, because that is what puts a session in the position of guessing which
checks it must run before it can commit.
