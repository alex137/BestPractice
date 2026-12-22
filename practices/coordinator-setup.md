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
ships:       ["tools/coordination_open_check.py", "tools/coordination_status.py", "tools/coordination_messages.py", "tools/coordination_stalls.py", "templates/coordinator/COORDINATION.md", "templates/coordinator/worker-rules.md", "templates/coordinator/coordinator-prompt.md", "templates/coordinator/successor-prompt.md", "templates/coordinator/thread-successor-prompt.md", "templates/coordinator/INTRODUCTION.md", "templates/coordinator/thread-card.md", "templates/coordinator/hourly-page-prompt.md", "templates/coordinator/setup-prompt.md", "templates/coordinator/agent-products.md"]
hooks:       [{"event": "PreToolUse", "matcher": "mcp__.*__create_session|mcp__.*__create_trigger|mcp__.*__update_trigger|mcp__.*__send_message", "run": "tools/coordination_messages.py", "args": ["--seat-hook"]}]
defines:     ["Set up a coordinator", "Stop the page", "Keep a page for me", "Start a fresh thread", "conversation thread", "coordinator", "paper worker", "reader", "lander"]
command:     {"Set up a coordinator": "Explain the arrangement, gather the threads already open into one list, put the coordinator's files into this repository and start one session that hands out the work, has it checked and landed, and reports to the thread you talk with.", "Stop the page": "Stop rebuilding the page of what needs your attention, which a coordinator setup keeps from the start; the address stays, with the last page on it.", "Keep a page for me": "Turn that page back on: one private page, for this repository only, rebuilt each time work lands; say what a rebuild costs.", "Start a fresh thread": "Have the thread you talk with write down what it was holding, start a new thread from the repository and give you its link, where a coordinator setup is on; you open the link yourself."}
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-30"
approved_by: "Alex, 2026-11-30: \"I like the interface coordinator architecture we have here? is that in best practice?\", then, to the proposal to write it in, \"Yes, write the coordinator setup and registry shape into BestPractice\"; the open-for-the-person guard the same day: \"fix the bestpractice on this inferface and orchestrator pattern to prevent this in the future when others use this pattern?\"; the introduction and the gathering of existing threads the same day: \"Yes, add the introduction and the adopt step.\"; five additions the same day (a question line a check can read, one waiting list across repositories, a spend line, a thread that batches and checks, two decision lists), asked for with \"Any other suggestions here to make this really great?\" and released with \"Yes, add all five suggestions.\"; Alex, 2026-12-01, one repository only (decided) and seven changes proposed to him (assented), with the page: \"what's waiting for me should only be the repo in which it is working. I don't want cross-repo contamination. Yes, I like your ideas here too. Do you want to have it maintain an artifact of all the things I should be paying attention to so I don't have to read through a blizzard of messages that accumulate overnight or is that too much overhead?\"; then, the same morning, as relayed by the conversation thread (decided): \"The page should be on by default.\"; Alex, 2026-12-01, the conversation thread handing itself over (decided): \"Can we make starting a fresh thread automatic when its context gets too long as part of the bestpractice?\" and \"I'd like it so when we start our new thread, its behavior is governed by the BestPractice version so we have the easiest to compare way to see whether all these improvements really worked properly.\"; the rented machine's limits and the refusal rule came in the same task, released by those words and not named in them (assented); a rented machine's limits read from the provider, Alex, 2026-12-01, of Amazon Web Services (AWS): \"Rented machine limits seem like something you get from AWS?\" (decided); Alex, 2026-12-01, after the first hand-off onto the practice as written, to the new conversation thread: \"Sounds like this handoff failed in a big way. Can you communicate back to thread that did this handoff to fix so we maybe it works when we try again?\"; the mends that followed (setup never done by a conversation thread, the seat never empty, moving an existing arrangement, the paraphrased rules to confirm) were that thread's findings, relayed, released by those words and not named in them (assented); the model each seat runs on, Alex, 2026-12-01: \"you should pick the model that makes sense for each task.  Assuming we were not optimizing for cost.  Would it be better for the coordiator to be opus of fable.  Can we have a practice of picking the right model for each thread?\" (decided, for a declared model per seat; the tiers in the starter table, the next-one-down rule and the first-message check are the conversation thread's proposal, assented), and the same day: \"And then new models are available you should update the table.\" (decided); the starter hand-over mark of 750,000 tokens for both the coordinator and the conversation thread, Alex, 2026-12-02 (decided): \"750k works.\" and, of the mark and the slimming of the seats, \"Both should get to BestPractice\"; archiving finished sessions without the person's word, and a sweep at each change of seat, Alex, 2026-12-03, in a conversation thread of another repository, relayed by it (decided for the generic rule; the done test, what stays the person's and the refusal wording are that thread's proposal and this change's, assented): \"Can we make archiving [that repository's] threads a BestPractice of just archiving them when they are done or doing a sweep every time we swap coordinator or conversation threads\"; landings relayed in batches, Alex, 2026-12-03, in a conversation thread of another repository, read in that thread's own record by the session that made this change (decided for batching and for making it a practice; the half hour was in the question put to him; what is never held, the declared row and one set of fixed lines for a batch are that thread's reading, assented): \"Yes batch and make that a best practice\"; a sole-role session retired only after its replacement has done the step, Alex, 2026-12-08, relayed word for word by the thread that heard him (decided): \"Let's adopt all four.\" and \"As best practices\"; a conversation thread's reply as four sections printed from the file it keeps, unread sizes left out, \"What's blocking\" kept for what is stopped, asks in one place, a number with a unit read as a measure, and less sent to the thread between the person's turns, Alex, 2026-12-09, relayed word for word by the two_am conversation thread after its 18 replies in about 70 minutes (assented; the eight parts were that thread's proposal, adopted, amended or refused one by one in decisions/2026-12-09-managing-thread-reply-pattern.md): \"Yes on your picks and the fixes to BestPractice\"; the coordinator woken on its interval, the direct line kept for work held on it, and the read time printed by the read, Alex, 2026-12-17, relayed by another project's thread (assented; the wording was that thread's proposal, amended here): \"Make the batching a BestPractice?\"; the account's unpushed-work and open-ask flags read before every archive, and a standing duty read from its dated record with the sweep's age checked, Alex, 2026-12-20, relayed by another project's thread under his standing word of 2026-12-18 (\"You clearly can start threads that do BestPractice updates. You do it.\"), after asking \"does this imply a bestpractice fix?\" (assented: the findings were that thread's, the wording and the check this change's); one lead by default, the coordinator justified in a line, and a reader only for a result that decides something, Alex, 2026-12-22, relayed by another project's thread (assented; the wording is this change's): \"Yes\" to \"BestPractice fixes: yes starts one session on the five above\""
strength:    assented
---
## Rule
**To turn it on in a repository, say "Set up a coordinator" to a session
there.** It shows the introduction, gathers the threads already open into
one list, puts the starter files in place and hands back the coordinator's
opening prompt. **It is never turned on unasked,** and gathering archives
nothing and answers nothing. **The default is one lead session that does the
work itself** ([coordinating-sessions-through-models](coordinating-sessions-through-models.md));
a coordinator is for work that can truly run side by side, and setup writes
the one line saying which work that is in the handover file's section 1. With no such work, setup
says so and recommends one lead; the person's word settles it. **Setup, and moving an arrangement the
repository already runs, is one session's only job:** the session the
phrase was said to, or a throwaway one it starts. **A conversation thread,
first or successor, never does either.** It starts from the finished file
with the thread prompt, reads its card and the first read one tool prints
from the file (`coordination_status.py --brief thread`), never the file's
sections whole and never this practice's file, and its first turn is held to a declared size. **Setup says in one line which of the
eight things the arrangement needs from the agent product this session
has,** so the person knows from the start what will be done by hand.

**Three kinds of session, each with one neighbour.** The conversation thread
talks with the person, passes their words on quoted exactly and relays
reports plainly; it does nothing else. The coordinator tasks one-task
workers, reads their 150-word reports and keeps the record, and reports up
only what has landed, in a batch, a conclusion that changed or a decision
that is the person's. A worker reports once and never merges.

**The coordinator reads reports, not branches, and does not merge.** A
branch whose result decides something, or that comes before money is spent,
goes to a reader, a fresh session that did not write the work, which checks
it against the stored results; it or a lander lands it through the
repository's one merge script. **Any other branch goes straight to a
lander,** on that script's own checks.

**The coordinator hands over at a declared context size,** read from outside
at every batch of landings and judged by
`python3 tools/coordination_status.py --size N`, whose line the reply
carries. **Quiet past the declared time, it is replaced from the handover
file, never woken;** so it lands its state, one paragraph and replaced each
time, before every stop. **The seat is never empty with work running:** the
predecessor stays, reading reports and spend, until its successor's first
message arrives, and one seat changes at a time. **A session that is the only one able
to do a step (land, publish, rent a machine) is retired only after its
replacement has done that step once and the result is verified on the
remote;** until then both exist, and the outgoing one can still do it.

**Each seat runs on a declared model, never on its parent's by default.**
The handover file's Limits carry "the model each kind of session runs on",
by tier, with who set it and the date it was last read against the models
the account offers; every creation prompt names the model from it. **A
model the product refuses means the next one down, said to the person in
the same reply,** so no seat is empty. **A coordinator's first message is
due within the declared minutes,** and the session that started it looks
when it is not. **A new model, or a hand-over, means the table is read
again** and the changed rows proposed to the person. **A long run or a rented machine whose
whole cost stays inside the declared figure starts without waiting for the
person, who is told what it is and what it costs as it starts; past the
figure it starts only on their quoted word. A machine starts only after
the account's own limits are read from the provider into the handover
file,** never recalled.

