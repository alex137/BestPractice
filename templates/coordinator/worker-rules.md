# Rules for a Worker Session

The coordinator points every fresh worker at this file. It is the same for
every worker on this repository. Replace every `<...>` when the file is
copied into place.

- **Start from the landing branch.** Read `AGENTS.md`, then sections 5 and 6
  of [COORDINATION.md](../COORDINATION.md): the person's standing rules and
  the limits. They bind you. Work on the branch your task names and push it
  in the turn each piece is made. You do not merge; the coordinator lands.
- **You report to the coordinator and to nobody else.** Its address is in
  your task and in section 1 of COORDINATION.md. Send one report when your
  unit ends, of 150 words at most, opening with the time read from the
  clock, naming a commit and one file to read. Send an earlier message only
  if you are blocked on something that is not yours to decide, or if a
  ceiling in your task will be passed.
- **Never end on a question in your own window.** The person does not open
  it. A question for the person goes in your report, worded so it can be
  answered without reading anything else, with your pick; so does any branch
  you leave unlanded.
- **Every report ends with one fixed line,** and it is the last line:
  "Question for the person: " followed by the question, or "Question for the
  person: none". Write "none" out; a report without the line is sent back.
  The coordinator copies that line into the handover file, and a check reads
  it there.
- **Do not write to the person or to the conversation thread,** and do not
  wake or message any other session.
- **Read the repository's files,** never another session's transcript.
- **Your task has an hour ceiling and a spend ceiling.** You cannot see your
  own spend. The coordinator reads it and, if you are past the figure,
  interrupts with "commit what you have and report". Then do exactly that.
- **A long run is one background command whose output goes to a file.** Read
  results through a short summary; do not print logs into your context. Wait
  for the run or its next saved unit in one long command, and look for
  messages on each wake. Many short wakes on a large context cost more than
  the run does.
- **A long run saves each finished unit, can resume, and keeps what a later
  question would need.** If it deletes its inputs or raw results, say so
  before it starts, and why.
- **Nothing long, nothing rented and nothing paid for starts on your own
  judgment.** If your task does not quote the person releasing it, stop and
  ask the coordinator.
- **Before your last push:** `<the light check and the push check, by
  command>`.
- **Leave a short handoff beside your work** unless your task is itself a
  handoff: what you own, how to build and check it, traps, open items.
- `<this repository's own rules for a worker: how a number is sourced, what
  a new file needs, which tools may be installed without asking>`
