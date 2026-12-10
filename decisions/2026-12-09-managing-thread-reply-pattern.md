---
date:        2026-12-09
question: |
  The two_am conversation thread proposed a second reply pattern for a
  session that manages other threads, plus changes to the reply checks and
  to what reaches such a session, eight parts in all
  (coordination/managing-thread-reply-pattern-proposal.md in two_am, main,
  commit e796c9935). Which parts does Precedent adopt, amend or refuse?
decision: |
  Five adopted, three amended (1, 5 and 7), none refused. The pattern binds
  the conversation thread coordinator-setup already defines, declared by
  the `Role: conversation` line its opening prompt already carries.
alternatives: ["A new 'manager' role beside 'conversation'", "A separate committed file for the four sections, apart from the handover file", "Rename Your next steps to Waiting on you for every role", "Require Waiting on you and Suggested for you as headed sections in every reply"]
decided_by:  Alex, relayed word for word by the two_am conversation thread ("Yes on your picks and the fixes to BestPractice"); each part's reading below is this change's
strength:    assented
---

# Reply pattern for a thread that manages other threads

Between two of Alex's messages about 70 minutes apart, a conversation
thread managing a coordinator, readers and renters of rented machines
printed 18 replies, and he found them unreadable. The proposal traced each
complaint to a cause. Here is what each of its eight parts became.

## 1. A second reply pattern, four sections, from one file: amended

**Adopted:** a conversation thread replies in four `## ` sections, in
order: Waiting on you (required, "Nothing." when empty), Suggested for you,
Decided for you (each with the words that reverse it), Machines and
spending. The reply check enforces the order and the required first
section, and holds each Waiting on you line to what yes and no do and the
pick.

**Amended, the role:** the proposal's "manager" is the conversation thread
coordinator-setup already defines, and its opening prompt already starts
`Role: conversation`. A new role name would have split one seat in two.
The reply check reads that line from the transcript with
`precedent_role.declared`, which a person typing in does not undo. The
practice loader still gives the thread every practice.

**Amended, the file:** the handover file is the one file the thread keeps
(registry-source-of-truth: one record, documents derive). Section 8 gives
Waiting on you, section 9 Decided for you, and a new section 13 holds
Suggested for the Person and Machines and Spending.
`coordination_status.py --reply --since-rev REV` prints the four. Waiting
on you is restated in full every time, because an open question is
restated until it is answered (the-boildown, item 1). The other three print
only the lines new since the last reply.

**Amended, an answer first:** when the person asks something, the answer
comes before the sections. "This shape and no other" would have stopped
the thread from answering them.

## 2. No landing summary, no What's blocking, no archive line: adopted

The Boildown's requirements step aside for this role (`roles_exempt` in
reply_check.json), and so do the first-line, archive, hold and repeat
checks. The gate prints only the rules that bind the role.

## 3. Size lines dropped when unknown: adopted

The two size lines are no longer required in a reply that relays a
landing, and a size line reading "unknown" is refused.
`coordination_status.py --size unknown` now prints a line in parentheses,
for the thread only, and still exits 1. The thread still reads both sizes,
and "hand over now" is still acted on in that turn. Spend stays required
in a landing relay.

## 4. What's blocking only when something is stopped: adopted

A "What's blocking" line that names only running work is refused, and
running work goes on "What's running", which the hold check accepts in its
place. That keeps Morgan's 2026-10-30 rule that a held session says what
runs, where, and when it next acts.

## 5. Waiting on you and Suggested for you required for every role: amended

**Adopted for every role:** a question put to the person ("Should I ...?",
"Do you want ...?") outside the closing section is refused. Item 5 of the
Boildown is renamed Suggested for you.

**Amended:** for most sessions the two are not required headed sections.
Item 1 keeps its name, Your next steps, which Morgan chose on 2026-09-15
(strength: decided), and the checks accept Waiting on you as the same item.
Renaming it everywhere would overturn his decision without his word, and
add two sections to replies that already have a place for asks. The
required sections bind the conversation thread, where the complaint was.

## 6. A number with a unit is not a counted set: adopted

A count written in digits before a unit noun ("6 points"), or after a
currency sign, is read as a measure. "34 cases" was already passed, since
counts over twelve are read as statistics. "Three points" in words is
still a set.

## 7. Silence allowed: amended

The product refuses an empty turn, which was recorded on 2026-10-06. The
shortest accepted reply was already a single line in parentheses, so the
pattern names it: "(Nothing for you.)". A wake may still get a short note
of up to three lines with no sections.

## 8. Workers report to files; a manager messaged for five things only: adopted

The coordinator sends the thread one line, a message's id or a commit, only
for something reserved for the person, a refusal, a run ready to start, a
machine past its limit, or the landing branch moving. Findings,
corrections, results and a quiet worker go into the files and the page,
and reach the person at their next turn. Workers already report to the
coordinator, not the thread, and that is unchanged.

## What is not known

Whether two_am's thread opens with `Role: conversation` was not checked.
Without that line the thread gets the ordinary reply rules. How much of a
coordinator's token use is messages was not measured, by the proposal or
here.
