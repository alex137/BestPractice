---
slug:        coordinator-setup
title:       One thread talks with the person; one coordinator tasks the workers and keeps the record
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A way of arranging sessions, turned on by a phrase in a message; no file path reaches it. Its own files (the handover file, the worker rules) are named by the repository that adopts it, so no glob written here would be true everywhere. Decided: 2026-11-30, when the practice landed."
occasion:    "a person says \"Set up a coordinator\", or plainly asks for one session to run the others so that they talk with only one thread; or says \"Stop the page\" or \"Keep a page for me\", or plainly asks to turn off or on the page of what needs their attention; or says \"Start a fresh thread\", or plainly asks to move to a new conversation thread"
gates:       []
index_clause: "one thread talks, one coordinator tasks one-task workers; starter files in place"
checked_by:  null
ships:       ["tools/coordination_open_check.py", "tools/coordination_status.py", "templates/coordinator/COORDINATION.md", "templates/coordinator/worker-rules.md", "templates/coordinator/coordinator-prompt.md", "templates/coordinator/successor-prompt.md", "templates/coordinator/thread-successor-prompt.md", "templates/coordinator/INTRODUCTION.md"]
defines:     ["Set up a coordinator", "Stop the page", "Keep a page for me", "Start a fresh thread", "conversation thread", "coordinator", "paper worker", "reader", "lander"]
command:     {"Set up a coordinator": "Explain the arrangement, gather the threads already open into one list, put the coordinator's files into this repository and start one session that hands out the work, has it checked and landed, and reports to the thread you talk with.", "Stop the page": "Stop rebuilding the page of what needs your attention, which a coordinator setup keeps from the start; the address stays, with the last page on it.", "Keep a page for me": "Turn that page back on: one private page, for this repository only, rebuilt each time work lands; say what a rebuild costs.", "Start a fresh thread": "Have the thread you talk with write down what it was holding, start a new thread from the repository and give you its link, where a coordinator setup is on; you open the link yourself."}
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-30"
approved_by: "Alex, 2026-11-30: \"I like the interface coordinator architecture we have here? is that in best practice?\", then, to the proposal to write it in, \"Yes, write the coordinator setup and registry shape into BestPractice\"; the open-for-the-person guard the same day: \"fix the bestpractice on this inferface and orchestrator pattern to prevent this in the future when others use this pattern?\"; the introduction and the gathering of existing threads the same day: \"Yes, add the introduction and the adopt step.\"; five additions the same day (a question line a check can read, one waiting list across repositories, a spend line, a thread that batches and checks, two decision lists), asked for with \"Any other suggestions here to make this really great?\" and released with \"Yes, add all five suggestions.\"; Alex, 2026-12-01, one repository only (decided) and seven changes proposed to him (assented), with the page: \"what's waiting for me should only be the repo in which it is working. I don't want cross-repo contamination. Yes, I like your ideas here too. Do you want to have it maintain an artifact of all the things I should be paying attention to so I don't have to read through a blizzard of messages that accumulate overnight or is that too much overhead?\"; then, the same morning, as relayed by the conversation thread (decided): \"The page should be on by default.\"; Alex, 2026-12-01, the conversation thread handing itself over (decided): \"Can we make starting a fresh thread automatic when its context gets too long as part of the bestpractice?\" and \"I'd like it so when we start our new thread, its behavior is governed by the BestPractice version so we have the easiest to compare way to see whether all these improvements really worked properly.\"; the rented machine's limits and the refusal rule came in the same task, released by those words and not named in them (assented); a rented machine's limits read from the provider, Alex, 2026-12-01, of Amazon Web Services (AWS): \"Rented machine limits seem like something you get from AWS?\" (decided)"
strength:    assented
---
## Rule
**To turn it on in a repository, say "Set up a coordinator" to a session
there.** It shows the introduction, gathers the threads already open into
one list, puts the starter files in place and hands back the coordinator's
opening prompt. **It is never turned on unasked,** and gathering archives
nothing and answers nothing. **Setup says in one line which of the
eight things the arrangement needs from the agent product this session
has,** so the person knows from the start what will be done by hand.

