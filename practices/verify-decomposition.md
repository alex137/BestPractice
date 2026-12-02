---
slug:        verify-decomposition
title:       Verify the decomposition, not the total — and never encode an impossibility
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Fires on a computed total being reported, wherever that happens. Decided: phase 4 routing pass."
occasion:    "computing, quoting or tabulating figures"
gates:       []
index_clause: "check the parts, not the total; never assert an impossibility"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork)"
source_practice_number: 42
---
## Rule
**Trust a model for how it is built, not for whether its answer looks
reasonable.** The tell is a headline number that survived several passes
without anyone re-deriving the *parts*: ask what each term physically pays
for, and whether anything is charged twice or not at all.

1. **Assert on the decomposition.** Check that each term is *present* and
   behaves correctly — a term non-zero whenever the two things it bridges
   differ, one path longer than another, a cost zero below a threshold and
   rising past it. Checks on the
   total pass while the parts are wrong.
2. **Derive it a second time, independently, and commit that derivation as
   a harness**: hand arithmetic where a closed form exists, a separately
   written integration where it does not. Only this catches cancelling
   errors, so it is the reliable one of the two.

**Where the registry already reaches one quantity by two routes, the script
computes both and prints their ratio** ("Two routes, in full"). Past a
tolerance stated beside the comparison, it fails or prints the disagreement
beside both figures. A result that overturns one route says nothing about
the other until that one is recomputed.

**A negative conclusion carries its sensitivity.** Before writing that
something cannot be done, vary the inputs that would relieve it and report
the boundary: *"blocked here, available there."* **Never encode an
impossibility as an assertion until you have done that**; it locks the
error in as an invariant. Both failure modes, with their examples, are
under Detail, *The two failure modes in full*.

## Detail
Each heading below that ends "in full" gives that part of the Rule in full. The Rule names each one where it needs it.

### The two failure modes in full
**The practice.** A model earns trust through how it is built, not through whether
its answer looks reasonable. Two failure modes exploit the gap, and both are
invisible to the checks people usually run.

The tell is a headline number that survived several passes without anyone
re-deriving the *parts*. Ask what each term physically pays for, and whether
anything is charged twice or not at all: a shared budget spent by two consumers,
work computed over the wrong path length, an actor whose own cost was never
booked because the analysis was framed around the other actor.

**Two things fix it, and only the second is reliable:**

1. **Assert on the decomposition.** Write checks that each term is *present* and
   behaves correctly — this quantity must be non-zero whenever those two differ,
   that path must exceed this one, this cost must be zero below a threshold and
   rise past it. Checks on the total pass happily while the parts are wrong.
2. **Derive it a second time, independently, and keep that derivation.** Hand
   arithmetic where a closed form exists; a separately written integration where
   it does not. Cancelling errors are exactly the class that only a second,
   differently-structured derivation catches. Commit it as a harness rather than
   discarding it — the errors it catches recur, and a review that lives in
   someone's scratch directory protects nothing.

The tell is a negative conclusion stated without a sensitivity beside it. Before
writing that something cannot be done, vary the inputs that would relieve it and
report the boundary instead: the conclusion is nearly always *"blocked here,
available there,"* which is far more useful than a flat no.

**Never encode an impossibility as an assertion until you have done that.** A
check that asserts a negative locks the error in as an invariant and defends it
against the next person who suspects otherwise — converting a soft mistake into
a hard one, and putting the burden of proof on whoever is right.

### Two routes, in full
**Two routes exist whenever the registry holds a total and also the pieces
that multiply out to it**: a power, and an energy per operation times a
rate; a cost, and a unit price times a count; a time, and a length over a
speed. Nobody has to decide to derive anything a second time. The second
derivation is already there, and the only step missing is the
multiplication.

- **The script that owns either figure computes the other route** and
  prints both, with their ratio, in the same output.
- **The tolerance is a registered choice**, stated beside the comparison
  ([numbers-are-sourced](numbers-are-sourced.md)), never a threshold typed
  into the script.
- **Past it, the script fails.** Where the work has to go on while the two
  are reconciled, it prints the disagreement beside both figures wherever
  either is printed, and neither is quoted alone.
- **Both routes are put on one basis before they are divided**
  ([scripts-assert-properties](scripts-assert-properties.md)).
- **A new result that overturns one route leaves the other where it was.**
  Say which one fell and that the other is being recomputed, and nothing
  about how that will come out
  ([diagnosis-is-measured](diagnosis-is-measured.md)).

