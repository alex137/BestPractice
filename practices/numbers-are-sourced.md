---
slug:        numbers-are-sourced
title:       Every number is a choice, a sourced figure or a model's output, never an estimate
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A number can be written into any document, table or model, so no narrower glob names them; the occasion is what selects it."
occasion:    "writing a number into a document, table or model"
gates:       []
index_clause: "a number is a choice, a stored-source figure or a model output; no estimates"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-17"
approved_by: "Alex, 2026-11-17"
strength:    decided
---
## Rule
**Every number in a document is one of three kinds, and the document says
which.**

1. **A choice**: a value the team picks. The text calls it a choice.
2. **A sourced figure**: it links to its source, and a copy of that source
   is stored in the repository, so the figure can still be checked after
   the link dies. Where the page offers no file, the copy is the passage
   quoted word for word in a source note, with the URL and the date read
   ([fetch-by-hand](fetch-by-hand.md)).
3. **A computed figure**: the output of a model in the repository whose
   only inputs are choices, sourced figures and defined constants
   ([computed-numbers-in-scripts](computed-numbers-in-scripts.md)).

**Nothing is just an estimate.** A figure recalled, guessed or rounded from
general knowledge does not go in, however clearly it is labeled
([no-invented-specifics](no-invented-specifics.md)). Where a figure is
needed and has no source yet, the document names the quantity, gives no
value, and lists it as an open item.

**A registered figure carries how it is known**, in a field beside its
value: measured or simulated, counted from a published source, a stand-in,
or not known. **A figure computed from others carries the weakest standing
among its inputs.** The script works that out, never the writer, and prints
it with the figure. **A document's lead never rests on a stand-in without
saying so in the same sentence** ("Standing, in full"). **The basis a
figure was computed on travels with it** (which configuration, which count,
which span), and two figures on different bases are never compared or
reported as one quantity. **A cause is given as shown or as inferred, never
bare:** an inferred one carries that word and the one measurement that
would settle it, in the note, the plan's row and every message that passes
it on, until that measurement is stored. A cause the person will be told
explains a loss is checked before it goes.

**The document says so under its contents**, in the paragraph on where its
numbers come from ([abstract-first](abstract-first.md)).

## Detail
### Standing, in full
**A stand-in is a choice made to keep a model running**: a value picked so
the scripts above it can run before the real figure exists. It is a choice
by this rule's first kind, and it is called a stand-in wherever it appears,
never a result. It does not bring the estimate back: it lives in the
registry, and a document quotes only what a script printed from it, with
its standing attached.

**Four standings, weakest last.** *Measured or simulated* names the run
that shows it. *Counted from a published source* names the stored copy.
Neither of those two ranks below the other. Below both is *a stand-in*,
which says what it stands for, and below that *not known*, which has no
value. A figure computed from several takes the lowest standing any one of
them carries, however small that input's share of the result, and a figure
resting on one that is not known has no value either.

**The script carries it.** Standing is a field of each registry entry
([registry-source-of-truth](registry-source-of-truth.md)). The function
that combines figures returns the weakest standing along with the value,
so a script cannot print one without the other, and every table, generated
block and headline shows it beside the number, naming the inputs that
pulled it down: *"X (stand-in: rests on A and B)"*. That names the work
that would firm the figure up. The standing is a qualifier, and it travels
with the figure into every document that quotes it
([quote-discipline](quote-discipline.md)).

**The lead.** A summary, an abstract or a headline that states a figure
resting on a stand-in says so in that sentence. A note under a table does
not do it, because the sentence is what gets quoted.

**What a check can read.** Two things are mechanical, and both belong in a
project's own model audit
([scripts-assert-properties](scripts-assert-properties.md)): a registry
entry with no standing, and a generated block that prints a figure whose
computed standing is a stand-in or worse with no marker beside it. Neither
is built in the engine yet ([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-30-checks-for-standing-binding-limit-two-routes-and-layer-scoreboard.md)).
Whether a lead sentence rests on a stand-in takes a reader.

## Why
A labeled estimate still gets quoted without its label, and a decision
built on it cannot be checked. A missing figure named as missing tells the
reader exactly what work is left.

## Story
2026-11-17, a consuming project's hardware design brief. The session's
rewrite carried order-of-magnitude area and latency estimates, prices
copied from an earlier text with no stored source, and bandwidths assumed
per process, each labeled as an estimate or an illustration. Alex: "We
should also impose a rule that every number either is linked to a source
with a copy stored in the repo or the output of a computation from a model
that uses sourced numbers also into the repo. Nothing should be just an
estimate." All of them came out of the brief and were listed as figures
still to be sourced.

**2026-11-30: standing.** In a dependent repo's hardware design study, in
the days before, a headline comparison was computed by scripts from a
registry in which more than half the input figures were stand-ins or not
known. It printed as a plain number, and it moved three times in a week as
stand-ins were replaced. Every number behind it obeyed the three kinds
above, and nothing on the page said which to hold loosely. Alex asked a
session what else that work should change here, and this is one of five
lessons it brought; the wording is the session's.

**2026-12-03: one name, two bases.** In one project two notes gave what
read as the same quantity, computed over different configurations, and a
third called the thing over its limit on a count the second had already
replaced, without naming the count. One verdict was withdrawn and the note
mended to give the figure at each count; the person had by then been told
the "over" as a finding. This was first written into
[quote-discipline](quote-discipline.md), whose text is held to its
inherited source by a check, so it lives here.

**2026-12-04: a cause passed on as fact.** In the same project a worker's
note gave why a circuit failed as settled; its reader held the figures but
marked the cause "inferred, not shown", since the run had stored no trace
that would show it. Another loss had been put down to parts that "could
not write", and the reader was told to check that one claim before the
person heard it. Each cost a refused landing and a mend.

## Install
No mechanical check: whether a figure has a source cannot be read off the
text, since a sourced figure and a recalled one are the same shape. The
paragraph under a document's contents is where a reader can hold it to the
rule.