**Three kinds of session, each with one neighbour.** The conversation thread
talks with the person, passes their words on quoted exactly and relays
reports plainly; it does nothing else. The coordinator tasks one-task
workers, reads their 150-word reports and keeps the record, and reports up
only when something lands, a conclusion changes or a decision is the
person's. A worker reports once and never merges.

**The coordinator reads reports, not branches, and does not merge.** A
reader, a fresh session that did not write the work, checks a finished
branch against the stored results; it or a lander lands it through the
repository's one merge script.

**The coordinator hands over at a declared context size,** read from outside
at every landing and judged by
`python3 tools/coordination_status.py --size N`, whose line the reply
carries. **Quiet past the declared time, it is replaced from the handover
file, never woken;** so it lands its state, one paragraph and replaced each
time, before every stop. **A long run or a rented machine starts only on
the person's quoted word, and a machine only after the account's own limits
are read from the provider into the handover file,** never recalled.

**The conversation thread has a size mark too, and hands itself over
unasked.** It reads its own size in the same run (`--own-size`), at every
landing it relays and at least once in an hour of activity. Past the mark,
in one turn, it lands what only it holds in the handover file, starts a
successor from the repository, tells the coordinator the new address and
opens its reply with the link; "Start a fresh thread" asks for the same at
any time. **The person opens the new thread themselves: no session can
move their window.** An instruction of theirs that is meant to last is
written to its proper home in the turn it is given.

**Nothing waits where the person never looks.** Every worker report ends
"Question for the person: ..." or "Question for the person: none". The
handover file lists every open question and unlanded branch, and no archive
or handover happens while a line is missing.

**Nothing crosses repositories.** The list, "What's waiting for me?", the
gathering of old threads and the page are each one repository's.

**The conversation thread checks before it alarms, and counts the cost.** It
verifies "unlanded", "stranded" or "blocked" against the repository or the
source before saying so, sends the coordinator one message a turn, and ends
each reply that reports work with the day's spend, "unknown" where unread.
**When the person returns after the declared time away, its first reply
lists the working calls made since they last wrote,** largest first, each
with the words that overrule it.

**The person's decisions, quoted and dated, are kept apart from the
sessions' own calls.** Nothing crosses without the person's words.

**Setup keeps one generated page of what needs the person,** republished
at one private address at each landing. "Stop the page" turns it off and
"Keep a page for me" turns it back on.

## Detail
**What "Set up a coordinator" does, in order.** The session shows the
person the introduction in full. It says in one line which of the eight
capabilities below it has here and which will be done by hand. It gathers the threads already open, as
below. It copies two starter files out of `templates/coordinator/` (the
handover file to the repository's root under its own name, the worker rules
to a `coordination` folder) and keeps the three opening prompts to hand, fills in what the repository already answers,
and asks the person for the limits it cannot read, in the same message that
shows them the gathered list. On a product or a model other than the one the
starter numbers were measured on, it asks for the size marks, the quiet time
and the ceilings too, and offers none of the starter values as a default. It lands the files, builds the page of what needs the person from the
handover file, publishes it as a private artifact, records its address in
the file and gives the person the link. It hands back the coordinator's
opening prompt, filled in.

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
   session listing, every page of it. A session belongs to this repository
   when the repository it is attached to is this one; that is the first
   signal, because the harness records it for every session. The `repo:`
   tag is the second, since sessions made before tagging carry none. A
   session attached to another repository is left out, whatever its title
   says. Tell the person the count, and what the listing cannot show, which
   as of 2026-12-01 is: sessions on another person's account; sessions on
   the person's own computer; scheduled runs; and any session attached to no
   repository whose tags do not name this one. Ask them to name a thread
   they know of that is missing.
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
- **The coordinator tasks the workers, starts a reader for each finished
  branch and keeps the handover file true.** It writes up only when something has
  landed, a conclusion has changed, or a decision is the person's (money,
  permissions, something they said to hold, a strategic call): one message
  for each, complete in itself. Between those it says nothing. Small calls
  are its own ([small-calls](small-calls.md)).
- **A worker is a fresh session with one task,** started from the landing
  branch, on its own branch, bound by the worker rules. It sends one report
  when its unit ends, of 150 words at most, naming a commit and one file to
  read, and it never merges.

