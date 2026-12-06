---
slug:        shared-index-is-a-directory
title:       A file many threads add entries to is kept as a directory, one file per entry
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "No locus. Any index, digest, registry, glossary or log in any repository can be the file every thread appends to, wherever it lives; the practice is a property of how a file grows, not of a path. Decided: 2026-10-12, with the practice."
occasion:    "creating, adding to, or merging a file several threads add entries to (index, registry, log, build graph, cache)"
gates:       []
index_clause: "one file per entry; generate the view; rebuild it on conflict"
checked_by:  "tools/precedent_check.py"
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-10-12"
approved_by: "Alex, 2026-10-12 -- \"yes do the directory split\", answering his own \"should we modify where_things_are to be a diretory rather than a file to solve this problem? Can we make bestpractice of using directories rather than files when we have files that are really just indexes of some sort?\""
strength:    decided
source_practice_number: null
---
## Rule
**A file that many threads add entries to -- an index, a digest, a
registry, a glossary, a log -- is kept as a directory with one file per
entry, and the file people read is generated from it.** Two threads that
each add an entry add two files and never meet in a merge.

**The shape is chosen when the file is created, by who will write to it.**
A new file that more than one thread or branch will add entries to starts
as a directory, whatever its format and whatever it is called: a build
tool's list of steps and a cache's index are such files as much as an index
or a log is. One writer today is no reason to wait when the design already
says that every thread adds its own entry.

**Only the generated view may conflict, and a conflict there is resolved by
taking either side and rebuilding it**, because the directory is the truth.
After a `git merge` stops, `python3 tools/precedent_resolve_merge.py` does
that for every generated file and stages the result, as a landing does.

## Detail
**What counts.** A file is an index when most of its growth is new rows or
new entries, each written by whichever thread produced the thing it lists.
A document people argue over paragraph by paragraph is not one; a table
every thread appends a row to is. So is a file of structured data that
a tool reads -- the steps of a build, the entries of a cache, a table of
parts -- when each thread adds the entry for its own work.

**The worked examples are already here.** `todo/` and `gotchas/` hold one
file per item, and `todo/TODO.md` and `gotchas/INDEX.md` are generated
lists. `MAP.source/` and `GLOSSARY.source/` hold a repository's own map and
glossary text the same way, and `MAP.md` and `GLOSSARY.md` are built from
them ([orientation-map](orientation-map.md)).

**Splitting a Markdown index that is headings plus pipe tables** is one
command:

    python3 tools/precedent_migrate_views.py --repo . --split-file docs/INDEX.md

It moves the text into `docs/INDEX/` -- one file per heading, one per row of
each section's main table, numbered with gaps -- leaves `docs/INDEX.md` in
place as the generated view, refuses unless the directory rebuilds the file
byte for byte, and lists the view in `tools/generated_files.json` where the
repository keeps one. Add an entry as a new file numbered between its
neighbours (`0015-` goes between `0010-` and `0020-`), then rebuild:

    python3 tools/precedent_migrate_views.py --repo . --join docs/INDEX --out docs/INDEX.md

`--check` on the join says whether the view is current and changes nothing;
the generated-files list runs it, and the commit backstop runs the rebuild
when an entry changes. A line typed into the view by hand is never
overwritten silently: the join refuses and names it. Links in an entry are
written as they were in the view, and the light check reads them against
the view's folder.

**An index generated from structured data already qualifies** -- a JSON
registry with one row per entry is still one file every thread edits, and
conflicts the same way once threads are busy enough. Splitting it is the
same idea in its own format. **Keeping both rows settles one such conflict,
once; the second is the signal to split.** A script, a merge rule or a
standing ruling written to put the file's entries back together after a
merge is the warning sign that the split is overdue: it is the work of a
split, spent on keeping the conflict.

**A file kept whole on purpose says so.** Where a file several threads add
to stays one file, the reason is written where the file is described: who
chose it, when, and why one file serves better here. With no such line the
choice was never made, and the file is split when the question comes up.

## Why
A table every thread appends to puts every thread's new row on the same
last line. Git cannot merge two different lines added at the same place, so
two branches that each did the obvious thing conflict, and the second one
to land stops. With one file per entry there is nothing to merge: each
branch adds a file the other never touched. The generated view can still
conflict, but resolving it takes no judgment -- either side, then a rebuild
-- so it never needs the person.

## Story
**2026-10-12, a downstream repository.** A branch failed to land twice on
merge conflicts in two hand-edited index files: its full "where things are"
index, a Markdown table with one row per document, and a plain-English
digest of its internal codes, a table with one row per code. Every
concurrent thread adds a row to each, so every pair of threads conflicted
on both.

The fix already existed for two other files. On 2026-10-04 Alex had asked
whether the map should be a directory "so we don't have so many collisions
when multiple threads are running", and `precedent_migrate_views.py
--split` was built for `MAP.source.md` and `GLOSSARY.source.md` -- but the
rule was written as a rule about the map, so nothing carried it to the
other indexes that collide the same way. Asked whether the practice should
be "using directories rather than files when we have files that are really
just indexes of some sort", Alex said "yes do the directory split", and
the split was generalized to any Markdown index the same day.

**2026-11-23 to 2026-12-02, a downstream repository: the rule fired too
late.** A session built a build tool whose list of steps was one JSON file,
and wrote in its how-to that each thread adds its own step. This practice
was in force and covered the file on its own words, but its occasion named
adding to or merging a file many threads already append to, and at that
moment the file was new and had one writer. The next day the same session
kept another set of records one file per step, "so two threads never edit
the same file". Three days in, landings began to conflict on the list of
steps, and went on doing so until the person asked whether the format had
been the right call: over the last two days, most of the merges that
conflicted did so on that file, nearly all of them because two branches had each
added a different step. The occasion now names the moment the file is
created, and a build graph and a cache by name.

**2026-12-02: keeping both rows had no end.** In the same repository this
practice then said that until a JSON registry is split, a conflict there is
resolved by keeping both rows. That is what its sessions did, by hand in
about twenty merges, then with a merge script, then under a standing
ruling, for six days. Each step complied with the sentence, so nothing
raised the split. The sentence now allows it once.

**2026-12-02: nobody could say whose call it was.** When the person asked
whether the single file had been the right choice, the repository held no
line saying who chose it or why: not in the commit that added it, not in
the tool's how-to. A review had to rebuild the answer from the merges. A
file kept whole now carries its reason.

**2026-11-05: the index line was shortened** to the wording a reduction pass proposed, same meaning (S. Alexander Jacobson, 2026-11-05 (strength: decided): "Actually apply your suggested rows", on the reduction pass of 2026-11-04).

## Install
Nothing to install: the split and the join ship with the engine
(`tools/precedent_migrate_views.py`). The `shared-index-is-a-directory`
check in `tools/precedent_check.py` names, as an advisory, a hand-written
Markdown file whose tables hold many rows and that has not been split; it
never stops work, because whether a long table really grows by many hands
is a judgment only the repository's people can make.
