---
title:         Coordination reports as files, a pinned conversation thread, and a page that asks only what is asked
kind:          proposal
status:        accepted
opened:        2026-12-04
closed:        null
superseded_by: null
supersedes:    []
audience:      contributor
summary:       "Three changes to the coordinator arrangement, decided together on 2026-12-04: workers and the coordinator write their reports as files in the repository instead of relaying them through the conversation thread; the conversation thread stays one pinned thread that compacts in place and keeps a short note; the page of what needs the person shows only questions still asked. The page, the message tool and the rules are done; the trial runs are under Steps."
---

# Coordination reports as files, a pinned conversation thread, and a page that asks only what is asked

## Abstract

The coordinator arrangement ([coordinator-setup](../practices/coordinator-setup.md))
relays every report twice on its way to the person: worker to coordinator,
coordinator to conversation thread, thread to person. Each relay to the
conversation thread is a turn charged for everything that thread holds, and
the practice's own Story records that as the thread's largest cost. The
person's page had also grown past reading.

Alex, 2026-12-04, decided: "Yes on all three plans. worker threads comms
directory, conversation threads staying pinned with handoffs, and
improvements to the need you note."

This plan is those three changes, the ways they lean on each other, and
the order they are built in.

## Contents

- [What changes](#what-changes)
- [How each change helps the others](#how-each-change-helps-the-others)
- [Open design choices](#open-design-choices)
- [Decisions](#decisions)
- [Steps](#steps)

## What changes

**1. Reports are files.** A worker's report, a reader's verdict, a
coordinator's ruling and the person's answer are each one file in a
messages directory, on a branch of its own so a report is visible before
its work lands. One file per message, new files only, so sessions of
several people never edit the same file
([shared-index-is-a-directory](../practices/shared-index-is-a-directory.md)).
Each file opens with a short fixed header: who wrote it, the task, who it
is for, a status word (landed, blocked, finding, question, answer), what
it spent, and one line on what slowed the work down. Views are generated
from the directory, never kept by hand.

**2. The conversation thread stays pinned.** It no longer hands itself
over to a successor at a size mark. It compacts in place, at a mark the
person sets, and keeps a short note of what only it holds: what the
conversation is in the middle of and what the thread has promised. The
note is replaced at each quiet point, because a compaction can arrive
with no warning, and is the first thing read after one. The thread reads
the messages directory when the person writes; a small fresh session
rebuilds the page each hour; a worker that is blocked tells the
coordinator, and only what needs a person reaches that person's thread.
The person declares quiet hours, in which nothing is written into the
thread and the morning's first reply is one digest.

**3. The page asks only what is still asked.** Done in step 1: the page
shows each open line as it stands now, offers answering words only while
a question is still asked, and counts closed lines without showing them.

## How each change helps the others

- With a status word on every file, the page is a filter over the
  directory. No list is kept by hand, so no closed line can linger on it.
- The thread reads only what is new, so it holds less, its note is
  shorter, and a compaction has less to lose.
- The page already says what is open for the person, so the thread's note
  carries only what the page cannot.
- The coordinator's handover file keeps only work in hand, so the seat is
  cheaper to run and to replace.
- The person's answers, as files, close their questions on the page and
  reach workers without a relay.

## Open design choices

These are settled in the step that builds them, each as a declared value
with who set it and when
([constants-are-risk-inputs](../practices/constants-are-risk-inputs.md)).

- The name of the messages branch and directory, and the month folders
  old messages move to.
- The compaction mark for the conversation thread, and whether the
  product lets a session set it for itself or only the person can.
- The hour's interval for the page session, and the quiet hours.
- What the coordinator's handover file still holds once reports are files.

## Decisions

- **The conversation thread compacts at 400,000 tokens.** Alex, 2026-12-04:
  "yes 400,000". Decided.
- **The page is rebuilt each hour.** Alex, 2026-12-04: "hourly seems
  good." Assented.
- **No quiet hours.** Alex asked, 2026-12-04, what they add once the page
  is good; the session's answer was almost nothing, and its pick was to
  leave them out. His next message: "Let's design for getting things done
  faster." A working call of the session's on that direction, open to
  overruling with "keep quiet hours".
- **A small run or a rented machine starts without the person.** Alex,
  2026-12-04: "yes, rented machine should start without me." Decided. The
  figure, $25 a run, was the session's proposal in the question he
  answered.
- **This repository runs it first, then one that runs a coordinator
  today.** Alex asked, 2026-12-04, why not this one. A working call of the
  session's on the same direction, open to overruling with "two_am first":
  a few days here to find faults where the tools live, then a week there
  to measure the saving.

## Steps

Done:

- [x] The page shows only what is still asked, with a test, the practice
  text and its Story (2026-12-04).
- [x] The message file's format, a tool that writes one and a tool that
  lists what is new for a named reader since a given moment, with tests
  (2026-12-04, [tools/coordination_messages.py](../tools/coordination_messages.py)).
- [x] The person's answers as message files, quoted and dated, closing
  the question they name (2026-12-04, the same tool).
- [x] The page reads the open questions and the news from the messages,
  and cannot show answering words for an answered question (2026-12-04).
- [x] The day's spend summed from the messages by a tool, saying how many
  gave no amount (2026-12-04).
- [x] The practice and the starter files rewritten so that messages take
  the place of the relays for a pinned conversation thread: the note, the
  size it is compacted at, reading on the person's turn, the blocked route
  through the coordinator, and the hourly page session's prompt
  (2026-12-04). The relay's rules stay beside it for a repository that has
  not moved.

Waiting, each on what it names:

- [ ] A weekly read of the "what slowed this down" lines, as a prompt in
  the starter files
  (needs: test -- there are no such lines to read until a repository has run on the format for a week)
- [ ] One repository runs the new arrangement for a week, with the
  thread's spend recorded beside the earlier figures, before a second
  repository moves
  (needs: external -- "Set up a coordinator" said in this repository by Alex, then a week of its use)