**The conversation thread stays one thread.** Where the handover file
declares the size it is compacted at, it is never replaced at a size: the
product compacts it there, on the person's setting, and the thread keeps
what only it holds in a short note in the handover file, replaced at each
quiet point because a compaction gives no warning, and read first after
one. "Start a fresh thread" still moves the person to a new thread at any
time: the thread lands its note, starts a successor from the repository,
tells the coordinator the new address and opens its reply with the link.
**The person opens the new thread themselves: no session can move their
window.** A thread whose file still declares a hand-over size hands itself
over at it, unasked, until the file is moved. An instruction of the
person's that is meant to last is written to its proper home in the turn
it is given, and asked whether it would hold for another team, person or
repository, as every session asks ([rule-scope-ask](rule-scope-ask.md)).

**Nothing waits where the person never looks.** Every worker report ends
"Question for the person: ..." or "Question for the person: none". The
handover file lists every open question and unlanded branch, and no archive
or handover happens while a line is missing.

**Nothing crosses repositories.** The list, "What's waiting for me?", the
gathering of old threads and the page are each one repository's.

**The conversation thread checks before it alarms, and counts the cost.** It
verifies "unlanded", "stranded" or "blocked" against the repository or the
source before saying so, sends the coordinator one message a turn, and puts
the day's spend under "Machines and spending" when it changed, or says
there that it was not read.
**When the person returns after the declared time away, its first reply
lists the working calls made since they last wrote,** largest first, each
with the words that overrule it.

**Landings reach the person in batches.** The coordinator sends the
conversation thread one message for all that landed in each declared
interval (30 minutes in the starter file), and the thread relays it in one
reply: one check against the landing branch, one reading of the two sizes
and one page rebuild for the whole batch; the reply itself carries only
what the batch changed in its four sections. **Never
held for a batch, at either step:** anything that waits on the person, with
its answering words; a finding against the thing being built; a price or a
result; a correction of something the person was already told; a refusal; a
machine started or found running; a seat past its size mark. The interval
is the person's to change, and a note for each landing stays theirs to
choose.

**Where the handover file says reports are kept as messages, nothing is
relayed.** A worker writes its report as a message and sends the
coordinator only its id. The coordinator writes what landed, what it found
and what it asks as messages for the person. The conversation thread reads
what is new for the person when they write, and writes their answers as
messages. A small fresh session rebuilds the page each hour, and between
the person's turns the thread is written to, one line naming the message
or commit, only for something reserved for the person, a refusal, a run
ready to start, a machine past its limit or the landing branch moving.
A blocked worker tells the coordinator; only what needs a person reaches
that person's thread.

**A conversation thread's reply is four sections, printed from the file it
keeps:** "Waiting on you" (every choice still open, each with what yes and
no do and the pick; "Nothing." when empty), "Suggested for you", "Decided
for you" (each with the words that reverse it) and "Machines and spending"
(what runs, its price, its limit, the words that stop it).
`python3 tools/coordination_status.py --reply --since-rev REV` prints them;
the last three carry only what changed since the last reply. **No Boildown,
no landing summary, no "What's blocking" and no archive line;** an answer to
what the person asked comes first, and results and worker status stay on
the page. A message holding nothing for the person gets one line,
"(Nothing for you.)". The opening prompt's `Role: conversation` holds the
reply check to this shape, a person typing in or not.

**The person's decisions, quoted and dated, are kept apart from the
sessions' own calls.** Nothing crosses without the person's words. A
long-standing rule of theirs recorded only as a paraphrase is a third kind,
kept to confirm, and is never shown as a call made while they were away.

**Setup keeps one generated page of what needs the person,** republished
at one private address at each batch of landings. "Stop the page" turns it off and
"Keep a page for me" turns it back on.

**A finished session is archived by whoever tasked it, without asking the
person,** and every change of seat sweeps for the ones missed. A session
the arrangement did not create, or one with unpushed work or a question
still open, stays the person's to archive. A refusal is reported with the
list, never worked around.

**The stall list is read first, and the top-ranked items always have a
worker.** `python3 tools/coordination_stalls.py` computes, from the ranked
open items and git, when work on each last landed, its next step and what
it waits on, and flags a top-ranked item idle past a declared limit that
waits on nothing, and one with no worker and no written reason. The
coordinator and the conversation thread read it at every wake or check,
before any message; the page carries it. A reader passes no note that names
a choice as the thread's or the person's until that choice is an open item
with an owner.

## Detail
**Who does the setup.** The session the person says it to, or a fresh
session that one starts with
[setup-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/setup-prompt.md)
and whose only job it is. Whichever does it does not go on to be the
conversation thread. Its last step is to start that thread with the thread
prompt and give the person the link, which they open themselves. A
conversation thread that sets up, or that moves an old record into the
handover file, has spent its context before the person writes a word to it;
a thread asked to do either starts a session for it and stays as it is.

**What "Set up a coordinator" does, in order.** The session shows the
person the introduction in full. It says in one line which of the eight
capabilities below it has here and which will be done by hand. It gathers the threads already open, as
below. It copies two starter files out of `templates/coordinator/` (the
handover file to the repository's root under its own name, the worker rules
to a `coordination` folder) and keeps the three opening prompts to hand, fills in what the repository already answers,
and **applies a default for every limit it could ask about, telling the
person each one, with the words that change it, in the same message that
shows them the gathered list**
([declared-default-is-applied](declared-default-is-applied.md)). It asks
only what has no default. The defaults are the starter file's: the
person's time zone as [tools/precedent_time.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_time.py) resolves it, and New York
where it resolves none; a spend ceiling of $1,000 for a long run and $25
for a count or a document pass, each said with what kind of job it caps;
machines may be rented when the rental provider's keys are in the
session's environment and not otherwise, with which was found; and no
standing rules, each being recorded when the person gives it. How many
paper workers run at once is the coordinator's call and is not put to the
person. On a product or a model other than the one the
starter numbers were measured on, it asks for the size marks and the quiet
time, and offers neither starter value as a default. It lands the files, builds the page of what needs the person from the
handover file, publishes it as a private artifact, records its address in
the file and gives the person the link. It starts the coordinator with its
opening prompt, records the time of the coordinator's first message in the
file, and starts the conversation thread.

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
   says. **Where the listing does not show a session's repository,** which
   is how the one product this has run on lists them as of 2026-12-01, that
   signal costs one read of the session's record for each session: read
   the record and nothing of the transcript, and say in the count how many
   were placed by their tags alone because their record could not be read.
   Tell the person the count, and what the listing cannot show, which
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
   list, and a thread found here is archived on their word: the
   arrangement did not create it.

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
- **The coordinator tasks the workers, starts a reader or a lander for each
  finished branch and keeps the handover file true.** It writes up only what has
  landed, a conclusion that has changed, or a decision that is the person's
  (money, permissions, something they said to hold, a strategic call): one
  message for each batch of landings and one at once for each of the
  others, complete in itself. Between those it says nothing. Small calls
  are its own ([small-calls](small-calls.md)).
- **A worker is a fresh session with one task,** started from the landing
  branch, on its own branch, bound by the worker rules. It sends one report
  when its unit ends, of 150 words at most, naming a commit and one file to
  read, and it never merges.

**A lighter coordinator: it reads reports, and others read the work.** When
a worker reports a unit finished whose result decides something, or that
comes before money is spent, the coordinator starts a **reader**: a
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

**Where several branches will be ready in the same hour, landings run as
one line with named turns.** The coordinator sets the line up before the
first of them is ready, never after the first collision. Each reader's task
says it starts the merge script only on the coordinator's words "your
turn", which name the commit that must be on the landing branch when it
starts; the next turn is given when that reader reports its commit or its
stop. Every session holding a verdict is in the line: one left out of it
races the rest. Two landings side by side can each pass every check and
one of them push nothing, and that whole run is lost. **A turn that waits
on a commit not yet on the landing branch is given ahead, conditionally:**
"if that commit is already there, it is your turn now; if not, wait to be
told". A reader told only "wait" sits idle after the commit lands until the
coordinator next takes a turn, and that has cost a landing over twenty
minutes.

**What the coordinator still reads itself:** the person's words as the
conversation thread passes them; every report and every verdict, whole; the
handover file; each session's spend at the time its task names; the open
check's output before an archive or a handover; and, on "Verdict: do not
land", the one file the verdict names, to decide whether the work goes back
to the worker or the question goes up to the person. It reads no diff, no
log and no transcript, and it runs no merge. A reader's verdict is a
session's judgment, so a coordinator that doubts one starts a second reader;
it does not open the branch. **A verdict that comes back inside a minute
carries little weight.** The coordinator reads how long the reader ran from
its session record and writes that beside the verdict when it is short; what
the verdict is then worth is the conversation thread's to judge.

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

**A figure whose check is minutes of arithmetic waits for the check.** A
finding against the thing being built still goes up at once, as what was
found and by whom. An inferred size for it ("may run about so much low")
does not go to the person while the recount that would settle it is a few
minutes' work: the recount goes with it. **A correction changes every note
that carries the old figure, in the same commit,** or the next reader
refuses the mend over the note that still disagrees.