**A lighter coordinator: it reads reports, and others read the work.** When
a worker reports its unit finished, the coordinator starts a **reader**: a
fresh worker session whose one task is that branch and which did not write
it. The reader reads the diff against the landing branch, checks each figure
and claim in the worker's report against the stored results the handover
file's Landing section names, runs the repository's checks, and sends a
verdict of 150 words at most opening "Verdict: land" or "Verdict: do not
land". On "land" it lands the branch through the repository's one merge
script, verifies by fetch and names the commit; where several branches wait,
a **lander** takes them in order through the same script and reads nothing
else. Neither changes the work: a defect goes back to the worker in the
verdict, and a conflict or a failing check stops the lander, which reports
it. Their rules are in the worker rules.

**What the coordinator still reads itself:** the person's words as the
conversation thread passes them; every report and every verdict, whole; the
handover file; each session's spend at the time its task names; the open
check's output before an archive or a handover; and, on "Verdict: do not
land", the one file the verdict names, to decide whether the work goes back
to the worker or the question goes up to the person. It reads no diff, no
log and no transcript, and it runs no merge. A reader's verdict is a
session's judgment, so a coordinator that doubts one starts a second reader;
it does not open the branch.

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
([administrator-requests](administrator-requests.md)) show the section as
one table: `python3 tools/coordination_open_check.py --waiting`.

**Nothing crosses repositories.** "What's waiting for me?" reads this
repository's "Open for the Person" and no other. The gathering at setup
takes this repository's threads and leaves the rest. The page shows this
repository. A person working in three repositories has three lists, each
asked for where it lives. The person asked for exactly that, in the words
the Story quotes. A table that mixes repositories puts one project's
questions in front of a person who came to work on another, and lets a
session in one repository read, and act on, what belongs to the next.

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

**A reply that relays a landing has three fixed lines, and the end-of-reply
check reads them.** It opens the landing with "**Coordinator landed:**" and
what landed, one line each with a link. It carries "**Coordinator size:**"
as the size tool printed it, and "**Spend today:**" with the day's total or
"unknown" and which part was not read. A reply with the first line and
without either of the others is refused. The check cannot see a landing
relayed without the first line; that much rests on the rule.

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

**A digest of the calls made while the person was away.** Each working call
records its time to the minute, whether it is large, medium or small, and
the exact words that overrule it. The handover file records when the person
last wrote. When they write again after longer than the file declares (four
hours in the starter file), the conversation thread's first reply opens
with the calls made since, one line each, largest first, each with its
overruling words: `python3 tools/coordination_status.py --away` prints them.
The size is the judgment of whoever made the call; the tool only sorts on
it. A call with no size or no date is still listed, last.

**One page of what needs the person, kept from setup onward.** Where the
arrangement is on, the page is on: setup builds and publishes the first one
without being asked, and each landing refreshes it. "Stop the page" turns it
off: nothing more is built, and the address keeps the last page. "Keep a
page for me" turns it back on. `python3 tools/coordination_status.py --page OUT.html` builds one
self-contained HTML page from the handover file alone: what is open for the
person with the answering words; the calls made while they were away with
the overruling words; what landed since they last wrote, a line and a link
each; what is running, with its ceilings and due time; the day's spend and
any ceiling passed; and an "as of" time in the person's zone. The page is
generated and never written or corrected by hand
([generated-artifact-provenance](generated-artifact-provenance.md)): a
wrong line is fixed in the handover file and the page rebuilt. It uses no
outside library, no script and no network, runs its text through the shared
typography ([curly-quotes](curly-quotes.md)), and is not committed. The
conversation thread publishes it as a private artifact, records the address
in the handover file, and republishes to that same address at each landing.
The tool says whether anything on the page changed since the last build;
when it did, the reply opens with the link. **It is one repository's page.**

**What the page costs, said plainly.** A refresh is one run of the tool and
one publish. The tool run is a command. The publish is where the cost is: a
harness that makes a session read a file before publishing it charges the
conversation thread for the page's whole length at every landing, and the
tool prints that length in bytes each time. Measured on the starter
handover file as of 2026-12-01: the tool ran in about a twentieth of a second and wrote
1,745 bytes. A real file's page is longer, since each open question, call,
landing and running session adds a line. What a refresh costs in money had
not been measured on any project by that date; the thread reads what the
first one cost, tells the person, and records it on the page's row in
Limits.

