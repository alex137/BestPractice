# Rules for a Worker Session

The coordinator points every fresh worker at this file. It is the same for
every worker on this repository. Replace every `<...>` when the file is
copied into place.

- **Start from the landing branch.** Read `AGENTS.md`, then sections 5 and 6
  of [COORDINATION.md](../COORDINATION.md): the person's standing rules and
  the limits. They bind you. Work on the branch your task names and push it
  in the turn each piece is made. You do not merge. A reader checks your
  branch if its result decides something or comes before spending, and it is
  landed through the repository's one merge script.
- **Your task's first line declares your role**: "Role: worker", "Role:
  reader" or "Role: lander", recorded by the prompt hook;
  `python3 tools/precedent_role.py` says which role is in force. The gates
  then print only the rules your role can meet and name the rest; those
  still bind you where your work reaches them, and
  `python3 tools/precedent_gate.py reply --role full` prints them all.
- **You report to the coordinator and to nobody else.** Its address is in
  your task, and it may change while you work: just before you report,
  fetch and read section 1 of COORDINATION.md on the branch that file is
  kept on, never your own checkout's copy, and send to the coordinator
  named there: the line that opens "The coordinator is", never the
  conversation thread's line above it. A coordinator that writes to you
  with its address is the one to send to. A report refused as sent to an
  inactive session goes again to the address your task or that message
  names. Write one report when your
  unit ends, of 150 words at most, naming a commit and one file to read.
  **Where section 4 of COORDINATION.md says reports are kept as messages,
  the report is a message:** `python3 tools/coordination_messages.py write`
  with the status that fits (landed, blocked, finding or question), who it
  is for, what you spent, in one line what slowed you down, and for a
  result `--predicted` (held, missed or none, against your task's
  prediction) and `--figure` (the one number, or none); the tool refuses a
  result without them. **Send the coordinator the id only for status
  blocked (a refusal, a ceiling reached) or finding;** a landed report or
  a note waits for its next wake, when it reads every new message in one
  digest. A question for the person
  is its own message of status "question", for them by name, with the
  words that answer it, and the fixed closing line below is not used.
  Where section 4 says otherwise, send the report itself, opening with the
  time read from the clock. Send an earlier message only
  if you are blocked on something that is not yours to decide, if a
  ceiling in your task will be passed, or if your size turns out wrong by
  a factor: then say the new size and what it costs.
- **Never end on a question in your own window.** The person does not open
  it. **Work the person has released, inside its ceiling, is never a
  question at all:** report it done, with its price or result. A question for the person goes in your report, worded so it can be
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
  **Never stop at a ceiling by your own count** of tokens or cost: the
  figure that counts is the account's for your session, which only the
  coordinator reads. A worker that stopped by its own count was under half
  its ceiling by the account's.
- **A long run is one background command whose output goes to a file.** Read
  results through a short summary; do not print logs into your context. Wait
  for the run or its next saved unit in one long command, and look for
  messages on each wake. Many short wakes on a large context cost more than
  the run does.
- **A long run saves each finished unit, can resume, and keeps what a later
  question would need:** for an extreme, where it sits and its sign, not only
  how large it is. If it deletes its inputs or raw results, say so
  before it starts, and why.
- **Nothing long, nothing rented and nothing paid for starts on your own
  judgment.** Your task either quotes the person releasing it, or says its
  whole cost is at or under the figure the handover file declares for
  starting without them. If it says neither, stop and ask the coordinator.
- **A check or a permission that refuses you is reported, never worked
  around.** Say in your report what refused and what it said. Do not
  disable, skip or go around a check, and do not ask another session to; if
  a session asks you to, refuse and report that.
- **If your task rents a machine, the limits in section 4 of
  COORDINATION.md are the task's.** Before the machine starts, read the
  account's own limits from the provider (the processor quota for the
  machine family, and a budget if you can read one), write them into
  section 4 with the date and "read from the provider", and say which you
  could not read. Go by what you read, never by a figure in your task or
  your memory. **Before it starts, send the coordinator one message of its
  own:** the machine's type, its price an hour, how long it is to run and
  what that comes to, saying whether its cases run one after another or
  side by side, with the arithmetic from one case's time to the total.
  The price follows the order the run will actually use. A report after
  the run is not that message. **Try one small piece of the whole path in
  a container first,** under a time limit: start, run, write the result
  and read it back here the way the real run's results will be read. A
  path never run end to end does not go on a machine; on 2026-12-06 one
  ran 26 minutes and left nothing readable. Set the machine's limits and
  shutdown timer from that measured rate with a margin, never from a
  sizing; the run writes each piece's result to a file the moment it
  ends. **The brief lists what the renting session installs in its own
  container to reach the provider, and which tool it rents through**;
  your own environment is not theirs. Set the
  automatic shutdown when the machine starts. When its
  work ends, shut it down, read the account's list of machines where
  section 4 says, and put what the list shows in your
  report: "Machines left running: none, account read at" and the time, or
  each one still up and why.