**A choice put to the person names what the record already holds and asks
only about what is open.** Before offering one, the thread reads where the
repository stores what is decided; offering a settled value as the choice
costs a correction to the person.

**The person sees the day's spend.** The coordinator sends, with each
batch of landings, its own running total and each worker's, and names any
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

**A reply that still lists landings carries the day's spend, and the
end-of-reply check reads it.** A conversation thread's reply leaves
landings on the page (its four sections, below), so this binds a thread
that lists them anyway, and any other session that relays one. Such a
reply opens with one "**Coordinator landed:**" line and under it what
landed, one line each with a link, and carries "**Spend today:**" with the
day's total or "unknown" and which part was not read. A size line appears
only when the size was read, as the size tool printed it; one reading
"unknown" is refused: it tells the person nothing. The check
looks for each line once in the reply, so ten landings need one set.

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

**A third kind: a standing rule recorded only as a paraphrase.** A
repository that has been worked in holds rules the person has long worked
by that nobody wrote down in their words. Such a rule is not a quoted
decision, and it is not a session's call: filed among the calls, it is
shown to the person as something decided while they were away. It goes
under "Standing, Paraphrased, to Confirm", a subsection of the standing
rules, with where the paraphrase was recorded and the words that confirm
it. It binds as it always has. The page lists these once under their own
heading, the digest counts them on one line and lists none, and an entry
moves up among the quoted rules when the person says the words.

**A digest of the calls made while the person was away.** Each working call
records its time to the minute, whether it is large, medium or small, and
the exact words that overrule it. The handover file records when the person
last wrote. When they write again after longer than the file declares (four
hours in the starter file), the conversation thread's first reply opens
with the calls made since, one line each, largest first, each with its
overruling words: `python3 tools/coordination_status.py --away` prints them.
The size is the judgment of whoever made the call; the tool only sorts on
it. A call with no size is still listed, last. **A call with no time is
never shown as new:** it cannot be placed after the moment the person last
wrote, so the digest and the page leave it out and the digest says how many
such calls there are. A call moved in from an older record keeps the time
it was first made.

**One page of what needs the person, kept from setup onward.** Where the
arrangement is on, the page is on: setup builds and publishes the first one
without being asked, and each batch of landings refreshes it. "Stop the page" turns it
off: nothing more is built, and the address keeps the last page. "Keep a
page for me" turns it back on. `python3 tools/coordination_status.py --page OUT.html` builds one
self-contained HTML page from the handover file alone: what waits on the
person's answer, each line as it stands now with the answering words; the calls made while they were away with
the overruling words; what landed since they last wrote, a line and a link
each; what is running, with its ceilings and due time; the day's spend and
any ceiling passed; and an "as of" time in the person's zone. The page is
generated and never written or corrected by hand
([generated-artifact-provenance](generated-artifact-provenance.md)): a
wrong line is fixed in the handover file and the page rebuilt. **The page
carries every ask in section 8, wherever in the section it sits, and is
checked against the file before it is published:** the build runs a page
check (`--check-page`) that fails when a line waiting on the person is
missing from "Waiting on your answer" or lacks its answering words, or when
an answered one is still there, and warns on an ask with no words. The
thread reads those lines before publishing and never tells the person
something is on the page that it has not seen there. **Each ask is a card, newest
first:** the ask in a line, the words that answer it with a copy button,
when it was asked; with two or more, one block pastes every answer at once.
Documents the work could not fetch sit in a "Documents Wanted" table under
section 8, which the page shows with a link each and an "open all" button. **Two relaxations, named as such:** "You last wrote" takes the newest
dated entry among the person's quoted words in section 5 when that is newer
than section 1's line, so a quoted entry with a wrong date moves it; and the
open check does not read the Documents Wanted table's rows as asks, so
nothing written in that table is checked as one.
The build time is at the top. It uses no
outside library, no script and no network, runs its text through the shared
typography ([curly-quotes](curly-quotes.md)), and is not committed. The
conversation thread publishes it as a private artifact, records the address
in the handover file, and republishes to that same address once for each
batch of landings.
The tool says whether anything on the page changed since the last build;
when it did, the reply opens with the link. **It is one repository's page.**

**The page asks only what is still asked.** A line under "Open for the
Person" that has been added to keeps its history after the word
"Earlier:", newest first, and the page shows only what comes before it.
A line whose present state says answered, landed, overtaken or done is
counted and not shown, and never carries answering words; a line open with
nothing asked of the person is folded under a count. A question answered
in a newer part of its line does not offer its old words again. The same
reading shortens a new seat's first read. This is the page's guard, not
the list's upkeep: a closed line still leaves the section, as above, and
the count on the page says how many have not.

**The coordinator reads reports as one digest per wake, not one turn per
report:** it wakes on the declared interval, never on each message, and
`coordination_messages.py digest --for coordinator --since MOMENT` prints
one line per new message from its header. **A sender uses the direct line
only for work held on the coordinator:** a blocked report, a finding, or a
finished piece that cannot move until the coordinator acts. Everything else
waits on the messages branch for the next read. **The moment it reads from
is written by the read that ran, never typed:** the digest's last line,
`Next --since`, is copied into the handover file, and a turn that ran no
digest, a direct line's included, leaves the moment where it was. A worker's
or reader's result carries `--predicted` and `--figure`, so the line says
whether it held. Several readers run at once, and where the landing queue
is used `tools/land_next.py --batch N` lands branches that share no file
together, checked once.

**A report, a question and an answer can each be one file.**
`python3 tools/coordination_messages.py write` puts one message on a
branch of its own, `coordination-messages`, as a new file that nothing
edits afterwards, so the sessions of several people write at once without
meeting in a merge
([shared-index-is-a-directory](shared-index-is-a-directory.md)). Each
message says who wrote it, for whom, on which task, a status (landed,
blocked, finding, question, answer or note), what it spent, and in one
line what slowed the work down. A question carries the words that answer
it. The person's answer is a message too, their words quoted and dated by
the thread that heard them, naming the question; from then on the question
is no longer open. `new --for NAME --since MOMENT` lists what was written
for one reader after a moment, `open --for NAME` the questions nobody has
answered, and `spend --day DAY` the day's spend as a sum that says how
many messages gave no amount. The page reads the same branch with
`--page OUT.html --messages --for NAME`: the open questions for that
person, and the news written for them since they last wrote. 

**Reports as messages, in full.** The handover file's Limits say how
reports are kept. Where they say "as messages":

- **A worker writes its report as a message** when its unit ends, with
  the status that fits (landed, blocked, finding or question), what it
  spent and what slowed it down, and sends the coordinator one line: the
  message's id. A reader's verdict is a message the same way. Nothing is
  copied into a reports table, and a report still names a commit and one
  file to read.
- **A question for the person is a message of status "question",** for
  that person by name, with the words that answer it. There is no closing
  "Question for the person" line: a report that asks nothing writes no
  question. The handover file's "Open for the Person" keeps only branches
  with work not landed.
- **The coordinator reads each report where it is written,** rules, and
  writes what the person should know as messages for them: what landed,
  a finding, a question. It keeps the handover file to work in hand: the
  running table, the limits, its state.
- **The conversation thread reads when the person writes.** Its first
  step in a turn of theirs is `new --for NAME --since` the moment it last
  read, which it keeps in "Where We Are". It tells the person what bears
  on what they asked, and points to the page for the rest. It writes each
  answer of theirs as a message of status "answer", their words quoted and
  dated, naming the question, and sends the coordinator the id.
- **A page a running seat works from is read again when it changes.** A
  vendor update can change the thread card or the coordinator's pages
  while both seats are running on their own summaries of the old ones.
  The thread's `--reply --since-rev REV`, run before every reply, compares
  those pages against REV and prints a line for the thread naming each
  that changed: it reads its own card again, whole, and sends the
  coordinator one line to read its pages again. After a compaction the
  thread reads its card again with its first read. A worker starts fresh
  from the landing branch, so it already reads the current rules.
- **A session the thread creates itself reports the same way:** a
  machine renter, a successor, a one-job session. Its prompt says to write
  each report as a message for the thread and to send one line with the id
  only for the five kinds below. While one runs, the thread reads
  `new --for NAME --since` on a timer, at the coordinator's wake interval,
  not only when the person writes, and tells the person only a finished
  result, a decision that is theirs, money past what they were told or
  something broken they can act on. **The permission check holds this:**
  `coordination_messages.py --seat-hook`, wired by this practice's
  `hooks:`, refuses a `create_session`, `create_trigger` or
  `update_trigger` prompt, or a `send_message` that hands a session a task,
  when it tells the receiver to report by direct message to the sender
  ("report to this thread", "by send_message", "reply to me"), and hands
  back the line to use. A stop, a ruling with no task in it, and a prompt
  that names the message tool pass.
- **A small fresh session rebuilds the page each hour,** from a scheduled
  task carrying the starter prompt
  ([hourly-page-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/hourly-page-prompt.md)).
  It builds the page with `--page OUT.html --messages --for NAME`,
  publishes it to the address in the handover file when the tool says
  something changed, writes one message naming any running worker past
  its due time, and stops. It starts empty each hour, so its cost does not
  grow. The page's builder is a script: where a product has no scheduled
  sessions, any scheduler that can run a command does this step.
- **The thread is written to between the person's turns only for five
  things:** something reserved for the person (a question only they can
  answer, a release past the figure), a refusal, a run ready to start, a
  machine past its limit, or the landing branch moving. The coordinator
  sends one line with the message's id or the commit. A finding, a
  correction, a result and a worker gone quiet go into the files and the
  page, and reach the person in the thread's next reply to them: each one
  that woke the thread got a reply printed for it.
