# Coordinating the Worker Sessions

This file is the handover for whichever session coordinates the workers on
this repository. The person talks with one session, the conversation thread.
The coordinator hands out the work, reads the short reports that come back
and keeps this record; a reader checks each finished branch that decides
something or comes before spending, and every branch is landed through one
merge script. **This file is about this repository and no
other.** The rule behind it is the practice
[coordinator-setup](https://github.com/alex137/BestPractice/blob/staging/practices/coordinator-setup.md).

Replace every `<...>` and delete this paragraph. A coordinator keeps each
section true as it works, and a successor is pointed at sections by number,
so the thirteen numbers and headings stay as they are. A new seat reads
this file through `python3 tools/coordination_status.py --brief thread` or
`--brief coordinator`, which lifts each section's parts by its heading, its
bullets and its tables; a section kept to that shape is read whole by
neither, and need not be. A repository may keep
sections of its own after section 13, and subsections inside a fixed one;
the checks pass over them.

## 1. Who Talks to Whom

- **The person** is `<name>`, in `<their time zone: what tools/precedent_time.py resolves, and New York where it resolves none; told to them at setup, theirs to change>`.
- **Why a coordinator and not one lead session:** `<the pieces of work that
  run at the same time, and what one session taking them in turn would
  lose>`. When that stops being true, the work goes back to one lead.
- **The person last wrote:** `<date and time, as 2026-01-31 21:40>`. The
  coordinator sets this each time the conversation thread passes their words
  down. The digest of calls made while they were away, and the page, are
  both reckoned from it.
- **The page of what needs the person** is `<its address>`, kept from setup
  onward. The person says "Stop the page" to turn it off and "Keep a page
  for me" to turn it back on; when it is off, this line says so and since
  when.
- **The conversation thread** is `<session address>`. It talks with the
  person and with the coordinator, and with nobody else. It sends the
  coordinator one message a turn, complete in itself. Before it tells the
  person that anything is unlanded, stranded or blocked, it checks that
  against the landing branch or the source itself. Each time it relays a
  landing it reads the coordinator's context size from outside and runs
  `python3 tools/coordination_status.py --size <what it read>`; the line
  that prints goes in its reply, and "hand over now" is acted on in that
  turn. **It reads its own size in the same run,** with `--own-size`, at
  every reply that relays a landing and at least once in an hour of
  activity. Past its mark in section 4 it hands itself over in that turn,
  unasked: it lands section 12, starts its successor with the conversation
  thread's successor prompt, tells the coordinator the new address in one
  message, and opens its reply with "**This thread is full.**" and the link.
  After that it answers only by repeating the link. The person says "Start
  a fresh thread" to have the same done at any time.
- **Its predecessor** was `<session address, or "none">`, handed over
  `<date and time>`; the successor archives it once the person has written
  in the new thread.
- **The coordinator** is `<session address>`, on branch `<branch>`, started
  `<date and time>`; its first message to the conversation thread arrived
  `<date and time, or "not yet">`. It rewrites section 7 and lands this file
  before every stop, so a successor can start from the file at any moment.
- **The coordinator's predecessor** was `<session address, or "none">`,
  retired `<date and time; "not yet" until the successor's first message has
  arrived>`, `<for its size, for a long quiet, or the other reason>`. **The
  seat is never empty with work running:** the predecessor stays, reading
  reports and spend, until that first message, and the check refuses a
  retirement recorded before it while a row stands in section 2. One seat
  changes at a time, the conversation thread's or the coordinator's.
- **The last sweep** was at `<date and time, or "none yet">`, by `<the
  incoming coordinator or conversation thread>`: archived `<each session,
  with its last spend reading>`; left open `<each session, with the reason:
  unpushed work, a question open, not created by the arrangement, or the
  refusal's own words>`. Replaced at each change of seat, never added to.
- **The worker rules** are at `<coordination/worker-rules.md, or the path
  this repository's scripts already cite>`.
- **Workers and readers report to the coordinator,** never to the
  conversation thread and never to the person.

## 2. Workers Running Now

One row for each live worker, reader and lander. A row leaves when the
session is done (its branch landed or recorded overtaken, its report in
section 10, idle, nothing unpushed, no question open) and whoever tasked it
has archived it, which needs no word from the person.

| Session | Branch | Task, in a line | Hour ceiling | Spend ceiling | Spend last read | Spend next read at | Started | Due |
|---|---|---|---|---|---|---|---|---|
| `<address>` | `<branch>` | `<task>` | `<hours>` | `<amount>` | `<amount at time, or "not read yet">` | `<time>` | `<date and time>` | `<date and time>` |

**Spend readings are handed over, not dropped.** A coordinator that stops
leaves each row's last reading and the time the next is due, and its
successor reads every running worker's spend in its first turn.

## 3. Landing

- **Landing branch:** `<what python3 tools/precedent_branches.py --landing prints>`.
- **Record branch:** `<the branch this file is kept on, where that is not
  the landing branch; otherwise delete this line>`. The open check leaves it
  out of the branches with unlanded work.
- **The one merge script:** `<the command that lands a branch here>`.
  Every landing goes through it, run by the reader that passed the branch
  or by a lander; nobody merges by hand, the coordinator included.
- **What a reader checks a branch against:** `<where this repository
  stores results: the saved outputs, the registry, the model files>`.
- **Before a landing:** `<the checks this repository runs, by command>`.
- **After a landing:** `<what is rebuilt or republished, or "nothing">`, and
  a fetch that shows the content is there.

## 4. Limits

Each is a declared choice with who set it and when. Change one here, in the
open, never in a task.

| Limit | Value | Set by, and when |
|---|---|---|
| The agent product and model these sessions run on | `<product and model>`; done by hand here: `<which of the eight capabilities in the practice, or "none">` | `<which session, when>`; on a product or model other than the one the starter values below were measured on, each starter value is asked of the person, never kept |
| Coordinator hands over at | 750,000 tokens of context | starter value, 2026-12-02 (Alex: "750k works."), below where automatic summarizing starts, about 784,000 tokens of a 1,000,000 window, read from session records on 2026-12-02; `<confirm or change>` |
| Conversation thread is compacted at | 400,000 tokens of context, by the product, on the person's setting; the thread is not replaced at a size, and keeps "Where We Are" in section 12 current | starter value; `<confirm or change>` |
| A conversation thread's first turn is at most | 60,000 tokens of context | starter value, 2026-12-03, replacing 375,000: a host repository's thread that read nine sections whole paid about 128,000; one that reads its card and the tool's first read (`coordination_status.py --brief thread`) loads about 30,000 tokens of the repository's own files, read in Precedent on 2026-12-03, plus the agent product's own prompt, which was not read; lower it to what the first real start is read to cost; `<confirm or change>` |
| A session's context size is read from | `<where this harness's session record shows it, by tool or screen>`; a record that shows 0 has not been filled yet, which is how it reads until a session's first turn ends, and is written "unknown" | `<who, when>` |
| A new coordinator's first message is due within | 10 minutes of its start; past that the conversation thread reads the session, and a coordinator the product refused is started again on the next model down | starter value, 2026-12-01; `<confirm or change>` |
| A coordinator quiet longer than | 60 minutes is replaced, not woken | starter value, 2026-12-01, the harness keeping a session's context ready for about an hour as of that date; `<confirm or change>` |
| Current state is at most | 120 words, in one paragraph | starter value, 2026-12-01; `<confirm or change>` |
| The digest of calls is owed when the person has been away | 4 hours | starter value, 2026-12-01; `<confirm or change>` |
| Reports, questions and answers are kept | as messages, one file each on the branch `coordination-messages` (`python3 tools/coordination_messages.py`); nothing is relayed. Sent to the conversation thread at once, as one line with the message's id or a commit, and only for: something reserved for the person, a refusal, a run ready to start, a machine past its limit, the landing branch moving | starter value, 2026-12-09, narrowed from six kinds after a thread woken for each printed 18 replies in about 70 minutes; `<confirm or change>` |
| The page is rebuilt | each hour, by a small fresh session started from a scheduled task, unless the person has stopped it; one rebuild cost `<what the first was read to cost, or "not read yet">` | starter value; `<confirm or change>` |
| Top-ranked items that always have a worker | 3: the first three by `rank:` among the open items under `todo/`; one without a worker carries the coordinator's reason in its `no_worker_because:` (`python3 tools/coordination_stalls.py`) | starter value, 2026-12-10 (Alex: "Yes", to the stall list and the top-three rule); `<confirm or change>` |
| A top-ranked item waiting on nothing is flagged when idle longer than | 24 hours since work on it last landed | starter value, 2026-12-10; `<confirm or change>` |
| Paper workers at one time | 2 | starter value, 2026-11-30; the coordinator's call, never put to the person |
| Readers at one time | 3, each on its own branch | starter value, 2026-12-07 (Alex, relayed quoted: "build all three"); four finished branches waited overnight behind one reader in a project that ran one; the coordinator's call, never put to the person |
| Branches landed together | up to 4 that share no file (`python3 tools/land_next.py --batch 4`), checked once; one at a time after a failed batch. Only where precedent.json declares a "lander" block; a repository that lands through a script of its own first adds that script's full check to the block's "gates", each word its own string, or the batch is refused | starter value, 2026-12-07; `<confirm or change>` |
| The coordinator wakes | every 15 minutes, and reads `coordination_messages.py digest` from the "Next --since" its last digest printed; between wakes only work held on it (a blocked report, a finding, a finished piece that cannot move until it acts) wakes it | starter value, 2026-12-07, replacing one wake per report: each report woke a seat at a cost of its wrapping and closing check, which wore seats out within an hour in one project; `<confirm or change>` |
| A worker's report | 150 words at most | starter value, 2026-11-30; `<confirm or change>` |
| Spend ceiling, a long run (a simulation or a rented machine) | $1,000 | starter value; applied at setup and told to the person, theirs to change |
| Spend ceiling, a count or a document pass (a job that only reads, counts or writes) | $25 | starter value; applied at setup and told to the person, theirs to change |
| Spend is read | at about half the task's hour ceiling | starter value, 2026-11-30; `<confirm or change>` |
| Spend is read from | `<where this harness shows a session's running total, by command or screen>` | `<who, when>` |
| The provider's own limit on processors, for the machine family to be rented | `<the figure>`, read from the provider on `<date>`; or "could not be read: `<why>`" | read from the provider by `<which session>`; the provider enforces it, so it binds whatever the rows below say |
| The account's budget or spending cap | `<the figure>`, read from the provider on `<date>`; or "could not be read: `<why>`" | read from the provider by `<which session>`, or `<the person, when>` where it could not be read |
| Any other limit the provider enforces on this account | `<each one, read from the provider on its date, or "none found">` | read from the provider by `<which session>` |
| A long run or a rented machine starts without the person's word when its whole cost, at its bound, is at most | $25 | starter value; the person's to raise or lower |
| Rented machines at one time | `<count where the rental provider's keys are in the sessions' environment; "none may be rented" where they are not>` | found at setup and told to the person, theirs to change |
| A rented machine is at most | `<size or type>`, at `<price>` an hour | `<the person, when>` |
| A rented machine shuts itself down after | `<hours>`, set on the machine when it starts, not left to a session | `<the person, when>` |
| Before a machine starts the person is told | its type, its price an hour, how long it is to run and what that comes to | starter value, 2026-12-01; `<confirm or change>` |
| After a machine's work ends | the session that rented it shuts it down and reads the account's list of machines; the conversation thread reads that list again before it tells the person, and none is left running | starter value, 2026-12-01; `<confirm or change>` |
| The account's machines are listed at | `<where the rental account shows every machine and its state, by command or screen>` | `<who, when>` |

**The model each kind of session runs on**, read against the models the
account offers on `<date>` by `<which session>`. Each new session is created
on the model its row names and never left to inherit its parent's. Models
are written by tier, since their names change: "largest" is the most capable
model the account can use today, "next down" the one below it, "small" the
smallest offered. The values are starter values, open to the person's
overruling, not doctrine.

| Kind of session | Model | Set by, and when |
|---|---|---|
| Conversation thread | largest; today `<model name>` | starter value, 2026-12-01; `<confirm or change>` |
| Coordinator | largest; today `<model name>` | starter value, 2026-12-01; `<confirm or change>` |
| Worker on a design, a count, a run or a document | largest, or next down where the task is plainly routine; the coordinator names which in the task | starter value, 2026-12-01; `<confirm or change>` |
| Reader | next down; today `<model name>` | starter value, 2026-12-01; `<confirm or change>` |
| Lander, spend and size readings, gathering threads | small; today `<model name>` | starter value, 2026-12-01; `<confirm or change>` |
| When the product refuses a row's model | the next one down, said to the person in the same reply, so no seat is empty; the row is not changed without the person | starter value, 2026-12-01; `<confirm or change>` |

**When the models change, the table is read again.** A session that sets
up or hands over this arrangement, or that sees a model offered which no row
names, reads the models the account offers, proposes the changed rows to the
person with what changed, and dates the line above once they answer.

**Ceilings passed,** each with the task, the ceiling, the total and why it
could not be stopped sooner: `<none yet>`.

**Spend by day.** The coordinator fills a row at each landing and sends it
up with the next batch of landings; the conversation thread adds its own figure
and closes each reply that reports work with the day's total. A figure that
was not read is written "unknown", never estimated, and a total that
includes one says which part is missing.

| Day | Coordinator | Workers, each named | Total | Read at | Ceilings passed |
|---|---|---|---|---|---|
| `<date>` | `<amount, or "unknown">` | `<worker: amount>` | `<sum, or "unknown: X not read">` | `<time>` | `<task, or "none">` |

## 5. Standing Rules From the Person

**Only the person's own decisions, each in their words.** One entry for each,
newest last: the rule in a bold phrase, then who said it and when, then
their words quoted exactly, then what follows from them. A release of a long
run or a rented machine is an entry here and names the one run it releases.
A call the conversation thread or the coordinator made is never an entry
here; it goes in section 9. The check refuses an entry without quoted words
and a date.

- **`<rule>` (`<name>`, `<date>`:** "`<their words>`"**).** `<what follows>`.

### Standing, Paraphrased, to Confirm

Rules the person has long worked by that were only ever recorded as a
paraphrase. They are not entries above, which need their words, and they
are not the sessions' calls in section 9, which would present them as
decided while the person was away. Each entry: the rule in a bold phrase,
where and when the paraphrase was recorded, and "confirm with" followed by
the quoted words that confirm it. They bind as they always have. The page
lists them once under their own heading, and no digest counts them. When
the person says the words, the entry moves up with their words and the
date; when they say otherwise, it is removed or rewritten as they say.

- **`<rule>`.** Recorded `<date>` in `<where>` as a paraphrase; confirm with "`<the words that confirm it>`".

## 6. Limits That Are Not the Coordinator's to Lift

- **Long runs and simulations** whose whole cost is past the figure in
  section 4 start only on the person's quoted word in section 5. At or
  under it they start without waiting, and the person is told as they start.
- **Rented machines** follow the same figure, and start only where section
  4 says machines may be rented. The person is told what section 4 says
  they are told, as the machine starts. The session that rents one is
  created by the conversation thread. How many, how large, the price an
  hour and the automatic shutdown are the person's figures in section 4.
  **Before any machine starts, the renting session reads the account's own
  limits from the provider** and writes them into section 4 with the date
  and "read from the provider", naming any it could not read. A limit the
  provider enforces binds over a figure anyone remembers. **The renting
  session sends what section 4 says the person is told in a message of its
  own before the machine starts,** and machine spend is read from each
  renting session's own record, never from a tally here.
  **Checking after is a step, not a courtesy:** the renting session shuts
  the machine down and reports the account's list of machines; the
  conversation thread reads that list itself before it says the work is
  done. A machine found running is shut down and reported in that turn.
- **A check or a permission that refuses is reported, never worked
  around.** No session asks another to disable, skip or go around a check,
  and none does it on another's asking; the refusal goes up with what it
  said.
- **Spending money** needs the person's own word.
- **Permission and settings changes** need the person's own word.
- **Nothing private goes to an outside service.**
- `<any other limit the person has set>`

## 7. Current State, as of `<date and time>`

`<One paragraph, at most the words section 4 declares: what is running, what
is held and why, what lands next. The coordinator replaces it at each
landing and before every stop, and never adds to it; what it used to say is
in this file's history, and each open item has its own file under todo/. A
successor reads this section first.>`

## 8. Open for the Person

One line for each question waiting on the person and each branch with work
not yet landed: what it is, which session or branch holds it, since when,
and what the person's answer would change. The conversation thread shows
the person this list whenever it is not empty. A line leaves only when it is
answered, landed or marked overtaken, and says which. **No worker is
archived and no coordinator hands over while a line is missing**; run
`python3 tools/coordination_open_check.py` before either.

A worker's question carries its report's mark from section 10 (R1, R2), and
the check refuses a recorded question with no line here. Each line says
"since" with the date and "answer with" followed by the quoted words that
answer it, so "What's waiting for me?" can show this section as one table.
That question is answered from this repository's section and no other.

**Every line that asks the person anything carries "answer with" and the
quoted words in that same line, and sits above "Ready to archive".** The
page reads the whole section, wherever a line sits, and the open check
refuses an ask below that line or one with no words, naming it. An answer
goes in front of the line it answers ("ANSWERED ..."), or in a later line
that starts with the same mark or branch; either takes it off the page's
"Waiting on your answer".

A line says where it stands first. When it is added to, the new state goes
in front and the old follows the word "Earlier:"; the page shows only the
part in front, and offers answering words only while the question is
still asked.

- `<question, or unlanded branch>`: `<report mark, session or branch, with the thread's link>`, since `<date>`; answer with "`<the words that answer it>`"; `<what an answer changes>`
- `<a question since answered or overtaken>`: `<thread's link>`; overtaken by `<what>`, `<date>`

### Documents Wanted

A document the work needs and could not fetch itself goes here, one row
each, after a plain download and a page reader were both tried and the
row says what refused ([fetch-by-hand](../../practices/fetch-by-hand.md)).
The page shows this table with a link each and an "open all" button.

| Document | Why | Needed | Link |
|---|---|---|---|
| `<name>` | `<what it settles; what refused a fetch>` | `<needed or optional>` | `<address>` |

**Ready to archive, on the person's word.** Sessions finished but not the
arrangement's to archive: threads gathered at setup, which it did not
create, and any whose archive a permission or a check refused. A session
the arrangement created and that is done is archived without being listed
here.

- `<thread's title and link>`: `<what it did, and where that landed>`; `<why it is the person's: not created by the arrangement, or the refusal's words>`

## 9. Working Calls, Open to Overruling

Calls the conversation thread or the coordinator made to keep work moving:
a figure proposed, a default picked, a reading of what the person meant
this week. A long-standing rule of theirs recorded without their words is
not a call; it goes under section 5's "Standing, Paraphrased, to Confirm".
One entry for each, newest last: the call, who made it, when to the minute,
and whether it is large, medium or small; why; the words "open to
overruling"; and the exact words that overrule it. A call moved here from
an older record keeps the time it was first made, and a call with no time
is never shown to the person as new. When the person comes back after the time section 4
declares, the conversation thread's first reply lists the calls made since
they last wrote, largest first: `python3 tools/coordination_status.py --away`. **Nothing moves from here to section 5 without the person's own
words, quoted and dated.** A "yes" to a proposal moves the call only if the
proposal's figures were in front of them; the entry then quotes both.

- **`<call>` (`<conversation thread or coordinator>`, `<date and time>`; `<large, medium or small>`).** `<why>`. Open to overruling; overrule with "`<the words that overrule it>`".

## 10. Worker Reports

One row for each report or verdict received, added in the turn it arrives,
with its closing line copied exactly: "Question for the person: ..." or
"Question for the person: none". A question that is not "none" gets its line
in section 8, carrying the mark, in the same turn. A report that arrives
without the line is not recorded as "none": the worker is asked for it. A
row leaves when its worker is archived and its question, if it had one, has
left section 8.

| Report | Session and branch | Received | Commit | Its closing line |
|---|---|---|---|---|
| `<R1>` | `<address>`, `<branch>` | `<date and time>` | `<commit>` | `<Question for the person: ... or none>` |

## 11. Landed Since the Person Last Wrote

One row for each landing, added when a reader or lander reports the commit
and a fetch shows it. A row leaves once the person has written after it
landed; the repository's history keeps the rest.

| When | What landed, in a line | Link |
|---|---|---|
| `<date and time>` | `<what>` | `<the commit's or pull request's address>` |

## 12. For the Conversation Thread

What a fresh conversation thread needs that no other section holds. The
conversation thread writes this section and no other, and lands it in the
turn it hands itself over; the coordinator leaves it alone. **An
instruction the person gives the conversation thread that is meant to last
is written to its proper home in the turn it is given:** a generic one is
proposed for a practice, a personal one goes to the person's individual
practice set, a project one to this repository's files (a decision about
the work to section 5). Only what has no other home yet is kept here, so a
fresh thread can start from the repository alone.

