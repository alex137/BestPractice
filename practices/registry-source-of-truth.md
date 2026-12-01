---
slug:        registry-source-of-truth
title:       State lives in one machine-readable registry; documents derive
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Genuinely unroutable — see spec/LOADER.md. A registry is recognised by what it is for, and this repo's are .json, .py and .md alike. Decided: phase 4 routing pass."
occasion:    "tracking state several documents must agree on"
gates:       []
index_clause: "state lives in one machine-readable registry; documents derive"
checked_by:  null
ships:       ["tools/registry_shape.py", "templates/registry/registry.json"]
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork); extended 2026-10-12, Alex
  (strength: decided): a fix that needs a second list of what a tool
  already lists is the warning sign -- \"yes, add it to this PR\"; extended
  2026-11-30, Alex (strength: assented): the one shape of a design
  registry -- \"Yes, write the coordinator setup and registry shape into
  BestPractice\""
source_practice_number: 7
---
## Rule
Any status that scripts or sessions make decisions on (what's
released, what's pending, what version is installed) lives in exactly one
machine-readable registry. Human-readable documents restate it; they never
own it. When registry and document disagree, the registry wins — and an audit
([convention-to-audit](convention-to-audit.md)) detects the disagreement.

**A fix that needs a second list of things some tool already lists is the
warning sign.** Stop, and find where that tool's own list is already read;
read it there too, and register nothing twice.

**A registry of design choices takes one shape:** the choices, the undecided
inputs, the assumptions, the statements the design must meet and each
figure's one owning model, with no figure of its own.
[spec/REGISTRY_SHAPE.md](https://github.com/alex137/BestPractice/blob/staging/spec/REGISTRY_SHAPE.md)
names the fields, and `python3 tools/registry_shape.py FILE` checks them.

## Detail

## Why
Duplicated state always diverges.

## Story
The worst version: a document header said one thing, the registry said
another, and a builder trusted the registry while humans trusted the header.
The fix was not "be careful" — it was declaring the registry the single
source of truth and auditing drift. Corollary: **baseline snapshots** —
record a content hash when state is declared (released, synced, approved),
and the audit flags any later change to content whose status claims it is
frozen.

**2026-10-12: the second list nearly built.** A rendered page kept going
stale because the commit-time rebuild never touched it. The first fix
proposed listing every render in the generated-files registry and labelling
each one, which would have spread into every consuming repository. The
renderer already listed its pages, and the same rebuild step already read
another tool's own list for the generated blocks inside documents; the
registry's own notes said so. The fix that landed reads the renderer's list. (A second cause surfaced while it was checked: two clones spelled the repository's address differently, so each machine's render differed from the other's.)
Asked why the better way was missed: the design started from the registry
the rebuild reads and asked how to fit the page into it, never whether
that step already handled a kind with a list of its own.

**2026-11-30: two registries, two shapes.** Two projects had each built a
registry for design work, and neither could be checked by the other's
tools. One had a single file of choices, assumptions and statements; the
other had figures owned in code and its undecided constants in a table
written by hand. Alex asked whether the shape could be one, and the spec
above keeps what each had right.

## Install
`process/manifest.json` (see [INSTALL.md](https://github.com/alex137/BestPractice/blob/staging/INSTALL.md)) is itself
a registry of this kind, with baseline hashes checked by
[tools/practice_audit.py](https://github.com/alex137/BestPractice/blob/staging/tools/practice_audit.py). Build your own registries
the same shape: entries + status + hash, one owner, one audit.

**The design registry's five sections, in one file.** The choices made,
each with its value, what it says, its fallback, who decided and when; the
inputs nobody has decided, each with the script that sweeps it; the
assumptions, each listed under the choices its evidence came from; the
statements the design must meet, each pointing at the figure that measures
it; and every figure a document may quote, with its one owning model.

**A design registry starts from the starter file.** Copy
[templates/registry/registry.json](https://github.com/alex137/BestPractice/blob/staging/templates/registry/registry.json)
to where the project's models live, replace its examples, and run
`python3 tools/registry_shape.py` on it before each push; both files arrive
with this practice. Write the one module that reads it, and have every
script take its choices from that module.

**A project that already has a registry of another shape changes this much,
and migrates when it next touches the file, not before:**

- **One file of choices, with figures quoted through named markers and no
  list of owners.** Add `figures`, one entry for each figure a document
  quotes, naming the single script that computes it. Give every choice a
  `fallback`, written `null` where there is none, and every statement an
  `id` and the figure that measures it. Sections of its own stay.
- **No single file: each model declares the figures it owns in code, and
  undecided constants sit in a hand-written table.** Keep the declarations;
  generate `figures` from them so the owner is still written once. Move each
  row of the table into `inputs`, with the script that sweeps it, and each
  decision recorded only in prose into `choices`, with who decided and
  when. The table becomes a view generated from the file.