- **A blocked worker writes a message of status "blocked" and tells the
  coordinator.** The coordinator clears what it can; what needs a person
  goes on to that person's thread as above.
- **Several people in one repository each have their own thread and their
  own page,** and share the one messages branch: a message is for one
  person by name, or for "all".
- **A repository that still relays moves by changing the Limits row** and
  the starter files it copied, in a session whose only job that is. Its
  earlier reports table and open list stay as the record; nothing is
  added to them after the move.

**What the page costs, said plainly.** A refresh is one run of the tool and
one publish. The tool run is a command. The publish is where the cost is: a
harness that makes a session read a file before publishing it charges the
conversation thread for the page's whole length at every refresh, and the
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
does not judge its own. **The reading is a step of relaying a batch of
landings, not something to remember:** the thread reads the size, runs
`python3 tools/coordination_status.py --size N` (or `--size unknown` when it
could not read it), and puts the line that prints into its reply. Past the
mark the line says "hand over now", the tool exits 1, and the handover is
called in that turn. An unread size prints as unknown and is never a pass.

**The conversation thread is replaced the same way, and calls it on
itself.** Nobody stands outside it to read its size, so the reading is its
own step: the handover file's Limits declare its mark, with who set it and
when, and where a session's context size is read (the harness's session
record). At every reply that relays landings, and at least once in an hour
of activity, it reads both sizes and runs
`python3 tools/coordination_status.py --size N --own-size M`; both lines go
in the reply. An unread size is "unknown", which is never a pass.

**A session's first turn cannot be read while it runs.** The session record
shows a context size of 0 until a turn has ended, so through its whole
first turn a thread's size is unknown, and the tool reads a 0 as unread.
The first turn is judged at the start of the second, with `--first-turn`,
against the figure the Limits declare for one (60,000 tokens in the
starter file, and where the row is missing). Past it, the thread tells the
person in that reply: it did work that was a setup session's, read
sections whole instead of its first read, or read more than its prompt
names.

**A thread whose file declares the size it is compacted at is not
replaced.** The product compacts a session's history on its own once the
person has set it to, and the Limits row records that size. The thread
cannot start a compaction and gets no warning of one, so it keeps nothing
only in its history: a lasting instruction goes to its home in the turn it
is given, and "Where We Are", one paragraph in the file's "For the
Conversation Thread" section, says what the conversation is in the middle
of and what the thread has promised. The thread replaces that paragraph at
each quiet point and before any long turn, and reads it, with its first
read, in the first turn after a compaction. `--own-size` judges its size
against the compaction row: past it, the product has not compacted the
thread, and the thread tells the person so in that reply, with the setting
to change or the words "Start a fresh thread".

**On "Start a fresh thread", or past a declared hand-over size, it hands
itself over in that turn.** In order:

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

**Before a conversation thread ends, what it learned is reviewed for the
practice set.** Before it hands itself over or is
archived, and early enough to finish before its mark, the thread has the
coordinator start a one-task worker that writes the review from the
repository's files and never from a transcript: each lesson in a line, what
happened with its commit or session, the rule it argues for, and where
upstream it would live. The generic ones are proposed to the practice set
by the export route ([practice-export-loop](practice-export-loop.md)), each
as its own small change so it can be taken or left. "Early enough" moves
with the mark; the Story has the first thread's reading of it.

