---
slug:        conclusion-reaches-the-deliverable
title:       A conclusion that affects a decision is in the document the decision-maker reads
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "No locus. The conclusion is reached in a reply, and the document it belongs in can be any file a decision-maker reads, sharing no path with whatever the session had open. Reached through the occasion index and the reply gate. Decided: 2026-12-09, when the practice landed."
occasion:    "replying with a new conclusion that affects a project decision"
gates:       ["reply"]
gates_why:   "The reply is where a session states the conclusion, and stating it there is what makes the work feel finished while the document still says the old thing."
index_clause: "open the document the decider reads: conclusion, support, limits are in it"
index_required: false
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-09"
approved_by: "Alex"
source_practice_number: null
---
## Rule
Before replying with a new conclusion that affects a project decision, **open
the deliverable the decision-maker will read.** Check that the reader can
find the conclusion, what supports it, and where the evidence runs out.
If anything is missing, update the source and check the version the reader
will see. For a generated report, regenerate it and inspect the relevant
section.

## Detail
**How it sits beside its neighbors.** [repo-is-memory](repo-is-memory.md)
says knowledge and work go into committed files;
[findings-return-through-repo](findings-return-through-repo.md) says a
finding another session needs is committed. Both are met by a commit
anywhere in the repository. This rule names the one place that counts for a
decision: the document the person deciding will open.

**Why it has no check.** Whether a reply carries a new conclusion, whether
that conclusion affects a decision, and which document the decision-maker
reads are each a reading of meaning. No pattern over a reply's text
separates a conclusion from a status line, and a check that guessed would
fire on ordinary replies.

## Why
A conclusion said in chat feels delivered. The person deciding reads the
report, not the thread, and a report that still says the old thing decides
the question the old way.

## Story
**2026-12-09: the report was not being updated.** Alex was writing a report
with a session and noticed that the session was not updating it as the work
went on. The rule was written that day as a paragraph of
[repo-is-memory](repo-is-memory.md)'s Rule, which is loaded into every
session; it took that Rule from 150 words to 211. A review the same day
proposed giving it a practice of its own, loaded at the reply, and Alex
agreed: "Your picks." (strength: assented).

## Install
Nothing to wire. The occasion index and the reply gate reach it.
