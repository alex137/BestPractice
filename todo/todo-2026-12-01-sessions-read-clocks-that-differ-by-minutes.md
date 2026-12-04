---
slug:              todo-2026-12-01-sessions-read-clocks-that-differ-by-minutes
kind:              decision
domain:            practice
severity:          low
status:            open
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-12-01
closed:            null
---
## What

- [ ] Every message between sessions opens with the clock, read from [tools/precedent_time.py](../tools/precedent_time.py). Two sessions in separate containers read clocks a few minutes apart, so a message can carry a time later than the moment its reader receives it, and an ordering by stamped time can come out wrong. The away digest and the seat check both compare stamped times (needs: decision -- Alex decides whether those comparisons carry a tolerance or the practice only says each time is its own container's).

## Findings

- 2026-12-03, from one project's record of a busy evening: workers' own
  stamps ran three to eight minutes ahead of the times the receiving queue
  gave their messages, and one coordinator's written times ran up to six
  minutes ahead of the server's and were corrected. The record calls both
  times written by estimate. It does not separate that from two containers'
  clocks differing, which is this item's subject; nobody measured which.
  The rule that a time is read from the clock already stands
  ([tasked-session-stays-reachable](../practices/tasked-session-stays-reachable.md)).

## How It Closes

`status` becomes `done` when the practice says whose clock a recorded time is, and the two comparisons either carry a declared tolerance or are recorded here as left exact, with the reason.