**A product's limit on how deep a chain of sessions can go is planned
for.** Where the harness caps the chain (8 deep as of 2026-12-04, by
the product's own refusal), each change of conversation thread adds a
level, so a session created by a late thread can start at the limit, and a
seat at the limit cannot create sessions or set reminders at all. Three
things follow. **Every brief is a file**, complete and ready to paste, so
whichever seat can still create sessions needs one message naming the
brief's path, the title, the model and the branch, not a conversation. **A
coordinator at the limit records what arrives, gives turns in order and
starts nothing,** and says so upward. **A fresh conversation thread is
started by the person, from a pasted prompt, before the chain is spent:**
a thread that sees its own sessions refused for depth tells the person in
that reply, since only a session they open by hand starts a new chain.

**What cannot be automatic.** The person has to open the new thread; no
session can move their window, and until they do, the new thread waits. A
session reads its size only when it takes a turn, so a thread nobody writes
to hands nothing over until the next message, and that one reply is paid
for at the old size. If the successor cannot be started (the harness
refuses, or a session cannot create another), the reply's first line says
the thread is full and that it could not start one, with what refused, and
the person starts it by pasting the prompt.

**The successor is governed by the repository as it stands, and by nothing
else.** Its prompt has it fast-forward its checkouts, read
[thread-card.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/thread-card.md)
and the first read `python3 tools/coordination_status.py --brief thread`
prints from the handover file, and install nothing. **The first read is a
tool's output, not a file's sections:** what waits on the person with the
words that answer it, the addresses, the limits as values without their
history, the person's rules of the last two days copied whole and every
older one named by its label, the recent calls, what landed and the
thread's own section. A rule is never summarized into it: an older one is
read whole, with `--section 5`, before anything is done on it. A limit is
read from that output each time, never remembered. It does not
open this practice's file, the introduction or the other starter files;
the card is what a thread needs of them. Nothing else changes: no setting, hook or environment file changes with the thread. It
does not read its predecessor's transcript. That is what makes the new
thread a fair test of the rules as written; anything the old one did by
habit and never wrote down is gone, which is the point of the next
paragraph. It introduces itself in three lines: that it is the new thread,
what is waiting on the person with the words that answer each, and the
page's link.

**An instruction meant to last goes to its home in the turn it is given.**
The person tells the conversation thread things that are not about one
task: how to write to them, what never to do, what to check first. Each is
written down where a later session will find it, in that turn, and asked
whether it would hold for another team, person or repository; where it
would, it is proposed upstream as a practice or a change to one, and the
reply says so ([rule-scope-ask](rule-scope-ask.md), which binds every
session and not only this arrangement).
A personal one goes to the person's individual practice set, which is also
where their reply preferences are declared. A project one goes to the
repository's files; a decision about the work goes among the standing
rules. The "For the Conversation Thread" section holds only what has no
other home yet, each with the person's words quoted and dated and the home
proposed for it, beside where the reply preferences are declared, a pointer
to the coordinator's and the page's addresses, and what the thread itself
had open: a question it was about to put, a ruling it was holding. **A
fresh thread must be able to start from the repository alone.**

**The stall list.** A seat woken by messages sees only what speaks, so a
first-ranked item nobody writes about looks fine for as long as nobody
writes. The list is computed at each run and never written by hand. What
the project declares, in each open item's frontmatter under `todo/`:
`rank:` (1 first; an unranked item is not on the list), `next_step:` (one
line), `waiting_on:` (empty for nothing, or naming a ruling, the person, an
outside figure, or a design that does not exist yet) and, where the
coordinator leaves a top-ranked item without a worker, `no_worker_because:`.
The handover file's Limits declare how many top items always have a worker
(starter 3) and how long one waiting on nothing may sit with nothing landed
(starter 24 hours). "Last landed" is the newest commit on the checked-out
branch that touched the item's file or names its slug. A worker counts when
a row of "Workers Running Now" names the slug. **Work goes to the highest
ranked item with no worker, not to whichever is mid-flight;** the
coordinator either starts one or writes why not in the item, and the list
stops flagging it. `coordination_status.py --brief` opens with the list and
`--page` shows it under "Stalled".

**A note that names a choice is filed before it passes.** A reader's
verdict is not "pass" while the branch's report or notes say a choice is
the thread's, the coordinator's or the person's ("a choice for the thread
and then the person") and no open item records it with its owner. The
reader files it under `todo/`, with `waiting_on:` naming whose it is, or
returns the branch with that as the finding.

**The model each seat runs on.** The starter file's model table is a
working pick, offered as starter values and open to the person's
overruling: the conversation thread and the
coordinator on the largest model the account can use; a worker on a design,
a count, a run or a document on the largest or the next down, by how hard
the task is; a reader on the next down; a lander, spend and size readings
and the gathering of threads on a small model. Models are named by tier in
the table, with today's name beside each, because names change
([volatile-rules-carry-dates](volatile-rules-carry-dates.md)). Which model a
task gets in general is
[session-spend-follows-the-task](session-spend-follows-the-task.md); the
table is what that rule reads as for these seats. **When the product refuses
a model,** for a usage limit or any other reason, the session creating it
uses the next one down at once and says so to the person in the same reply;
the table's row changes only on the person's word. **When the models
change,** a session that sets up or hands over either seat, or sees a model
offered that no row names, reads what the account offers and proposes the
changed rows to the person with what changed, and the table's date moves
when they answer.

**A new coordinator's first message is checked for.** The session that
started a coordinator reads it again if no first message has come within the
minutes the Limits declare (10 in the starter file). A coordinator is quiet
by design, so a refused or stalled one looks exactly like a busy one from
outside. `python3 tools/coordination_open_check.py` refuses a coordinator
line with a start time, no first message and more minutes gone than
declared, and the first-message time that line already records is what it
reads.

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
sessions that meet the done test below. The
conversation thread starts the successor with the successor prompt. The
successor reads the first read `--brief coordinator` prints, and a whole
section only when a case needs it, and its first message to
the conversation thread is the signal to archive its predecessor.

**The coordinator's seat is never empty with work running.** The
predecessor stays where it is, reading reports and spend, until the
successor's first message reaches the conversation thread. The thread
records that message's time on the coordinator's line of the handover file,
then marks the predecessor retired, then archives it, in that order. A
worker reads the coordinator's address from the file just before it
reports, so a report sent during the change reaches whoever holds the seat.
**Spend readings are handed over:** the outgoing coordinator leaves each
running worker's last reading and the time the next is due in the workers
table, and the successor reads every running worker's spend in its first
turn. A coordinator replaced after a long quiet is not woken for any of
this, and where a worker is still running it too is left unarchived until
the first message. **One seat changes at a time:** when the conversation
thread and the coordinator are both due, the second hand-over starts after
the first successor's first message, and during a setup or a move the
session that tasked the running workers keeps reading them until the new
coordinator's first message. The open check refuses a predecessor marked
retired while a worker is listed as running and no first message is
recorded.

**A one-task session is archived once it is done, by whoever tasked it,
without asking the person.** That covers workers, readers and landers, and
a session the conversation thread created for one job. Done means all of
these: its branch is landed, or recorded in section 8 as overtaken and by
what; its report is recorded in section 10; its last turn has ended and it
is idle; nothing is unpushed in it, which from outside means the commit its
report names is on the remote after a fetch and the report says nothing is
left behind; and no question of its is still open with the person. The
open check runs first, as for any archive. **And the account's own flags
are read for every session, one at a time or in a sweep:** before any
archive of another session, `get_session` is read and a session whose
`external_metadata` carries `unpushed_work` or `open_ask` is not archived;
it is listed with its link and the flag. Archiving releases the container,
so unpushed work there is gone. A helper that sweeps gets this in its
brief in those words, because a helper does only what its brief says. A session left open after its
work is done can still be written to by mistake and keeps its container,
and the person was being asked to close each one by hand.

**Every change of seat sweeps.** When a coordinator or a conversation
thread is replaced, the incoming seat lists every session of the
arrangement once its first message is out, archives each that meets the
done test, and records the sweep in section 1's "The last sweep" line,
replaced each time: each session archived with its last spend reading, and
each one left open with the reason. The retired seat is archived as above:
a coordinator once its successor's first message has arrived, a
conversation thread once the person has written in the new one. **A sweep
of more than a few sessions goes through one helper that returns one
table;** archiving them one call at a time pulls every session record into
the seat, which once cost a coordinator about 60,000 tokens by its own
count for eighteen archives. The seat archives by its own call only a
single named session.

**A standing duty is read from its dated record, never from the last
brief.** The sweep, and any other duty a seat repeats, is listed in the
terms file and leaves a dated line on the page each time it is done. A
new seat's brief may be shortened, but it points at that list and never
restates it, so a duty cannot drop out with the words around it.
[`tools/coordination_open_check.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_open_check.py) refuses a page whose last sweep is
older than the seat now holding it.

**What stays the person's:** a session with unpushed work, one with a
question still open, and one the arrangement did not create, such as the
threads gathered at setup. Those go on section 8's ready-to-archive list
with the reason, and are archived on the person's word.

**A refused archive is reported, never worked around.** Where a permission
or a check refuses it, the seat lists the session with what the refusal
said, in its next message up and in the sweep line. The person then
archives it from that session's menu, or allows the archive tool in their
settings, which is their own change to make; no session makes it for them.
**An archive asked for only by another session's message may be refused,
and that is correct:** a permission check that weighs who asked sees a
peer's request, not the person's word. The seat that holds the person's own
words, or the done test above, is the one that archives.

**What starts without the person, and what only their word starts.** A
simulation or any other long run, and a rented machine, start without
waiting when the whole cost at its bound (the hourly price times the
hours after which the machine shuts itself down, with its session's
ceiling) is at most the figure the handover file's Limits declare, $25 in
the starter file, and machines may be rented at all. The person is told as
it starts: what it is, the price an hour, how long, what that comes to,
and the words that stop it. Nothing is asked. Past the figure, the same
work starts only on the person's words, quoted with their date in the
handover file's standing rules; such a release names one run and releases
no other. The figure is the person's, and they raise or lower it by
saying so. A session that will rent a machine is created by the
conversation thread, the session the word came to, never by the coordinator.
**So is a session that writes in another repository:** the conversation
thread creates it on the person's word for it, rooted in that repository
from the outset, with one task and its own branch there, and the
coordinator never creates one on its own, because the product has refused
such creations from the coordinator and accepted them from the seat the
person talks to; why it draws the line there is not known. **A rule made in
answer to a refusal records exactly what was refused** -- which seat, which
repository, read or write -- **and is read again the first time a route past
it succeeds**, so it does not outlive the refusal it answers.

**Work released before it is priced is sized by its own worker.** Each
unit's worker sizes its run on paper, pushes that with its predictions,
sends the coordinator one line with the figure, and starts without waiting
where the figure is inside the line the release states; over the line, it
waits. No separate sizing worker stands between the release and the price,
and the person has the whole table as the lines come in. **A size found
wrong by a factor is said at once,** in the worker's next message, with the
new size and what it now costs; the coordinator reads each worker's spend
against its ceiling at the halfway mark, and gives a rerun that must be
written afresh to a fresh worker, never to one already carrying a large
context.

**Released work is reported, never asked about.** Once the person has
released a class of work and a spend ceiling, a run, a design or a closing
inside both is a fact the session reports: done, with its price or result
and the words that would stop it. It is not put to them again as a choice,
by any seat, in a report or in the session's own window. What still goes to
the person is what falls outside the release: a size past the project's,
a comparison, a vendor, spend past the ceiling, a setting or a permission.
A session that finishes or stops ends with what it did and asks nothing in
its own window, which the person may open hours later and find a question
already settled.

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

**The renting session sends those four itself, before the machine starts,**
in a message of its own to whoever tasked it, and that message goes to the
person in the turn it arrives. A report after the run is too late to be the
telling. **A reading of machine spend reads each renting session's own
record,** never a tally in the handover file: a tally says nothing of a
machine started since it was written, and "none spent" read from it can be
false while one runs.

**A choice to rent weighs the renting session's own spend and the code the
machine needs, never the hourly price alone.** The session that rents,
waits and reads back can cost several times its machine, and code cut to
fit a machine is work too.

**A rented run is tried on one small piece first.** Before the machine
starts, one piece of the run goes through in a container, under a time
limit, writing its result to a file as it ends and printing progress. The
rented run's own limits and shutdown timer are then set from that measured
rate with a margin, never from a paper sizing, and the run writes each
piece's result to a file the moment it ends, so a limit that fires keeps
what finished. A run sized at a few hours that keeps its readings only in
memory can hit its limit with nothing to show.

**A check or a permission that refuses is reported, never worked around,**
and no session asks another to disable, skip or go around one
([reach-or-ask](reach-or-ask.md)). In an arrangement where sessions task
sessions, the shortest way past a refusal is to hand the refused step to a
session with different permissions; only the conversation thread creating a
machine-renting session, or a session that writes in another repository, on
the person's quoted word, is that kind of handing-on, and both are written
down above.

**Every task carries two ceilings, hours and spend, and the coordinator
reads the spend.** A worker cannot see its own cost. The coordinator reads
the worker's running total at the time the task names (about half its hour
ceiling by default) and, past the figure, interrupts with "commit what you
have and report". A ceiling that was passed is recorded where the limits are.

**Every message between sessions opens with the clock,** read from
[`tools/precedent_time.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_time.py),
never reckoned, and a worker's report is 150 words at most.

**How many paper workers run at a time is the coordinator's call**
([small-calls](small-calls.md)), recorded in the handover file's Limits
and shown on the page; the starter value is two. A paper worker counts,
reads or writes and runs nothing long.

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
when. The starter file carries the values the first project ran on: a
handover at 750,000 tokens of context for the coordinator and the same for
the conversation thread, two paper workers
and 150 words (as of 2026-11-30). A mark of a million does not work on a
window of 1,000,000 tokens: by a reading of the sessions' own records,
automatic summarizing starts at about 784,000 tokens of that window (as of
2026-12-02, read from session records; verify it on the model in use), so a
session would be summarized before it reached its mark and lose what it held.
A handover size depends on the model, its window and its prices, so it is the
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

**Finished rows leave the handover file as the coordinator goes, not at a
clean-up.** A successor reads the file whole, so every closed row is paid
for at each opening and again on every wake. When a worker's work has
landed or been overtaken and its question is answered, its rows in the
workers table and the reports table move to a dated record beside the
file: moved, never deleted, in a commit that touches nothing else, after
the open check passes. It is a habit at each landing, because a single
clean-up does not hold. **A report's row is written by a script from
arguments** wherever the repository has one, because an edit carries the
old text and the new through the coordinator's context. The vendored
engine tools ship no such script yet (as of 2026-12-02), though a repository
may keep one of its own; and the engine's open check reads the reports
table, so it must learn to read the dated record before closed report rows
can leave. Until the repository has such a script, a report goes in with
the shortest edit that adds its row, never by rewriting long lines in the
coordinator's own context.

**What the slimming does not reach.** The system prompt, the tool
definitions and the first turn's own work are in no file, and moving rows
leaves them untouched; how much of a real opening the moving saves is
unknown until an opening is read from a session record.

**Where readers merge the handover file's branch into a landing, the file
is checked at the landing's own tier before every push of it,** not only by
the light check. Quoting a worker's report does not exempt its words. **So
is every other file kept on that branch,** a standing brief included: each
landing carries them all, and one line the full check refuses in any of
them refuses every landing until it is mended. **The worker runs the
landing's full check on its branch merged with the landing branch before
it asks for a reader,** and the reader's verdict says whether that check
ran on the merged result. A verdict that skips it can pass what the
landing then refuses on wording alone.

**Moving an arrangement the repository already runs.** A repository that
has coordinated its sessions in its own way has a record already, often a
long one. Moving it is the setup session's job and nobody else's, and it
goes like this:

1. **Count first.** Before anything moves, the session counts what the old
   record holds and writes the counts down: the person's rules that carry
   their words, their rules that do not, open questions, unlanded branches,
   the sessions' own calls, running workers.
2. **Map each kind to its section.** Quoted rules go to the standing rules.
   Rules without the person's words go under "Standing, Paraphrased, to
   Confirm". Sessions' calls go to the working calls, each with the time it
   was first made, or with none where the old record gives none. Open
   questions and unlanded branches go to "Open for the Person", each branch
   checked by ancestry first. Running sessions go to the workers table with
   their last spend reading.
3. **Keep what has no fixed section, after the fixed ones.** The twelve
   sections and their headings stay as they are, first. Sections of the
   repository's own follow them: who owns which files, the work's own
   published pages, spend by shift, what each shift learned, earlier
   sessions. The checks read the fixed sections by heading and pass over
   the rest, and a successor's prompt does not load them.
4. **The worker rules may stay where they are.** Where the repository's
   scripts already cite a path, the rules stay at it, the starter rules are
   merged in, and the handover file names the path on its "The worker rules
   are at" line. The prompts point at that line and the open check reads
   the path from it.
5. **Where the record is kept on a branch of its own,** the handover file
   names it on its "Record branch" line, and the open check stops listing
   it as unlanded work.
6. **Check the move by its counts.**
   `python3 tools/coordination_open_check.py --count` prints what each
   fixed section now holds. Set beside the counts from step 1, every
   difference is accounted for by name in the session's report, or the move
   is not done.
7. **Work that is running keeps its reader.** The session that tasked the
   running workers goes on reading their reports and spend until the new
   coordinator's first message.

**No broadcasts.** A message goes only to the session that must act on it,
with everything in the one message. A worker learns a new coordinator's
address when it next has work, never by being woken for it, and reads the
address from the handover file just before it reports. **One exception:**
a worker cut from the landing branch reads that branch's copy of the file,
which names the old seat until the new coordinator's section 1 lands. So
every brief names the coordinator's session outright as well as pointing at
section 1, and an incoming coordinator writes its address to every live
worker and reader until its section 1 is on the landing branch. Reports
sent to a retired seat are refused as sent to an inactive session, and an
offer once reached nobody for forty minutes that way. **A session's
address in a message is pasted from the result that created or listed
it,** never typed from memory.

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

The eight, each with what is done by hand without it, what is kept and what
is lost, are a table in
[agent-products.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/agent-products.md),
with what three other products' public pages said of each as of 2026-12-01.
In short: starting a session from a session, sending one a message, reading
another's context size and its spend, listing a repository's sessions,
archiving one, publishing a private page at a stable address, and running a
check at the end of each reply. **A product with none of the eight still
runs the arrangement,** as a set of files and a person who carries
messages. The arrangement has been run on one product, Claude Code in its
cloud sessions, and on no other.

**The starter numbers are one model's.** The 750,000-token size marks, the
60 minutes of quiet and the worked costs in the introduction were measured
on the one product above, on the model the first project ran on and at its
prices: the size marks as of 2026-12-02, the quiet time and the costs as of
2026-12-01. The size marks follow from what
that model charges to re-read a long history, and stay below the point where
its window starts summarizing automatically (about 784,000 of 1,000,000
tokens as of 2026-12-02, read from session records). The quiet time follows from
how long that product keeps a session's context ready. Neither carries to
another model. On any other product or model the setup's questions ask the
person for these, with the spend ceilings, and write each with who set it
and when. Where the person has no figure yet, the row says "not set" and
the thread asks again after the first day's bill. The handover file's
Limits section has a row for the product and for what is by hand on it.

**A restart costs what the seat holds.** What a coordinator's restart costs
follows its size, so a seat is replaced on its size mark or at a quiet
moment, never on a count of restarts; and it keeps each restart cheap by
reading the tool's first read of the handover file, never a long section whole.

**A release of many units is planned for at the seat, before the reports
start.** A coordinator that takes a whole turn for each report fills far
faster than in ordinary work. So before such a release the conversation
thread reads the coordinator's size; where what is left would not carry
the reports the release will bring, the seat changes then, at the quiet
moment, and not mid-flood. While the reports come the size is read more
often than once a batch, and each report costs as little as the file
allows: its row by script or the shortest edit, its note upward in the
batch. **What goes to a seat is batched too.** Anything for the coordinator
that is not a refusal, a finding or a wait on the person goes in one
message at a fixed interval; rulings and asks arriving one a turn were a
seat's dearest half hours, by its own measure.

**Landings reach the person in batches.** Relaying each landing as it
happens is the conversation thread's largest cost: every relay is a turn
charged for the thread's whole context, and the note mostly repeats a
verdict the person already has. So the handover file's Limits declare an
interval, 30 minutes in the starter file, with who set it and when.

- **The coordinator** sends the conversation thread one message at each
  interval, naming every landing since the last with its commit, and the
  day's spend once. Nothing landed means no message. It still records each
  landing in the handover file as it happens; only the message waits.
- **The conversation thread** relays that message in one reply. It checks
  the landings against the landing branch in one run
  (`coordination_open_check.py --landed` takes several branches), reads the
  two sizes once, rebuilds and republishes the page once, and prints only
  what the batch changed in its four sections; a batch that changed none of
  them gets "(Nothing for you.)".
- **What is never held for the batch,** coordinator to thread and thread to
  person: anything that waits on the person, with the words that answer it;
  a finding against the thing being built; a price or a result; a
  correction of something the person was already told; a refusal; a machine
  started or found running; a seat past its size mark. Each goes at once,
  in its own message, and a landing that carries one of them goes with it.
- **The interval is the person's.** They may lengthen it, shorten it, or
  ask for a note at each landing again; the Limits row changes on their
  word and says what they chose.

A size mark is still read at least once in an hour of activity, so a longer
interval does not stretch that.

**A conversation thread's reply.** The thread writes for one reader, and
the closing section written for a session that does its own work fits it
badly: it has no branch of its own worth a line, nothing of its own to
block, and its "work" is other sessions'. So its reply has its own shape,
and the reply check holds it there by the role its opening prompt declares
(`Role: conversation`, read by [`tools/precedent_role.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_role.py)'s `declared`, which
a person typing in does not undo).

- **Four `## ` sections, in this order.** "Waiting on you" is required,
  "Nothing." when empty; each line is a choice in plain words, what yes and
  no each do, the pick, and the words that answer it. "Suggested for you"
  holds what nothing waits on. "Decided for you" holds the calls made for
  the person, each with the words that reverse it. "Machines and spending"
  holds what runs, its price, its limit and the words that stop it, the
  day's spend when it changed, and a seat past its size mark. An empty
  section other than the first is left out.
- **Printed, not composed.** The four come from the handover file: section
  8 for what waits, section 9 for the calls, and section 13's "Suggested
  for the Person" and "Machines and Spending". `python3
  tools/coordination_status.py --reply --since-rev REV`, REV being the commit
  the last reply was printed from, restates every open question and prints
  only the new lines of the rest. The thread commits the file before it
  prints, so the next reply has a REV to read from.
- **Nothing else, except an answer.** When the person asked something, the
  answer comes first, in plain words, then the sections. No narration of
  what a worker said, no landing list, no size lines, no Boildown and no
  archive line. Results and worker status are on the page.
- **A message with nothing for the person gets one line.** The product
  refuses an empty turn, so the shortest accepted reply is a single line
  in parentheses: "(Nothing for you.)". A worker's or coordinator's
  message that changes one of the four sections gets the changed lines
  and nothing more.
- **Sizes are read, not printed, when unread.** The thread still reads both
  sizes where section 4 says; a size it could not read is left out of the
  reply, and `coordination_status.py --size unknown` says so in a line that
  is not a reply line. A seat past its mark goes under "Machines and
  spending", and "hand over now" is still acted on in that turn.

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

**The paperwork that hid the fault (2026-12-22).** In one project, in one
day, about 155 sessions wrote about 480 notes around some two dollars of
machine time, and between them hid an approved fix that no run had used. A
reader on every branch was part of the count. The default became one lead,
and readers went only to results that decide something.

**The first-ranked item nobody touched (2026-12-10).** In one project with a
ranked list of open items, the first-ranked one sat untouched for a day
while every coordinator seat worked a noisier one, and a decision that was
the person's sat in one sentence of a note with no owner. Nothing computed
what was idle: the ranking was a hand-written page and the status page
showed only what waited on the person; the seats were woken by messages,
so a silent item looked fine; work went to whatever was mid-flight; and the
reader passed a note that named a decision without filing it. Alex approved
the stall list, its section on the page and the top-three rule as a
proposal to this repository: "Yes".

**The landing that stopped for twelve hours (2026-12-08).** In one project a
single session landed checked work. It reached its size limit and was
replaced; its replacement's first landing was refused by the permission
check, the outgoing session had already been retired, and nothing landed
until the person came back. The person adopted the rule above for every
project: "Let's adopt all four." and "As best practices" (relayed word for
word by the thread that heard him).

**The page that missed five asks, and the coordinator worn out by its mail
(2026-12-07).** In one project the page builder read the open-asks list only
down to its "Ready to archive" line; five live asks appended below it never
reached a page published every hour for four days, while one stale ask
stayed on it. The page check and the whole-section reader came from that.
The same day the project reported its coordinator seats wearing out within
about an hour, each relayed report costing a turn's wrapping and closing
check, and finished branches waiting overnight behind one reader. The
person said "build all three", and the digest, parallel readers and the
batched landing queue followed.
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

**2026-12-01: the first hand-off onto the practice as written.** A project
that had run its own arrangement for weeks moved onto this one. The prompt
it used had the new conversation thread read this whole file, then 806
lines, and the starter files, and move a large existing record into the
fixed sections, all in its first turn. It reached about 264,000 tokens
against its own mark of 250,000 before the person had written a word in it,
and its size could not be read meanwhile, because the session record stays
at 0 until a turn ends. The practice's tools and starter files had not
arrived with its text. The page it built could not be published, because
the publish check did not know the tool that built it. The outgoing
coordinator retired before its successor existed, and two workers reported
into the gap, one of them past its spend ceiling with nobody reading it.
Rules the person had long worked by, recorded without their words, were
filed among the sessions' calls, and the digest presented them, with calls
days old that carried no time, as made while they were away. Alex,
2026-12-01, to the new thread: "Sounds like this handoff failed in a big
way." The setup session, the card, the first-turn figure, the seat rule,
the part on moving an arrangement and the third kind of rule each answer
one of those.

The model table answers what happened later the same day. A new
coordinator was created on its parent's model; three minutes in, the product
refused that model for the account's usage limit, with a reset days away,
and the session sat dead for two and a half hours without anyone noticing,
because a quiet coordinator is what a working one looks like. Nothing had
named a model for any seat, so each inherited its parent's, and nothing
checked that a new coordinator had ever spoken. The first-message check, the
next-one-down rule and the table each close one of those.

**2026-12-02, the first project's lessons review.** Alex, of the review
before a thread ends (decided): "Let's also do a review of what we've
learned here to add to BestPractice.  We should do that before the end of
every interface thread session." and, a quarter of an hour later, "Before
we run out of 750k tokens". The first thread to do it read "early enough"
as started by 600,000 tokens against a mark of 750,000. The same day a
reader's verdict of "holds" arrived well under a minute after the reader
was created, from a single turn: long enough for the unit tests to run, thin for the full reading and the hand trials it listed; it was
recorded as received, with that caution beside it. A coordinator's creation
of a session rooted in another repository was refused and the same creation
accepted from the conversation thread; two earlier refusals in the same
three days had the same shape and were not about another repository, a
session that would rent a machine and a worker for a step an earlier
session had been refused. The handover file, measured that day, was nearly all
of what a fresh coordinator was told to read, most of its report rows were
closed with "none", and it had nearly doubled in a day after one clean-up;
each edit to it cost the coordinator thousands of tokens. Three landings were refused on wording the coordinator had written
between full checks: an abbreviation with no long form, a phrase read as
lineage, a quoted tool's word. The rows-leave rule, the script-written
report row, the check before each push, the fast-verdict caution and the
seat that creates a session in another repository each answer one of these.

**2026-12-02, the same project: what slimming saves.** One coordinator's
context roughly tripled in under two hours, most of it, by
that coordinator's own reading, its edits to the handover file; the
shortest-edit rule answers that. Of one recorded opening, about half was in
files. The opening's size was taken from one
session's note and not read from a session record, which is why the share
the moving saves is written as unknown.

**2026-12-02, the same project.** What a coordinator's restart cost turned
out to follow the seat's size, not how many times it had restarted, so the
size mark and a quiet moment are what decide a replacement.

**2026-12-02, the same project.** Relaying every landing to the person as it
happened was found to be the conversation thread's main cost.

**2026-12-03: a note at every landing, on a busy evening.** In a host
repository some forty sessions were reporting and landings came every five
to ten minutes. At each one the conversation thread checked the landing,
read both sizes, rebuilt and republished the page, committed, and wrote the
person a full reply with its fixed lines. Its context was past 300,000
tokens, so each of those turns cost about $3, and the thread's spend went
from about $20 to about $29 in a quarter of an hour. The person had a note
every few minutes that mostly repeated verdicts they already held. The
coordinator grew by about 144,000 tokens in eleven minutes the same way,
one turn for each report. Those figures are that thread's account, relayed
and not read again here. The paragraph added the day before said landings
"close together" go in one message, and named no interval, no list of what
must not wait and no place to set either. Asked whether to batch landings
into one note each half hour, Alex: "Yes batch and make that a best
practice".

**2026-12-03, the same evening: what a release of many units showed.** The
person released many units at once and some thirty-five sessions reported
to one coordinator. Readers landed side by side and lost the landing
branch to one another, about fifteen passing runs by the record's count,
until each was given its turn; two more were lost because two readers had
been left out of the line. Two coordinators in a row filled in about an
hour and a half each, a turn for every report. Four landings were refused
on one line of a brief kept on the coordinator's branch, which the rule of
the day before, written for the handover file alone, had not reached. A
renting session reported its machine only after it had run for an hour,
and meanwhile the coordinator reported no machine spend from the file's
tally. That session's own spend came to several times its machine's. An
inferred shortfall reached the person, was recounted within a quarter of
an hour and found not to hold, and the mend was refused once over a note
still carrying the old caveat. A thread put to the person a choice the
record already held, and once wrote a session's address from memory. On
the good side, each simulation's own worker sized its run first, and the
person had the price table within the hour. These are that project's
record as a worker wrote it up, not read again here.

**2026-12-04: a morning of seat limits and settled questions.** In the
same project the person twice asked why they were being asked about work they
had already released ("Why do you keep asking questions like this?"), once
over a question a finished session had left in its own window, where they
found it hours after it was settled. A coordinator's first reminder for
itself was refused because the chain of sessions had reached the product's
depth limit, and from then on briefs went as files for the thread to start.
Workers cut from the landing branch wrote to a retired coordinator, whose
address their copy of the file still carried. A rented run sized at a few
hours ran six with nothing finished, its readings held in memory behind a
limit that could not be lifted, and its rerun in a container took about
five times its sizing. One coordinator filled itself archiving eighteen
sessions by hand. A landing waited forty-four minutes over wording a full
check on the merged branch would have caught first. These are that
project's record as a worker wrote it up, checked here against its
handover file for the depth refusal, the person's words and the retired
address.

**2026-12-01: the mark was raised to 500,000.** That afternoon four
coordinators were seated one after another between 16:19 and 18:15, each
lasting under an hour at $3 to $19. A coordinator's opening read alone
took it to about 200,000 tokens, which left little of a 250,000 mark for
work, so each was replaced almost as soon as it had read in. The person,
the same evening: "Raise the handover mark to 500,000 and make that a best
practice". Both marks in the starter file moved; the first-turn figure
stayed at 125,000.

**2026-12-03: finished sessions archived without waiting for the word.**
Until then every finished worker and replaced seat sat on a list until the
person said to archive it, and the list grew faster than they read it. The
same morning a fresh conversation thread, told by its predecessor's
hand-over message to archive that predecessor once the person had written,
was refused by the permission check, and its archive was weighed again
only once the person's own words were in the thread. That refusal was
right: the request had come from a session. The person asked for finished
sessions to be archived when done, or swept at each change of seat, and
the done test and the sweep above are the result.

**2026-12-03: a first turn of about 128,000 tokens.** A host repository's
new conversation thread read nine sections of its handover file whole,
some through a helper, before its first reply. In a full day it used the
addresses, what waited on the person, the limits' values, the last day of
the person's rules and the seat's calls, and its own section; the limits'
history and months of older rulings went unused. Alex, the same day:
"Yes, let's work on shortening a new thread reading list." The reading
list became one command's output, `--brief`, with whole sections on
request, and the starter's first-turn figure went from 375,000 to 60,000.

**2026-12-04: a page of 124 lines, two of them questions.** A host
repository's page listed 124 lines as open for the person. Read here that
day with the reading above, 2 still asked for an answer, 16 were open with
nothing asked, and 106 said answered, landed, overtaken or done and had
never left the list. Each line had grown by additions, its history kept
after "Earlier:", so one line could fill a screen, and the page put
"Answer with" beside questions the person had answered days before. Alex,
shown it: "it is long and hard to read". The page now reads where each
line stands and asks only what is still asked.

**2026-12-04: five questions at setup that should have been defaults.**
A setup in a host repository asked the person for their city, two spend
ceilings, whether machines may be rented, whether two workers at a time
suited them, and for any standing rule. Alex, the same day: the city
should default to New York "and tell the user it is doing that so that
they can update whenever"; "default $1000 for long job. I don't understand the
short job question."; rental "should be yes if the keys are in the
environment"; on two workers, "Who cares?"; on a standing rule, "what
does this even mean?" Setup now applies each default and says so, the
short-job ceiling is said with what it caps, and the worker count is the
coordinator's. The $25 for a short job is the session's proposal, from
the $8 to $25 such sessions were given in a host repository, as read from
its page that day; it is his to change.

**2026-12-04: small runs stop waiting for the person.** In a host
repository each rented run had waited for the person's quoted word, some
of them costing well under a dollar, and each wait held work for as long
as the person was away. Asked whether a rented machine should start
without asking when it fits under a figure, with $25 a run proposed, Alex:
"yes, rented machine should start without me. Let's design for getting
things done faster." The session read that as covering a long run in the
container too, and as the reason quiet hours were left out of the
arrangement.

**2026-12-04: reports become files, and the thread stays pinned.** The
conversation thread's relays had been its largest cost (the entries
above), and a thread replaced at a size mark meant the person changing
windows. Alex, that day: "we have two different AIs reading the same
content from the worker threads"; "it would be easier to have the convo
thread stay pinned"; then "Yes on all three plans.", "yes 400,000" for
the size the thread is compacted at, and "hourly seems good" for the
page. He asked what quiet hours would add once the page was good, and
they were left out. The plan is
[spec/COORDINATION_REPORTS_AND_PINNED_THREAD_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/COORDINATION_REPORTS_AND_PINNED_THREAD_PLAN.md).
No repository had run a week on messages when this was written, so the
relay's rules stay beside it for one that has not moved.

**2026-12-09: eighteen replies in seventy minutes.** In one project the
conversation thread managed a coordinator, readers and renters of rented
machines. Between two of Alex's messages about 70 minutes apart it printed
18 replies, one for each message another session sent it, because the
product refuses an empty turn. He wrote: "You keep doing these commentaries
on responses from other threads that are hard to understand without
context. You have suggestions for me embedded here that should really be in
a suggested for me at the bottom. Then a summary of coordinator and thread
size that is repeatedly unknown of 1m tokens which is a pointless response.
Then a few whats blocking that are really just status updates of other work
underway and not actually blocking. So they are labeled wrong. And what we
don't have is a clear section of anything waiting on me which we should
also have." The thread proposed a reply in four sections, and he answered
"Yes on your picks and the fixes to BestPractice". The proposal's eight
parts, and which were adopted, amended or refused, are in
[decisions/2026-12-09-managing-thread-reply-pattern.md](https://github.com/alex137/BestPractice/blob/staging/decisions/2026-12-09-managing-thread-reply-pattern.md).

**2026-12-10: the thread's own sessions reported by direct message.** In
one project the handover file declared reports as messages, and the
workers and readers used them, well over a hundred messages to the
coordinator. But the conversation thread wrote the prompts for the
sessions it created itself, machine renters and successor coordinators,
from an older hand-written pattern: "Report to this thread only, by
send_message". They obeyed, each report woke the thread, and the thread
relayed each to the person, who had asked several times for workers to
write to a directory and for the thread to check it periodically and
message him only when it made sense. Nothing written held the thread's
own prompts to the declared channel, so the instruction was lost at each
summary of the thread's context, and the thread also started a second
reports folder before finding the shipped one. Alex approved the proposal
for a check ("Yes", relayed by that project's thread), and the seat hook
and the card's paragraph on sessions the thread creates came from it.

**2026-12-10: the card changed under a running thread.** The vendor update
of 2026-12-07 delivered the card's paragraph saying that where reports
are kept as messages the thread relays nothing. That project's thread was
already running, worked from its own carried-over summary, and never read
the card again, because nothing told it to. Alex approved adding a
re-read ("Yes", relayed by the same thread), and the role-page line in
`--reply` came from it.

**2026-12-17: direct messages and a typed read time.** In a long-running
project a coordinating session took about forty direct messages in three
hours. Each one woke it, each wake re-read its whole conversation, and its
cost grew until it was replaced after three hours where earlier seats had
lasted seven. Separately, it kept its last read time by hand and moved it
on turns where a message woke it but no full read ran, so five worker
notes sat unread for up to an hour, one of them a finished piece cleared
to land. Both stopped once senders kept the direct line for held work, the
coordinator woke on its timer and batched the rest, and the read time
moved only in the turn that ran the read. Those are that project's
figures, relayed and not measured here. Asked "Make the batching a
BestPractice?", Alex was answered yes by that project's thread; the
wording, and the `Next --since` line that makes the read time something a
read prints rather than something a session types, are this change's.


**Six archived with work in them, and a sweep that stopped (2026-12-20).**
In one project a coordinator's helper archived eighteen finished sessions
in one sweep. Six carried the account's unpushed-work or open-ask flag and
were archived anyway, because the helper's brief did not say to read
them. The same arrangement had stopped sweeping days earlier: the duty was
carried in the brief each new seat started from, and when that brief was
shortened to make startup cheaper the sweep dropped out with it. The page
lost its sweep line and nothing said so, while finished sessions piled up
and the person's app showed a row of them as waiting on them. The flags
were written into the open check, and the coordination check now refuses
a sweep older than the seat.

## Install
The starter files arrive with the practice
([practice-carries-its-files](practice-carries-its-files.md)), under
`templates/coordinator/`:

| Starter file | Becomes |
|---|---|
| [COORDINATION.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/COORDINATION.md) | the handover file, under the same name at the repository's root |
| [worker-rules.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/worker-rules.md) | what every worker is pointed at, under the same name in a `coordination` folder |
| [coordinator-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/coordinator-prompt.md) | the first coordinator's opening message |
| [successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/successor-prompt.md) | each later coordinator's opening message |
| [thread-successor-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/thread-successor-prompt.md) | every conversation thread's opening message, the first one's and each successor's |
| [hourly-page-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/hourly-page-prompt.md) | the prompt of the scheduled task that rebuilds the page each hour |
| [thread-card.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/thread-card.md) | what a conversation thread reads of the arrangement, in place of this file; read from where it is |
| [setup-prompt.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/setup-prompt.md) | the opening message of the one session that sets up, or moves an existing arrangement |
| [agent-products.md](https://github.com/alex137/BestPractice/blob/staging/templates/coordinator/agent-products.md) | read at setup on a product other than the one this has run on |

**Every file named here is in the adopting repository at the same path**
once the practice is in force: `templates/coordinator/` and the tools
under `tools/` that the practice ships. A session that cannot open the links above, which lead to
the source's copy, opens the file at that path in its own checkout.

**A repository with work already under way** turns it on the same way, and
one that already runs an arrangement of its own follows "Moving an
arrangement the repository already runs" in Detail. The setup session
gathers the open threads, moves the person's standing instructions into the
standing rules with their words and dates where the repository records
them, and puts any it can only paraphrase under "Standing, Paraphrased, to
Confirm".

**A handover file made before the seat rule (2026-12-01)** has a
coordinator line that does not say when its first message arrived, no
"Spend last read" column, no "first turn" row in Limits and no "Standing,
Paraphrased, to Confirm" subsection. The open check says the seat was not
checked until the line's wording is copied in from the starter file; the
size tool judges a first turn against 60,000 tokens until the row is there.

**A handover file without a "For the Conversation Thread" section, or
without the Limits rows for the conversation thread's mark, where a size is
read and the rented machine,** predates the thread's own hand-over
(2026-12-01). The size tool refuses `--own-size` until the mark's row is
copied in from the starter file, and the open check says the section was
not checked. The conversation thread copies both in, has the person confirm
the mark, and moves each standing instruction it holds only in its own
history to its home, or into the section, before it next relays a landing.

**A handover file without the two stall rows** ("always have a worker",
"idle longer than") predates the stall list (2026-12-10). The tool uses the
starter values, 3 and 24 hours, until the rows are copied in, and lists
nothing until the open items under `todo/` carry `rank:`; it says so on its
first line rather than reporting nothing stalled.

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
than one paragraph or its declared word count. It refuses a predecessor
marked retired while a worker runs and no successor's first message is
recorded, and a declared path for the worker rules with no file at it. It
leaves out the engine's own data branches and the branch the file declares
as its record. Its `--landed` form gives a named branch its verdict,
`--waiting` prints this repository's open list as a table, and `--count`
prints what each fixed section holds, for a move to be checked against.
[`tools/coordination_status.py`](https://github.com/alex137/BestPractice/blob/staging/tools/coordination_status.py)
judges the coordinator's size, the conversation thread's own and the
coordinator's quiet against the declared numbers, prints the digest and
builds the page, which it notes for the publish check so that the page can
be published unedited. With `--first-turn` it judges a thread's first turn
against its declared figure. `--brief thread` and `--brief coordinator`
print a new seat's first read, and `--section N` one section whole. The end-of-reply check notes, on the next turn, a reply that opens a
landing with "**Coordinator landed:**" and lacks the coordinator's size
line, the thread's own or the spend line, and a reply whose thread
size line says "hand over now" unless it opens with "**This thread is
full.**" and a link. The open check refuses an instruction kept for the
conversation thread without the person's quoted words and a date.

Resting on the rule alone: that setup and a move are done by a session
whose only job it is, and that a conversation thread reads its card and no
more; that the first turn is judged at the second; that the predecessor
does stay and read, which the check sees only as a line in the file; that
a move's counts were taken before it began; that the conversation thread reads its own
size once an hour when nothing lands, and that the size it passes is true;
that it lands its section, tells the coordinator and falls silent after the
link, and that the successor archives it; that a session archived without
the person's word met the done test, and that each change of seat swept;
that a lasting instruction is
written to its home in the turn it is given; that a rented machine's
account is read after, by both sessions, and that its limits were read from
the provider before it started; that no session asks another to go
around a check; that landings are held for the batch and that nothing on
the never-held list waits for one; that the conversation thread reads the size and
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
