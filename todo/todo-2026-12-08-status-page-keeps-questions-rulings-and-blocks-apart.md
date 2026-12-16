---
slug:              todo-2026-12-08-status-page-keeps-questions-rulings-and-blocks-apart
kind:              decision
domain:            practice
severity:          medium
status:            open
disposition:       ask
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        person
noted:             2026-12-08
closed:            null
---
## What

- [ ] Proposal, not built: the status page shows only what truly waits on the person, says why each thing is theirs, keeps three kinds apart, closes a wanted document when it arrives, and shows how fresh each line is. Waits on the person's word (needs: a yes, a change, or a no).

**What failed.** A project running the coordinator arrangement reported, on 2026-12-08, four failures on its page in one night. These are relayed and not reproduced here.

1. A wanted document stayed "needed" for hours after the person attached it, though the record held an answered line for it and the file was stored. They uploaded it three times. Nothing ties a Documents Wanted row to its answer or its stored file, and the page check passed throughout.
2. Things that were not questions sat under "Waiting on your answer": a design choice the coordinator could rule on itself, and two machine starts the person had already approved that a permission check had refused.
3. No line said why it needed the person. They asked why they were being asked at all.
4. Nothing showed whether a line was still current.

**Options attacked.**

1. *Better wording rules in the coordinator prompt only.* Attacked: the rules already say released work is never asked and a call is made, not asked; they were broken. A rule the page cannot see is a rule the page cannot enforce. Rejected alone; kept alongside.
2. *A session that reviews the page before it is published.* Attacked: another seat to pay for, and it judges prose by prose. The failures are structural (a missing field, a missing link between two rows), which a script checks for nothing. Rejected.
3. *Fields on each section 8 line, read by the builder and enforced by the page check.* Survives.

**The proposal.**

- **Each section 8 line says its kind,** one word at its head: `ask` (only the person can answer), `told` (a ruling made and told after, with the words that reverse it), or `blocked` (waits on an action only the person can take, with where to take it and what it does). The page shows three parts: "Questions only you can answer", "Decided for you, reversible", and "Waiting on something you do"; only the first is phrased as a question.
- **Every `ask` carries `why yours:`** with one plain reason it cannot be decided without them (their money past a ceiling, their account, their judgment on a matter the record gives them). The page check fails an `ask` without it, and the open check refuses it, as it already refuses an ask with no answering words.
- **A released thing is never an `ask`.** A permission refusal of work the person already released is `blocked`, saying what the refusal needs from them, quoting their earlier words; the check fails an `ask` whose mark matches an entry among the person's decisions.
- **A wanted document closes itself.** Each Documents Wanted row carries the path where the file will be stored. The builder drops a row whose file exists on the branch it reads, or whose mark has an answered line, and the page check fails when a row and its answer are both present.
- **Each waiting line carries `confirmed:`** with the time it was last checked as still open. The page shows it; a line unconfirmed for longer than a section 4 limit (starter value: 12 hours) is shown flagged, and the builder prints those lines for the coordinator to confirm or clear before the next build.

**What breaks.** Existing files have no kind word: the builder reads a line without one as `ask`, as today, and the open check names it until it is given one, so nothing silently disappears. A wrong kind word hides nothing: every kind is shown, only in different parts. The stored-file test needs the file's path written in the row, which the person's thread knows when it stores the upload.

**What it would cost to build.** One session's work: the three fields, the three parts and the document closing in [coordination_status.py](../tools/coordination_status.py) and [coordination_open_check.py](../tools/coordination_open_check.py) with tests; the starter file's section 8 and the coordinator prompt; a paragraph in [coordinator-setup](../practices/coordinator-setup.md). Then Update Vendors, and a one-time pass over each project's section 8 to add the kind word.

**The words to build it:** "Build the status page kinds." A change: say which part.

## How It Closes

`status` becomes `done` when the page keeps the three kinds apart with the fields above, or `dropped` when the person says no, either recorded here with the person's words and date.
