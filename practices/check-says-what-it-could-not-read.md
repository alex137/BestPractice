---
slug:        check-says-what-it-could-not-read
title:       A check never returns a number, or a pass, it cannot stand behind
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session writing or reviewing a check that counts or compares, in any repository and any language. The occasion index is the channel. Decided: 2026-12-02, when the practice was proposed."
occasion:    "writing, running or reviewing a gate, audit, cache or heavy solve"
gates:       []
index_clause: "could not count is an answer; say what it skipped; no pass over unread rows"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-02"
approved_by: "pending review"
---
## Rule
**A check that counts returns the count, or says it could not count. It
never returns a number it cannot stand behind.** Where an input's form
defeats the counter, the check reports "could not count" for that entry and
why, and that is a result a reader can act on.

**A check that skips what it cannot read says how many it skipped,** and
its closing line claims only what it read. "Every row is on the list",
printed over rows the check never opened, is a false pass.

**Each form known to be miscounted gets a test,** so the next change to the
counter cannot bring the miscount back quietly.

## Detail
This is about checks whose answer is a number or a pass over a set: a
counter compared with a recorded count, an audit that walks rows, a gate
that matches entries against a list. It does not ask a check to read
everything. A check may skip an entry it has no way to judge; what it may
not do is let the skip look like a count of zero or like a pass.

It sits beside [review-against-a-contract](review-against-a-contract.md),
which covers code that decides what not to do. The one-line contract here:
*a number or a pass is printed only for what was read.*

## Why
A wrong count looks exactly like a right one. A counter that undercounts
raises false alarms where the record is right, and stays silent where the
record is stale by the same amount. A pass line over unread rows is worse,
because people stop looking where a check says it has looked.

## Story
**2026-12-02, a check that counts definitions in drafts.** Its first reader
found three undercounts: two definitions on one line counted as one, a
definition split across lines counted as none, and an indented or
blockquoted one counted as none. The ruling sent it back with one
instruction for all three: fix the form, or have the check report "could
not count" for that entry and never a number, with a test for each.

**2026-12-01, a check that matched each report's question to an open
list.** It looked for a mark in the first cell of each row and skipped a
row that had none. No row carried one. Its closing line, "every recorded
report's question is on the list", was printed all day over rows it had
never read. It showed itself only when a report happened to contain text
the check took for a mark.

## Install
Nothing checks it mechanically. The occasion index carries the trigger, so
the line reaches every repository with its next catalogue refresh.
