---
slug:        entry-store-ships-with-the-engine
title:       Records several threads add to use the engine's one store, on a side branch or in the tree, and no repository designs its own format
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session about to create a build's records, a cache or any other store of entries, wherever the repository keeps it. It shares the occasion of shared-index-is-a-directory, which is the same moment. Decided: 2026-12-02, when the practice was proposed."
occasion:    "creating, adding to, or merging a file several threads add entries to (index, registry, log, build graph, cache)"
gates:       []
index_clause: "true on any branch: the result cache; merges with the work: split, same layout"
checked_by:  null
defines:     ["entry store"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-02"
approved_by: "pending review. The direction is Alex's, 2026-12-02 (strength: decided, as a direction): \"The easiest would be that installing best practice also installs the cache.\" This text and the engine work it asks for are a proposal. Alex, 2026-12-02, in the session that revised it: \"Yes\" to one store kept in two places, the shipped result cache and the same engine and layout in the working tree."
---
## Rule
**Records several threads add to go in the engine's one store, never in a
format a repository designs.** One question picks where it keeps them:
**is the record true on any branch, or does it belong to one branch's
version of the work?**

- **True on any branch** -- a result keyed by a hash of the code that made
  it: the result cache the engine already ships
  ([shared-result-cache](shared-result-cache.md)), on a branch of its own
  that never merges, which every thread reads and adds to.
- **Belongs to the work** -- a build's steps, a ledger, what has settled: in
  the working tree, one file per entry named by its key, and a view built
  from the entries ([shared-index-is-a-directory](shared-index-is-a-directory.md)).
  Until the engine ships this mode, a session splits such a file into that
  layout by hand.

**A repository owns its entries and nothing else**: which stores it has,
what an entry holds, and the tools that read the view.

## Detail
**What the engine installs.** One tool and one declaration:

- **A declaration of the repository's stores**, each with a name, the
  folder that holds its entries, the view built from them, and the field an
  entry is named by. An installed repository starts with none declared and
  adds one in a line.
- **A tool that adds, joins and checks.** It writes an entry as its own
  file, joins the entries into the view, says with `--check` whether the
  view is current, and lists every declared view in the generated-files
  list, so the commit backstop and the merge resolver already treat it as
  generated ([shared-index-is-a-directory](shared-index-is-a-directory.md)).
- **A split for a file that exists.** Given one JSON file whose entries sit
  under a key, it writes the folder, leaves the file in place as the view,
  and refuses unless the join gives the same bytes back. This is the
  Markdown split, in the second format.
- **A merge step for a branch that predates the split**: what the incoming
  branch changed in the view alone is carried into the entry files, then
  the view is rebuilt; a change both sides made to the same entry stops.

**What the engine already has, and what this adds.** The engine keeps its
own shared records one entry to a file: the result cache
([shared-result-cache](shared-result-cache.md)) and the lease board
([lease-in-flight-work](lease-in-flight-work.md)), both on a branch of
their own. It splits and joins a Markdown index, keeps the list of
generated files, and rebuilds a generated file after a merge. What it does
not have is the same for structured records kept in the working tree, and
that is the gap a repository fills with its own design.

**Stores on a branch and stores in the tree are different jobs.** A result
that any session can recompute belongs in the result cache, on its branch,
where nothing is ever merged. A record that is part of the work -- a
build's steps, a settled mark -- is committed with the work and merges with
it, and that is what the entry store is for.

**What install and the vendor update each do.** Install lays down the tool
and an empty declaration, and names the store in the project's
instructions file, so the first session that needs one finds it there
before it writes its own. The vendor update brings the tool to a
repository that has the engine already; it then looks for a tracked JSON
file that the repository's own history shows several branches adding
entries to, proposes the split for each one it finds, and makes it only on
a yes, one commit per file.

**The vendor update changes nothing in a store that is already in the
standard layout.** It reads before it writes: for each store it finds, it
compares what is there with the layout below and, where they match, leaves
every file as it is and says so. Where they differ, it first prints what it
would move, rename or rewrite, and waits for a yes. It never deletes an
entry and never rewrites one's contents; an entry it cannot place is left
where it was and named, and the update stops there for that store
([repair-cannot-discard-work](repair-cannot-discard-work.md)). Run a second
time, it finds nothing to do.

**One layout, two places.** An entry is its own file, named by its key, and
an index in one format sits beside the entries. On the result cache's
branch the publishing tool writes the index in the same commit, because it
carries facts the entries do not (who published each, and when), and a
compare-and-swap push means two publishers never clash. In the working tree
the index is a view generated from the entries and listed as generated,
because a merge must be able to rebuild it. The engine underneath is one,
the branch store that already serves the result cache and the lease board
in two modes; the working-tree store is its third, and is the part not yet
built. A repository whose store was built to those tools' description
should need no change; that is checked in the repository itself, by
comparing how its files are named, what fields an entry carries and where
its view is built, never assumed from here.

## Why
A rule that says "one file per entry" still leaves each repository to
build the store, and the cheapest thing to build is one file. A store that
is already there costs less than designing one, so the right shape is also
the easy one. And when every repository's records are laid out alike, a
fix to the merge handling is made once.

## Story
**2026-11-23 to 2026-12-02, a downstream repository.** A session built a
build tool and kept its list of steps in one JSON file that every thread
added to. The engine it had installed already kept three kinds of record
one entry to a file, and the practice asking for that shape was in force.
None of it was a store the session could use for a build's steps: the
result cache holds heavy results on a branch, and the split works on
Markdown. So it wrote its own, as one file. Landings conflicted on that
file for six days, and the repository grew four scripts to put JSON files
back together after a merge. When the person asked for the format to be
made the same across repositories, and for the fix to cover why this one
had gone wrong, his answer to how was: "The easiest would be that
installing best practice also installs the cache."

The repository's own split, made the same day, is the pattern: a folder
of entry files, a join with a check, the view listed as generated, and a
merge step for branches from before the split.

**2026-12-02: two layouts that were one.** A dry-run vendor update found a
dependent repository's cache kept flat on a branch with a tool-written
index, beside this practice's description of a folder per store with a
generated view, and a reader found the practice telling sessions to use a
store the engine did not ship. Read side by side, the cache was the engine's
own, and the two descriptions answered two jobs: results true on any branch,
and records that merge with the work. The practice now names both places
and one engine, and says what a session can do before the working-tree mode
exists.

## Install
**Proposed 2026-12-02. The result cache ships; the working-tree mode does
not yet.** Until it does, [shared-index-is-a-directory](shared-index-is-a-directory.md)
governs, and a repository that splits a file by hand follows the layout
above so the vendor update finds little to move.
