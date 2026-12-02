---
slug:              todo-2026-11-29-turn-start-reply-rules-are-cut-off-before-the-session-reads-them
kind:              analysis
domain:            engine
severity:          medium
status:            open
disposition:       ask
remind_on:         null
blocked_on:        null
batch:             null
decision:          "option 1: a short core first, and a size the print must stay under (Alex, 2026-11-30, to the session's own pick: \"merge and your picks.\")"
decision_strength: assented
waiting_on:        null
noted:             2026-11-29
closed:            null
---
## What

- [ ] **The reply rules printed at the start of every turn do not reach the session, so its first replies are refused for rules it was never shown.** Reported 2026-11-29 by a consumer's session: a freshly started session had three replies refused in a row (no Boildown heading, then no What's blocking line, then a question that did not say what each answer does). Measured the same day in a session rooted here: the turn-start print (`precedent_gate.py reply --brief`) is 12,402 bytes in this repository and 14,276 in that consumer, and the part the stop hook refuses on starts 4,379 and 5,981 bytes in. The harness showed that session a preview of about 2,000 bytes of a print of about 11,400 and put the rest in a file; the preview held one notice about an unreachable practice set and none of the requirements. So "printed at the start of every turn" is true of the tool and false of what a session sees. Alex chose option 1 on 2026-11-30 (strength: assented); it was built the same day and what is left is to see it work. (needs: a fresh session's first reply, which no session can observe of itself)

## Options

1. **A short core first, and a size the print must stay under.** The print opens with the handful of lines every reply is refused without (the heading, its first bullet, the archive line, What's blocking, a question states what each answer does), in under 2,000 bytes, then says where the rest is. A check holds the whole print under a declared size, the way `session-load-budget` holds the files a session loads. Costs nothing per session; a session still has to open the full text for the less common rules. This session's pick: it fixes the measured cause, and it keeps working when a notice is printed above it only if the core goes first, which it would.
2. **Make `the-boildown` resident.** Its Rule goes into the block every session loads. It then cannot be cut off, and it costs every session its length on every turn, against a resident block that already has a ceiling.
3. **Both.**

## How It Closes

`status` becomes `done` when the choice is made and, for a yes, a fresh session's first reply passes the reply check without having opened the full text.

## Notes

The limit at which the harness cuts a hook's print is not recorded here: only that about 11,400 bytes were cut to a preview of about 2,000 on 2026-11-29. Whoever builds option 1 measures it first.

Built 2026-11-30: a requirement in a set's `reply_check.json` may carry `core`, one short sentence, and [precedent_gate.py](../tools/precedent_gate.py) opens the turn-start print with those sentences, ahead of every notice and inside its first 2,000 bytes. The universal set declares five. In this repository the block ends under 1,000 bytes in. The same tool adds a note at the end of a print over 16,000 bytes. What the item still waits on is its closing condition: a fresh session whose first reply stands without it having opened the full text. The next session started in a repository that has taken this engine can say so here.
