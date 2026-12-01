---
slug:        outside-code-needs-a-word
title:       Code from outside runs unasked only when it is a well-known tool from its official source
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session about to download, install or run something it did not write, in any repository. The occasion index is the channel. Decided: 2026-12-01, when the practice was written."
occasion:    "about to download, install or run code from outside the repository, or to rent a machine"
gates:       []
index_clause: "well-known open-source tool, official source: go; anything else, ask first"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-01"
approved_by: "Alex, 2026-12-01: \"All of these except, perhaps, New York time should be BestPractice defaults. Timezone should be repo specific.\""
strength:    decided
---
## Rule
**Code from outside is downloaded and run without asking only when it is a
well-known open-source tool, taken from its official source.** That means
the project's own site or repository, or the standard package index for
the language.

**Anything else waits for the person's word first:**

- **anything obscure**: a package, script or binary few people use, a
  personal fork, a copy from somewhere other than the project's own home;
- **anything that wants a credential** to be fetched, installed or run;
- **any rented machine**, whatever is to run on it.

Ask in one line: what it is, where it comes from, why the work needs it and
what it could reach. Do what the answer does not touch meanwhile.

## Detail
**This is a default of the universal set.** A person's or a repository's
own set may name tools, sources or accounts that need no asking, and that
declaration governs there.

**Well-known is a judgment, and doubt is an answer.** A compiler, a
language's standard tools, a library thousands of projects depend on: yes.
Something found in a search an hour ago that the session could not
describe without reading its page: ask. A tool the repository's own files
already declare as a dependency is the repository's choice and needs no
new word.

**A credential is asked for by the harness's own secure means,** never
pasted or printed ([reach-or-ask](reach-or-ask.md)). **A rented machine**
has rules of its own once the person has said yes: its limits are read from
the provider and written down before it starts, and the account is read
again after ([coordinator-setup](coordinator-setup.md)).

## Why
Code that runs in a session runs with everything the session can reach: the
repository, the credentials in its environment, the person's name on what
it pushes. A widely used tool from its own home has many eyes on it. An
obscure one has the session's, for the minute it took to find.

## Story
2026-12-01: a conversation thread had been carrying "no outside code beyond
well-known tools without his word" as one person's preference, beside a
rented machine's limits. Alex, asked which of those were his alone:
"All of these except, perhaps, New York time should be BestPractice defaults. Timezone should be repo specific."

## Install
Nothing checks it mechanically. The occasion index carries the trigger, so
the line reaches every repository with its next catalogue refresh.
