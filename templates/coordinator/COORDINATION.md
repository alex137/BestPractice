# Coordinating the Worker Sessions

This file is the handover for whichever session coordinates the workers on
this repository. The person talks with one session, the conversation thread.
The coordinator tasks the workers, lands their work and reports to the
conversation thread. The rule behind it is the practice
[coordinator-setup](https://github.com/alex137/BestPractice/blob/staging/practices/coordinator-setup.md).

Replace every `<...>` and delete this paragraph. A coordinator keeps each
section true as it works, and a successor is pointed at sections by number,
so the numbers and headings stay as they are.

## 1. Who Talks to Whom

- **The person** is `<name>`, in `<their city or time zone>`.
- **The conversation thread** is `<session address>`. It talks with the
  person and with the coordinator, and with nobody else. It sends the
  coordinator one message a turn, complete in itself. Before it tells the
  person that anything is unlanded, stranded or blocked, it checks that
  against the landing branch or the source itself.
- **The coordinator** is `<session address>`, on branch `<branch>`, started
  `<date and time>`, until the conversation thread names its successor.
- **Its predecessor** was `<session address, or "none">`, retired
  `<date and time>`, `<for its size, or the other reason>`.
- **Workers report to the coordinator,** never to the conversation thread
  and never to the person.

## 2. Workers Running Now

One row for each live worker. A row leaves when the worker's work has landed
and the session is archived.

| Session | Branch | Task, in a line | Hour ceiling | Spend ceiling | Spend read at | Started |
|---|---|---|---|---|---|---|
| `<address>` | `<branch>` | `<task>` | `<hours>` | `<amount>` | `<time>` | `<date and time>` |

## 3. Landing

- **Landing branch:** `<what python3 tools/precedent_branches.py --landing prints>`.
- **Before a landing:** `<the checks this repository runs, by command>`.
- **After a landing:** `<what is rebuilt or republished, or "nothing">`, and
  a fetch that shows the content is there.

## 4. Limits

Each is a declared choice with who set it and when. Change one here, in the
open, never in a task.

| Limit | Value | Set by, and when |
|---|---|---|
| Coordinator hands over at | 250,000 tokens of context | starter value, 2026-11-30; `<confirm or change>` |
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

## 7. Open Work, as of `<date and time>`

What is running, what is held and why, what lands next and what waits on the
person. Each item links its file under `todo/`. A successor reads this
section first.

- `<item>`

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
answer it, so "What's waiting for me?" can gather this section from every
repository into one table.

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
newest last: the call, who made it and when, why, and the words "open to
overruling". **Nothing moves from here to section 5 without the person's own
words, quoted and dated.** A "yes" to a proposal moves the call only if the
proposal's figures were in front of them; the entry then quotes both.

- **`<call>` (`<conversation thread or coordinator>`, `<date>`).** `<why>`. Open to overruling.

## 10. Worker Reports

One row for each report received, added in the turn it arrives, with the
report's closing line copied exactly: "Question for the person: ..." or
"Question for the person: none". A question that is not "none" gets its line
in section 8, carrying the mark, in the same turn. A report that arrives
without the line is not recorded as "none": the worker is asked for it. A
row leaves when its worker is archived and its question, if it had one, has
left section 8.

| Report | Session and branch | Received | Commit | Its closing line |
|---|---|---|---|---|
| `<R1>` | `<address>`, `<branch>` | `<date and time>` | `<commit>` | `<Question for the person: ... or none>` |