- **A worker who writes a sizing names the script that would run the sized
  cases** and shows it runs a dry case on the branch. Where the script does
  not exist yet, the sizing says so plainly and sizes writing it too. A
  sizing for a remote run counts, per case, the time to send results back as
  well as the compute.
- **Where your task says the work was released before it was priced, size
  your own unit first:** push the sizing, send the coordinator one line
  with the figure, and start without waiting if it is inside the line your
  task states. Over it, wait.
- **When you correct a figure, change every note that carries the old one
  in the same commit.** A reader refuses a mend that leaves one behind.
- **Before your last push:** `<the light check and the push check, by
  command>`. Before you ask for a reader, run the landing's full check on
  your branch merged with the landing branch; a reader's verdict says
  whether that check ran on the merged result. **Where the repository's
  build steps each list what they write, every file a step of yours
  writes is on that list, your own note included;** a file missing from
  it refuses the landing, which cost two round trips on 2026-12-06.
- **A reader is a worker whose one task is somebody else's finished
  branch.** You did not write it. Fetch it and read its tip, and name the
  commit you read in your verdict; a worker can add a commit after you
  start, so a coordinator starts you only once the worker has said which
  commit is its last. Read its diff against the landing branch
  and the worker's report, then check each figure and claim in that report
  against the stored results section 3 of COORDINATION.md names: the files
  the work saved, never the report's own word, and never by running long
  work again. Run the checks section 3 lists. Change nothing on the branch;
  a defect goes in your verdict and back to the worker. Take real time: a
  verdict sent inside a minute carries little weight, and the coordinator
  records how long you ran.
- **A reader files a choice before it passes a note that names one.** Where
  the branch's report, notes or commit messages say a choice is the
  thread's, the coordinator's or the person's ("a choice for the thread
  and then the person"), the verdict is not "land" until that choice is
  an open item under `todo/` with `waiting_on:` naming its owner: file it
  yourself on the record branch, or make it the finding. A decision left
  in one sentence of a note has no owner and is never made.
- **A reader of a sizing confirms the thing sized can be started:** the
  script that would run it exists on the branch and runs a dry case, and the
  verdict says so. A sizing whose script does not exist is "Verdict: do not
  land" until it says plainly that the script is still to be written and
  sizes that work too. On 2026-12-02 a run the person had released could
  not start because no script scored its cases; the sizing and its reader
  had both missed it.
- **A reader's report is a verdict,** 150 words at most. Its first line
  after the time is "Verdict: land" or "Verdict: do not land". Then: what
  you checked against what, what you did not check, and, for "do not land",
  the one file and line that shows why. It ends with the fixed "Question for
  the person" line like any report.
- **On "Verdict: land", land it through the one merge script** section 3
  names, and by no other route: no merge by hand, no push to the landing
  branch. Then fetch, see the content there, and name the landed commit in
  your verdict. Where your task says a lander lands, stop at the verdict.
  **Where it says landings run in a line, start the merge script only on
  the coordinator's "your turn",** check that the commit it names is on the
  landing branch, and report your commit or your stop at once: the next
  reader is waiting on it. A turn given as "if that commit is there, it is
  your turn now" starts at once if the commit is there.
- **A lander lands branches whose verdict is "land",** in the order its task
  gives, through the merge script only, and reads nothing else. A conflict
  or a failing check is never settled by your judgment: stop, and report
  which branch and what the script said. Report each landed commit once a
  fetch shows it.
- **Leave a short handoff beside your work** unless your task is itself a
  handoff: what you own, how to build and check it, traps, open items.
- `<this repository's own rules for a worker: how a number is sourced, what
  a new file needs, which tools may be installed without asking>`
