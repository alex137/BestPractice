---
slug:        fix-says-cause-or-instance
title:       A report of a fix says whether it fixes the cause or this instance only
tier:        resident
severity:    default
applies_to:  ["**"]
applies_to_why: "Resident; its applies_to is not this file's business. Made resident 2026-12-14 because the on-demand rules it condenses did not reach the sessions that needed them."
occasion:    "reporting, reviewing or receiving a fix"
gates:       ["review"]
gates_why:   "A reviewer is one of the three it names: the one who returns a fix that does not say which."
index_required: true
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-14"
approved_by: "Alex, 2026-12-14, both times relayed by a session in a dependent repository and not heard in this one. First: \"we have ask why five times sort of rule.  Why didn't that get applied here?  Can we make that stronger?\" Then, at about 18:32 New York time, asked \"Do you want the two new rules moved up in BestPractice so every project gets them?\" with yes said to mean the cause-or-instance rule always on: \"yes on your picks. Why are you asking me about BestPractice rules?\"; the second ask read as a miss, Alex, 2026-12-18, relayed by a session of another project: \"You clearly can start threads that do BestPractice updates. You do it.\" (assented: the wording was that session's proposal); the search for an earlier fix, Alex, 2026-12-22, relayed by another project's thread (assented; the wording is this change's): \"Yes\" to \"BestPractice fixes: yes starts one session on the five above\""
strength:    assented
---
## Rule
**A report that something was fixed ends with one of two phrases: "fixes
the cause" or "fixes this instance only".** Before the phrase it gives the
whys, down to a cause that would have produced other failures than this
one. **A reviewer returns a fix whose report lacks the phrase, and whoever
tasked the work asks when nobody has.** **Two of a kind means a shared
fix, never a third patch:** a failure is written where the next session
will read it before it is patched, and a second of its kind stops the
patching until the shared cause is fixed, **starting with a search of the
repository's decisions for a fix already found or approved.** **A second ask is a report of a
miss:** when a person asks for the same thing again, the reply first says
what the first ask left undone and why, then does it.

## Detail
This is the always-loaded core of two fuller rules.
[upstream-fix](upstream-fix.md) says where a cause lives and where its fix
must go. [mistakes-become-rules](mistakes-become-rules.md) says how to ask
why and how to encode the prevention. Both stay as they are; a session
that reaches for the phrase and cannot honestly write "fixes the cause"
opens those.

**The whys stop at a cause that is not this failure's own.** "The file was
missing from the list" is the instance. "The list is written by hand and
nothing compares it with what the job reads" is a cause: it explains this
failure and the next one with a different file. A chain that ends on
something only this failure has is not finished.

**"Fixes this instance only" is an honest report, and often the right
one.** A narrow worker told to mend one run should mend it. What it may
not do is report "mended" and stop. The phrase is what tells the tasker
there is a cause still at large, and the same report says what it is or
that it was not found.

**Three seats, one question, no gap between them.**

- **The session that makes the fix** writes the whys and the phrase.
- **The session that reviews it** checks more than whether the patch is
  sound: a report without the phrase goes back, and "fixes the cause" is
  tested by asking what other failure the same cause could still produce.
- **The session or person that tasked the work** owns the question when
  it arrives unanswered. In an arrangement where sessions task sessions
  ([coordinator-setup](coordinator-setup.md)), a coordinator that relays
  "mended" without the phrase has dropped it, and a lander does not land
  a fix whose report lacks it.

**Where a failure is written.** In the open item the work belongs to
([item-closes-on-its-condition](item-closes-on-its-condition.md)), or, for
an environment or tooling trap, as a file under `gotchas/`
([environment-gotchas](environment-gotchas.md)). One entry per failure:
what was seen, the whys, the phrase. It is written before the patch, and
the list is read before writing it, because the point is to see the
second one arrive.

**Look for the earlier fix before a second workaround.** Search `decisions/`,
the open and closed items and the registry of choices, once in the words of
the fault and once in the words of what it spoils
([base-branch-is-the-record](base-branch-is-the-record.md)). A fix found
there is used. The second workaround is built only when the search found
none, and its report says what was searched.

**What counts as the same kind.** The same cause one why down, whatever
the surface. Four runs that die in four ways because a path was never
exercised before it mattered are one kind. Asking the second why of each
is what shows it; a list of symptoms alone will not.

**What the second one changes.** Patching stops. The session says so to
whoever tasked it, names the two entries and the cause they share, and
proposes the shared fix. A patch may still go in where the work cannot
wait, called a band-aid as [upstream-fix](upstream-fix.md) point 7 has it.

## Why
A fix that removes the symptom looks finished to everyone who sees it:
the worker, the reader, the person. Unless the report is made to say
which kind of fix it is, the only one who ever asks is the person, and
only after the pattern has become too obvious to miss. A short phrase
that must be present is cheap to write, and easy to notice when it is
missing.

## Story
**2026-12-14: the rule existed and did not bite.** In one project, four
runs failed on one day from a single cause, and each was patched on its
own. [upstream-fix](upstream-fix.md) point 1 already asked every fix to
say whether it removes the cause or only the instance, and
[mistakes-become-rules](mistakes-become-rules.md) already asked why five
times. Reading this repository against the account that came with the
proposal, three things let the day go the way it did:

- **Both rules were on-demand.** They reach a session as one line each in
  a long list printed at the end of a turn. A narrow worker
  told to mend one run mended it and reported it mended.
- **No seat owned the second why.** The worker fixed, the reader checked
  that the fix was sound, the coordinator relayed, the lander landed.
  Neither rule named who asks when the report does not say.
- **Nothing put the failures side by side.** Each was handled as it came,
  and no rule said that a second of a kind changes what is done.

The person asked whether the problem was general after the fourth. He
then asked why the ask-why rule had not applied, and whether it could be
made stronger.

**Considered and not built: a pattern in the reply check.** The proposal
asked whether a reply that says "fixed", "mended" or "patched" without
either phrase could be refused. Those words turn up in replies that report
no fix at all, and a refusal there would teach sessions to paste the
phrase to get past it, which is worse than its absence. The phrase is
short enough for a reader to look for.

**2026-12-22: the same fault forced by hand, twice.** In a dependent
project one bad value was worked around by setting it by hand, and later
worked around by hand again, while its approved fix sat in the repository.
Neither session had searched for one.

**2026-12-18: the same ask, twice.** In another project the owner had
asked for parallel work, and a day later asked for it again: machines had
been split, but the landing line and a chain of runs nobody re-read still
held the work in sequence
([ready-changes-land-together](ready-changes-land-together.md)). The
second ask was itself the evidence that the first had not been carried
through, and no rule said a reply to it should name what was left undone
before doing it. The sentence on a second ask was added then.

## Install
Nothing checks it mechanically. It is resident, so every session reads it
at the start. Where sessions are tasked by a coordinator, the task prompt
for a fix may ask for the phrase by name, and the reader's prompt may ask
for it back.
