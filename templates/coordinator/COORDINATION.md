# Coordinating the Worker Sessions

This file is the handover for whichever session coordinates the workers on
this repository. The person talks with one session, the conversation thread.
The coordinator hands out the work, reads the short reports that come back
and keeps this record; a reader checks each finished branch and it is landed
through one merge script. **This file is about this repository and no
other.** The rule behind it is the practice
[coordinator-setup](https://github.com/alex137/BestPractice/blob/staging/practices/coordinator-setup.md).

Replace every `<...>` and delete this paragraph. A coordinator keeps each
section true as it works, and a successor is pointed at sections by number,
so the numbers and headings stay as they are.

## 1. Who Talks to Whom

- **The person** is `<name>`, in `<their city or time zone>`.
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
  turn.
- **The coordinator** is `<session address>`, on branch `<branch>`, started
  `<date and time>`, until the conversation thread names its successor. It
  rewrites section 7 and lands this file before every stop, so a successor
  can start from the file at any moment.
- **Its predecessor** was `<session address, or "none">`, retired
  `<date and time>`, `<for its size, for a long quiet, or the other reason>`.
- **Workers and readers report to the coordinator,** never to the
  conversation thread and never to the person.

## 2. Workers Running Now

One row for each live worker, reader and lander. A row leaves when the
session's work has landed and the session is archived.

| Session | Branch | Task, in a line | Hour ceiling | Spend ceiling | Spend read at | Started | Due |
|---|---|---|---|---|---|---|---|
| `<address>` | `<branch>` | `<task>` | `<hours>` | `<amount>` | `<time>` | `<date and time>` | `<date and time>` |

## 3. Landing

- **Landing branch:** `<what python3 tools/precedent_branches.py --landing prints>`.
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
| Coordinator hands over at | 250,000 tokens of context | starter value, 2026-11-30; `<confirm or change>` |
| A coordinator quiet longer than | 60 minutes is replaced, not woken | starter value, 2026-12-01, the harness keeping a session's context ready for about an hour as of that date; `<confirm or change>` |
| Current state is at most | 120 words, in one paragraph | starter value, 2026-12-01; `<confirm or change>` |
| The digest of calls is owed when the person has been away | 4 hours | starter value, 2026-12-01; `<confirm or change>` |
| The page is refreshed | at each landing, unless the person has stopped it; one refresh cost `<what the first refresh was read to cost, or "not read yet">` | `<who, when>` |
| Paper workers at one time | 2 | starter value, 2026-11-30; `<confirm or change>` |
| A worker's report | 150 words at most | starter value, 2026-11-30; `<confirm or change>` |
| Spend ceiling, a long run | `<amount>` | `<who, when>` |
| Spend ceiling, a count or a document pass | `<amount>` | `<who, when>` |
| Spend is read | at about half the task's hour ceiling | starter value, 2026-11-30; `<confirm or change>` |
| Spend is read from | `<where this harness shows a session's running total, by command or screen>` | `<who, when>` |

**Ceilings passed,** each with the task, the ceiling, the total and why it
could not be stopped sooner: `<none yet>`.

**Spend by day.** The coordinator fills a row at each landing and sends it
up with the landing's report; the conversation thread adds its own figure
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

## 6. Limits That Are Not the Coordinator's to Lift

- **Long runs and simulations** start only on the person's quoted word in
  section 5.
- **Rented machines** start only on the person's quoted word, after they are
  told the machine's type and hourly price. The session that rents one is
  created by the conversation thread. `<the most machines, the largest size,
  the highest hourly price and the latest shutdown the person has set>`.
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

- `<question, or unlanded branch>`: `<report mark, session or branch, with the thread's link>`, since `<date>`; answer with "`<the words that answer it>`"; `<what an answer changes>`
- `<a question since answered or overtaken>`: `<thread's link>`; overtaken by `<what>`, `<date>`

**Ready to archive, on the person's word.** Threads whose work has landed
and whose questions are answered, found when the open threads were gathered
at setup or since:

- `<thread's title and link>`: `<what it did, and where that landed>`

## 9. Working Calls, Open to Overruling

Calls the conversation thread or the coordinator made to keep work moving:
a figure proposed, a default picked, a reading of what the person meant, an
instruction of theirs that could only be paraphrased. One entry for each,
newest last: the call, who made it, when to the minute, and whether it is
large, medium or small; why; the words "open to overruling"; and the exact
words that overrule it. When the person comes back after the time section 4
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
