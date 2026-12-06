---
slug:              todo-2026-12-01-read-a-conversation-threads-first-turn-and-set-the-starter-figure-from-it
kind:              verify
domain:            practice
severity:          low
status:            open
disposition:       wait
remind_on:         null
blocked_on:        "a project that starts a conversation thread from the thread prompt as now written and reads its first turn"
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-12-01
closed:            null
---
## What

- [ ] The starter handover file declares that a conversation thread's first turn is at most half its mark. That is a ceiling nobody measured: a thread that reads its card and the named sections should cost far less. The figure is a declared choice and the first real start is where it gets read (needs: external -- a project that starts a thread from the thread prompt as now written; none has yet).

**Finding, 2026-12-03.** A host repository's new conversation thread paid
about 128,000 tokens to read in, mostly one long section read through a
helper. Still to judge: whether the reading list in
[thread-successor-prompt.md](../templates/coordinator/thread-successor-prompt.md)
can name a shorter part of that section.

**2026-12-03, the reading list shortened.** The thread prompt and the
successor prompt now read one tool's output,
`python3 tools/coordination_status.py --brief thread` (or `coordinator`),
instead of the file's sections; on the starter file it comes to about
1,400 tokens. The starter row is now 60,000, a declared choice: about
30,000 tokens of the repository's own files measured here, plus the agent
product's own prompt, which no session could read. The row is still
unmeasured on a real first start, so this item stays open.

## How It Closes

`status` becomes `done` when the starter row in [templates/coordinator/COORDINATION.md](../templates/coordinator/COORDINATION.md) carries a figure read from a real first turn, with the date it was read.