- **The person's reply preferences are declared in:** `<their individual
  practice set, by name; or "here, below", if they have none>`.
- **Addresses:** the coordinator's and the page's are in section 1, kept
  true there and read from there.
- **This section was last landed:** `<date and time>`, at commit `<commit>`.

### Where We Are

One paragraph, replaced at each quiet point and before any long turn, and
read first after a compaction: what the conversation is in the middle of,
what the thread has promised the person, and the moment it last read the
messages.

`<the paragraph>`

### Standing Instructions With No Other Home Yet

One entry for each, newest last: the instruction in a bold phrase, who said
it and when, their words quoted exactly, then where it is proposed to move.
The check refuses an entry without quoted words and a date.

- **`<instruction>` (`<name>`, `<date>`:** "`<their words>`"**).** `<the home proposed for it, and what it waits on>`.

### What the Thread Itself Had Open

What was in the thread's hands and nowhere else when it handed over: a
question it was about to put to the person, a ruling it was holding, an
answer it had not yet passed down. A question already put is in section 8
and is not repeated here.

- `<what it is>`: `<what the successor does with it>`

## 13. For the Person's Reply

What the conversation thread's reply prints besides section 8's open
questions and section 9's calls. Each line is one thing, added in the turn
it happens; `python3 tools/coordination_status.py --reply --since-rev REV`
prints the lines new since the commit the last reply was printed from.

### Suggested for the Person

Optional things nothing waits on, each with what taking it up would do.

- `<the suggestion>`: `<what taking it up does, and what it costs>`

### Machines and Spending

What runs and what it costs: each machine or long run with its price, its
limit and the words that stop it; the day's spend when it changes; a seat
past its size mark.

- `<what runs, where>`: `<price>`, limit `<limit>`; stop with "`<the words>`"