**The coordinator is replaced before its context grows costly.** The handover
file declares the size at which that happens. The conversation thread reads
the coordinator's size from outside and calls the handover; the coordinator
does not judge its own. **The reading is a step of relaying a landing, not
something to remember:** the thread reads the size, runs
`python3 tools/coordination_status.py --size N` (or `--size unknown` when it
could not read it), and puts the line that prints into its reply. Past the
mark the line says "hand over now", the tool exits 1, and the handover is
called in that turn. An unread size prints as unknown and is never a pass.

**The conversation thread is replaced the same way, and calls it on
itself.** Nobody stands outside it to read its size, so the reading is its
own step: the handover file's Limits declare its mark, with who set it and
when, and where a session's context size is read (the harness's session
record). At every reply that relays a landing, and at least once in an hour
of activity, it reads both sizes and runs
`python3 tools/coordination_status.py --size N --own-size M`; both lines go
in the reply. An unread size is "unknown", which is never a pass.

**Past its mark it hands itself over in that turn, without being asked.**
In order:

1. It writes the handover file's "For the Conversation Thread" section and
   lands the file. That section is the only one it writes.
2. It starts a successor conversation thread with
   [thread-successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/thread-successor-prompt.md),
   filled in, tagged as [session-tags](session-tags.md) asks.
3. It tells the coordinator the new address in one message. A coordinator
   quiet past its limit is not woken for this; the successor's prompt says
   so, and the next coordinator learns the address from the file.
4. It opens its reply to the person with one line: "**This thread is
   full.**", continue in the new one, and the link.

After that it answers nothing except to repeat the link. The successor
archives it once the person has written in the new thread, never before,
so the person is not left holding a link to nothing. "Start a fresh thread"
runs the same four steps at any size.

**What cannot be automatic.** The person has to open the new thread; no
session can move their window, and until they do, the new thread waits. A
session reads its size only when it takes a turn, so a thread nobody writes
to hands nothing over until the next message, and that one reply is paid
for at the old size. If the successor cannot be started (the harness
refuses, or a session cannot create another), the reply's first line says
the thread is full and that it could not start one, with what refused, and
the person starts it by pasting the prompt.

**The successor is governed by the repository as it stands, and by nothing
else.** Its prompt has it fast-forward its checkouts, read the practice,
the introduction and the handover file's named sections, and install
nothing: no setting, hook or environment file changes with the thread. It
does not read its predecessor's transcript. That is what makes the new
thread a fair test of the rules as written; anything the old one did by
habit and never wrote down is gone, which is the point of the next
paragraph. It introduces itself in three lines: that it is the new thread,
what is waiting on the person with the words that answer each, and the
page's link.

**An instruction meant to last goes to its home in the turn it is given.**
The person tells the conversation thread things that are not about one
task: how to write to them, what never to do, what to check first. Each is
written down where a later session will find it, in that turn. A generic
one is proposed for a practice ([mistakes-become-rules](mistakes-become-rules.md)).
A personal one goes to the person's individual practice set, which is also
where their reply preferences are declared. A project one goes to the
repository's files; a decision about the work goes among the standing
rules. The "For the Conversation Thread" section holds only what has no
other home yet, each with the person's words quoted and dated and the home
proposed for it, beside where the reply preferences are declared, a pointer
to the coordinator's and the page's addresses, and what the thread itself
had open: a question it was about to put, a ruling it was holding. **A
fresh thread must be able to start from the repository alone.**

**After a long quiet, start fresh.** A coordinator that has done nothing for
longer than the handover file declares is not woken; the starter file says
60 minutes, as of 2026-12-01. The harness keeps a session's context ready for
about an hour; after that, one message to it is charged for the whole of its
history again, which costs more than a successor reading the file.
`python3 tools/coordination_status.py --quiet MINUTES` says which to do. The
conversation thread starts the successor from the handover file as it was
last landed, with no word from the old coordinator, so **the coordinator
lands its state before every stop,** every turn that ends with it waiting,
and not only at a called handover.

