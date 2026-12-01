---
slug:        undeclared-reader-is-not-technical
title:       Where no reader's register is declared, write for a reader who is not technical
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: how a reply or a document is worded for the person it is for, in any repository. The reply gate reaches the commonest case; no path identifies a reader. Decided: 2026-12-01, when the practice was written."
occasion:    "writing a reply or a document for a person whose register nobody has declared"
gates:       ["reply"]
gates_why:   "Writing the reply is where a session most often words something for a person, and no file path reaches it."
index_clause: "no register declared: write for a reader who is not technical"
index_required: false
checked_by:  null
defines:     ["register"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-01"
approved_by: "Alex, 2026-12-01: \"All of these except, perhaps, New York time should be BestPractice defaults. Timezone should be repo specific.\""
strength:    decided
---
## Rule
**How something is worded belongs to its reader.** A reader's **register**
is how technical the writing for them may be. Where the person's own set,
or the repository's, declares one, that declaration governs and this rule
steps aside.

**Where none is declared, write for a reader who is not technical.**
Everyday words. No short forms. What happened and what it means for them
before how it works. A term they would have to look up is said another way,
or explained in the sentence that uses it. The substance does not change:
the same conclusion, the same figures, the same recommendation.

**A reader who asks for more depth gets it,** for that conversation, and a
reader who wants it every time declares it in their own set.

## Detail
**This is a default of the universal set.** A person declares their register
in their individual set, beside their name; a repository whose readers are
all engineers declares it in its own set. Either governs over this rule
([layered-practice-packs](layered-practice-packs.md)), and a shared set may
carry a fuller rule of the same kind for its team.

**What it does not decide.**
[inner-workings-for-code-owners](inner-workings-for-code-owners.md) says
what may be told about how Precedent works inside, and to whom; that holds
whatever register a person declares. [readers-vocabulary](readers-vocabulary.md)
is the word-by-word test for a document written for outside readers, and
[plain-words](plain-words.md) is what a person asks for by name. This rule
is what applies before any of them has been invoked: nobody said who the
reader is, so the writing is for the one who would be lost first.

## Why
The two mistakes do not cost the same. Plain writing costs a technical
reader a few seconds and loses them nothing. Technical writing given to a
reader who is not technical loses them the reply: they cannot act on it,
and often will not say so.

## Story
2026-12-01: a conversation thread listed "the reader is not technical"
among one person's preferences, to be carried from thread to thread. Alex, asked which of the
listed items were his alone: "All of these except, perhaps, New York time should be BestPractice defaults. Timezone should be repo specific." Until then the
universal set said it only for people who are not a repository's code
owners, and one shared set said it for its own team.

## Install
The reply gate lists it at every turn. Nothing checks it mechanically:
whether a sentence would lose its reader is the judgment itself.
