---
slug:        coordinator-setup
title:       One thread talks with the person; one coordinator tasks the workers and lands their work
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A way of arranging sessions, turned on by a phrase in a message; no file path reaches it. Its own files (the handover file, the worker rules) are named by the repository that adopts it, so no glob written here would be true everywhere. Decided: 2026-11-30, when the practice landed."
occasion:    "a person says \"Set up a coordinator\", or plainly asks for one session to run the others so that they talk with only one thread"
gates:       []
index_clause: "one thread talks, one coordinator tasks one-task workers; starter files in place"
checked_by:  null
ships:       ["tools/coordination_open_check.py", "templates/coordinator/COORDINATION.md", "templates/coordinator/worker-rules.md", "templates/coordinator/coordinator-prompt.md", "templates/coordinator/successor-prompt.md", "templates/coordinator/INTRODUCTION.md"]
defines:     ["Set up a coordinator", "conversation thread", "coordinator", "paper worker"]
command:     {"Set up a coordinator": "Explain the arrangement, gather the threads already open into one list, put the coordinator's files into this repository and start one session that hands out the work, lands it and reports to the thread you talk with."}
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-30"
approved_by: "Alex, 2026-11-30: \"I like the interface coordinator architecture we have here? is that in best practice?\", then, to the proposal to write it in, \"Yes, write the coordinator setup and registry shape into BestPractice\"; the open-for-the-person guard the same day: \"fix the bestpractice on this inferface and orchestrator pattern to prevent this in the future when others use this pattern?\"; the introduction and the gathering of existing threads the same day: \"Yes, add the introduction and the adopt step.\"; five additions the same day (a question line a check can read, one waiting list across repositories, a spend line, a thread that batches and checks, two decision lists), asked for with \"Any other suggestions here to make this really great?\" and released with \"Yes, add all five suggestions.\""
strength:    assented
---
## Rule
**To turn it on in a repository, say "Set up a coordinator" to a session
there.** It shows the introduction, gathers the threads already open into
one list, puts the starter files in place and hands back the coordinator's
opening prompt. **It is never turned on unasked,** and gathering archives
nothing and answers nothing.

**Three kinds of session, each with one neighbour.** The conversation thread
talks with the person, passes their words on quoted exactly and relays
reports plainly; it does nothing else. The coordinator tasks
one-task workers, lands their work, and reports up only when something
lands, a conclusion changes or a decision is the person's. A worker
reports once and never merges.

**The coordinator hands over at a declared context size, read from outside.
A long run or a rented machine starts only on the person's quoted word.**

**Nothing waits where the person never looks.** Every worker report ends
"Question for the person: ..." or "Question for the person: none". The
handover file lists every open question and unlanded branch, and no archive
or handover happens while a line is missing.

**The conversation thread checks before it alarms, and counts the cost.** It
verifies "unlanded", "stranded" or "blocked" against the repository or the
source before saying so, sends the coordinator one message a turn, and ends
each reply that reports work with the day's spend, "unknown" where unread.

**The person's decisions, quoted and dated, are kept apart from the
sessions' own calls.** Nothing crosses without the person's words.

## Detail
**What "Set up a coordinator" does, in order.** The session shows the
person the introduction in full. It gathers the threads already open, as
below. It copies the four starter files out of `templates/coordinator/` (the
handover file to the repository's root under its own name, the worker rules
to a `coordination` folder), fills in what the repository already answers,
and asks the person for the limits it cannot read, in the same message that
shows them the gathered list. It lands the files and hands back the
coordinator's opening prompt, filled in.

**The introduction is one file, shown at two moments and no others.**
[INTRODUCTION.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/INTRODUCTION.md)
says, for a reader who is not technical, what each kind of session does, how
the person works with it, what they are asked at setup and what it costs
beside one thread. Its two opening lines are shown once, by the session that
first installs Precedent in a repository: that the arrangement exists and
which words turn it on. The whole of it is shown when the person says "Set
up a coordinator", before any question. It is not shown at session start.
**Nothing turns the arrangement on but the person's own words;** a small
repository with one thread does not need it.

**Gathering the threads already open.** A repository that has been worked
in has sessions the person stopped opening, some ending on a question, some
naming a branch. The setup brings them to the one list:

1. **List the account's sessions for this repository** with the harness's
   session listing, every page of it, picking them out by repository tag and
   by title. Tell the person the count, and what the listing cannot
   show, which as of 2026-11-30 is: sessions on another person's account;
   sessions on the person's own computer; scheduled runs; and any session
   whose title and tags do not name the repository. Ask them to name a
   thread they know of that is missing.