**The state is replaced, never added to.** "Current State" in the handover
file is one paragraph within the declared word count (120 in the starter
file): what is running, what is held and why, what lands next. The
coordinator rewrites it at each landing. What it said before is in the
file's history, and an open item has its own file under `todo/`. The open
check refuses a second paragraph or a word over the count.

At a called handover the coordinator lands the file and archives the
sessions whose work has landed and whose questions are on the list. The
conversation thread starts the successor with the successor prompt. The
successor reads only the sections that prompt names, and its first message to
the conversation thread is the signal to archive its predecessor.

**What only the person's own word starts.** A simulation or any other long
run, and a rented machine, start only on the person's words, quoted with
their date in the handover file's standing rules; a release names one run and
releases no other. A session that will rent a machine is created by the
conversation thread, the session the word came to, never by the coordinator.

**A rented machine's limits are read from the provider, not remembered.**
Before any machine starts, the session that will rent it reads the
account's own limits from the provider: the processor quota for the machine
family it means to use, for one, and a budget or spending cap if the
account lets it read one. It writes what it read into the handover file's
Limits, each figure with the date and the words "read from the provider",
and says plainly which limits it could not read and why. **A limit the
provider enforces is the binding one:** where a declared row and the
provider disagree, the provider's figure is what will happen, the row is
corrected, and the person is told. A figure nobody read this time is not a
limit, however long a thread has repeated it.

Worked example, as of 2026-12-01: on Amazon Web Services the processor
quota for a family of machines is on the account's Service Quotas page, or
from `aws service-quotas list-service-quotas --service-code ec2`, and a
budget from `aws budgets describe-budgets`. If the key in use may not read
the budget, the Limits row says "budget: could not be read, the key is not
allowed to", and the person is asked for the figure.

**What the provider does not enforce stays a declared row, with who set
it:** the highest price an hour, the automatic shutdown, that none is left
running, and that the account is checked after.

**A rented machine's limits are declared, and checking after is a step.**
The handover file's Limits carry the person's figures: how many machines at
one time, how large, the highest price an hour, and the automatic shutdown,
which is set on the machine when it starts and not left to a session to
remember. They also carry what the person is told before one starts (its
type, its price an hour, how long it is to run and what that comes to) and
what happens after: the session that rented it shuts it down and reads the
account's list of machines into its report, and the conversation thread
reads that list itself before it tells the person the work is done. None is
left running. A machine found up is shut down and reported in that turn.

**A check or a permission that refuses is reported, never worked around,**
and no session asks another to disable, skip or go around one
([reach-or-ask](reach-or-ask.md)). In an arrangement where sessions task
sessions, the shortest way past a refusal is to hand the refused step to a
session with different permissions; only the conversation thread creating a
machine-renting session, on the person's quoted word, is that kind of
handing-on, and it is written down above.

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
is created (`role:coordinator` for the coordinator, `role:worker` for a
worker, a reader and a lander), and
[session-spend-follows-the-task](session-spend-follows-the-task.md) which
model a task gets. None of that is repeated in the starter files; the worker
rules point at it.

**The numbers are declared, not doctrine**
([constants-are-risk-inputs](constants-are-risk-inputs.md)). The handover
size, the quiet after which a coordinator is replaced, the state's word
count, the time away that earns a digest, the number of paper workers, the
report's length and the default ceilings sit in the handover file's Limits
section, each with who set it and
when. The starter file carries the values the first project ran on, as of
2026-11-30: a handover at 250,000 tokens of context, two paper workers, 150
words. A handover size depends on the model and its prices, so it is the
first one to re-read ([volatile-rules-carry-dates](volatile-rules-carry-dates.md)).

**The handover file is the coordinator's memory, and nothing else is**
([repo-is-memory](repo-is-memory.md)). Its sections are fixed so a successor
can be pointed at them by name: who talks to whom, with every session's
address; the workers running now; how work lands; the limits; the person's
standing rules, each with their words quoted and dated; the limits that are
not the coordinator's to lift; the current state; what is open for the
person; the sessions' own working calls; the worker reports received;
what has landed since the person last wrote; and what a fresh conversation
thread needs that has no other home. A call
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

**What the arrangement needs from the agent product, and what is done by
hand without it.** Everything the arrangement keeps is in files: the
handover file, "Open for the Person", the two decision lists, the worker
rules, the open check and the status tool, all plain Markdown and Python.
What it borrows from the product is eight capabilities, and each has a
fallback the person or the session carries out by hand.