**What a check can read.** A project declares, in its registry, each pair
of routes to one quantity, and its model audit refuses a declared pair that
no script compares. The engine cannot know which quantities have two
routes, and no such check is built
([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-30-checks-for-standing-binding-limit-two-routes-and-layer-scoreboard.md)).

## Why
**(a) A plausible total can hide errors that cancel.** If one term is omitted and
another is over-counted, the sum can land in exactly the range you expected, and
every downstream figure will look sane. Re-running the model does not help: it
reproduces its own assumptions faithfully, including the wrong ones. Nor does
tightening the tolerance on the output — the output was never the problem.

**(b) A negative result is often a parameterisation, not a property.** A model
answers the question its constants encode. If the levers that would relieve a
constraint are hard-wired to baseline values, the model can only ever report the
blocked case — and prose then promotes one parameterisation into a law of
nature. *"X is impossible"* becomes the finding when the truth was *"X is
impossible with these particular settings."*

**(c) The rule runs in both directions.** A *favorable* lever gets the same
treatment: when an analysis identifies "the cheap relief," the lever is not
characterized until it is swept to saturation, reversal, or a change of
binding constraint, with its costs charged at each point. An analysis that
stops at the first comfortable value silently promotes that value into a
settled operating point — the inquiry was framed as a feasibility question
(*"does it close?"*), so *"it closes"* terminated it, and nobody returned to
ask the design question (*"where should it sit?"*). The tell on this side: a
tuning constant wearing a settled-sounding name — *doctrine*, *baseline*,
*standard* — with no recorded decision behind it. Such a constant is an
assumption in uniform: nobody re-opens it, because the name says someone
already decided, and nobody did.

## Story
No dated incident was recorded. The rule names two failure modes, and both
are written from the same observation: **they are invisible to the checks
people actually run.**

**(a) A plausible total can hide errors that cancel.** Omit one term,
over-count another, and the sum lands in exactly the range you expected --
after which every downstream figure looks sane. Re-running the model does
not help, because it reproduces its own assumptions faithfully, including
the wrong ones. Tightening the tolerance on the output does not help either;
the output was never the problem.

**(b) A negative result is often a parameterisation, not a property.** A
model answers the question its constants encode. If the levers that would
relieve a constraint are hard-wired to baseline values, the model can only
ever report the blocked case -- and prose then promotes one parameterisation
into a law of nature. *"X is impossible"* becomes the finding when the truth
was *"X is impossible with these particular settings."*

The tell follows from both: a headline number that survived several passes
without anyone re-deriving the parts. Trust comes from how a model is built,
not from whether its answer looks reasonable.

**The favorable side.** A geometry setting labeled as settled was
picked in passing — a physical floor times a round margin — while the thread's
attention was on a pass/fail verdict. It sat unexamined while carrying a
double-digit-percent improvement, and when a reader's question finally forced
the sweep, a same-day audit found a second identically-shaped constant on the
same governing constraint, un-swept and worth a comparable gain. Only the
unfavorable levers had ever been varied, because this practice's pressure
previously ran one way. Removing that whole class is
[constants-are-risk-inputs](constants-are-risk-inputs.md).

**2026-10-31: the Rule cut to what a session must do, and the rest moved to Detail whole.** Reviewing the longest quarter of each repository's Rules that day, a session found this one at 329 words, carrying reasons, measurements or quotes beside what a session must do; it now holds 203 (both counted with `wc -w` over the Rule section). Morgan, after the four cuts of 2026-10-30: Morgan asked for the longest Rules to be reviewed and shortened this way, and approved it (strength: assented); his words are in [todo-2026-10-30-very-deep-check-findings](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-30-very-deep-check-findings.md). Every Rule paragraph that changed moved word for word into Detail, under the headings ending "in full" that the Rule names; nothing was deleted ([reduction-pass](reduction-pass.md)).

**2026-11-30: two routes nobody multiplied out.** In a dependent repo's
hardware design study, in the days before, a board's power had been derived
one way and the energy of one operation another. The two disagreed by
nearly four times, for days, because no script multiplied one out and set
it beside the other. When a later run overturned one of them, a session
announced that the other was overturned too, and it was not. Brought as one
of five lessons when Alex asked a session what else that work should change
here; the wording is the session's.

## Install
**Related:** [check-source-architecture](check-source-architecture.md) (an option you invented is not a baseline) is the same
family one level up — there the *framing* is unexamined rather than the terms.