2. **Read each one's status and last message, and nothing earlier.** A
   transcript read in full costs more than the thread is worth here.
3. **Check every branch a thread names against the landing branch by
   ancestry, after a fetch,** before calling anything unlanded:
   `python3 tools/coordination_open_check.py --landed BRANCH ...` gives
   each one a verdict from the repository. A thread's last status line goes
   stale the moment someone else merges its work. A branch landed as one
   squashed commit reads as unlanded; a merged pull request from it settles
   that.
4. **Write the result into "Open for the Person",** each line with the
   thread's link: a question still waiting; a branch with work truly not
   landed; a question since answered or overtaken, marked so, with what
   overtook it; and, apart, the threads that are finished and ready to
   archive. A thread still in the middle of work goes in the workers table
   and learns the coordinator's address when it next has work.
5. **Archive nothing and answer nothing.** The person answers from the one
   list, and a thread is archived on their word.

**What the person should expect when they say it where threads are already
open:** the introduction; a line saying how many threads were found and
what could not be seen; a few minutes while each thread's last message is
read; then one message with the list (what still waits on them, what is not
yet landed, what was overtaken and by what, what is ready to archive, each
linked to its thread) and the setup's questions. Their existing threads are
not touched. Once they have answered, the files land and the coordinator
starts.

**Every question the conversation thread puts to the person comes with the
exact words that answer it,** what each answer costs and how long it takes,
so that a reply can be those words and nothing more.

**Three kinds of session, and each talks to one neighbour.**

- **The conversation thread talks with the person and with the coordinator,
  and does no other work.** It passes the person's words to the coordinator
  quoted exactly, with the date, and relays the coordinator's reports to the
  person in plain language. It tasks nobody else.
- **The coordinator tasks the workers, lands their work on the landing branch
  and keeps the handover file true.** It writes up only when something has
  landed, a conclusion has changed, or a decision is the person's (money,
  permissions, something they said to hold, a strategic call): one message
  for each, complete in itself. Between those it says nothing. Small calls
  are its own ([small-calls](small-calls.md)).
- **A worker is a fresh session with one task,** started from the landing
  branch, on its own branch, bound by the worker rules. It sends one report
  when its unit ends, of 150 words at most, naming a commit and one file to
  read, and it never merges.

**Open for the person: one list, and three things that cannot happen
without it.** A worker never ends on a question in its own window, which the
person does not open; the question goes up in its report, and the
coordinator passes it on. The handover file's "Open for the Person" section
carries one line for each question waiting on the person and each branch
with work not yet landed. No worker is archived and no coordinator hands
over while a line is missing: before either, the coordinator runs
`python3 tools/coordination_open_check.py`, which lists the branches with
unlanded work and fails on any the section does not name. The conversation
thread shows the person that list whenever it is not empty. A line leaves
only when it is answered, landed or marked overtaken, with which.

