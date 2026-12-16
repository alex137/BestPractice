---
slug:        session-load-budget
title:       Every always-loaded surface carries a declared ceiling, in every repo in force
tier:        on-demand
severity:    default
applies_to:  ["AGENTS.md", "CLAUDE.md", "**/AGENTS.md", "**/CLAUDE.md", "templates/*AGENTS.md*", "tools/session_load_budgets.json"]
applies_to_why: "Its own applies_to, and a tight locus for once: what a session loads before its first turn is a short, known list of files, and the registry declaring their ceilings is the other file a change here touches. Decided: 2026-09-11, when the practice landed."
occasion:    "adding to a file every session loads, or asking what a session pays before it starts work"
gates:       []
index_clause: "declare a ceiling for what every session loads; reduce by archiving"
checked_by:  "tools/precedent_check.py"
defines:     ["always-loaded surface", "session load"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-09-11"
approved_by: "Morgan, 2026-09-11 (strength: decided) -- asked whether the very deep check reviews token cost across this repo and the repos it calls, and said the review and the reduction that follows it should be a rule; caps warn on the way into pre-staging and refuse into staging, Morgan, 2026-09-30 (strength: decided); no raise before a reduction pass, offsets excepted, Morgan, 2026-10-08 (strength: decided); one declared total refuses and the parts are reported, Morgan, 2026-10-28 (strength: decided): \"Go, one number everywhere\""
---
## Rule
**Everything a session loads before it does any work carries a declared
ceiling, and every ceiling lives in one registry** —
[tools/session_load_budgets.json](https://github.com/alex137/BestPractice/blob/staging/tools/session_load_budgets.json):
the instructions file, anything it includes, the generated resident block
and the session-start file. A loaded surface missing from the registry is a
finding; so is one over its ceiling that the change being checked grew.
Growth from a source the change did not touch is printed as "OVER by", for
the person to decide ("The registry and its findings", in Detail).

**Where a repository declares one total, `session_load_tokens`, that total
is the only budget that refuses**; every part is measured and reported. A
repository with no total keeps the per-part budgets ("One declared total").

**Measure every repo in force, not the one you are rooted in.** The cost is
the sum of every attached source, and a cap on one part is not a cap on the
whole.

**Reduce by moving, never by deleting.** Ask of each part "would a session
hit this today", never "how big is it". The moves and the report they owe
are [reduction-pass](reduction-pass.md)'s.

**Only the person raises a budget**: show the number before and after, ask,
and record their own words in the registry's `approved_budgets`. A formula,
fallback or newly summed source that makes a number bigger is a raise too.
Never raise one to make a red check green, never before you are blocked,
and when one blocks you, do a reduction pass first. The exceptions are an
offset and a set the person asked to add ("Raising a budget"). Say any
budget change in the reply's Boildown.

**Over a cap, the quick check warns and the full check refuses.** Tell the
person it must be brought under before the full check will pass it.

**When the resident cap refuses a new practice, the person picks what comes
out**: list the resident practices with what each costs, recommend one, and
wait for an answer.

## Detail
**What counts as an always-loaded surface.** Anything in a session's context
before its first turn: `AGENTS.md` and `CLAUDE.md` (and whichever of the two
the harness reads), the generated resident block and occasion index inside
them, `.precedent/SESSION_PRACTICES.md`, and each attached source's own
instructions file. Not: a practice's Rule pulled on occasion, a spec read
because somebody asked, or anything reached through a link. The line is
whether a session pays for it having decided nothing.

**Two ceilings that are not the same ceiling.** `resident_block_tokens` is a
hard build cap — [tools/build_views.py](https://github.com/alex137/BestPractice/blob/staging/tools/build_views.py) refuses to
generate a resident block over it, so the trade is forced at the moment
somebody promotes a practice. A surface `ceiling` is a review trigger: it
fails the check, and what it asks for is a reduction pass, not a deletion.
**The occasion index is capped where it grows.** Each practice source declares its own share of every
consumer's index as `occasion_share_tokens` in its `precedent-source.json`,
and `build_views.py` refuses to build that source over it. A repository
with no `occasion_index_tokens` of its own is capped at the sum of its
declared sources' shares plus `repo_local_occasion_tokens` for its own
`local/` practices, so a set that grows is refused in the set, not in every
repository that uses it.
`section_review_tokens` is neither — it is the size at which
[tools/very_deep_check.py](https://github.com/alex137/BestPractice/blob/staging/tools/very_deep_check.py)'s SESSION LOAD
section flags one `##` section as worth splitting.

**Where the reduction usually is.** In practice it is one section, not the
whole file: a gotchas section that has accumulated settled entries, an index
that has grown a row per file rather than a row per question, a preamble
that has become a changelog. Read the per-section table SESSION LOAD prints
and work the largest one; the total is an outcome, never the target.

**Three moves, in the order worth trying.** **Delete** only what is duplicated
somewhere the session already reads — and check that it really is, word for
word, rather than assuming. **That first move is mechanical now**: the check
reports text a change adds that already sits in a practice file, and the deep
read reports every such run in the whole surface. Neither decides — repetition
sharp enough to be worth saying twice is a real answer — but nothing has to be
found by reading everything any more. **Retire** what can no longer happen, to a linked
record with the verdict that retired it. **Split** what is still live and still
long: the section keeps one line per item and the text moves out whole, which
is [environment-gotchas](environment-gotchas.md)'s index-plus-record shape and
the only one of the three that scales. A split is the largest reduction
available and the easiest to do dishonestly, so the rule is the same every
time: **nothing is shortened on its way out**, and whatever checked the text
where it was has to follow it.

**This does not license trimming a source you do not own.** A team or
individual source over its ceiling is a finding to report to whoever owns it
([cross-source-rollout](https://github.com/alex137/BestPractice/blob/staging/practices/cross-source-rollout.md)), not an edit to make from
here.

**Approvals, targets and the hard ceiling.**
`approved_budgets` in the registry holds, per budget, the highest value the
person approved: `max`, `approved_by` (their name, the date and their quoted
words) and `strength`. `baseline` marks the values in force when the list
began, recorded rather than freshly approved.
`precedent_check.py --only budget-within-approval` reads each budget through
`build_views.effective_budgets()`, the same functions that enforce it, and
fails on any above its approval or with none. It needs no base commit, so it
answers the same at commit, push, merge and CI, whoever merged
what. A surface's `target` is where it is meant to live: over it, the
session-start file opens with a warning, once per session, and the reply
gate asks for one line in The Boildown in every reply. Its `hard_ceiling`
is enforced where growth is made, and only there: nothing refuses a commit
in the repo that loads the file, because no commit there can make a file
built from other repos smaller. `session-file-allowances-fit` requires each
carried source's `occasion_share_tokens` plus its `resident_block_tokens`,
plus the entry's `fixed_allowance`, to add up to at most the hard ceiling,
and each source's own build refuses to grow past those numbers.

The headings below from "The registry and its findings" on give the Rule in full. The Rule names each heading where it needs it.

### The registry and its findings

**Everything a session loads before it does any work carries a declared
ceiling, and every ceiling lives in one registry** —
[tools/session_load_budgets.json](https://github.com/alex137/BestPractice/blob/staging/tools/session_load_budgets.json).
That is the instructions file, anything it includes, the generated resident
block, and the session-start file the private sources write. A surface that
is loaded and not in the registry is the finding; so is one over its ceiling
that the change being checked grew. Growth from a source that change did not
touch is not its finding: the merge and push gates print it as "OVER by", and
the person decides between a reduction pass and a new ceiling.

### One declared total

**Where a repository declares one total, that total is the only budget
that refuses.** `session_load_tokens` in its registry holds the sum of what
a session there loads -- the instructions file, CLAUDE.md and the
session-start file -- and every part's number (the resident and occasion
caps, a source's occasion share, each surface's ceiling, the brought and
individual budgets) is measured and reported, never refused. Moving a rule
between sets, copying a set in or fixing how a share is counted leaves the
total where it was, so it asks nobody. The person declares the total once,
in their individual set, and Update Vendors copies it with their words into
each repository, so CI reads the same number; the merge and push gates
print which part a branch grew. A repository with no total keeps the
per-part budgets this rule describes
([spec/SESSION_LOAD_ONE_TOTAL_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/SESSION_LOAD_ONE_TOTAL_PLAN.md)).

**A person's individual set is never charged to a repository's ceiling.**
It is held to a budget of its own, `individual_set_tokens` in the set, and
to 10,000 tokens where the set declares none, because no repository can
shorten a rule its person brought.

### Every repo in force, and a cap on one part

**Measure every repo in force, not the one you are rooted in.** A session
loads its own instructions file *and* whatever each attached team,
individual and repo-local source contributes, and the cost is the sum. A
per-repo cap that is green in each repo separately says nothing about what
any session actually pays.

**A cap on one part is not a cap on the whole, and reading it as one is the
failure this exists to prevent.** The resident block's cap governs the
resident block. It governed about 4% of this repository's own
session load while the rest went unmeasured for weeks.

### Reducing by moving

**Then reduce — and reduce by moving, never by deleting.** The question for
each part is **"would a session hit this today"**, never "how big is it". What
still bites stays, whatever it costs; what no longer bites moves to a linked
archive **in full**, because the payload of a gotcha is the story of what
failed ([environment-gotchas](environment-gotchas.md)). A trimming pass that
chases the total deletes the entries that are working, and leaves a live
section of unexplained rules behind.

**The moves, in order, and the report they owe are
[reduction-pass](reduction-pass.md)'s** — six of them, cheapest and
provably lossless first, and it is what the person is asking for when they
say **"Reduction pass"**. Not repeated here: one menu, in the practice that
performs it.

### Raising a budget

**A ceiling is a watermark, not an endorsement.** It is set at what the
surface measured when it was last reviewed, so it ratchets down and never
drifts up unnoticed. **Only the person raises one**: show them the number
before and after, ask, and record their own words for that raise in the
registry's `approved_budgets`. That covers every budget *in force*, so a
formula, fallback or newly summed source that makes the number bigger is a
raise even when no field changed. Never raise one to make a red check green,
and say any change to a budget in that reply's Boildown.

**Never raise a budget before you are blocked, either, and when one blocks
you, do a [reduction pass](reduction-pass.md), not a raise** -- every token
budget, in every source: a ceiling, a cap, a set's `occasion_share_tokens`, a
person's `brought_sets_tokens`. Ask for a raise only after the pass, with its
report, and only the person's own words for that raise allow it. **Two
exceptions.** An offset: tokens a change frees elsewhere -- a supporting set
removed, its share given to the set that replaces it -- may pay for a raise
of up to what they freed, recorded as `"strength": "offset"` with
`offset_from`, `freed` and `previous_max`, and said with both numbers. And
**a set the person asked to add**: the set's `occasion_share_tokens` is a cap
its own approvers already hold it to, so the person's request for the set is
the approval for that much and no more. Record it as `"strength":
"source-added"` with `source`, `share` (no more than the set declares) and
`previous_max`, quoting the person asking for the set, and say both numbers.

### Warn at the quick check, refuse at the full one

**A cap warns at the quick check and refuses at the full one.** Over a
cap,
[tools/build_views.py](https://github.com/alex137/BestPractice/blob/staging/tools/build_views.py)
still writes the block and prints a warning, and the quick check reports
the cap checks as warnings, so a branch that gets only the quick check can
land. **Tell the person it must be brought under before the full check
will pass it:** the full check refuses it (`loader-within-caps`,
`session-load-budget`, `session-file-allowances-fit`). A raised budget
still needs the person's own words, whichever check runs.

### Who picks what comes out

**When the resident cap refuses a new practice, the person picks what comes
out.** The refusal says to demote or retire a resident practice — that is a
session's cue to **ask**, not to choose. List the resident practices with what each costs and what
dropping it would let through, recommend one, and wait for an answer.
Demoting a practice to `on-demand` to make room changes which rules fire in
every session afterwards, decided by the session that wanted the room.

**The person's words for a raise are said in the window of the session that
makes the edit.** A raise relayed by another session -- however exactly it
quotes them -- is refused by the permission check, and that refusal is
correct: a limit a check enforces is not loosened on a relayed word. The
session says so, makes no other attempt, and the person repeats it where
the edit is made.

## Why
Nothing is wrong at any single commit. Every line in an always-loaded file
was right to add on the day it was added, and it only goes wrong in
aggregate, months later — which is exactly the failure a per-commit gate
cannot see, and exactly the failure a declared ceiling can.

The cost is real and it is paid on every turn of every session. It is also
paid *first*, before the work, so it comes out of the same budget the work
needs — a repository that spends twenty thousand tokens explaining itself has
that much less room for the thing it was opened to do.

The reason this needs a rule rather than a habit is that the measurement and
the remedy pull in opposite directions. Measuring rewards deletion; the
content being measured is the accumulated cost of every trap this project has
already paid for once. **A rule that only said "measure" would reliably make
the repository worse.** So the ceiling and the "would a session hit this
today" test ship together, and the archive-in-full clause is the part that
does the work.

## Story
**Morgan asked for it on 2026-09-11**, as a question about
[very-deep-check](https://github.com/alex137/BestPractice/blob/staging/practices/very-deep-check.md): does the very deep check review token
use across the repo *and the repos it calls*, check the 2,000-token cap at
its various points, and then look for where usage can be reduced — and if
not, that should be a rule.

Half of it was already there and half was not. Pass 3 of the very deep check
carries "What every session loads, and what it costs", added 2026-09-08 after
the resident block's 2,000-token budget was found reporting green for weeks
while [AGENTS.md](https://github.com/alex137/BestPractice/blob/staging/AGENTS.md) around it passed 17,000 — the budget
governing 4% of the cost, with nothing measuring the rest. That pass moved 24
gotcha entries' full text to
[record/GOTCHAS_ARCHIVE.md](https://github.com/alex137/BestPractice/blob/staging/record/GOTCHAS_ARCHIVE.md) and took ≈4,900
tokens off every session, deleting nothing.

**What was missing was everything that makes it a rule rather than a
paragraph.** It ran only inside the very deep check — on request, rarely, by
a session that thought to ask. It measured only `repo_root`, so the attached
sources were never counted despite the very deep check's own scope sentence
saying every repo in force. And no surface had a declared ceiling, so
"reporting green" meant only that no single section had crossed a flag: the
file as a whole could not be over anything, because it was not under
anything.

Measured the day this was written, on this repository: `AGENTS.md` **19,687
tokens**, of which the gotchas section is 10,494, the occasion index 2,678 and
the resident block 894 — plus `.precedent/SESSION_PRACTICES.md` at 2,887.
**22,624 tokens before the first turn**, with a cap declared over 894 of them.

**It fired on its own repository within the hour**, which is the part worth
keeping. The ceiling was set at 19,000 against a checkout 14 commits behind;
merging `precedent-beta-v01` brought a freshness-guard gotcha added upstream
the same day and put the file at 19,687, over its own ceiling. The rule's
first demand is a reduction pass, so that is what was run: every entry
[tools/very_deep_check.py](https://github.com/alex137/BestPractice/blob/staging/tools/very_deep_check.py) flagged as claiming its
own trap settled was read against the tree, and each still bites — including
the new one, which says in its own words that the shape of the trap survives
the fix. So nothing was archived and the ceiling was raised once, to 20,000,
with that reasoning written into the registry entry. **A ceiling raised after
the review is the mechanism working; one raised instead of it is the failure
the clause is about**, and the difference is only ever visible in what the
`why` field says.

**The ask-before-demoting clause was added later the same day**, also by
Morgan, asking what happens when a new resident practice would break the
2,000-token cap: *"do we check to see if it kills the 2000 token limit before
we do that? If it does, it should ask what we want to remove."* The check
existed — [tools/build_views.py](https://github.com/alex137/BestPractice/blob/staging/tools/build_views.py)
refuses to write an over-budget block and exits non-zero — and what was
missing was the second half: its failure message tells a session to demote or
retire something, and says nothing about whose call that is. The obvious
reading of a refusal is that the session clears its own path.

**No raise before the block, 2026-10-08.** A session added a set to the
ones Morgan brings everywhere, measured that it no longer fit his 700-token
budget for them, and raised the budget to 1,200 in the same commit, telling
him afterwards. No check saw it: `brought_sets_tokens` was the one budget
`effective_budgets()` did not read. Morgan: *"I don't like bumping limits,
instead do a reduction pass ... don't update token limits unless I
explicitly authorize it, and if you are blocked in that then unblock
yourself by doing a reduction pass. The exception is if we are making
changes to remove tokens elsewhere so it evens out then that's fine (such as
if we remove a supporting set repo then it's okay to allocate its tokens to
the new repo etc)."* The budget went back to 700, the check now reads it,
and an offset is recorded with what it freed. Strength: decided.

**A set the person asked for, 2026-11-20.** A consumer installed a
shared practice set at its owner's request. The set declared no
`occasion_share_tokens`, so it counted at its measured size, about 480
tokens; the consumer's derived occasion cap rose by that much, past the
baseline in `approved_budgets`, and `budget-within-approval` refused the
install. Alex: *"I don't understand why we have that limit. So please raise
it. ... Perhaps we need to fix whatever rule is deciding we should have a
limit like that."* Two fixes, one in each place that owns part of it. The
set routes its rules by path and declares a small share, so it no longer
costs every session an index line. And the request to add a set now counts
as the approval for the share that set declares (`source-added`), the
mirror of the 2026-10-08 offset: a consumer can neither be blocked by a set
the person asked for nor take more than the set's own cap. A consumer-side
override of a set's `applies_to` in `precedent.json` was considered and not
built: it would be a second place deciding where a rule fires, and the
set's own file is the one its approvers review. Alex, 2026-11-22, asked
whether this was the right way to settle it, with that as the pick: *"yes,
open both PRs"* (strength: assented).

**2026-10-31: the Rule cut to what a session must do.** The Rule had grown to 878 words; it now holds the ceilings, the one total, who raises a budget and what a cap does at each check, in 320 words (both counted with `wc -w` over the section). Every paragraph it held moved word for word into Detail, under the headings the Rule names; nothing was deleted. Morgan asked for the longest Rules to be reviewed and shortened this way, and approved it (strength: assented); his words are in [todo-2026-10-30-very-deep-check-findings](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-30-very-deep-check-findings.md).

**2026-09-29: the occasion index capped where it grows.** Behind the Detail's paragraph of that name, on each source's `occasion_share_tokens`: Morgan, 2026-09-29, strength: decided.

**2026-09-30: a cap warns at the quick check.** Behind the Detail's "A cap warns at the quick check and refuses at the full one": Morgan, 2026-09-30 (strength: decided), asked for the warning to tell the person it needs fixing, and for no change to the refusal. The full check refuses it exactly as before.

**2026-10-28: one total.** Behind the Detail's paragraph on the one total the person declares: Morgan, 2026-10-28 (strength: decided): "Go, one number everywhere" ([spec/SESSION_LOAD_ONE_TOTAL_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/SESSION_LOAD_ONE_TOTAL_PLAN.md)).

**2026-09-30: no commit block in the repo that loads the file.** Behind the Detail's "Approvals, targets and the hard ceiling", that nothing refuses a commit in the repo that loads the file: a commit block for that was built 2026-09-30 and retired the same day, never switched on; Morgan: "Since it's never used then let's retire it completely. Approved. Act."; strength: decided.

**2026-12-02: a relayed raise refused, a direct one taken.** A coordinator
relayed the person's words to raise an occasion-index allowance; the
session holding the branch tried the edit and its permission check refused
it. Minutes later the person said the same in that session's own window,
and the edit went through.

**2026-12-06: an undeclared individual set gets a default of 10,000.** A
dependent repository failed its session check over a personal set of about
48 tokens, because the set's own budget applied only where the set declared
one. Alex decided the same day that a set declaring none is held to 10,000
and never charged to a repository's ceiling (strength: decided; commit
12002d495).

## Install
The registry is
[tools/session_load_budgets.json](https://github.com/alex137/BestPractice/blob/staging/tools/session_load_budgets.json): one
entry per always-loaded surface, each carrying `ceiling`, the `measured` size
and the date it was `reviewed`, plus the `resident_block_tokens` cap
[tools/build_views.py](https://github.com/alex137/BestPractice/blob/staging/tools/build_views.py) enforces at build time and
the `section_review_tokens` flag
[tools/very_deep_check.py](https://github.com/alex137/BestPractice/blob/staging/tools/very_deep_check.py) prints against. Both
tools read the registry rather than carrying their own literal, so no cap is
spelled twice.

`python3 tools/precedent_check.py --only session-load-budget` runs the
mechanical half in any repo the engine is vendored into: it fails on a loaded
surface with no entry, and on one over its ceiling. An adopting repo with no
registry gets a named skip, not a pass.

**Keeping the registry is the opt-in, and carrying the practice file is not a
second condition.** That check binds wherever
[tools/session_load_budgets.json](https://github.com/alex137/BestPractice/blob/staging/tools/session_load_budgets.json)
exists, whether or not the repo vendors
this practice's own text — a repo that wrote a ceiling down has asked for it
to be enforced. Before 2026-09-22 it also required the practice file, and a
repo that declared ceilings without it got a skip reading *"this check
belongs to a source this repo does not resolve"* — true of the practice, and
wrong about the registry sitting right there. Its AGENTS.md ran 476 tokens
over its own declared ceiling with every check green.

The sum across every repo in force — and the reduction pass itself — is
[very-deep-check](https://github.com/alex137/BestPractice/blob/staging/practices/very-deep-check.md)'s SESSION LOAD section, which prints
this checkout and each attached source, section by section, **and reports any
file over the ceiling its own repo declared.** Those are two different
findings on purpose: a section flagged for review is a reading-cost question,
and a file over its ceiling is this rule being broken.
