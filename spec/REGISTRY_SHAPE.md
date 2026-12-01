---
title:         The Shape of a Design Registry
kind:          reference
status:        current
opened:        2026-11-30
closed:        null
superseded_by: null
supersedes:    []
audience:      session
summary:       The one shape a project's design registry takes — five sections and their required fields — so that a choice, an undecided input, an assumption, a statement the design must meet and a figure's owner each have one place, and the registry holds no figure of its own.
---
# The Shape of a Design Registry

**A project whose documents quote figures from models keeps one registry
file in this shape.** It is the registry
[registry-source-of-truth](../practices/registry-source-of-truth.md) asks
for, made specific for design work: what was chosen and by whom, what nobody
has decided, what the results take for granted, what the design must meet,
and which model owns each figure. A starter is at
[templates/registry/registry.json](../templates/registry/registry.json), and
[tools/registry_shape.py](../tools/registry_shape.py) checks a file against
this page.

**Contents:** [The Five Sections](#the-five-sections) ·
[Two Rules the Sections Enforce](#two-rules-the-sections-enforce) ·
[The Reader](#the-reader) · [What Is Left Open](#what-is-left-open) ·
[Where the Shape Came From](#where-the-shape-came-from)

## The Five Sections

One JSON file. It opens with `about`, a sentence saying what the file is the
one place for. Every field listed is required; `fallback` alone may be
`null`, which says no fallback exists.

| Section | Holds | Each entry carries |
|---|---|---|
| `choices` | a decision somebody made, by name | `value`, `says` (what it commits the design to, in a plain sentence), `fallback` (the choice taken if this one fails), `decided_by`, `date` |
| `inputs` | a quantity a figure reads that nobody has decided | `is` (what it is, with its unit), `says` (why it is undecided and what would retire it), `standing` (`swept` or `held`), `decided_by` (who registered it, or "nobody"), `date`, `values_from` (the script whose results hold the values swept), `read_by` (the scripts that read it) |
| `assumptions` | what the headline results take for granted | `statuses` (the words a status may take in this file), and a `list` whose entries carry `id`, `says`, `under` (the choices whose design the evidence came from), `status`, `evidence` |
| `statements` | what the design must meet, each written so a result passes or fails it | `id`, `says`, `figure` (the registered figure that measures it), `evidence` (where the result is stored, or that it has not been run) |
| `figures` | every figure a document may quote, by name | `says` (what it is, with its unit), `owner` (the one model that computes it) |

A file may hold further sections of its own (plain labels for its keys, a
parts list). The check reads the five and ignores the rest.

## Two Rules the Sections Enforce

**The registry holds no figure of its own.** A choice's `value` is what was
chosen: an option's name, or a size somebody set. A computed number is never
typed into the file. A figure's entry names its owner and stops, an
undecided input's values stay in the results of the script that sweeps
them, and a statement points at a figure. The registry cannot drift from
the models because it holds nothing they compute.

**Every figure has exactly one owning model.** `owner` is one path, a name
appears once under `figures`, and a document quotes a figure only through
its owner's output ([docs-track-models](../practices/docs-track-models.md)).
Where one model re-emits another's number, the number stays under its first
owner. A figure with two owners is two figures that will disagree.

**An assumption sits beside the design its evidence came from.** `under`
names choices in the same file. When a choice changes, every assumption
listed under it is the list of what must be shown again, and an assumption
whose evidence was gathered under an earlier choice says so in its `status`.

**A decided input moves.** An entry under `inputs` is undecided by
definition ([constants-are-risk-inputs](../practices/constants-are-risk-inputs.md)).
When a test or a named, dated decision settles it, it leaves `inputs` and
becomes a choice, with who decided and when.

## The Reader

One module reads the file, and scripts read choices through it; no script
opens the registry itself or types a choice's value. The reader's own check
compares what documents state with what the registry and the owners'
results say, and fails on a disagreement. That check belongs to the project,
since only it knows where its documents keep their figures;
the shape check reads the file's shape and that the paths it names
exist, and no more.

## What Is Left Open

- **How a document carries a figure** (a generated block, a named marker)
  is the project's own, as long as one owner writes it.
- **The words in `statuses`.** The starter carries six: `run`, `partly`,
  `model_only`, `earlier_design`, `none`, `failed`.
- **Other registries.** A registry of filings, releases or installs is a
  different registry with its own entries. This shape is for design choices
  and the figures that rest on them.

## Where the Shape Came From

Two projects had each built half. One kept a single file of choices,
assumptions and statements with no figure in it, read through one module.
The other had no single file: each model's code declared the figures it
owned and a check kept documents in step, with its undecided constants in a
table written by hand. The sections for choices, assumptions and statements
follow the first; `figures` and its one-owner rule follow the second;
`inputs` gives the hand-written table a place a script can read. Alex,
2026-11-30: "can we standardize the shape of the registry?"