**A worker's question is on a line the check can read.** Every report's last
line is "Question for the person: " and the question, or "Question for the
person: none"; "none" is written out, so a missing line means a report cut
short and is sent back, never read as no question. The coordinator records
each report in the handover file's "Worker Reports" table in the turn it
arrives, with a mark (R1, R2) and that line copied exactly, and in the same
turn writes a question that is not "none" into "Open for the Person" with
the mark.
[`coordination_open_check.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_open_check.py)
refuses a handover or an archive
while a recorded question has no line there. It still cannot see a report
that was never recorded, a question asked anywhere but the closing line, or
whether the copy says what the worker asked.

**Each line names the words that answer it,** after "answer with", and its
date after "since". That is what lets "What's waiting for me?"
([administrator-requests](administrator-requests.md)) gather the section
from every repository the session can read into one table.

**The conversation thread sends the coordinator one message a turn,
complete in itself.** Every message costs the coordinator its whole context
again, so three short ones cost three readings where one would do. What the
person said in a turn, and what the thread wants done about it, go together.

**Before the conversation thread tells the person anything is unlanded,
stranded or blocked, it checks the claim itself.** For a branch that is
ancestry after a fetch:
`python3 tools/coordination_open_check.py --landed BRANCH`. For a source
said to be out of reach it is a plain read of the source's own address. A
thread's last status line and a block relayed from another session are both
often stale by the time they arrive, and the person acts on what they are
told. If the thread cannot check, it says that the claim is relayed and
unchecked, and from whom.

**The person sees the day's spend.** The coordinator sends, with each
landing's report, its own running total and each worker's, and names any
task that passed its ceiling. The conversation thread adds its own and ends
each reply that reports work with the day's total; a passed ceiling is named
in the reply where it is learned, not at the day's end. The figures are read
from the harness's own running total for each session, at the place the
handover file's Limits section names for this harness, and are kept by day
there. **A figure that was not read is said to be unknown,** and a total
missing a part says which part
([no-invented-specifics](no-invented-specifics.md),
[numbers-are-sourced](numbers-are-sourced.md)). Nothing here is reckoned
from a task's length or a model's price.

**Two decision lists, from the first day.** The handover file's standing
rules hold only what the person decided, each entry with their words quoted
and dated. A second section, "Working Calls, Open to Overruling", holds
what the conversation thread and the coordinator decided to keep work
moving: a figure proposed, a default picked, a paraphrase of something the
person said. Each says who made it and that it is open to overruling.
Nothing moves from the second list to the first without the person's own
words; a bare "yes" moves a call only when the proposal's figures were in
front of them, and the entry then quotes both
([decision-strength](decision-strength.md)). The check refuses an entry in
the person's list that has no quoted words or no date.

**The coordinator is replaced before its context grows costly.** The handover
file declares the size at which that happens. The conversation thread reads
the coordinator's size from outside and calls the handover; the coordinator
does not judge its own. The coordinator writes its state into the handover
file, lands it and archives the workers whose work has landed and whose
questions are on the list. The
conversation thread starts the successor with the successor prompt. The
successor reads only the sections that prompt names, and its first message to
the conversation thread is the signal to archive its predecessor.

**What only the person's own word starts.** A simulation or any other long
run, and a rented machine, start only on the person's words, quoted with
their date in the handover file's standing rules; a release names one run and
releases no other. A session that will rent a machine is created by the
conversation thread, the session the word came to, never by the coordinator.

**Every task carries two ceilings, hours and spend, and the coordinator
reads the spend.** A worker cannot see its own cost. The coordinator reads
the worker's running total at the time the task names (about half its hour
ceiling by default) and, past the figure, interrupts with "commit what you
have and report". A ceiling that was passed is recorded where the limits are.

**Every message between sessions opens with the clock,** read from
[`tools/precedent_time.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_time.py),
never reckoned, and a worker's report is 150 words at most.

**At most two paper workers run at a time** unless the handover file
declares another number. A paper worker counts, reads or writes and runs
nothing long.

**This adds an arrangement to rules that already bind each session in it.**
[report-up-the-chain](report-up-the-chain.md) says where a report goes,
[tasked-session-stays-reachable](tasked-session-stays-reachable.md) how a
change of plan reaches a working session and how a long job is waited on,
[session-tags](session-tags.md) how each session is tagged and titled when it
is created (`role:cos` for the coordinator, `role:worker` for a worker), and
[session-spend-follows-the-task](session-spend-follows-the-task.md) which
model a task gets. None of that is repeated in the starter files; the worker
rules point at it.

**The numbers are declared, not doctrine**
([constants-are-risk-inputs](constants-are-risk-inputs.md)). The handover
size, the number of paper workers, the report's length and the default
ceilings sit in the handover file's Limits section, each with who set it and
when. The starter file carries the values the first project ran on, as of
2026-11-30: a handover at 250,000 tokens of context, two paper workers, 150
words. A handover size depends on the model and its prices, so it is the
first one to re-read ([volatile-rules-carry-dates](volatile-rules-carry-dates.md)).

**The handover file is the coordinator's memory, and nothing else is**
([repo-is-memory](repo-is-memory.md)). Its sections are fixed so a successor
can be pointed at them by name: who talks to whom, with every session's
address; the workers running now; how work lands; the limits; the person's
standing rules, each with their words quoted and dated; the limits that are
not the coordinator's to lift; the open work; what is open for the person;
the sessions' own working calls; and the worker reports received. A call
the conversation thread or the coordinator made sits in its own section,
never among the person's, so nobody later writes that the person decided it.

**No broadcasts.** A message goes only to the session that must act on it,
with everything in the one message. A worker learns a new coordinator's
address when it next has work, never by being woken for it.

**A new task goes to a fresh session** whenever the repository's files are
enough to do it from. A long-lived worker is replaced at the end of a unit,
after its own short handoff has landed, never in the middle of a run.

**What the conversation thread must do for itself.** A thread rooted above
the repositories runs none of their hooks, so it fast-forwards its checkouts
before quoting any rule and reads the reply rules by hand
([fresh-before-write](fresh-before-write.md)).

