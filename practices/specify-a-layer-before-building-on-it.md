---
slug:        specify-a-layer-before-building-on-it
title:       In layered work, a layer is specified before anything is computed on top of it
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Loads with numbers-are-sourced (adds_to), whose index line covers writing a number into a document, table or model; that is the moment a figure for a higher layer is about to be made, and no path names it."
occasion:    "counting, sizing or comparing something built from units that are still being specified"
gates:       []
index_clause: "specify the lower layer first; park the work above it, never delete it"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
adds_to:     numbers-are-sourced
added:       "2026-11-30"
approved_by: "Alex, in a dependent repo in the days before 2026-11-30: \"let's stop doing calculations on anything larger than a board until we've really nailed the cost and performance of a board\"; the general rule's wording is a session's, proposed 2026-11-30 at his request for improvements from that work, and pending his review"
---
## Rule
**In layered work, a layer is specified before anything is computed on top
of it.**

1. **"Specified" is a short written list**: the statements the lower layer
   must be able to make with no stand-in behind them. The person accepts
   the list as the meaning of the word.
2. **A scoreboard generated from the registry reports how many of them can
   be made today**, and for each that cannot, what is missing.
3. **No count, sizing or comparison is made on a higher layer until every
   statement can be made.**
4. **Work already done above is parked, never deleted**: kept, marked as
   resting on a layer not yet specified, and out of every headline.

## Detail
**The list is a handful of sentences a reader would want to rely on**: what
one unit costs, what it does, what it draws. Each is tied to the registry
figures it needs. A statement can be made when every one of those figures
is measured, simulated or counted from a published source, and cannot
while any is a stand-in or not known
([numbers-are-sourced](numbers-are-sourced.md), "Standing, in full").

**The person accepts the list before it is used.** What "specified" means
is their call, and a session that draws the line itself has only moved the
argument. Changing the list later is the same kind of decision, dated.

**The scoreboard is generated, never typed**
([computed-numbers-in-scripts](computed-numbers-in-scripts.md)). It reads
the standing of each figure behind each statement and prints "N of M can be
made", with the figures holding back each of the rest. It is the same view
as a parts list, one level up
([one-parts-list](one-parts-list.md)), and it is what answers "can we go
up a layer yet".

**Parked means findable and quiet.** The scripts and notes for the higher
layer stay in the repository, each marked with the layer it waits on, out
of the build's headline outputs and out of any lead. When the scoreboard
is full they are rerun, never read back as they were.

**What a check can read.** The project's build refuses to print a
higher-layer figure while the lower layer's scoreboard is short of full.
That is the project's own build step; no engine check is built
([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-30-checks-for-standing-binding-limit-two-routes-and-layer-scoreboard.md)).

## Why
A figure for ten thousand units is the figure for one unit multiplied, so
it is exactly as well known as that one figure and looks far more
important. While the unit is still moving, every count, sizing and
comparison above it has to be redone each time it moves, and in between
each of them is quoted as if it had settled.

## Story
In the days before 2026-11-30, in a dependent repo's hardware design study.
Calculations had gone on above the level of a board while the board's own
cost and performance still rested partly on stand-ins. Alex: "let's stop doing
calculations on anything larger than a board until we've really nailed the
cost and performance of a board... Until we have board performance and
cost really specified, it is hard to have reliable data about stuff that
uses these boards." Brought here as one of five lessons when he asked a
session what else that work should change.

## Install
Nothing to install. A project that works in layers writes the lower
layer's statements into its registry, has its build generate the
scoreboard from them, and marks the work above as parked until it is full.
