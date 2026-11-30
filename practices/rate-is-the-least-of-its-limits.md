---
slug:        rate-is-the-least-of-its-limits
title:       A rate is the least of every limit on it, and the script names the one that binds
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Loads with verify-decomposition (adds_to), whose index line covers computing figures; a throughput can be computed in any script or note, so no path names it."
occasion:    "computing a throughput, a capacity or how busy something is"
gates:       []
index_clause: "list every limit on a rate, compute each, take the least, name which binds"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
adds_to:     verify-decomposition
added:       "2026-11-30"
approved_by: "pending review: proposed 2026-11-30 by a session Alex asked for further improvements from recent work in a dependent repo; the wording is the session's"
---
## Rule
**A throughput, a capacity or a "how busy" figure is the least of every
limit on it, each one named.** Before the figure is printed:

1. **List every resource that could bound it**: whatever is filled, used
   up, occupied or waited for per unit of work.
2. **Compute the limit each one sets**, in the same unit, and take the
   least.
3. **The script prints which one binds**, with the others beside it.

**An assumption that removes a limit is stated beside the figure**, in the
same sentence or the same table row, never only in a list of caveats.

## Detail
**The list is the work.** Storage that fills, a fixed number of devices
each used once per unit of work, a link, a queue, a person's hours: each
sets its own ceiling, and the rate is whichever ceiling is lowest. The list
lives in the registry the script reads
([registry-source-of-truth](registry-source-of-truth.md)), so adding a
resource is one entry and the script takes the least again.

**A limit nobody has computed stays on the list**, marked not yet computed.
Until it is, the figure is printed as an upper bound, the least of the
limits worked out so far, and it says which are still open.

**Each limit carries its standing.** A limit computed from a stand-in is a
stand-in, and so is the rate when that limit is the one that binds
([numbers-are-sourced](numbers-are-sourced.md)).

**What a check can read.** In a script that prints a rate, `self_check()`
asserts that the figure equals the least of its listed limits and that the
output names the binding one
([scripts-assert-properties](scripts-assert-properties.md)). Whether the
list is complete takes a person who knows the thing. No engine check is
built ([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-30-checks-for-standing-binding-limit-two-routes-and-layer-scoreboard.md)).

## Why
A rate worked out from one resource answers "how fast could this one part
go", and it reads as how fast the whole thing goes. The resource someone
computed first is the one that came to mind, which is no evidence that it
binds. And an assumption that removes a limit, once it is filed among the
caveats, has stopped being read by the time the figure is quoted.

## Story
In the days before 2026-11-30, in a dependent repo's hardware design study.
A throughput was computed from one resource, how fast storage filled, and
printed. A second resource, a fixed number of converters each used once
per unit of work, bound it 7.4 times lower. The note had written of the
assumption that set the second limit aside that "nobody has drawn" it, and
assumed it anyway. Brought as one of five lessons when Alex asked a session
what else that work should change here.

## Install
Nothing to install. A project that reports rates keeps each rate's limits
in the registry its scripts read and has the script print the binding one.
