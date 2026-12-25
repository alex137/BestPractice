---
slug:        tasked-session-stays-reachable
title:       A session doing long work for another stays reachable, and a change of plan is not sent until it is acknowledged
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Tasking another session, or working for one, is a moment, not a file; the occasion index reaches it."
occasion:    "tasking a session with long work, changing its plan, or working for one; or the day's first session on a project of several days"
gates:       []
index_clause: "plan changes interrupt and are acked; reports open with the time; read the clock"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-19"
approved_by: "Alex, 2026-11-19: 'yes on bestpractice', to the proposal that the late-messages trap and its rule go upstream"
strength: decided
---
## Rule
**A message that changes what another session should do is not sent until that session says it has it.** Send it so that it interrupts, say in its first line that it interrupts only the wait and that background work keeps running, ask for a one-line acknowledgment, and send again if none comes. Put everything the other session needs in the one message.

**A session doing long work for another keeps itself reachable.** Its long job runs in the background, saves its progress and can resume ([slow-steps-report-and-cache](slow-steps-report-and-cache.md)); the session waits on it in short commands; on every wake it looks for messages from whoever tasked it before it looks at the job; and its first report after any gap lists the messages it has seen, by subject.

**A session reads the clock; it never works the time out from the last thing it saw.** A message arrives with no time on it, a person's included, and the gap before it may be a minute or a day. Before stating the time, how long something took or a "done by", run [`tools/precedent_time.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_time.py). **Every report from one session to another opens with the date and time it was written, in the person's zone**, so the session receiving it can tell a late delivery from a late start. **Before reporting a stall or a delay, compare against the other session's own start record**, never against when you believe you asked.

## Detail
A send that reports "delivered" says the message was accepted, not that it was read. A session in the middle of a turn does not see a message of ordinary priority until that turn ends, and a turn that babysits a job ends when the job does.

**Interrupting is cheap when the work is in the background.** It ends a wait. It does not end the job, so long as the job was started detached and writes its progress to disk. A session that runs its long job in the foreground has made itself unreachable for exactly as long as the job takes; that is the thing to avoid, not the interruption.

**One message, not three.** Messages sent over an hour can arrive in any grouping, or all at once, and a session that acts on the first before the second arrives acts on a plan already withdrawn. When a second message would change the first, send one that replaces both and says so.

**The acknowledgment is the delivery.** Whoever sent the message looks for it. Where a fleet is large, the sender keeps the list of what is unacknowledged in front of it and treats an unacknowledged change of plan as work not yet handed over.

**For the session that receives:** saying which messages it has seen costs one line and is the only way the sender can tell a message that was ignored from one that never came. A session that finds a message hours old says so plainly and says which of its work the message would have changed.

**No message says when it arrived.** A session sees its own last reply and then the next message, with nothing between them, and the natural reading is that one followed the other at once. That reading is a guess. A person answers when they answer; a message between sessions waits for a turn to end. The clock is the only thing in the session that knows, and reading it costs one command. This holds for a session that talks with a person as much as for one that runs workers: the finish time it gives the person is the clock now plus the work, never its last reply plus the work.

**The time on a report is the sender's, written when the report is.** It is the one fact the receiver cannot work out for itself. With it, a report that says 09:10 and is read at 14:00 is plainly a late delivery, and the work it describes is five hours further on than it says. Without it, the receiver dates the report by when it read it.

**A start record is something the other session wrote when it began:** the time on its first report, its first commit on the branch, its lease ([lease-in-flight-work](lease-in-flight-work.md)). A delay is the distance from that record to the clock now, measured against what the work was said to take. "I asked long ago and it is not done" is two guesses, when you asked and when it started, and a stall reported from them sends a coordinator after work that is running on time.

This sits beside [report-up-the-chain](report-up-the-chain.md), which says where a session's own report goes, and [relayed-message-is-a-suggestion](relayed-message-is-a-suggestion.md), which says how much weight a message from another session carries once it has arrived. This rule is about whether it arrives.

## Why
A fleet's orchestrator steers by message. If its messages land hours late it is steering from a picture that is hours old, and every worker is, at any moment, possibly executing a plan that was replaced. The waste compounds: the work is redone, the sessions that depended on it wait, and the orchestrator reads each late arrival as one worker's lapse and does not see the pattern.

## Story
[gotcha-2026-11-19](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-11-19-messages-to-a-busy-session-arrive-hours-late.md): about a night of machine time across seven sessions, and one worker that received eleven messages at once twelve hours after the first was sent. The orchestrating session had itself told the workers to hold their turns open.

**The stall that was not one.** In a dependent repo, one session talked with the person and a coordinator session ran the workers. The conversation session took the person's go-ahead to have come just after its own last reply; it had come about nineteen hours later. From that guess it gave a finish time that was wrong, then reported a nineteen-hour delay that had not happened and asked the coordinator to chase it. The clock rule, the time on every report and the start record were added for that: [gotcha-2026-11-28](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-11-28-a-message-carries-no-time-and-a-session-guesses-when-it-came.md).

## Install
Nothing to install. A session that tasks others loads this rule when it does; a brief written for a worker says, in its own words, to check for messages on each wake, to list what it has seen, and to open each report with the date and time from `python3 tools/precedent_time.py`.
