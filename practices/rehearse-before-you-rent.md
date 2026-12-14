---
slug:        rehearse-before-you-rent
title:       Every path a rented machine will run is run once before the machine is rented
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session about to rent a machine to run a job, in any repository. The occasion index is the channel. Decided: 2026-12-14, when the practice was written."
occasion:    "about to rent a machine to run a job, or a rented run has just failed"
gates:       []
index_clause: "run the shipped bundle's real launch line; one case first; count returns"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-14"
approved_by: "Alex, 2026-12-14, relayed by a session in a dependent repository and not heard in this one: asked \"Want me to send these five points to BestPractice as a proposed practice for every project that rents machines?\", he answered \"yes.\" The wording here is this repository's. Asked later that day, at about 18:32 New York time, \"Do you want the two new rules moved up in BestPractice so every project gets them?\", he answered \"yes on your picks.\""
strength:    assented
---
## Rule
**Before a machine is rented, every path it will run has been run once
where a failure costs nothing.** In order:

1. **Rehearse the shipment.** Unpack only what will be shipped into an
   empty folder and run the machine's real launch line there, quoting
   included. The heavy program is replaced by a stand-in, named as one,
   that fails on any file it is asked for that is not in the folder. The
   first case of every distinct kind is carried past the heavy call to
   the line that stores its result.
2. **Compute the shipping list where it can be read.** Where the job's
   needs are text (include lines, imports), the list is built from them,
   and a list missing one is refused.
3. **One case first, on the machine.** The first case runs alone. If it
   errors or stores nothing, the machine sends its log home and ends
   itself.
4. **Look at the machine, never at a counter.** Within five minutes of
   the start, confirm on the machine itself that a case is running and
   writing, and look again on an interval stated before the start.
5. **Count what comes home against what was stored,** before the machine
   is ended. A short fetch stops the end step before anything is deleted.
6. **A machine whose launcher has exited with nothing running ends
   itself.**

## Detail
**What this adds to what is already in force.** The word to rent, and the
cost said first, are
[outside-code-needs-a-word](outside-code-needs-a-word.md). What may run on
a machine that holds nothing is
[sandbox-less-trusted-code](sandbox-less-trusted-code.md), which also
counts what streams back. Sizing the run from one measured piece, the
provider's limits and the check of the account afterwards are
[coordinator-setup](coordinator-setup.md)'s rented-machine rules. Saving
each case as it ends is
[slow-steps-report-and-cache](slow-steps-report-and-cache.md). None of
those asks whether the bundle that goes up is the bundle that was tried.
A piece that passes in the working checkout proves the code; it says
nothing about a file left off the list, and nothing about the launch line.

**Why an empty folder.** A working checkout has every file, so a missing
one can never fail there. The rehearsal fails for the same reason the
machine would only when it sees what the machine will see and nothing
else.

**Why the stand-in must fail on a missing file.** A stand-in that returns
a canned answer without opening its inputs passes with half the bundle
absent. It is a stand-in in
[name-the-target-case](name-the-target-case.md)'s sense: named wherever
its result appears, and never reported as a run of the real program.

**Why past the heavy call.** A dry check that stops where the heavy
program would start has never run the lines after it: parsing the output,
naming the result, writing it. Those lines run on the machine for the
first time, after the expensive step has been paid for.

**Why every distinct kind.** Cases that differ in the files they pull in
or the branch of code they take are different paths. One of each is the
smallest set that touches them all.

**Why the real launch line.** A case key with a character the shell
reads, passed unquoted, launches nothing. The machine then looks like a
machine that is working. Only the exact line, run as the machine will run
it, shows this.

**Why look, and why five minutes.** A count of cases launched is what the
launcher believes. A process list and a result file with a fresh time on
it are what happened. Five minutes is this practice's own figure, chosen
to be longer than a start-up and far shorter than a run; a project whose
first case takes longer states its own before the start
([constants-are-risk-inputs](constants-are-risk-inputs.md)).

**Why count before ending.** Listings and transfers have limits, and many
stop at one without an error. Once the machine is gone, what was not
fetched is gone with it. The count the machine made of what it stored is
compared with the count that arrived, and the end step runs only when
they match ([verify-postcondition](verify-postcondition.md)).

**An idle machine ending itself is a second guard, not the timer.** The
shutdown timer set at the start still stands. This one ends the machine
when its work is over or never began, which the timer would let run to
its limit.

**A rented run that fails is read against this list before it is
patched.** Which step would have caught it? If one would, the fix is to
do that step, and the report says so
([fix-says-cause-or-instance](fix-says-cause-or-instance.md)).

## Why
A rented machine is the most expensive and the slowest place to find out
that a file is missing or a line was never run. Everything it does can be
done once, cheaply, beforehand, except the heavy step itself, and the
failures that waste a rental are almost never in the heavy step.

## Story
**2026-12-14: four failed runs, one cause.** In one project, four runs on
rented machines failed on the same day, each differently on the surface.
Files the heavy program pulls in for itself were never on the shipping
list, so every case died at once. A line after the heavy call raised an
error the dry check had never reached. The launch line passed case keys
unquoted, nothing launched, and the machine sat idle for hours. The fetch
of results stopped short without saying so. Under all four: a path the
machine runs had never been run before the machine was rented. Each was
patched on its own and the patch was sound. The shared fix was ordered
after the fourth, when the person asked whether the problem was general.

## Install
Nothing checks it mechanically. The occasion index carries the trigger, so
the line reaches every repository with its next catalogue refresh. A
project that rents machines often keeps the rehearsal as one script beside
its launcher, so step 1 is a command and not a habit.
