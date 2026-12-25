---
slug:        ready-changes-land-together
title:       Ready changes land together, and no start waits behind a landing
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "No locus. The moment is a queue of reviewed changes or waiting jobs, which no file path shows; the changes themselves can touch any file. The occasion index carries it. Decided: 2026-12-18, when the practice was written."
occasion:    "two or more reviewed changes are ready for the same landing branch, or two or more jobs are waiting to start"
gates:       []
index_clause: "ready changes land together, one check; no start waits; name what chains read"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-18"
approved_by: "Alex, 2026-12-18, relayed by a session of another project: \"You clearly can start threads that do BestPractice updates. You do it.\" (assented: the wording was that session's proposal, amended here)"
strength:    assented
---
## Rule
**When several small, independently reviewed changes are ready for the
same landing branch and each landing pays a fixed check, they land
together:** merged in a stated order, any conflict named and settled in
the line that says they are ready, one full check on the merged tree, each
change still carrying its own review. A change is never held back from a
gathered landing to wait for an unrelated one. **Where jobs each need a
record landed before they may start, every ready record lands in one
landing; a start never waits behind another's landing.** **Before two jobs
are chained, name the result one reads from the other and where it reads
it;** "it was planned that way" is not a dependency.

## Detail
**What stays separate.** Each change keeps its own review and its own
commit, so any one can be read or reverted alone. Gathering changes the
check and the push, not the review.

**Order and conflicts are said before the merge.** The ready line names
the order, each pair that touches the same lines, and how each conflict is
settled. A conflict that turns up only during the merge stops the gathered
landing; it is not settled silently. Where the repository has a landing
queue that gathers only changes sharing no file (`tools/land_next.py
--batch N` here), that is the safe default, and this rule asks for more
only where the conflicts are named.

**Gathering never delays.** The rule exists to make the line shorter. A
change ready now goes in the next landing with whatever else is ready; it
does not wait for one still under review. A failing check on the gathered
tree is traced to the change that broke it, that change comes out, and the
rest land.

**A chain is re-read when the plan is.** A sequence written into an
earlier plan is an assumption about what each run reads from the one
before. When the plan is redrawn, each link is checked: if the later run
does not read the earlier one's result, the two run at once. The same
holds for figures a plan rests on
([volatile-rules-carry-dates](volatile-rules-carry-dates.md)).

**Where sessions coordinate,** the coordinator's landing line and its
batches ([coordinator-setup](coordinator-setup.md)) are how this is done;
this rule says what the line is for.

## Why
A fixed check per landing turns the landing line into the slowest queue in
the project, and it is easy to miss because each landing on its own looks
quick enough. Splitting the work across more machines does nothing for
work that then waits in that line, or behind a chain nobody re-read.

## Story
**2026-12-18: the queue that governed speed was not the one being split.**
In a project whose landing check took about half an hour, reviewed changes
landed one at a time, so an evening's work queued behind a single slow
line, and results that were home and read waited hours to be recorded.
Gathering three ready changes and several dozen old review notes into one
landing cost one check, not one each. The owner had asked for parallel
work a day earlier; the machines had been split, but the landing line and
an unexamined chain of runs had not. Of six runs held in sequence because
an earlier plan said so, three truly read the run before and three did not.

## Install
Nothing checks it, for a specific reason: whether a ready change waited
for an unrelated one, or whether a chained run reads the one before, is
known only to whoever drew the plan; no file in the tree records either.
Nothing to install. Where a repository lands through a queue, the queue's
batch setting is where this is carried out; where it has none, the session
landing the changes merges them onto one branch in the named order and
runs the full check once.
