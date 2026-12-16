---
slug:              todo-2026-12-07-coordinator-reads-worker-reports-as-a-digest-not-one-message-each
kind:              decision
domain:            practice
severity:          medium
status:            done
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          "build it (Alex, 2026-12-07 10:01 New York, relayed quoted by the conversation thread that heard it: \"build all three\")"
decision_strength: decided
waiting_on:        null
noted:             2026-12-07
closed:            2026-12-07
---
## What

- [x] Proposal, now built: the coordinator stops being woken once for every worker or reader report, and reads what is new in one digest at each scheduled wake. Waits on the person's word (needs: a yes or no on the words at the end).

**The issue.** A project running the coordinator arrangement reported, on 2026-12-07, that its coordinator seats wear out within about an hour: handed over well short of their allowance, growing by about a fifth of that allowance every half hour, dozens of seats so far, each handover costing minutes and money. A coordinator there measured each incoming worker or reader message at about 2,000 tokens of wrapping, plus the closing check the turn runs. A reader seat wore out the same way. These are that project's figures, relayed and not measured here.

**What already exists.** Reports are already files: [`tools/coordination_messages.py`](../tools/coordination_messages.py) writes each report as one file on a branch of its own, with a fixed header (who, task, for whom, status, spend, what slowed it) and a word limit it refuses past ([plan](../spec/COORDINATION_REPORTS_AND_PINNED_THREAD_PLAN.md)). What still costs a turn is the ping: the [coordinator prompt](../templates/coordinator/coordinator-prompt.md) has each worker send the coordinator its report's id, and every such message is a turn of its own with its wrapping and its closing check. The cost is in the wake, not the reading.

**Options attacked.**

1. *A cheap helper session reads every new report file at each wake and returns a digest.* Attacked: the header is already fixed, so a script can print the digest exactly, every time, for nothing; a helper session costs its own start, can drift in what it keeps, and is one more seat to wear out. Rejected in favor of a script.
2. *A separate session that tightens a report or asks its sender to clarify.* Attacked: a round trip per unclear report, a third seat, and the sender may be gone by then. The form check at write time already refuses a report that is over length or missing a field, while the sender is still there to fix it. Extending that check does the tightening at no cost. Rejected.
3. *Give the coordinator a larger allowance, or let it compact in place the way the conversation thread does.* Attacked: it moves the wall without lowering the cost per report. Worth doing anyway, separately; not the fix.
4. *No ping for ordinary reports; one digest per scheduled wake.* Survived, with the changes below.

**The one that survived.**

- Two header fields join the form, checked at write: `predicted` (held, missed, or none, against the prediction the task carried) and `figure` (the one number the work produced, or none). "What it needs from the person" stays a question message with its answering words, which the form already requires; "what is left" goes in the body.
- `coordination_messages.py digest --for coordinator --since MOMENT`: one line per new message, oldest first, from the headers alone, with the count of each status and the day's spend so far. No session reads the bodies unless a line calls for it.
- A worker or reader sends the coordinator a message only for a refusal, a ceiling reached, or a finding against what is being built. Everything else is a file it reads at its next wake.
- The coordinator wakes on a schedule (15 minutes, a section 4 limit, not a constant) and runs the digest since its last wake, recorded in section 7.

**What breaks, and the answer to each.**

- *Urgency.* Anything that cannot wait 15 minutes is exactly what still pings: refusal, ceiling, finding. A question for the person never needed the coordinator; it reaches the page from the messages branch already.
- *Ordering.* Each message carries its own time in the header, and the digest sorts by it. Clocks across sessions agree to the minute through the shared time tool, and within one task the sender's own order holds.
- *A worker that dies before it writes.* It dies silently today too. The hourly page session already names workers past their due time to the coordinator, so a missing report shows up as a quiet worker within the hour. A report that names a commit not on the remote is caught by the check the coordinator already runs before it archives a worker.
- *How the coordinator learns a branch has a new report.* It does not watch branches: reports are on the one messages branch, and `digest --since` is a fetch of that branch and a header read.
- *Latency.* Landed work waits up to one wake before the coordinator starts what depended on it. Where tasks chain tightly, the wake shortens in section 4; a dependent start is not worth a ping per report.
- *Break-even.* Scheduled wakes cost a turn each, even idle. At 15 minutes that is four an hour; the change saves turns whenever more than four reports arrive in an hour, and costs a little when fewer do.

**Prediction to record before building.** Seat life rises in proportion to the share of the coordinator's turns that were inbound reports. The project should count that share from one worn-out seat's transcript first. If it is small, the wall is somewhere else, and this change is not worth making.

**What it would cost to build.** One session's work in this repository: two header fields and the digest subcommand in [`coordination_messages.py`](../tools/coordination_messages.py), with tests; three paragraphs changed across the coordinator prompt, the worker rules and the starter file's section 4; a line in [coordinator-setup](../practices/coordinator-setup.md). Then Update Vendors in each project that runs the arrangement.

**The words to build it:** "Build the report digest."

## Outcome

Alex, 2026-12-07 at 10:01 New York, answering an ask whose yes words were "Build all three", typed "build all three" (relayed word for word by the conversation thread that heard it). Built the same day: `coordination_messages.py digest`, `--predicted` and `--figure` checked on a worker's or reader's result, the starter files changed so only a blocked report or a finding wakes the coordinator, and a 15-minute wake as a section 4 limit. The prediction above still wants the project's count of how many of a worn-out seat's turns were incoming reports; that measurement is the project's to make, and it decides whether the wake interval stays.

## How It Closes

`status` becomes `done` when the digest is built and the coordinator prompt says to read it instead of taking one message per report, or `dropped` when the person says no, either recorded here with the person's words and date.