## Why
A person working with many sessions ends up reading the traffic between
them, and a session that both talks with the person and runs the work grows
until every reply costs its whole history. Splitting the two keeps the
thread the person reads short and in their language, and lets the session
that carries the detail be replaced without the person noticing.

The handover is called from outside because the session that most needs
replacing is the one least able to tell. The quoted word exists because a
long run or a rented machine costs money the person has not seen yet, and a
paraphrase of "yes" drifts toward whatever the paraphraser was hoping for.

## Story
It was worked out in a private project, where the coordinator changed hands
many times and each of the rules above was written after its absence cost
something.

A worker that woke itself every few minutes to watch a run spent several
times what the same run cost when it waited in one long command. A run that
ran as one unbroken turn passed its ceiling, because its spend could not be
read until the turn ended. A coordinator that tried to create a session to
rent a machine was refused by its own permission check, and the conversation
thread, which the person's word had come to directly, created it instead;
that became the rule. And a figure the conversation thread had proposed, and
the person had only said yes to, was later written up as the person's own
until they said they had never set it.

**What it still let through, found the day it was written down.** Workers
had ended on a question in their own windows, which the person never opens.
Coordinators had archived those workers and handed over with the questions,
and with branches that had never landed, recorded nowhere. The conversation
thread kept no list. None of it surfaced until the person asked why so many
sessions were waiting on answers they had never been shown: work paid for
and of no use to them. The "Open for the Person" section and its check are
the answer; the check exists because the first version of the rule rested
on each coordinator remembering.

Alex, 2026-11-30, asked whether the arrangement was in the shared practices
and how to turn it on in another repository that predates it.

**The same night, a thread's last status line was taken for the state of
its branch.** The line said the work was unlanded; another session had
merged it since, and the branch was reported to the person as waiting when
nothing was. The gathering step reads ancestry for that reason. Alex then
asked whether a newly installed repository would be told the arrangement
exists, and what saying the command does to the threads already open; the
introduction and the gathering step answer those.

**Five more, each from something the first project hit,** added the same
day on Alex's "Yes, add all five suggestions." A worker's question could
still be lost between its report and the list, because nothing recorded the
report. A person working in several repositories had one list of what
waited on them in each and no way to see them together. The person had no
running view of what the sessions were spending. The decisions the
conversation thread made on its own sat among the person's. And on one
evening the conversation thread did two things the rule now forbids: it
sent the coordinator several short messages where one would have done, each
costing the coordinator its whole context again, and it told the person
that work was stranded on the strength of a status line and a relayed
block, both of which were stale.

## Install
The four starter files arrive with the practice
([practice-carries-its-files](practice-carries-its-files.md)), under
`templates/coordinator/`:

| Starter file | Becomes |
|---|---|
| [COORDINATION.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/COORDINATION.md) | the handover file, under the same name at the repository's root |
| [worker-rules.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/worker-rules.md) | what every worker is pointed at, under the same name in a `coordination` folder |
| [coordinator-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/coordinator-prompt.md) | the first coordinator's opening message |
| [successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/successor-prompt.md) | each later coordinator's opening message |

**A repository with work already under way** turns it on the same way. The
session that sets it up gathers the open threads as Detail says, moves the
person's standing instructions into the standing rules with their words and
dates where the repository records them, and puts any it can only
paraphrase among the working calls until the person says it again.

**A handover file made before 2026-11-30** has no "Working Calls" or "Worker
Reports" section. The check says so and checks no questions until the two
sections are copied in from the starter file; sessions' own rulings then
move out of the standing rules, which the check refuses once it finds them
there unquoted.

The introduction,
[INTRODUCTION.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/INTRODUCTION.md),
arrives beside the starter files and is shown from where it is, never
copied into the repository.

It needs a harness in which one session can create, message, read and
archive another. Where that is missing the person carries the messages, and
each one is weighed as
[relayed-message-is-a-suggestion](relayed-message-is-a-suggestion.md) says.
One part is checked mechanically:
[`tools/coordination_open_check.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_open_check.py),
which arrives with the practice, compares the branches holding unlanded work
with the handover file's "Open for the Person" section, requires a line
there for each recorded report's question, and refuses an entry in the
person's list without quoted words and a date. Its `--landed` form gives a
named branch its verdict, and `--waiting` prints the open lists of the
checkouts it is given as one table. Listing the sessions is not a tool:
only a session can ask the harness for them. The spend line, the one
message a turn and the check before an alarm rest on the rule alone.
For the rest, the handover file is what a reviewer reads.
