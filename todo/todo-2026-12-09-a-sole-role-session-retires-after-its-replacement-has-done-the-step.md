---
slug:              todo-2026-12-09-a-sole-role-session-retires-after-its-replacement-has-done-the-step
kind:              decision
domain:            practice
severity:          medium
status:            done
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          "all four in force: 1 and 2 on the person's relayed words (\"Let's adopt all four.\", \"As best practices\"), 3 and 4 on his own words in this repository"
decision_strength: decided
waiting_on:        null
noted:             2026-12-09
closed:            2026-12-09
---
## What

- [x] Proposals 1 and 2 are now in force (see Outcome). Two more the person asked for, 3 and 4 below, wait on his own word in a BestPractice session. Originally proposed: two changes from a project's handoff that stopped all landing for about twelve hours. Alex adopted both for that project on 2026-12-08 ("Let's adopt all four.", relayed word for word by its thread) and agreed they belong in the shared set; he has not said to build them here (needs: his word to build).

**What happened.** In a project running the coordinator arrangement, one session at a time lands checked work on its main branch. That session reached its size limit and was replaced. The replacement's first landing was refused by the permission check: its command, on one line, set the commit identity to the person's, checked out the landing branch and ran the landing script. The outgoing session had run the same landing minutes earlier, without an identity change in the command, and was allowed. The outgoing session was already retired, the project's rule made a refusal final, and nothing landed until the person came back.

**Proposal 1, for [coordinator-setup](../practices/coordinator-setup.md):** a session that is the only one able to do a step (land, publish, rent a machine) is retired only after its replacement has done that step once and the result is verified. Until then both exist, and the outgoing one can still do it.

**Proposal 2, for [commits-credit-the-driver](../practices/commits-credit-the-driver.md) and the session-start routine:** no session sets the commit identity by hand inside a working command. Session start sets it, since it already knows who drives, so a fresh session's first state-changing command is the plain command. Where a session must set it, that is a step of its own, alone, never chained with a write to a shared branch.

**Weighed.** Proposal 1 costs one overlap of two seats per handoff of a sole role, minutes long, against a stall of hours when the replacement cannot do the step. Proposal 2 costs nothing at run time; the identity line moves to session start, where it is set once. Neither weakens the permission check: the refused command was refused for what it looked like, and a plain command does not look like that.

**Noted, not proposed for the shared set:** the project also allowed one plain retry of a routine step refused after many allowed runs, and saved a standing permission for its landing script. Alex judged both calls for that project alone.

**What it would cost to build.** A paragraph in each named practice and the coordinator starter files, and a check in the session-start routine that the commit identity is set; one session's work.

**The words to build it:** "Build the sole-role handoff and the identity rule."

## Outcome

Alex, 2026-12-08, relayed word for word by the thread that heard him: "Let's adopt all four." and then "As best practices". Built the same day: proposal 1 in [coordinator-setup](../practices/coordinator-setup.md), proposal 2 in [commits-credit-the-driver](../practices/commits-credit-the-driver.md).

- [x] **3, refusals:** a permission-check refusal of a routine step allowed many times before may be tried once more in its plainest form; a second refusal, or a first refusal of anything new, costly or a machine start, is final. Blocked on the person's own word in a BestPractice session: it changes how every project's sessions answer the permission check, and a relayed approval is not enough for a change to a check (the thread card's own rule).
- [x] **4, standing permission for the landing step:** a project saves a standing permission for its landing step, as narrow as the command sessions run, approved by the person once and recorded with their words. Blocked on the same, for the same reason.

Alex typed, in this repository's own session on 2026-12-08: "Adopt the refusal-retry and standing-landing-permission rules for every project." Both are now in [reach-or-ask](../practices/reach-or-ask.md).

## How It Closes

`status` becomes `done` when both rules are in the practices named, or `dropped` when the person says no, either recorded here with the person's words and date.