| The product lets a session | The arrangement uses it to | By hand, without it | Kept | Lost |
|---|---|---|---|---|
| Start a session from inside a session | start the coordinator, each worker, each reader and every successor | The person opens each new session and pastes in the opening prompt the thread or the coordinator wrote out for them | Every prompt, the worker rules, one job to a session | Work that goes on while the person is away; each job waits for them to open its session |
| Send a message to another session | carry the person's words to the coordinator, tasks to workers, and the 150-word reports back | The person pastes each message and each report across, whole, clock line and question line included | The report's shape, the question line, "Open for the Person" | The quiet between the three moments: the person reads everything they carry |
| Read another session's context size from outside | call the hand-over at the size mark | The thread asks the person for the figure from the product's own screen, and writes "unknown" when they cannot give one | The handover file, and a hand-over whenever the person says so | Hand-over at a size mark; an unread size is never a pass, so the thread says each time that it could not judge |
| Read a session's spend | show the day's total and stop a job at its ceiling | The thread asks the person for each figure, and writes "unknown" and which part is missing | The hour ceiling on every task, and the rule that no figure is guessed | Spend ceilings, and the day's total wherever a part is unknown |
| List a repository's sessions | gather the threads already open, at setup | The person names the threads they have open, or pastes each one's last message | The check of the repository itself for work a thread says it made; the open check, which reads branches | Adoption of threads nobody named |
| Archive a session | close a finished worker and a replaced coordinator or thread | The person archives or closes each one on the list the thread gives them | The list, with the reason each is finished | Nothing but the person's time; an old session left open can still be written to by mistake |
| Publish a private page at a stable address | keep the one page of what needs the person | `coordination_status.py --page` writes the page to one fixed path in the repository and it lands with the handover file; the reply links that file | The same page, built from the same file | An address that works outside the repository; the page is as private as the repository and no more, and each refresh is a commit |
| Run a check at the end of each reply | refuse a landing relayed without the two size lines and the spend line, and a full thread that does not hand over | The session reads the reply rules with `python3 tools/precedent_gate.py reply` and runs the status tool, as a step before each reply | The lines themselves, printed by the tool | The refusal: a missed step is caught by a reader of the handover file, later, or not at all |

**A product with none of the eight still runs the arrangement,** as a set
of files and a person who carries messages. What that buys is the record
and the single list of what waits on them. It no longer buys their time
back, and on a small project it is not worth turning on.

