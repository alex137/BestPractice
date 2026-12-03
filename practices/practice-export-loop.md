---
slug:        practice-export-loop
title:       The practice-export loop (how this repo propagates)
tier:        on-demand
severity:    default
applies_to:  ["PRACTICES.md", "practices/**", "templates/**", "tools/**", "process/upstream/**"]
applies_to_why: "Set at phase 1 from the Install text, which named a path unambiguously. Decided: phase 1."
occasion:    "merging a branch that improved a generic practice"
gates:       ["merge"]
gates_why:   "The export gate fires before a thread ends; a merge is where that is checked."
index_clause: "vendor upstream as tracked files; check improvements back in"
index_required: false
checked_by:  "tools/precedent_check.py"
defines:     []
status:      active
in_force_at: null
visible_to:  code-owners
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork)"
source_practice_number: 14
---
## Rule
A dependent repo vendors this repo at `process/upstream/` as plain
tracked files (no submodule — zero runtime dependency, sessions never break
on a missing remote). Install is **adaptive** (generic → specific: an agent
instantiates templates with the repo's subject matter); therefore export is
**abstractive** (specific → generic), and the mapping is recorded in
`process/manifest.json` so neither direction relies on memory. The **export
gate**: before a thread ends, if it improved a generic practice, fold the
abstracted form into `process/upstream/` in the same branch.
**A practice change is written here directly by a session rooted here,**
and a dependent repository takes it at its next vendor update; folding it
into a vendored copy is the route only where no such session can be had.

**Where a repository declares its sources in `precedent.json`, the vendored
copy is at the path that file gives its universal source,** not at
`process/upstream/`, and the fold goes there. **The route needs read access only:** a consumer's
session never attaches this repository with push to propose a practice.

## Detail
In a repository that declares its sources in `precedent.json`, the
generated copies of a folded change are rebuilt with
`python3 tools/precedent_sync_views.py --repo .` before the drift check will
pass.

**Finished work does not wait for unfinished work.** When some of a set of
changes is ready to go upstream and some is still being written, the ready
part goes now and the rest follows on the same branch or a later one; a
carry-up is never held so that everything travels together.

**A batch of practice changes is tried on a dependent repository before it
merges here.** A dry-run vendor update runs against a scratch copy of one
dependent repository, read-only there and pushing nothing, pointed at a
local merge of the batch; that repository's own checks run on the result,
and the report -- whether it applied, every refusal and warning with its
cause, and what a real update would change -- goes with the branch.

## Why
Live coupling (submodules read at session start) breaks sessions
exactly when orientation matters most, and makes capture ([capture-gate](capture-gate.md)) a
cross-repo operation that gets skipped. Vendored-and-tracked makes the
export a local commit; the cross-repo step happens only at deliberate
check-ins.

## Story
No dated incident was recorded; the design is argued from two failure modes
of the obvious alternative.

**Live coupling breaks sessions exactly when orientation matters most.** A
submodule read at session start makes the practice layer a runtime
dependency, so a missing or unreachable remote takes out the very thing a
cold session opens first.

**It also makes capture a cross-repo operation, and cross-repo operations
get skipped.** That is the more subtle cost: `capture-gate` asks a session to
fold in what its work implied before merging, and a gate whose action
requires touching a second repository is one a session under time pressure
will defer, then lose.

Vendoring as plain tracked files answers both. Export becomes a local
commit, and the cross-repo step happens only at deliberate check-ins, when
somebody has decided to do it.

The adaptive/abstractive pairing follows from that asymmetry: install goes
generic to specific, so export must go specific to generic, and the mapping
is recorded in the manifest so neither direction depends on anyone
remembering what was changed.

**2026-12-02: the route outlived its reason.** A dependent repository's
sessions folded practice changes into their vendored copy because a session
writing in another repository had once been refused. That rule stood for
about six hours after a session rooted upstream had been created and
accepted, so finished changes waited in the copy for a carry-up. Alex, the
same day, as relayed by his conversation thread: "Write practice changes in
BestPractice directly." The Rule now says so.

**2026-12-02: carried up in two parts.** A carry-up began with the changes
already written and took two later ones onto the same branch when they
landed, instead of waiting for all of them.

**2026-12-02: a dry run caught what the suite here could not.** Before a
batch of carried-up practices merged, a vendor update was run against a
scratch copy of a dependent repository. It applied cleanly, but the new
practices took that repository's occasion index past the budget its person
had approved, a limit this repository's own suite never sees; the trial
merge also showed where the batch clashed with another open branch.

## Install
[INSTALL.md](https://github.com/alex137/BestPractice/blob/staging/INSTALL.md) is the full playbook;
[tools/practice_audit.py](https://github.com/alex137/BestPractice/blob/staging/tools/practice_audit.py) audits the manifest
(drift between installed files and their recorded baselines) on every run.
[tools/checkin.py](https://github.com/alex137/BestPractice/blob/staging/tools/checkin.py) drives the cross-repo mechanics, and
**both directions of its mirror destroy work, so both are guarded**:
`update` refuses to overwrite unexported local changes, and `push` refuses
when the vendored tree is behind upstream — it deletes files it does not
have, so pushing from a stale tree silently reverts whatever upstream
gained. `--force` bypasses either.

A caution learned the hard way, worth stating because the tooling cannot
fix it: **`--force` on a mirror is a destructive command with no undo.**
Both guards were added after real losses in a single session — a stale tree
that would have reverted two upstream practices, caught only by a human
reading `status`; and then a `--force` passed to bypass the *other* guard,
which silently reverted three unexported additions including the guard code
itself. If you must force a mirror, copy what you are about to overwrite
first. The guard you are bypassing is the one that knows what you are about
to lose.
