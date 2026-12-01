---
slug:            gotcha-2026-11-28-a-message-carries-no-time-and-a-session-guesses-when-it-came
status:          live
noted:           2026-11-28
severity:        notable
retired:         null
retires_when:    every message a session receives, a person's included, shows the time it was sent
---
## Symptom

A session tells the person when something will be done, and the time is
already past or far too early. Or it reports that another session has
stalled for hours, and that session turns out to be on time.

## Story

In a dependent repo, one session talked with the person and a coordinator
session ran the workers. The conversation session proposed some work and
waited for the person's go-ahead. The go-ahead came about nineteen hours
after the session's last reply.

The message had no time on it. The session saw its own reply and then the
go-ahead, with nothing between them, and took the one to have followed the
other at once. It never read the clock. From that guess it gave the person
a finish time that was wrong. Later, comparing the clock against when it
believed the go-ahead had come, it found nineteen hours unaccounted for,
reported them as a delay in the work, and asked the coordinator to chase a
stall. There was none: the work had started when the go-ahead really
arrived and was running to time.

The reports that passed between the two sessions carried no time either,
so neither could check the other's account against its own.

Nothing covered it. The rule that a "how long" carries when it lands said
where the zone comes from, not that the present time is read and never
inferred. The rule on timestamps is about moments written into files.

**Why nothing upstream was proposed until the person asked.** The session
owned up to the mistake in a reply and offered to read the clock in
future, which fixes that session and no other. Two rules ask for more, and
neither fired. The session was opened above the repositories it works
with, so none of their hooks ran in it, the stop hook included, and it was
not running the reply check by hand. It edits no files, so nothing routed
by path reached it. And the rule on turning a mistake into a prevention
was reached only when work is reviewed, which a session that converses
never does.

## Fix

Practice [tasked-session-stays-reachable](../practices/tasked-session-stays-reachable.md):
a session reads the clock with `python3 tools/precedent_time.py` before it
states a time, an elapsed duration or a "done by"; every report from one
session to another opens with the date and time it was written, in the
person's zone; and a stall is measured from the other session's own start
record, never from when the reporter believes it asked.

For the second half: [mistakes-become-rules](../practices/mistakes-become-rules.md)
is now on the reply gate and says a correction of your own mistake in a
reply is a fix; and [tools/precedent_run_session_hooks.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_run_session_hooks.py) installs a
user-level Stop hook that runs each repository's end-of-reply check in a
session opened above its repositories, and tells that session to read the
reply rules with `python3 tools/precedent_gate.py reply` before every reply.
