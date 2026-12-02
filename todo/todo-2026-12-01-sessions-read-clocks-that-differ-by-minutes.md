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

## How It Closes

`status` becomes `done` when the practice says whose clock a recorded time is, and the two comparisons either carry a declared tolerance or are recorded here as left exact, with the reason.
