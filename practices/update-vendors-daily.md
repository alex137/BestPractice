---
slug:        update-vendors-daily
title:       A repository that vendors Precedent updates at least daily, and at once after an update it caused
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A cadence, not a file: it binds a repository's standing session or a scheduled task, and the moment a session finds its own change landed upstream. No path marks either. The occasion index carries it. Decided: 2026-12-20, when the practice was written."
occasion:    "a repository vendors Precedent or a shared set, or a session's own change to a source has just passed upstream"
gates:       []
index_clause: "at least daily once main has passed; at once after a source update you caused"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-20"
approved_by: "Alex, 2026-12-20, about 21:40 New York time, typed in another project's thread and relayed by it: \"Yes at least daily and make updatevendors regularly itself a BestPractice. Also to update vendors more promptly when you have a thread that itself completes a BestPractice update.\" (decided for the cadence and the prompt update; the wording, the order of what goes first and the day-old notice are this change's, assented)"
strength:    decided
---
## Rule
**A repository that vendors Precedent or a shared set runs Update Vendors
at least once a day without being asked,** taking only a source commit that
has passed its own validation, and tells the person after what it took.
**When a session in that repository caused or tasked a change to a source,
it brings that change in as soon as the change has passed**, not at the
next daily run. Neither goes ahead of work the repository has ruled comes
first. **A behind-notice that has stood for more than a day is raised to
the person**, not only printed.

## Detail
**Who runs it.** The repository's standing session
([master-maintainer](master-maintainer.md)), or a scheduled task where
there is none. The run is the ordinary sequence
([vendor-update-runbook](vendor-update-runbook.md)), merge included.

**"Passed" means its passed marker.** The update takes the newest source
commit with a recorded pass and says which commit that was. A newer commit
without one waits for the next run; it is never taken on trust.

**What goes first.** Where the repository has ruled that some work lands
before an update (a run in flight that pins the engine, a release
freeze), the daily run waits for it and says so in its report. It does
not skip silently.

**The prompt update.** A session that sent a fix upstream, or tasked
another session to, checks once the fix's commit has passed and runs the
update then. It does not wait for the day's run, because the person is
usually waiting on that fix.

**A notice older than a day.** [drift-notice](drift-notice.md) already
raises a behind-notice at once. A copy that is still behind a day later
means the daily run did not happen or could not finish; the next reply
says so plainly, with the reason if known.

## Why
Session start only printed that a vendored copy was behind, and nothing
moved until someone said "Update Vendors". A fix landed upstream for a
project's own failure could sit unused there for days, and the person had
to remember to ask.

## Story
**2026-12-20: "does it update automatically?"** The owner asked whether a
project picks up a change pushed to the practice layer on its own. The
answer was no: session start printed a notice and nothing more. That same
day several fixes the project had asked for landed upstream and waited.
The owner asked for a daily update and a prompt one after a session's own
upstream change, and for both to be a practice.

## Install
Nothing checks it mechanically yet. A repository with a standing session
puts the daily run in that session's round; one without schedules it as a
task that runs the one Update Vendors command.