**What is known and what is not, as of 2026-12-01.** The arrangement has
been run on one product, Claude Code in its cloud sessions, and on no
other. Nothing below was tried: it is what each product's public pages
said when read on 2026-12-01, for the three other products
[templates/harness/](https://github.com/alex137/BestPractice/blob/staging/templates/harness/README.md)
has adapters for. "Not confirmed" means the pages read did not say; it does
not mean the product lacks it. A cell that names a command says the command
is documented, and not that a session may run it for itself.

| Capability | Codex | Gemini CLI | Grok Build |
|---|---|---|---|
| Start a session from inside a session | `codex cloud` starts cloud chats from a terminal, and `/subagents` exists; that a session may start a full session of its own is not confirmed | `/agents` manages subagents; a separate session is not confirmed | subagents exist (a `--no-subagents` flag, `SubagentStart` and `SubagentStop` events); a separate session is not confirmed |
| Send a message to another session | `codex queue`: "Queue a text message for an existing session by UUID or exact name" | not confirmed | not confirmed |
| Read another session's context size from outside | `/status` shows it inside the session; from outside, not confirmed | `/stats model` shows token counts inside, and a saved session keeps its token statistics; reading another session's, not confirmed | not confirmed |
| Read a session's spend | `/usage` shows the account's token usage; a session's spend in money, not confirmed | not confirmed | not confirmed |
| List a repository's sessions | `codex cloud list` and a session list to resume from; by repository, not confirmed | `--list-sessions`, for the current project | `grok sessions list`; by repository, not confirmed |
| Archive a session | `codex archive` | delete only (`--delete-session`); no archive on the pages read | delete only (`grok sessions delete`); no archive on the page read |
| Publish a private page at a stable address | not confirmed; `/export` writes a file | not confirmed; `/chat share` writes a file | not confirmed; `grok export` writes a file |
| Run a check at the end of each reply | a `Stop` hook that can hold the turn ([PARALLELS.md](https://github.com/alex137/BestPractice/blob/staging/templates/harness/PARALLELS.md), read 2026-09-28); the reply check itself is not ported | `AfterAgent` fires once a turn, is handed the final text and can reject it; the reply check itself is not ported | a `Stop` event fires when a turn ends; that it can hold the turn is not confirmed |

The pages, each read 2026-12-01: for Codex, the
[command reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli);
for Gemini CLI, its [command reference](https://geminicli.com/docs/reference/commands),
[session management](https://geminicli.com/docs/cli/session-management) and
[hooks reference](https://geminicli.com/docs/hooks/reference.md); for Grok
Build, its [command reference](https://docs.grok.com/build/cli/reference.md)
and [hooks page](https://docs.grok.com/build/features/hooks.md). The Gemini
CLI command reference carried a notice that day that the product "was
replaced by Antigravity CLI on June 18th, 2026" for its unpaid tier and
Google One users. The successor's pages were not read, so every Gemini CLI
cell describes the older product. These products change often
([volatile-rules-carry-dates](volatile-rules-carry-dates.md)): a session
setting up on one of them reads its pages again and trusts the product in
front of it over this table.

**The starter numbers are one model's.** The 250,000-token size marks, the
60 minutes of quiet and the worked costs in the introduction were measured
on the one product above, on the model the first project ran on and at its
prices, as of 2026-11-30 and 2026-12-01. The size marks follow from what
that model charges to re-read a long history. The quiet time follows from
how long that product keeps a session's context ready. Neither carries to
another model. On any other product or model the setup's questions ask the
person for these, with the spend ceilings, and write each with who set it
and when. Where the person has no figure yet, the row says "not set" and
the thread asks again after the first day's bill. The handover file's
Limits section has a row for the product and for what is by hand on it.

## Why
A person working with many sessions ends up reading the traffic between
them, and a session that both talks with the person and runs the work grows
until every reply costs its whole history. Splitting the two keeps the
thread the person reads short and in their language, and lets the session
that carries the detail be replaced without the person noticing.

The coordinator reads reports and not branches because its context is the
one every message is charged against: a diff read there is paid for again
on each later turn, where a reader pays for it once and is closed.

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

**What the first project's bill showed, 2026-12-01.** The size reading at
each landing rested on the conversation thread remembering it, and was
missed twice: coordinators ran to 316,000 and 318,000 tokens against a mark
of 250,000. A coordinator's own session cost $30 to $43 a shift against $52
to $71 for all of its workers together, because it read every report in
full and did every merge. The handover file's account of the current state
grew to dozens of long paragraphs. One night the sessions made 37 working
calls, and the person met them the next morning as a long run of messages.
The size tool and its line, the reader and the lander, the one-paragraph
state and the digest each answer one of those.

**The same day, the gathering across repositories was undone.** It had been
added the night before as one of the five. Alex, 2026-12-01: "what's waiting
for me should only be the repo in which it is working. I don't want
cross-repo contamination." He then asked whether a page of what needed his
attention was worth its overhead. It first landed off until asked for; he
answered the same morning, "The page should be on by default.", so setup
keeps it from the start, one phrase stops it, and the practice says what a
refresh costs.

**The conversation thread never read its own size.** On the first
project it held each coordinator to a 250,000-token mark and had no mark of
its own. Over two weeks it reached about 450,000 tokens and $2,398,
re-reading all of that for every short relay, and nothing in the practice
said how to replace it. What it knew that the repository did not, among it
the person's standing instructions on how to be written to and two rules
about checks and rented machines, would have gone with it. Alex,
2026-12-01: "Does this also mean that it is easier to recycle out of
interface threads as their contexts get long?", then "Can we make starting
a fresh thread automatic when its context gets too long as part of the
bestpractice?" He asked that the new thread run on the practice as written,
"so we have the easiest to compare way to see whether all these
improvements really worked properly."

**2026-12-01: a limit carried in memory.** On the first project the
conversation thread held "16 processors" as a rule for rented machines and
passed it on from memory. The provider's own quota was 16 all along, a
limit the account enforces whatever any thread remembers. Alex, shown
the limit listed as a preference of his: "Rented machine limits seem like
something you get from AWS?"

## Install
The five starter files arrive with the practice
([practice-carries-its-files](practice-carries-its-files.md)), under
`templates/coordinator/`:

| Starter file | Becomes |
|---|---|
| [COORDINATION.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/COORDINATION.md) | the handover file, under the same name at the repository's root |
| [worker-rules.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/worker-rules.md) | what every worker is pointed at, under the same name in a `coordination` folder |
| [coordinator-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/coordinator-prompt.md) | the first coordinator's opening message |
| [successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/successor-prompt.md) | each later coordinator's opening message |
| [thread-successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/thread-successor-prompt.md) | each later conversation thread's opening message |

**A repository with work already under way** turns it on the same way. The
session that sets it up gathers the open threads as Detail says, moves the
person's standing instructions into the standing rules with their words and
dates where the repository records them, and puts any it can only
paraphrase among the working calls until the person says it again.

**A handover file without a "For the Conversation Thread" section, or
without the Limits rows for the conversation thread's mark, where a size is
read and the rented machine,** predates the thread's own hand-over
(2026-12-01). The size tool refuses `--own-size` until the mark's row is
copied in from the starter file, and the open check says the section was
not checked. The conversation thread copies both in, has the person confirm
the mark, and moves each standing instruction it holds only in its own
history to its home, or into the section, before it next relays a landing.

**A handover file without the Limits rows that say "read from the
provider"** predates that rule (2026-12-01). The rows are copied in from the
starter file and filled by the next session that is to rent a machine,
before it starts one.

**A handover file made before 2026-12-01** has an "Open Work" section where
"Current State" now is, no "Landed Since the Person Last Wrote" section, no
"The person last wrote" line, and working calls without a size or
overruling words. The open check says the state's length was not checked
until the section is renamed and cut to one paragraph, with the rest left
to the file's history; it names calls without overruling words and does not
fail on them. The Limits rows for the quiet, the state's length and the
digest are copied in from the starter file.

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
**What is checked, and what rests on the rule.**
[`tools/coordination_open_check.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_open_check.py),
which arrives with the practice, compares the branches holding unlanded work
with the handover file's "Open for the Person" section, requires a line
there for each recorded report's question, refuses an entry in the person's
list without quoted words and a date, and refuses a "Current State" longer
than one paragraph or its declared word count. Its `--landed` form gives a
named branch its verdict, and `--waiting` prints this repository's open
list as a table.
[`tools/coordination_status.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_status.py)
judges the coordinator's size, the conversation thread's own and the
coordinator's quiet against the declared numbers, prints the digest and
builds the page. The end-of-reply check refuses a reply that opens a
landing with "**Coordinator landed:**" and lacks the coordinator's size
line, the thread's own or the spend line, and refuses a reply whose thread
size line says "hand over now" unless it opens with "**This thread is
full.**" and a link. The open check refuses an instruction kept for the
conversation thread without the person's quoted words and a date.

Resting on the rule alone: that the conversation thread reads its own
size once an hour when nothing lands, and that the size it passes is true;
that it lands its section, tells the coordinator and falls silent after the
link, and that the successor archives it; that a lasting instruction is
written to its home in the turn it is given; that a rented machine's
account is read after, by both sessions, and that its limits were read from
the provider before it started; that no session asks another to go
around a check; that the conversation thread reads the size and
runs the tool at all, and uses the fixed opening line when it relays a
landing; that the size it passes is the one it read; that a quiet
coordinator is replaced and not woken; that the digest is given on the
person's return; that the coordinator starts a reader and opens no branch
itself, and that a reader checked what its verdict says it checked; that
nothing is read from another repository; the one message a turn; and the
check before an alarm. Listing the sessions is not a tool: only a session
can ask the harness for them. **Nothing checks the section on other agent
products, and none is expected:** that setup says which of the eight
capabilities the session has, that a fallback is carried out by hand, and
that the numbers are declared again on another model all rest on the rule. For the rest, the handover file is what a
reviewer reads.
