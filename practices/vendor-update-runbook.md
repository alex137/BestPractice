---
slug:        vendor-update-runbook
title:       Taking an upstream update into a vendored tree
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file class — it fires when an update is being taken, and the files it touches are a vendored tree whose paths differ in every consuming repo. Routed by the `merge` gate. Decided: 2026-09-08, when the practice landed."
occasion:    "a message says \"Update Vendors\", or an upstream update is taken into a vendoring repo"
gates:       ["merge"]
gates_why:   "An update lands as a merge, and the merge is the last moment the sequence can still be checked before it is someone else's committed history."
index_clause: "source clone first, both layers move separately, then merge"
checked_by:  null
defines:     ["Update Vendors", "BP"]
command:     {"Update Vendors": "Pull in the latest version of the shared rules from the project they come from, stopping only for the decisions that are yours to make, and publish the result -- the merge is part of the phrase. Say it as \"Update Vendors and merge\": Claude Code's auto mode lets a merge through only when your own words name it."}
status:      active
in_force_at: null
visible_to:  code-owners
supersedes:  []
overrides:   null
added:       "2026-09-08"
approved_by: "Morgan; amended 2026-09-14, Morgan -- the phrase now carries
  the merge as well as the update; amended 2026-09-21, Morgan (decided) --
  step 1 makes the clone current rather than telling somebody to; amended
  2026-09-23, Morgan (assented) -- a classic install is migrated, not
  updated; amended 2026-09-24, Morgan (decided) -- every update retires
  the old install's leftovers (step 10); amended 2026-09-27, Morgan
  (decided) -- the sequence is one command, tools/precedent_update.py;
  amended 2026-10-05, Alex (decided) -- a repo may follow staging instead
  of main by declaring upstream_branch in its precedent.json; amended
  2026-10-06, Morgan (decided) -- a declared set that is retired is dropped
  by the update itself, only when no active rule would be lost; amended
  2026-10-06, Morgan (decided) -- \"Please fix all of these at their roots.
  Act\": the merge refreshes stale views, a hook or settings change asks for
  the person's yes before the commit; amended 2026-10-08, Morgan (decided)
  -- upstream's version is the default over a local one: \"a definite
  preference towards using the upstream wording\"; amended 2026-10-08,
  Morgan (decided) -- the merge takes the full 40-character head commit or
  none, and the BestPractice clone is found by its origin, wherever the
  attach tool put it; amended 2026-10-11, Morgan (decided) -- the phrase is
  best said as \"Update Vendors and merge\", and \"Update All Vendors\"
  (practices/update-all-vendors.md) runs it for every repository the
  person uses Precedent in; amended 2026-10-14, Morgan (decided) -- upstream's
  version is the default in every layer and every kind of conflict, applied
  without asking: \"keep only what is unique or necessary or essential for
  this repo\", and \"Let repin-kept re-pin repo-specific differences without
  asking me\"; amended 2026-10-20, Morgan (decided) -- the update ends with
  Root issues on the repository it updated, a plain summary in the chat and
  one Prompt Please, as Update All Vendors does after each repository;
  amended 2026-11-01, Morgan (decided) -- \"All the issues above - act, do
  the root fixes, and booked\": step 9 runs tools/precedent_source_survey.py,
  and step 8 applies wherever a repo declares sources, practice sets
  included; amended 2026-11-02, Morgan (decided) -- \"When I update
  vendors it should just be for the repo that the session is rooted in or
  that I explicitly ask to be updated\": steps 8 and 9 attach, clone and
  survey nothing beyond this repo and what the person names; amended
  2026-11-02, Morgan (decided) -- \"I should get a reminder with update
  vendors to say that for any BP repo that I didn't say that for
  previously\": the allow-list change leads the reply until answered, and
  the answer is kept in precedent.json; amended 2026-11-12, Morgan
  (decided) -- \"Option B definitely!!!!!\": a private copied-in source is
  attached for Update Vendors, not at session start, and the update clones
  and refreshes it itself"
---
## Rule
**"Update Vendors" asks for the whole sequence below, merge included, with
no second authorization.** It is best said "Update Vendors and merge":
Claude Code's auto mode clears a merge only on words that name it. If auto
mode refuses a step anyway, say in one line that auto mode stopped it, not
this repository's rules, and ask for it by name -- "Land `<branch>` on
<landing branch>" on the `--land` route, "Merge PR #N into <landing
branch>" when there is a pull request -- and never route around it. For
every repository at once, the phrase is
[Update All Vendors](update-all-vendors.md). This Rule is what to do, in
order; the Detail section has the how and why under the headings named
here, and the Story the incidents.

**Run one command from the consuming repo, with the BestPractice clone's
own copy -- never a vendored one:**

    python3 ../BestPractice/tools/precedent_update.py --repo .

**The clone is any checkout whose origin is `alex137/BestPractice`**,
wherever it sits: often lowercase, `../bestpractice`, or
`../alex137/bestpractice`. Look before typing the path:
`ls -d ../[Bb]est[Pp]ractice ../*/[Bb]est[Pp]ractice` ("The one command and
the BestPractice clone"). **Follow that clone's copy of this runbook**, on
the branch this repo takes updates from, not the copy vendored here ("Follow
the upstream copy of this runbook"). **A classic install is migrated, not
updated**, and a repo with no `tools/ENGINE_MANIFEST.json` finishes its
migration at step 10(e) ("Classic installs and unfinished migrations").

**Act on its outcome** ("What the command does, and its three outcomes").
It runs steps 1, 3, 4, 5, 6 and 10 with no question in between and stages
what it wrote.

- **DONE** (exit 0): commit, then do steps 7 to 9, 11 and 12. On `main` or
  your landing branch it first prints
  `git switch --no-track -c "$(python3 tools/precedent_branch_name.py update-vendors)"`:
  run it before committing.
- **NOTHING TO UPDATE** (exit 0), DONE's short form: every layer was
  current and nothing was staged. The update has run steps 7 to 9 itself; act only on what it
  prints, and steps 11 and 12 have nothing to publish. The reply says it in
  one line -- "nothing to update; checks clean" -- with the landing, when
  the branch carries nothing the landing branch lacks, a clause in that
  line rather than a step. Where it says the landing branch is ahead of
  `main`, that move is the next step.
- **LEFT FOR YOU** (exit 1): work each named file under the conflicted-file
  review below, then run it again. The rerun keeps the same source commit
  until a run reports DONE; `--move` takes the newest. Spell out
  `--take-anyway <commit>` (only on the person's word) or
  `--take-set <name>`; a bare `--take` is refused.
- **FAILED** (exit 2): nothing is published. Run it again as it is; an edit
  you made after the failure is refused until you commit it.

**Attach the private copies first.** Run the same command with
`--attach-list` and make each `add_repo` call it prints (read access):
session start no longer attaches a copied-in source whose copy is private,
so Update Vendors is the one moment it is read. The update then clones each
beside the repo, refreshes the copy and records the date that session
start's freshness line reports; it stops on one only when the attach is
refused ("Private copies are checked here, not at session start").

Every copied-in set and every file a source exports is refreshed; a
repository freezes one only by its own `"hold": "<why>"`. **A whole copy
carries every file the engine reads from a set's folder** (the registry in
[tools/precedent_set_files.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_set_files.py)):
one missing or different from the set at the copied commit is left for
you, never DONE, and the first update with that engine adds what an older
copy lacked, one line per file. **A new copy
between repositories is added only as a declared source**, never by a sync
script. Where `precedent.json` says `"update_full_check": "after"`, start
the [precedent_check_after.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_check_after.py)
DONE names in the background once the update is pushed.
`python3 tools/precedent_merge_vendors.py`, run before a push, commits a
finished update by itself ("When a merge runs the update for you").

**Hooks and settings.** When the update staged anything under `.claude/`,
it prints the files under QUESTIONS FOR THE PERSON with the sentence to
say. Pass that sentence on before committing, and never ask it as a
yes-or-no question ("Hook and settings changes need the person's own
words").

**The allow-list change leads the reply.** When the update prints "Waiting
for you to say one sentence to stop getting permission requests", the reply
opens with that line in bold, then what the change does and the exact
sentence, before anything else and never among the other questions.
His yes, given through the rerun with his words, is recorded in
`precedent.json`'s `allow_list_answer` and stands for every later
allow-list-only change; a no is recorded with `--allow-list no
--answered-by '...'`, and the refresh then never adds those rules here.
**A change applied on that recorded yes is not held for a fresh ask.**
That covers the lines letting a session clone the repositories of an
account a declared practice set lives under: they only read, the engine
derives them from the sets declared here, and the report names the account
and the set. Ask fresh for a line the engine did not derive, or one that
permits more than reading.

**Upstream's version is the default, applied without asking**, in every
vendored layer and every kind of conflict ("Upstream's version is the
default"). **The conflicted-file review:** every conflicted file is
reviewed, never overwritten on sight, by one question -- does the local
version do anything upstream's does not, and does that matter?

- **It says what upstream says, in any words:** take upstream's.
- **It is this repository's own** -- its names in a `<placeholder>`, links
  to its own files, a rule kept on purpose, a fix upstream lacks: keep that
  part, carry upstream's change in around it, record why, and ask nobody.
- **Neither is clear:** ask the person, with your pick.

A committed local edit to a received file is judged from the report's
**LOCAL EDITS** diff and `JUDGE:` line; keep one only with the
`precedent_local_edits.py keep` line the report prints ("Committed local
edits to received files"). `--force`, `record-ci` and "take theirs" come
after the review, never instead of it. Record every difference kept on
purpose where the next update reads it, and list every conflicted file in
the pull request with its verdict and why ("Recording a difference kept on
purpose"). Never hand-edit a vendored file to resolve a merge ("Hand edits
and porting").

**A red check stops the publish.** Report what failed and publish nothing;
the phrase removes the second question, not the gate ("The gate stays").

**The steps.** The command is the current code: where a step and the
command disagree, the step is what needs fixing. Where a step has more
than its line here, the full text is under its "in full" heading in the
Detail section.

1. **Make the SOURCE clone current first, against the branch this repo is
   pinned to** -- the update does this. Every install follows BestPractice's
   `main` unless its `precedent.json` names BestPractice's pre-release
   branch as its `upstream_branch`. Never hand-edit the pin, never ask
   whether to, and never `git switch` onto the pinned branch first.
2. **Read every vendored layer separately.** A repo usually vendors more
   than one — the loader *engine* and the practice *catalogue* are
   different trees with different manifests, and **they move
   independently**. Checking one and reporting "current" is the common
   failure.
3. **Refresh the engine, and take the branch tip.** Hooks, CI workflows,
   `engine_paths`, an unedited `tools/bootstrap.sh` and unedited `AGENTS.md`
   template sections come with it; edited ones are reported `DIVERGED` for
   step 10(d). A consumer's workflow that runs something the local check
   does not is left alone under an
   `IMPORTANT -- GITHUB WORKFLOW LEFT ALONE` banner: tell the person, in
   those words. If [tools/todo_migrate.py](https://github.com/alex137/BestPractice/blob/staging/tools/todo_migrate.py) arrived and `TODO.md` is still
   one old-format file, run `python3 tools/todo_migrate.py --source todo.md
   --apply` then `python3 tools/build_todo_index.py` now. Updating several
   repos, note the tip first, check each against it at the end, and roll a
   laggard forward, never the others back.
4. **Take the catalogue update with `checkin.py update`**; only a repo
   deliberately pinned to some other branch takes the manual mirror. A
   `LOST` line is one upstream never had: carry it or pass `--accept-loss`
   knowingly, and never hand-write `upstream.commit`. **Decide every
   earlier decline again** against the current upstream text, and record
   each one kept as a `declined` manifest entry.
5. **Regenerate the generated views in the same change.**
6. **Run this repo's own check for the branch it lands on** -- the command
   does.
7. **Run
   [tools/precedent_source_credentials.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_credentials.py)**
   before calling the update done. `MISSING` means the session is running
   without that source: say so.
8. **Check that every source repository is still CALLED what this repo
   calls it**, with
   [tools/precedent_source_names.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_names.py),
   wherever a source in force is a separate repository. In a hosted
   session pass `--canonical OWNER/NAME` for **each source in force**
   (every source the tool lists, the individual set and what it brings in
   included, not only the declared ones), each confirmed against
   `list_repos`, which attaches nothing; Update Vendors' DONE output
   prints the command with every name filled in. Report a source still
   `UNVERIFIED` as that. Where no source in force is a separate
   repository, say "not applicable: no source in force here is a separate
   repository" -- a practice set with sources runs it like any other
   repo. If either
   step names a path inside `process/`, pass `--repo .`.
9. **Check whether a source should be added or dropped -- yourself, and
   only from what is already here,** with
   [tools/precedent_source_survey.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_survey.py),
   run bare: it reads the sources in force and the clones already beside
   this repo, and gives each a verdict. **Update Vendors works on this
   repository alone, plus any the person names:** never attach, clone or
   survey another repository on your own initiative, and never pass the
   account's whole `list_repos` reach. A repository the person names goes
   in as `--candidate OWNER/NAME`, and that one you attach read-only and
   clone if it is `NOT ON DISK`. Everything else not cloned here is the
   tool's one closing line, said as it is; only
   [Update All Vendors](update-all-vendors.md) reaches past it. **Never put
   it to the person as an open question:** nothing found is one line; a
   `SHOULD ADD?` or `SHOULD DROP?` is a finding with a recommendation. A
   retired set is dropped by the update itself. When what this repo
   declares changes, `grep -n '<name>' AGENTS.md CLAUDE.md` for each source
   name and reword any standing enumeration outside a dated Story.
10. **Retire legacy leftovers -- on every update, not only after a
    migration.**

    **(a)** Read the end of step 3's refresh output. **(b)** Work its
    **Left for you** list item by item: delete with
    `python3 tools/precedent_decommission.py PATH --reason "..." --apply`,
    or record why it stays -- never by name alone. **(c) Fix stale source
    paths:** clone or move a set the refresh found still at its old path,
    rerun, then run step 8's tool. **(d)** Bring diverged template-written
    text up to the template: move this repo's own steps into
    `tools/bootstrap.local.sh` and copy the template back over
    `tools/bootstrap.sh`; give each `DIVERGED` `AGENTS.md` section what it
    lacks unless it already says it in its own words; rename each retired
    branch the run lists; delete hardcoded `git config user.name` or
    `user.email` lines. A difference kept on purpose goes under
    `kept_template_divergences`; when upstream changes a kept section, take
    upstream's, or keep what is this repo's own and re-pin it with
    `python3 tools/precedent_vendor_engine.py repin-kept ../BestPractice
    "AGENTS.md <heading>" --by-rule --reason "<why>"` (`--confirmed "<their
    words>"` only after a close call the person answered). Never paste the
    hashes by hand. **Each block a kept item lacks takes its own verdict**:
    covered (quote where), send-upstream (the link),
    local-add-on (the add-on practice) or standardize (copy it in), with
    `python3 tools/precedent_vendor_engine.py judge-kept "<item>" BLOCK_ID
    VERDICT`; a reason copied onto several items is refused. **(e)** No `tools/ENGINE_MANIFEST.json`: say so, confirm
    with the person, and finish the migration; if not now, stop before
    publishing. **(f)** File the secrets only the person can delete in one
    `todo/` item, `disposition: ask`, `remind_on` today; a session never
    deletes one. **(g)** Run
    `python3 tools/precedent_check.py --only ci-workflow-approved`. In a
    consumer it should be clean: do not ask. In a practice source, show each
    file's job and trigger in one line and ask; record the answer with
    `precedent_update.py --keep-workflow PATH --answered-by '...'` or delete
    the file. **Never approve one on the person's behalf.** Then run
    `python3 tools/ci_fleet_audit.py --repo OWNER/NAME` and, for each side
    branch it names, say whether it holds unmerged work and hand over its
    one-click delete link. **(i)** Fix every `MUST FIX` and read every `read`
    line under `citations`. **(j)** Report all of it in the reply, and check
    `github_ci_workflows` is set the way the person wants.
11. **Verify by content on the remote, before the merge in step 12**, on
    the pushed branch or the pull request's head, never by ref equality.
12. **Publish it, without asking again.** Commit, push and merge the result
    the way this repository lands work, and report which branch it landed
    on. **The commit message names every file the report's COMMIT MESSAGE
    lines list.**
    **Give the merge tool the full 40-character head commit, or none**:
    `git rev-parse HEAD` right after the push, or
    `git ls-remote origin refs/heads/<branch>`. If auto mode refuses, ask
    right away, before running anything else, in the words above. **When
    the merge goes through, the merge tool's own result is the
    postcondition for this turn**: name it before the call, report
    `merged: true` and the merge commit's SHA, and run nothing after it.
    The fetch that confirms it runs at the start of the next turn, or is
    skipped when the next stage's own tool confirms it; the reply says
    which ("Steps 11 and 12 in full").

**Then run [Root issues](root-issues.md) on the repository it updated**: a
plain summary in the chat and one Prompt Please block.

**A refusal naming a file that no longer exists upstream means reseed, not
investigate** ("A refusal naming a file upstream no longer has").

## Detail
The headings below give the Rule in full; the Rule names each heading where it needs it.

**BP is BestPractice**, the repository this update copies the engine and the
universal catalogue from, and the short name people use for it in every
repository. It is defined here, once, so every repository's generated
glossary carries it and nobody has to spell it out in each document.

### The phrase, the merge and auto mode
**"Update Vendors" is the phrase that asks for this**, and it authorizes the
whole sequence below without asking again -- a standing phrase for an
operation a person otherwise has to spell out every time. **It carries the
merge too**: when the sequence below is done, land what it produced -- say
the target branch out loud, commit, push, open the pull request, merge --
without going back for a second authorization. That is step 12, and it is
part of the phrase rather than a separate grant.

**Claude Code's auto mode may still refuse that merge** ("Merge Without
Review"): the phrase names an update, and its safety check clears a merge
only on words that name the merge. That is not this repository's rules.
**So the phrase is best said as "Update Vendors and merge"**, which names
the merge in the person's own words before it happens. That is expected
from the check's own rule and, as of 2026-10-11, not yet seen working, so
until a run confirms it, a refusal is still handled the same way: say so in
one line and ask for it by name, and never route around it. **The words fit
the route:** on the `--land` route, which opens no pull request, ask for the
landing with the branch named -- "Land `<branch>` on <landing branch>",
because there "Merge PR #N" has nothing
to name and the person's own word for the step is what clears it; "Merge PR #N
into <landing branch>" only when there is a pull request
([gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-10-04-auto-mode-refuses-update-vendors-own-merge.md)).
**For every repository the person uses Precedent in at once, the phrase is
[Update All Vendors](update-all-vendors.md).**

**It ends with [Root issues](root-issues.md) on the repository it
updated**, after step 12: every bug, warning, fix or band-aid the update met
whose cause lives upstream, given as a plain summary in the chat and one
Prompt Please block. That is Update All Vendors' steps 6 and 7 with a list
of one; a run of many collects the list repository by repository and
compiles it once at the end.

### The one command and the BestPractice clone
**The sequence is one command.** From the consuming repo,
run the BestPractice clone's own copy -- never a vendored one:

    python3 ../BestPractice/tools/precedent_update.py --repo .

**The clone is any checkout whose origin is `alex137/BestPractice`**, at
whatever path it sits: `../BestPractice` beside the repo, or where the
attach tool cloned it, often lowercase: `../bestpractice` beside the repo
(where `../BestPractice` does not exist), or
an `<owner>/<repo>` path such as `../alex137/bestpractice`. Look before
typing the path: `ls -d ../[Bb]est[Pp]ractice ../*/[Bb]est[Pp]ractice`. Run that clone's
[tools/precedent_update.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_update.py);
[precedent_merge_vendors.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_merge_vendors.py)
and the update's own refusal of a vendored copy find it by its origin the
same way.

### Private copies are checked here, not at session start
**A copied-in source whose copy is private is checked only by Update
Vendors.** A copy is already in the repository as files, so
nothing loads from its clone; the only reason a session reached its
repository at start was to ask whether it had moved, which for a private
one meant an attach the person approved in every session, for a repository
the session never read. The copy changes only here anyway.

Private means the copy's own `precedent-source.json` does not say
`"visibility": "public"`; the engine never names a source. A public copy,
such as a shared set, is still asked at every session start. One source can
choose for itself with `"freshness": "session-start"` or
`"freshness": "update-vendors"` on its entry in `precedent.json`; nobody has
to set it.

So, before the run, `--attach-list` prints `add_repo <owner>/<name> (read
access)` for each private copy with no clone on this machine. The run clones
a missing one beside the repository itself, refreshes it, and writes
`checked_at_update_vendors` into `process/manifest_<name>.json`; session
start then reads "checked at the last Update Vendors, <date>" for it,
never NOT VERIFIED. Only when the clone fails, because the attach was
refused or not made, is the copy left for you, with the attach to make.
The code is `copies_to_attach` and `refresh_copies_step` in
[tools/precedent_update.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_update.py)
and `freshness_at_update_vendors` in
[tools/precedent_resolve.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_resolve.py).

### What the command does, and its three outcomes
It does steps 1, 3, 4, 5, 6 and 10 in order, with no question in between,
and ends with one of three outcomes. It stages what it wrote and deleted
first, so the deep check judges what the commit will hold. **DONE** (exit
0): nothing is left, so commit and go on to steps 11 and 12. **When it
staged nothing at all, DONE's short form is NOTHING TO UPDATE**: no commit,
no review, steps 7 to 9 run by the update itself with only their findings
printed, and a line on what still waits -- commits the landing branch
lacks, or a landing branch ahead of `main`. A credential or a rename
changes without any code changing, which is why those steps still run. **When the
checkout is on `main` or on the branch your work lands on**, DONE prints the command that moves the staged update onto
a session branch first, `git switch --no-track -c "$(python3
tools/precedent_branch_name.py update-vendors)"`: for a person on the
ladder the push check refuses a branch that tool did not name (anyone else
may use any name), and `git switch -c` carries the staged diff as it is. The update prints it rather than switching itself, because it
reads the current branch at several steps. **LEFT FOR YOU** (exit 1): the calls
that belong to this repo, each named with its file and its question -- work
them under the conflicted-file review below, then run it again. The rerun
takes the same source commit the first run read, and so does every run after
it until one reports DONE, so the target does not move while you work the
list; `--move` takes the newest commit instead. Two flags start
`--take`, so always spell them out: `--take-anyway <commit>` takes a commit
whose GitHub test has not passed, on the person's word, and `--take-set
<name>` refreshes, this once, a copied-in set the repository holds; a bare
`--take` is refused with both named. **Every copied-in set,
voice packs and the sets they carry included, is refreshed on a normal update**, and
the report says how far it moved; a repository freezes one only by its own
`"hold": "<why>"` on that source in its `precedent.json`.
**So is every file a source exports**: a
voice repository's compiled prompts, a rules file. A copy taken for those
alone is declared `"exports_only": true`, and a moved one has each changed
file listed in the report
([spec](https://github.com/alex137/BestPractice/blob/staging/spec/VENDORED_SHARED_SETS.md#files-a-source-exports)).
**A new copy between repositories is added only as a declared source**,
never by a sync script: the full check fails on any folder copied in that
`precedent.json` does not declare, and a declared copy that could not be
refreshed is left for you, never DONE. **Saying "Update Vendors"
is the go-ahead for a change it brings to the person's voice**, with no
separate yes. Every one is
listed in the same run, and while any is open the deep check is not started:
it is the slow step, so it waits until nothing cheaper is in its way. Where
the landing branch takes the full check, the basic tier runs first, and a
finding there is reported without starting the full one. **A repository
whose `precedent.json` says `"update_full_check": "after"` stops at the
basic tier:** DONE then names
[precedent_check_after.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_check_after.py)
to start in the background once the update is pushed, which runs the full
check on what landed and, if it fails, files the failure under `todo/` and
pushes it. It prints the check's lines as they arrive, each stamped with
the minutes since the start, so a run stopped at a time limit shows where
it was; it runs on the Python `precedent.json` declares, whatever `python3`
is; and it reads the results the starting checkout has saved, from the
untracked directories `"check_after_shared_dirs"` names there. Opt in only
where someone is sure to
hear: the session that starts it, or a host check after the merge. **FAILED**
(exit 2): a step could not run or the deep check is red, and nothing is
published. Run it again as it is: the vendored files that run staged and
nobody has changed since are its own output, so the rerun puts them back and
writes them again rather than refusing them as uncommitted edits; one you
changed after the failure is yours, and is refused until you commit it. Steps 7 to 9 are still the session's, and so are 11 and 12. The
numbered steps below say what the command does and why; they are for
investigating, not a checklist to walk by hand. Where one of them and the
command disagree, the command is the current code, and the step is what
needs fixing ([spec/ONE_COMMAND_UPDATE_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/ONE_COMMAND_UPDATE_PLAN.md)).

### When a merge runs the update for you
**A merge runs it for you when anything is behind**:
`python3 tools/precedent_merge_vendors.py`, run before the push, commits a
finished update as a commit of its own, or takes a run that left calls or
failed back whole and names why. Say "Update Vendors" yourself to
work through what a NOT TAKEN run listed. **The same step refreshes views a
moved practice source left stale**, as a commit of its own: a push to a
working branch is no longer refused for a stale view it did not bring, so
this is where the refresh happens.

### Hook and settings changes need the person's own words
**A change to hooks or settings needs the person's words naming it, asked
for before the commit.** Claude Code's auto mode holds a commit that changes
`.claude/` until the person approves it, and it clears the commit only on
words that name it (as of 2026-10-15): a bare "Yes
approved" is refused, "Commit the .claude/settings.json allow-list change"
goes through. So when the update staged anything there, it still
finishes, and prints the files under QUESTIONS FOR THE PERSON with the
sentence to say. Pass that sentence on, before committing, and never ask it
as a yes-or-no question
([gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-10-15-auto-mode-clears-only-words-that-name-the-action.md)). The merge step commits by itself, so there
the update and the views refresh are taken back and said instead, until
the person's words arrive as `PRECEDENT_HARNESS_GO_AHEAD="<their words>"`.

### The gate stays
**This does not lift the gate the chain already runs through**, and it does
not add one. Step 12 publishes by the repository's usual conventions, and
those are what decide whether a push may happen at all. Step 6 below is the
landing branch's check, and it sits before the merge for that reason: a red check stops this merge exactly as it stops any
other. What the phrase removes is the second question, not the gate. So a
failing check is reported, with what failed, and nothing is published -- that
is the sequence working, not a refusal needing permission to stand.

### Upstream's version is the default
**Upstream's version is the default, and the session applies it without
asking.** **It covers every vendored layer** -- the catalogue,
the engine, the shared and individual sets, the templates, anything else an
update syncs -- **and every kind of conflict an update meets**: a kept
template section, a committed local edit to a received file, a drift
report, a merge conflict, a hand-written rule in `AGENTS.md` or `CLAUDE.md`
that an updated practice touches. Take upstream's version and drop the
local one. **Carry over only what is this repository's own**: its own names
written into a `<placeholder>`, links to its own files, a rule it keeps on
purpose, a fix upstream does not have yet. Keep that, say why, and record
it (below), re-pinning a kept section yourself (`repin-kept --by-rule`,
below). A local duplicate of what upstream says, even in other words, is
dropped. **Ask the person only on a real close call** -- local substance
that is neither upstream's nor plainly this repository's -- with your
pick. A local quick fix ends here: it was always meant to last until
upstream had its own ([upstream-fix](upstream-fix.md) point 7).

### The conflicted-file review
**Every conflicted file is reviewed, never overwritten on sight.** An
update meets this repo's own changes in many places: a refusal to overwrite
a hand-edited file, a drift report, a merge conflict, a hand-written rule in
`AGENTS.md` or `CLAUDE.md` that an updated practice now touches. Each one
gets the same question before anything is resolved: **does the local
version do anything upstream's does not, and does that matter?**

- **It says what upstream now says, or the same in other words**: take
  upstream's. The local copy is a duplicate, and a duplicate is the copy
  that goes stale.
- **It is this repository's own** (the carry-over list above): keep that
  part, carry upstream's change in around it rather than choosing one side
  wholesale, and record why where this repo's tools will see it next time
  (below). No question to the person.
- **Neither is clear**: that is the close call. Ask the person whether the
  difference is deliberate, with your pick. If not, take upstream's; the
  rule in force wins.

### Committed local edits to received files
**A committed local edit to a received file is reviewed by the command
itself**
([spec/LOCAL_EDITS_TO_RECEIVED_FILES_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/LOCAL_EDITS_TO_RECEIVED_FILES_PLAN.md)),
for an engine file in `tools/`, a hook or declared engine path the engine
manifest records, `process/upstream/`, and a section 0 catalogue that has its
own `CATALOGUE_SYNC.json`. It compares the
file as it was vendored, as this repo committed it, and as upstream has it
now: an edit upstream has not touched stays, since upstream has no fix of
its own yet; one upstream changed on the same lines is replaced by
upstream's version, most likely the same bug fixed there, and the report
names the commit holding the local one and how to bring it back. **One
upstream changed elsewhere in the file is replaced by upstream's version
too.** What the local edit would still add is shown as a diff
under **LOCAL EDITS**, a `JUDGE:` line beside the outcome names the file,
and the session judges it by the rule above:
`python3 ../BestPractice/tools/precedent_local_edits.py keep --repo . --path FILE --object ID --why "..."`,
as the report prints it, puts it back over upstream's change, checks it,
and records the reason. A file recorded under `kept_template_divergences`
with a reason is never replaced. Every one is listed under **LOCAL EDITS**
in the report, in every outcome, and the ones kept are still local edits:
`python3 ../BestPractice/tools/precedent_local_edits.py send --repo . --why "..."`
carries them upstream as a branch. **An uncommitted edit still stops the
update, with nothing written.** CI workflows are still refused as before,
and go through the review below.

### Recording a difference kept on purpose
**`--force`, `record-ci` and "take theirs" come after this review, never
instead of it**; each one discards the local side in a single step. A
difference kept on purpose is recorded so the next update does not ask
again: a `diverged` or `declined` entry in `process/manifest.json` for a
file of the vendored catalogue, a `kept_template_divergences` entry in
`precedent.json` for `tools/bootstrap.sh`, an `AGENTS.md` section (step
10(d) says how), or a received file in `tools/` or `process/upstream/`
(keyed by its path, `template_sha256` set to upstream's current sha256), a
declared file under `local_ci_workflows` in a practice source's `precedent.json`, a repo-local
practice with `overrides:`, or a hand-written rule worded as an exception
to the practice it departs from. **The pull request lists every conflicted
file with its verdict** — kept, taken from upstream, or merged — and why.
[current-rule-governs](current-rule-governs.md) says
which side wins when the review finds a real conflict.

### Hand edits and porting
**Never hand-edit a vendored file to resolve a merge.** The vendored tree
is not this repo's to change: restore it to what the manifest records and
re-run the refresh. An uncommitted hand edit is refused, a hook or CI
workflow edit is refused as drift, and `--force` is the wrong answer to
either refusal — it discards the guard rather than the edit.

**Port a change between a vendored copy and its upstream with a
three-way merge, never a file copy** — `precedent_local_edits.py send` does
exactly this for the consumer-to-upstream direction. Copying the consumer's file over
the upstream's deletes whatever the upstream gained since the last sync,
and nothing reports it. The merge base is **the consumer's last-synced
copy** — the upstream file the vendored one was taken from — not whatever
common commit git offers; the wrong base reports conflicts that are not
there and hides ones that are. Read the conflict count before using the
result, and never ship a file that still holds a conflict marker.

### Follow the upstream copy of this runbook
**Follow the upstream copy of this runbook, not the one vendored here.**
The copy in this repo is from the last sync, and every correction made to
the procedure since then is exactly what it lacks. Once step 1 has made the
source clone current, read `practices/vendor-update-runbook.md` in that
clone, on the branch this repo takes its updates from, and follow that
([current-rule-governs](current-rule-governs.md)).

A vendored tree is updated by a fixed sequence, in this order, because
every step's answer is wrong if the one before it was skipped.

### Classic installs and unfinished migrations
**First, is this repo running the loader at all?** A classic install —
`process/upstream/` vendored, no universal source in `precedent.json`, no
generated block in `AGENTS.md` — is not updated, it is migrated, in the
same change:
[spec/MIGRATING_EXISTING_INSTALLS.md](https://github.com/alex137/BestPractice/blob/staging/spec/MIGRATING_EXISTING_INSTALLS.md).
`practice_audit.py`, `checkin.py update` and the session-start bootstrap all
say so when it is. An update that leaves the repo classic has refreshed text
that no session reads, and the repo
still has nothing in force.

**The same goes for a repo that runs the loader but has no
`tools/ENGINE_MANIFEST.json`** — its engine sits only under
`process/upstream/tools/`, because the migration stopped before its step 7.
`refresh` cannot run there, so nothing in step 3 reaches it. Step 10(e) says
what to do; `practice_audit.py` fails on it (check 8) and `checkin.py update`
says so, both from the vendored tree under `process/upstream/`.

### Step 1 in full: making the source clone current
1. **Make the SOURCE clone current first, against the branch this repo is
   pinned to** — not the source's default branch. A stale source makes
   every later step confidently wrong: the diff is against the wrong
   lineage, and "already up to date" is the answer you get.

   **For BestPractice that branch is `main`, for every install** --
   the branch that has passed every local check and the
   GitHub test. An install whose `process/manifest.json` records
   an older BestPractice branch is repointed to `main` in this same update,
   and so is its `tools/ENGINE_MANIFEST.json`.
   **Step 3's refresh writes both itself: never edit the
   pin by hand, and never ask whether to.** It is already decided, and a
   hand edit to the file that says which branch a repo tracks is exactly
   what a harness permission check holds for a human. A
   repo left half repointed, engine on `main` and catalogue on the older
   branch, is repointed by re-running step 3.

   The consequence to know: a change reaches your other repositories only
   once it is on BestPractice's `main`.

   **One repo may follow BestPractice's pre-release branch instead of
   `main`, by declaring it in its own `precedent.json`**; the Detail section says how and
   what it gives up.

   **What reads a commit and what reads a working tree, which is the whole
   point of the step.** Inside Update Vendors, everything is read by commit,
   out of what the fetch brought: the ENGINE by blob (see the pin note
   below), the vendored CATALOGUE by `checkin.py update --from-ref`, which
   reads with `git archive`, and the code doing the update is never older
   than that commit.
   [tools/precedent_update_driver.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_update_driver.py)
   runs it from a temporary worktree of the newer commit when the clone's
   own code is behind, and the report's `code:` line says which commit ran
   ([todo-2026-10-11-update-vendors-runs-stale-driver-code](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-11-update-vendors-runs-stale-driver-code.md)).
   **What still reads a WORKING TREE is the session, not the update:** the
   practices in force each session are resolved live from the source
   clones —
   [tools/precedent_materialize.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_materialize.py) has no
   fetch call in it at all — so for that half, whatever is checked out *is*
   the input. That is why the clones are still brought current, and why a
   clone made before 2026-10-11, which lacks the driver, needs one
   `git pull` before its first update.

   **It is done, then checked — an instruction alone was proven not to
   work.** `precedent_refresh_sources.py --apply` now brings each clone to
   its declared `base_branch` as its first action, verifies the working tree
   actually arrived there, and **refuses to report success when it could
   not**: a skipped source is named, and the run exits non-zero
   ([todo-2026-09-21-refresh-output-blocks-the-next-pull](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-09-21-refresh-output-blocks-the-next-pull.md)).

   **Two things it deliberately does not do.** It never touches a modified
   file the clone's own `ENGINE_MANIFEST.json` does not list — the engine may
   discard its own output, never a person's edit — and it never repairs a
   clone carrying unpushed commits of its own. Both are reported and left
   alone: rebasing somebody's work to get a vendoring tool unstuck is the
   trade that made this loop in the first place.

   **You do not have to name that branch, and you must not check it out.**
   The pin is compiled into the vendored tool as `SOURCE_BRANCH` in
   [tools/precedent_vendor_engine.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_vendor_engine.py),
   and `refresh` fetches it and reads `tools/` out of it **by blob** —
   `git show <commit>:tools/<file>` — so the clone's own `HEAD`, branch and
   working tree are never touched. A fresh clone satisfies this step; so
   does an existing clone, because the fetch is the tool's first move.

   **So do not preface this sequence with a `git switch` onto the pinned
   branch.** In a consuming repo that branch does not exist at all — the pin
   names a branch of the SOURCE, not of the repo being updated — and in a
   clone of the source it reintroduces exactly the behaviour that was taken
   out of the tool on purpose: the old code ran `git checkout` plus
   `git pull` in the clone, which moved a person off whatever branch they
   were on, and in CI moved the job's own workspace so that every later step
   silently ran against the pinned branch instead of the commit under test,
   with `git status` clean throughout. That cost several sessions on pull
   request #110, and `_source_tools_at`'s docstring carries the finding.

**One repo may follow `staging` instead, by saying so
in its own `precedent.json`: `"upstream_branch": "staging"`.** The
default is unchanged: a repo that names nothing follows `main`. Only
`main` and `staging` are accepted; any other name -- the branch that
has had only seconds of checking among them -- is refused, with the
update saying so and following `main`.
The update reads the declaration and moves both records itself -- the
engine's `source_branch` and the catalogue's `upstream.branch` -- in the
same run, so this is still never a hand edit to either. What a repo
gives up by declaring it: `staging` has not had GitHub's clean-machine
test. Removing the declaration moves the pins back to `main`; an engine
already ahead of `main` is then left as it is until `main` catches up,
never rolled back.

**Step 1 is first because it is the one nobody thinks of as part of the
update.** The instinct is to start with the command that does the
vendoring. Every failure mode below step 1 is silent — no error, just an
answer computed against the wrong tree.

**On what "up to date" means for the source clone.** Fetch the pinned
branch by name. A clone can be current on its default branch and many
commits behind the branch that actually matters, and a shallow clone will
report divergence that does not exist — deepen before believing any
comparison.

### Step 3 in full: refreshing the engine
3. **Refresh the engine, and take the branch tip.** Expect two passes when
   the tool replaces itself; the second is not a retry, it is the new copy
   running its own corrected file list.
   **This also refreshes `.claude/hooks/*.sh`**, drift-checked
   and tracked in the same `ENGINE_MANIFEST.json` as `tools/`
   (`hook_files`/`hooks_sha256`). A repo vendored before 2026-09-15 has no
   `hook_files` in its manifest yet; its first refresh prints a
   one-time catch-up notice and vendors all of them, even though the
   `tools/` commit may already match. **One time is the point: a second
   refresh at the same commit prints "nothing to do".** Seeing the notice
   twice in a row
   is a bug to report. `.claude/settings.json` is only ever **added to**,
   never edited: the refresh adds the entries its kind's
   `HOOK_WIRING` lists and the repo lacks, and it also
   gives `freshness-guard.sh` the branch in `precedent.json`'s
   `base_branch` when no existing entry names one. For a consumer, the same
   refresh writes and wires the individual-set bootstrap hook, first in
   `SessionStart`, when the person running it has an individual set (no
   repository URL is written into it), and merges
   `templates/gitignore.template` into `.gitignore`. A consumer's own hook
   wiring stays its own: decline any of these in `precedent.json`'s
   `declined_adapters` with the reason.
   **It also refreshes the CI workflow files the engine ships** from
   `templates/github-actions/*.template` -- a consuming repo's
   `leak-gate.yml` and `light-check.yml`, and a public practice set's
   `precedent-branch-cleanup.yml`, the one workflow a set may carry
   ([source-sets-run-no-ci](source-sets-run-no-ci.md)) -- tracked in the
   same `ENGINE_MANIFEST.json` (`ci_workflow_files`/`ci_workflows_sha256`).
   The retired files of the old install (a consumer's
   `bestpractice-docs.yml`, a set's `views-drift.yml` and
   `precedent-check.yml`) are deleted by the refresh, and a manifest with no
   `ci_workflows_sha256` yet records a baseline on its first refresh rather
   than overwriting a file it never recorded.
   **In a consuming repo, that baseline caution does not
   apply, and nothing is asked.** A consumer's CI converges to upstream: the
   refresh rewrites whichever of `leak-gate.yml` and `light-check.yml` is
   installed to the current template, tracked or not, hand-edited or not
   (an absent one stays absent), and
   removes every other workflow upstream does not ship, unless the person
   approved it in their own words in `github_ci_approved`. A declaration
   under `local_ci_workflows` no longer keeps one in a consumer; the update
   asks once, keep or delete, and a keep is recorded by rerunning it with
   `--keep-workflow PATH --answered-by '<their words>'`, which also drops
   the declaration. **Nothing
   needed is lost:** a file that runs anything the local push check does not
   run (a script, a test runner, a third-party action) is **left alone, and
   flagged loudly**: an `IMPORTANT -- GITHUB WORKFLOW LEFT ALONE` banner
   before and after the update's summary, a **Left for you** line naming
   what to move into the local check, and an open item in the repo's
   `todo/`. Tell the person, in the reply, in those words. The next update
   finishes it once the command runs locally. Each replacement
   and removal is printed as done; a file git does not hold, or one with
   uncommitted edits, is left under **Left for you** so its content is never
   lost. The checks a
   removed workflow ran belong in the local push check, which runs before
   every push; the removal line names the scripts it ran. A practice source
   is unchanged by this.
   **It also refreshes any file the repo declares under
   `engine_paths` in its own `precedent.json`** — an upstream path mapped to
   a local one, for a file the repo must keep at a path of its own:
   `{"templates/harness/claude-code/hooks/commit-identity.sh":
   "bootstrap/commit-identity.sh"}` is precedent-individual's, which
   `session-start.sh` and that set's own `adapters` both reach by that path.
   Tracked in `ENGINE_MANIFEST.json` (`engine_paths`/`engine_paths_sha256`)
   and drift-checked like `tools/`. **A newly declared file is adopted only
   if it is already identical to upstream**; otherwise the refresh refuses,
   names how many lines differ, and `--force` does not waive it — move the
   difference upstream first. A mapping onto a path an adapter writes, or
   one this engine already vendors, is refused outright.
   **It also refreshes a consumer's `tools/bootstrap.sh`
   — but only while it carries no local edits.** Unedited means it matches
   the baseline hash `ENGINE_MANIFEST.json` records for it
   (`template_instances_sha256`), or, where nothing is recorded yet, it is
   byte-identical to some past version of upstream `templates/bootstrap.sh`.
   Either way it is rewritten to the current template. A copy with local
   edits is never rewritten, `--force` included: the refresh reports it
   `DIVERGED`, names each template block it lacks by line, and puts it on
   the **Left for you** list for step 10(d).
   **It also refreshes the sections `AGENTS.md` took from
   its template, on the same terms, one section at a time.** A section is a
   `##` or `###` heading and what follows it; the generated loader block is
   not one, and stays the sync's (step 5). An unedited section — matching
   the hash recorded under `agents_md_sections_sha256`, or with nothing
   recorded, identical to that section in some past version of the
   template — is rewritten to the current template. An edited one is never
   rewritten, `--force` included: it is reported `DIVERGED` with each
   bullet, paragraph or table row of the template's section it lacks, down
   to the missing sentences, and goes on **Left for you**. A section the
   template has and the file does not is reported `MISSING` once, and never
   written in.
   The same run lists every line of `AGENTS.md`, `CLAUDE.md` and
   `tools/bootstrap.sh` that still names a **retired branch**
   (`precedent-beta-v01`), outside the
   generated block. Nothing else outside `tools/`, `.claude/hooks/`, the CI
   workflows, `tools/bootstrap.sh` and those `AGENTS.md` sections is
   touched.
   **Check whether this refresh newly vendors
   `tools/todo_migrate.py` or `tools/build_todo_index.py`** — the one-time
   per-item TODO migration tool and its ongoing index generator
   ([spec/OPEN_ITEM_AND_GOTCHA_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/OPEN_ITEM_AND_GOTCHA_PLAN.md)
   Part 4.2). Vendoring the tool is not the same as running it, and nothing
   else says so: a repo can hold both for days
   and never have run the migration. If `TODO.md` is
   still the old single-file format (no `todo/` directory, no `# TODO has
   moved` stub heading), run `python3 tools/todo_migrate.py --source todo.md --apply` then
   `python3 tools/build_todo_index.py` as part of this refresh, not as a
   follow-up. Step 6's full check also catches this —
   [todo-migrate-available-but-unused](todo-migrate-available-but-unused.md)
   — but the fix belongs here, at the refresh that brought the tool in,
   not deferred to whoever next happens to run the check.
   **When the same update is going into more than one repo, note the tip
   before you start and check every repo against it at the end.** Each refresh
   resolves the tip at the moment it runs, so two repos updated an hour apart
   can land a commit apart with nobody having done anything wrong.
   **Close that gap by rolling the laggard FORWARD, never by holding the
   others back.** Level matters less than current: a repo pinned to an
   ancestor is missing whatever landed after it.
   Holding the others back makes every one of them miss it and removes the
   very difference that makes anyone look.
   `--from-ref <commit>` is for the two cases where an exact commit is the
   point — vendoring a commit whose diff you actually reviewed, and
   reproducing a bug against an older engine — never for making a rollout
   tidy.

### Step 4 in full: the catalogue update
4. **Take the catalogue update with `checkin.py update`.** Every install
   follows `main`, BestPractice's default branch, and step 3 has already
   repointed a retired pin, so the pin and the default agree and the
   pinned-branch hold does not fire. **Only a repo deliberately pinned to
   some other branch** takes the manual mirror instead
   ([spec/MIGRATING_EXISTING_INSTALLS.md](https://github.com/alex137/BestPractice/blob/staging/spec/MIGRATING_EXISTING_INSTALLS.md)'s
   "The default-branch gotcha"): a tool resolving the default there would
   mirror the wrong lineage over the pinned tree, a wholesale revert
   wearing an update's clothes.

   **`checkin.py record`'s carry check reads the COMMITTED tree on the
   remote, not your working tree**, so restoring a file locally after a
   `record` and re-running changes nothing it sees: it lists
   `origin/<branch>` with `git ls-tree` and reads each file back with
   `git show origin/<branch>:<path>`. The "restore it and re-record" move is
   not a way around `--accept-loss`; it only works once the restore is
   itself committed and pushed.

   **A line upstream deleted itself is never counted as lost.**
   Where your base branch takes the update later than the
   branch it first landed on, its committed tree is often one sync behind
   the manifest. The check
   compares that tree against every upstream commit it could have come
   from, and sets aside what upstream's own history deleted, saying how
   many. **A `LOST` line it prints is a line upstream never had**: carry it
   or pass `--accept-loss` knowingly -- never hand-write `upstream.commit`
   to step around it
   ([gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-09-26-the-carry-check-counted-upstream-s-own-deletions-as-lost.md)).

   **`record` and `status` read the source clone's COMMITTED tree too**:
   `origin/<pinned branch>`, never the folder on disk.
   So a gitignored file a session-start hook wrote into that clone --
   `.claude/settings.local.json`, `.precedent/` -- cannot fail
   them, and `push` never deletes a file git does not track there. **If
   `record` ever names one of those files, that is a bug to report, not a
   file to delete**: deleting it only lasts until the next session start
   writes it back.

   **Then decide every earlier decline again, in this same change.** Any
   upstream practice this repo once declined or deferred ("a duplicate of
   our own rule", "not now") was declined as its text stood *then*. For each
   one, read the current upstream file and decide again: adopt it, or keep
   declining it with a reason that fits the current text. A decline that
   lives only in prose (a sync note, a paragraph in `AGENTS.md`) goes into
   the manifest as a `declined` entry
   ([INSTALL.md §5](https://github.com/alex137/BestPractice/blob/staging/INSTALL.md#5-the-manifest-schema-processmanifestjson)),
   so the next sync does not depend on somebody remembering it. Any other
   hand-written rule an updated practice now touches gets the
   conflicted-file review at the top of this runbook.
   `checkin.py update` lists the declines this update has moved past, and
   `practice_audit.py` fails on them at step 6 until each is decided again
   ([current-rule-governs](current-rule-governs.md)).

### Steps 5 and 6 in full: views and the landing branch's check
5. **Regenerate the generated views in the same change.** A refreshed
   generator whose output has not been re-run leaves the repo's committed
   views describing the old engine, and its own `--check` then fails on
   work that is otherwise correct. The bump and its output land together.
6. **Run this repo's own check for the branch it lands on**, not the
   upstream's -- the one command does, with `--push-command`. The commit
   stamps a regenerated AGENTS.md's version header,
   and the repo's own checks refuse stale views.

### Steps 7 and 8 in full: reaching and naming the sources
7. **Check that this environment can still reach its PRIVATE sources**,
   before you call the update done. A vendor update is when a new engine
   file arrives that the environment may not be configured for, and it is
   the one moment somebody is looking at how this repo gets its practices
   at all. Run
   [tools/precedent_source_credentials.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_credentials.py);
   `MISSING` means a source is absent and no credential is set, so the
   session is running on the universal catalogue alone and nothing else
   will say so.
8. **Check that every source repository is still CALLED what this repo
   calls it** — *in a repo that declares sources.* A renamed repository
   redirects indefinitely, so the clone, the fetch and the materialize all
   keep succeeding under the old name and nothing anywhere fails. This is
   the one moment a session is already online and already reconciling its
   sources, so it is where the question gets asked. Run
   [tools/precedent_source_names.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_names.py);
   `UNVERIFIED` means the name was not checked, which is not the same as
   checked and current.
   **In a hosted session, take each source's name from `list_repos` and
   pass it as `--canonical OWNER/NAME`, once for each source in force --
   every source the tool lists, which takes in the person's individual
   set and the sets it brings, not only those `precedent.json` declares;
   attach nothing for this step.** Update Vendors' DONE output prints the
   command with each name filled in from the clones' remotes; check those
   names against `list_repos` before running it. The session's proxy answers GitHub's API only
   for attached repositories, and read access does not attach a public
   one, because git can already read it, so the tool alone leaves a public
   set `UNVERIFIED` (as of 2026-09-30). `list_repos`
   gives each repository's `full_name` as GitHub calls it now, which is
   the answer this step needs, and listing grants nothing. A source the
   list carries exactly reads `OK`. One it does not carry stays
   `UNVERIFIED`, and you report it that way: it may have been renamed, or
   be out of the account's reach. A push grant for a
   name check is more reach than the question needs, and Update
   Vendors never widens what a session can touch.

   **Where no source in force is a separate repository this step is not
   applicable, and that is different from skipped.** Say "not applicable:
   no source in force here is a separate repository" and move on. A repo
   that declares no sources still has one when the person's individual
   set is in force. **Whether the repo is a practice set
   does not decide it:** a set's `precedent.json` can declare sources like
   any consumer's (a shared set whose subject is writing declares the
   universal set and a shared one), and the tool is in the shared `ENGINE_FILES`, so every
   kind of repo has it. Step 7's
   [precedent_source_credentials.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_credentials.py) is in `ENGINE_FILES` too,
   because a session rooted in a practice set needs the person's own
   individual set exactly as much as a consumer does.
   **Read both tools' answers as answers about THIS repo, and check that
   they are.** On the commonest consuming
   layout of all, an engine vendored at `process/upstream/tools/` sits
   inside a vendored tree that carries a `precedent.json` of its
   own. `consuming_repo_root()` in
   [tools/precedent_source_credentials.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_credentials.py)
   finds the consuming repo from there, so these steps need no `--repo` and
   no caveat. **If either step names a
   path inside `process/`, the engine copy you are running predates that
   fix: pass `--repo .` and take the answer from that run.**

### Step 9 in full: sources to add or drop
9. **Check whether a source should be added or dropped — yourself, and
   raise only a concrete finding.** Steps 7 and 8 both ask about the
   sources this repo already declares — can they be reached, are they
   still called that. Neither can ask the question underneath: *should
   this repo be declaring something it isn't?* **A set that was never
   declared is invisible.** It produces no `MISSING`, no `UNVERIFIED`, no
   error and no absent file — only a repo quietly resolving fewer
   practices than its owner believes, and no check will ever report it,
   because **the sets a repo COULD declare are not derivable from the sets
   it does.**

   So the session looks, and an update is when: somebody is already
   looking at how this repo gets its practices. **It looks only at what is
   already here.** Run
   [tools/precedent_source_survey.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_survey.py)
   with no arguments. It surveys every source in force here, the
   individual set and the sets it brings included, and every clone already
   sitting beside this repo (`../NAME` or `../OWNER/NAME`, matched by its
   origin, never by its folder name). For each it reads
   `precedent-source.json` (no file: a project, `NOT A SET`) and prints
   `THIS REPO`, `DECLARED`, `IN FORCE`, `NOT A SET`, `SHOULD ADD?` with the
   set's subject, `SHOULD DROP?`, or `NOT ON DISK`.

   **Update Vendors works on the repository the session is rooted in, plus
   any repository the person names, and nothing else.** So the session never lists the account's
   repositories for this step, never attaches one, never clones one and
   never surveys one the person did not name. A repository the person does
   name is passed as `--candidate OWNER/NAME`; if it comes back
   `NOT ON DISK`, attach that one read-only, clone it beside this repo and
   run the survey again, because the person asked for it. The tool exits 1
   only for a named repository or a declared source it could not read.
   **What was not looked at is said, never hidden:** the survey's last
   line says that repositories not cloned here were not surveyed, and the
   reply carries that line as it is. That keeps an
   unchecked repository from being reported as if it were a pass, without turning
   the step into a sweep. The wider look, every repository the person
   uses Precedent in, is [Update All Vendors](update-all-vendors.md), and
   only because the person said those words. **The reach-or-ask hook stays
   as the backstop:** it
   catches an attach this runbook does not ask for.

   **Never put it to the person
   as an open question** — "should any source be added or dropped?" is
   the question [the-boildown](the-boildown.md) forbids. Nothing found is said in one line.
   Something found is a finding with a recommendation: *"precedent-shared-X
   is not declared here; its subject is Y, which this repo does — declare
   it?"*, or a declared set whose subject this repo no longer has. Do not
   skip the look because nothing looks wrong — nothing looking wrong is
   the symptom, not the all-clear.

   **A declared set that is retired is dropped by the update itself.**
   A set marks its own retirement
   in its `precedent-source.json` (`"retired": {"date": ..., "folded_into":
   [...]}`), or GitHub reports it archived; the update then removes it from
   `precedent.json` and says so, but only when every active rule it holds
   is in force in another declared source. One that still holds a rule
   found nowhere else stays declared, and the rule is left for you by name.
   A set GitHub only answers *Not Found* for is never dropped: that is also
   what lost access to a private repository looks like.
   `python3 tools/precedent_vendor_engine.py drop-retired .` does the same
   on its own.

   **Once the answer changes what this repo declares, grep before moving
   on.** Run `grep -n '<name>' AGENTS.md CLAUDE.md` for every source name
   now declared, one name at a time. A hit outside a dated Story, gotcha,
   or incident write-up is a standing enumeration of the declared sources
   sitting in hand-authored prose — the same staleness risk this whole step
   exists to catch, one level down. Reword it to describe the set
   dynamically (a count, or a pointer to `precedent.json`) rather than
   naming it.

### Step 10 in full: retiring legacy leftovers
10. **Retire legacy leftovers — on every update, not only after a
    migration.** Whatever the old, pre-Precedent install left behind goes in
    this update. This step is how that reaches every install
    without anyone remembering a sweep. Do all of it:

    **(a) Read the end of step 3's refresh output.** The refresh already
    deleted what it could recognise: a leftover workflow whose CONTENT has
    the old install's shape (`bestpractice-upstream-sync.yml`,
    `bestpractice-docs.yml`, `views-drift.yml`), tracked or not, hand-paused
    or not; a retired hook nothing calls; and `ci_debounce_minutes` in
    `precedent.json` or `identity.json`. Each deletion is staged and
    recorded in `process/decommissioned_paths.json`. What it would not do is
    under **Left for you** at the very end.

    **(b) Work that list, item by item.** Read each kept file, hook or
    field. Then either delete it with
    `python3 tools/precedent_decommission.py PATH --reason "..." --apply`,
    or record why it stays: in a practice source, a CI workflow under
    `local_ci_workflows` in `precedent.json` with its reason (a consumer
    keeps a workflow only by the person's approval); anything else in the
    pull request.
    **Never by name alone.** In a consumer the refresh has already settled
    every workflow (step 3), so what is left here is a file it could not
    safely touch. In a practice source, `light-check.yml` and a set's own
    workflows are live checks, not leftovers, and a sweep that trusts
    names deletes them
    ([spec/CI_MINUTES_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/CI_MINUTES_PLAN.md)
    item 14). A live one is paused first and decommissioned a cycle later,
    as [tools/precedent_decommission.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_decommission.py)
    requires.

    **(c) Fix stale source paths.** Each source in `precedent.json` whose
    path is not its current name gets both corrected — the practice sets
    were renamed `precedent-team-*` → `precedent-shared-*`. The
    refresh makes that repoint itself (name, path, and level
    `team` → `shared`) and says so; it lists only a set whose clone still
    sits at the old path with nothing at the new one, which you clone or
    move before running it again, and any other mismatch. GitHub redirects
    the old name, so nothing fails: the repo just clones the same set
    twice, or not at all. Run step 8's tool afterwards.

    **(d) Bring diverged template-written text up to the template:
    `tools/bootstrap.sh`, `AGENTS.md`'s sections, and retired branch
    names.** For `tools/bootstrap.sh`: the
    refresh already rewrote an unedited copy (step 3). One it reported
    `DIVERGED` has local edits, and the output lists each block of upstream
    `templates/bootstrap.sh` it lacks, as `templates/bootstrap.sh:LINE
    "heading" -- missing` or `-- N of its M lines absent or changed`.
    **Move this repo's own steps into `tools/bootstrap.local.sh`**,
    which the template runs just before its final `exit 0`
    and refresh never touches; then copy the template back over
    `tools/bootstrap.sh`, so it is unedited and the next refresh keeps it
    current. Only where that cannot work, copy each listed block in by
    hand, keeping every line this repo added, then re-run step 3's
    refresh: it should report the file as carrying every block. **The
    report also names any lines after a top-level `exit`:** those never
    run, which is how a hand merge silently dropped a consumer's own
    steps. Move them into the local file. Never replace the whole file to get there, and
    never reach for `--force`, which does not touch it anyway. **The one
    exception is the old install's wrapper**, a `tools/bootstrap.sh` that
    only runs `process/upstream/tools/bootstrap.sh` — BestPractice's own
    session bootstrap, not the template, so it runs the wrong script. The
    refresh recognises one that carries nothing else and
    replaces it with the template itself, saying `REPLACED`. One with lines
    of its own is reported with a note saying so: replace it with
    `templates/bootstrap.sh` by hand and carry those lines in.

    **A difference kept on purpose is recorded, not re-decided every
    update.** When the person confirms a reported
    `tools/bootstrap.sh` or `AGENTS.md` section is worded this repo's way
    deliberately, add it to `precedent.json` under
    `kept_template_divergences`, keyed exactly as the report names it —
    `tools/bootstrap.sh`, or `AGENTS.md` and a space and the heading line —
    with the reason and the `template_sha256` the report prints under the
    item:

    ```json
    "kept_template_divergences": {
      "AGENTS.md ### Session start": {
        "reason": "we start sessions our own way; see the section",
        "template_sha256": "<the hash the refresh printed>"
      }
    }
    ```

    **The reason alone is not enough: each block the item
    lacks takes its own verdict**, recorded under the entry's `blocks` by
    `python3 tools/precedent_vendor_engine.py judge-kept "<item>" BLOCK_ID
    VERDICT` with the id the report prints -- `covered --quote "<the local
    words that say it>"`, `send-upstream --detail <link to the pull request
    or issue>`, or `local-add-on --practice <path of the add-on practice>`;
    `standardize` means copy upstream's block in, never a verdict to keep.
    A reason recorded word for word on two items is refused as stock:
    one reason across several sections
    leaves template lines nobody has judged. A section moved
    out of AGENTS.md is compared wherever it now lives (`moved_to`, or the
    same heading in a top-level or `docs/` file). From then on the refresh
    prints one `KEPT ON PURPOSE` line with the reason, leaves it off **Left
    for you**, and `precedent_update.py` can end DONE. The hash pins the decision to the template text it was made
    against. When upstream changes the text of a kept `AGENTS.md` section,
    the report shows upstream's own change, from the pinned text to today's,
    rather than every block the section has always left out. A change that
    is formatting alone (links or code spans round the same words), or one
    whose new wording the section already carries, re-pins by itself, as a
    `PIN UPDATED` line. So does a change that touches no line
    the section changed: read three ways against the pinned text, every
    line upstream changed, and the lines beside it, is one the section
    carries as upstream wrote it. The section is never
    rewritten, so that change is not copied in either. Otherwise upstream's
    change reaches what the section words its own way, and **the default is
    upstream's section** (the rule above): replace the section with it and
    remove the entry. Where this repository's wording is its own (the
    carry-over list above), keep that, copy in the rest of upstream's
    change, and re-pin it yourself:
    `python3 tools/precedent_vendor_engine.py repin-kept
    ../BestPractice "AGENTS.md <heading>" --by-rule
    --reason "<why it still differs>"` records the standing rule, the date
    and the reason. Only after a close call
    the person answered does `--confirmed "<their words>"` take the place
    of `--by-rule`, recording their words. The reason replaces the one from before this
    decision; never paste the hashes by hand. An entry with no reason is
    not honoured. A `diverged` entry in `process/manifest.json`
    does not do this — that manifest tracks the vendored catalogue, and
    nothing that reads it looks at these files.

    **For each `AGENTS.md` section reported `DIVERGED`**, the output names
    the template line of each block the section lacks, and under a block it
    has only part of, each sentence it lacks. Read each against what the
    section already says. Where the repo says the same thing in its own
    words, leave it — the report compares text, not meaning, so a local
    rewrite of a template sentence always lists that sentence. Where it
    does not, copy the template's text in, fill its `<placeholders>` with
    this repo's real names, and keep every line the repo added. A section
    reported `MISSING`: copy it in where it belongs if it applies here, or
    leave it out and say so in the reply — the next refresh notes it in one
    line and stops listing it. **Each retired branch name** the run lists:
    change it to the new name on that line, unless the line records the
    rename on purpose, in which case name the new branch on the same line
    and the report stops listing it. Upstream keeps the old name working as
    an alias until no refresh reports one, so this is not an emergency, and
    it is how the alias gets to retire. The run never lists a line inside
    the generated block, because the sync rewrites it. If one still names a
    retired branch after step 5's regeneration, the text came from a practice, and
    `precedent_check.py --only retired-branch-name-ships`, run in the set
    that publishes it, names the practice to fix there.

    **In the same file, remove a hardcoded git identity.** A literal
    `git config user.name` or `user.email` in `tools/bootstrap.sh` or
    `.claude/settings.json` names a person in a shared template; the
    refresh lists each one under **Left for you**. Delete just those lines,
    keeping the rest of the file. `commit-identity.sh` resolves who
    is committing. **A fallback branch is not an exception.** One that
    names a person "only when the individual source has not resolved yet"
    adds nothing and can do harm. With no individual source,
    `commit-identity.sh` already sets the right author from
    `PRECEDENT_COMMIT_*` or the authenticated GitHub account; with neither,
    its backstop refuses the bot-authored commit rather than letting it
    through; and with a second person's identity declared, the fallback
    overwrites it with the named one.

    **(e) Finish an unfinished migration.** No `tools/ENGINE_MANIFEST.json`
    means (a) could not run at all. Say so out loud, confirm with the person
    that this update will finish the migration — it is bigger than an
    update — then do
    [spec/MIGRATING_EXISTING_INSTALLS.md](https://github.com/alex137/BestPractice/blob/staging/spec/MIGRATING_EXISTING_INSTALLS.md)
    from step 7 on, which seeds the engine at `tools/`. Then run step 3's
    refresh and continue from (a). If the person says not now, stop before
    publishing: step 6 fails until it is done.

    **(f) File the secrets only the person can delete.** List every
    repository secret no remaining workflow reads. The refresh names the
    ones it can see: what a deleted workflow read (the Claude keys, once the
    upstream sync is gone) and `PERSONAL_PACK_TOKEN`. Write **one** `todo/`
    item for the person listing them all, with `disposition: ask` and
    `remind_on` set to today, and where to delete them (Settings → Secrets
    and variables → Actions). A session cannot delete a secret; never say it
    did.

    **(g) Get the person's approval for every workflow file that stays.**
    Run `python3 tools/precedent_check.py --only ci-workflow-approved`.
    **In a consuming repo this should already be clean:** step 3 replaced
    the engine's workflows with the templates and removed every other one
    nobody approved, without asking. A file it still names is one the
    refresh left under **Left for you** (untracked, or uncommitted edits):
    commit or discard the edit and refresh again. Do not ask the person
    about it. **In a practice source**, every file it names bills at least a
    minute per run in a private repo, and nobody has approved it as it
    stands. For each one, show the person
    what it runs and **when it triggers**, in one line, and ask. Record the
    answer in `precedent.json`'s `github_ci_approved`, pinned to the file's
    sha256 and quoting their words (`precedent_update.py --keep-workflow
    PATH --answered-by '...'` writes it), or delete the file. **Never approve one
    on the person's behalf**, and never "fix" a trigger to make it pass
    without asking
    ([ci-workflow-approved](ci-workflow-approved.md)). Until every file passes, step 6 fails and so does every push.

    **The update only changes the branch it lands on**, so a side branch
    keeps whatever workflow files it had. That matters only for an active
    one: a branch runs a workflow when it is pushed, and a stale branch
    nobody pushes runs nothing. Run `python3 tools/ci_fleet_audit.py --repo
    OWNER/NAME` for this repo. It reads only side branches with a commit in
    the last 7 days and names any whose workflow would run on its next
    push. For each one, say whether the branch holds anything unmerged, and
    hand the person its one-click link to delete it
    ([never-delete-a-remote-branch](never-delete-a-remote-branch.md)).

    **(i) Fix this repo's citations of anything the update withdrew or
    reworded.** Run `python3 tools/precedent_practice_refs.py --withdrawn
    --changed-since HEAD --staged` (the one command runs it for you and
    reports it as `citations`). Each `MUST FIX` line is a link, lookup or
    Rule mention in this repo's own files naming a practice no longer in
    force: repoint it to the practice the tool names, or say in prose what
    it covered. Each `read` line cites a practice whose Rule this update
    reworded under the same name: read it, and fix it if it now describes
    the old rule. Citations inside files this repo received -- another
    source's practices, the vendored engine -- are that source's to fix, and
    the tool leaves them out
    ([practice-change-propagates](practice-change-propagates.md)).

    **(j) Report all of it in the reply**: what the refresh deleted, what
    you deleted, what stays and why, each workflow's approval, the citations
    step (i) fixed, and the todo item.

    While here, check `github_ci_workflows` (formerly `ci_workflows`)
    ([GITHUB_ACTIONS.md](https://github.com/alex137/BestPractice/blob/staging/documentation/GITHUB_ACTIONS.md))
    is set the way the person actually wants, not just inherited from
    whatever an earlier install or migration left.

### Steps 11 and 12 in full: verifying and publishing
11. **Verify by content on the remote**, never by ref equality
   ([verify-postcondition](verify-postcondition.md)), **and before the merge
   in step 12, on the pushed branch or the pull request's head.** What
   merges is that head, so its content is the check that matters, and it
   runs before anything Claude Code's own safety check can refuse: once
   the merge goes through, the very next command, a read of
   the merged branch, is blocked as "Merge Without Review" (as of 2026-10-01), so a check
   left for after the merge never runs
   ([gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-10-01-auto-mode-blocks-the-read-after-update-vendors-merges-its-own.md)).
12. **Publish it, without asking again.** Commit, push and merge the result
    the way this repository lands work, and report which branch it landed
    on. **The commit message names every file the report's COMMIT MESSAGE
    lines list**: what the update rewrote outside `process/upstream/` and
    `tools/`. An update can replace a hand-written
    map or glossary, and under a message that names neither nobody
    notices. The phrase authorizes this step; do not stop after step 11 and ask.
    Every condition the repository puts on landing still holds -- a branch
    the repository restricts is still restricted, and a step this session
    cannot reach hands off rather than coming back as a question. **If the safety check refuses a step
    here, report that step by name and stop; never route around it.**
    Claude Code's auto mode refuses this merge as "Merge Without Review"
    even though the phrase authorizes it (as of 2026-10-01). **Ask right away,
    before running anything else**: after that refusal, even reads are
    refused under the same reason until the person speaks again
    (as of 2026-10-08). End the turn with one line that
    auto mode stopped it, not this repository's rules, and the words that
    name the step and its branch: "Land `<branch>` on <landing
    branch>" on the `--land` route, which has no pull request, or "Merge
    PR #N into <landing branch>" when there is one.
    **Give the merge tool the full 40-character head commit, or none.**
    Read it with `git rev-parse HEAD` right after the push, or
    `git ls-remote origin refs/heads/<branch>`, never a short form: GitHub
    refuses a 7-character expected head SHA, and a merge that fails that
    way starts the same refusal of every later command as one auto mode
    refused (as of 2026-10-08). The update's DONE says so, and every
    merge line `precedent_branches.py` prints carries the head in full.
    **When the merge goes through, the merge tool's own result is the
    postcondition for this turn**: name it before the call (the pull
    request merged into the landing branch), then report what the tool
    returned, `merged: true` and the merge commit's SHA, and run nothing
    after it. Even a read-only `git fetch` after a successful merge the
    person's words did not name is refused as "Merge Without Review"
    (as of 2026-10-09). The fetch that confirms the landing branch holds
    the merge runs at the start of the next turn, or is skipped when the
    next stage's own tool confirms it, and the reply says which of the two
    will happen.

### A refusal naming a file upstream no longer has
**A refusal naming a file that no longer exists upstream means reseed, not
investigate.** The refresh runs *this repo's own vendored copy* of the
vendoring tool, which carries the file list it was vendored with — so the
first refresh after upstream renames or drops an engine file asks for a
path that is genuinely gone.

## Why
An update is not one operation, it is a small pipeline where each stage
consumes the last stage's output. Run out of order it does not fail, it
produces a confident, wrong result — and a vendored tree that is silently
wrong is worse than one that is obviously stale, because nothing will
prompt anyone to look again.

## Story
**The phrase was chosen 2026-09-08**, by Morgan, in the same conversation
that moved `go-merge` and `park-it` up to universal: *"Let's use the phrase
'Update Vendors' to trigger vendor-update-runbook."* It is plural on
purpose -- a repo usually vendors more than one layer, and the step people
skip is the second one.

**Amended 2026-09-14, on Morgan's instruction**, to carry the merge:
*"Also Update the definition of \"update vendors\" to include invoking go
merge."* The sentence it replaced had said the opposite in as many words --
that the phrase authorized the update and never the merge of what the update
produced. **Strength:** decided (2026-09-14, Morgan)

The original split was defensible and cost a step every time: an update that
stops at a verified, unpushed tree is a job half-finished, and the person who
typed one phrase to avoid being asked a question got asked one anyway, at the
end, about work that was already done and already checked. **What the split
was protecting is still protected, by the thing that was actually doing it:**
step 6's full check, which runs before anything is published and is what a
`Go update` here would have run into regardless. Removing the sentence removes
a second authorization, not a gate.

**Asked for by Morgan, 2026-09-08**, after watching a session do this from
memory across four repositories: *"maybe we define another phrase ... with
the general instructions on how to update the vendored in files? (Starting
with make sure your local copy of your main repo is up to date etc)."*

Every step here is a failure somebody already paid for. A consumer went
**167 commits behind** with the practice meant to catch it never firing,
because a branch pin had disabled both of its delivery paths for the same
honest-looking reason and neither knew about the other. A different repo
was told "up to date" by a check that only ever compared generated files
against declared sources — a real check, answering a different question
than the one being asked of it. A sync tool that resolved the remote's
default branch would have mirrored `main` over a beta-pinned tree. And on
the day this practice was written, three practice sets could not refresh at
all: upstream had renamed an engine file, and each set's own vendored copy
of the vendoring tool still asked for the old path.

**Step 8 is a failure that never failed.** A team source was renamed on
GitHub, and a consuming repo went on declaring, cloning, attaching and
materializing under the old name with every check green, for an unknown
number of sessions -- because GitHub redirects a renamed repository
indefinitely. It surfaced on 2026-09-11 only because a person recognised a
name he had retired. The content was right the whole time; the name was a
ghost, and every vendored reference to it was one repository-settings change
away from a 404 nobody could date.

**Step 8 then sent three sessions hunting for a file that was never there.**
Written with no caveat, it named `tools/precedent_source_names.py` as
something to run, and that file is in `CONSUMER_ENGINE_FILES` only -- by a
deliberate decision recorded in `precedent_vendor_engine.py`'s own comment,
because it reads a multi-source config a practice SET does not have. So in a
set the step is unrunnable by design, and on 2026-09-13 three sessions
following this runbook in one hit it: each was left choosing between
reporting a step it had skipped and searching for a missing engine file,
and a missing file reads like a broken vendoring, which is the expensive
direction to guess. The scoping clause is the whole fix. **A runbook step
that names a tool has to say where that tool exists**, because the session
reading it has no other way to tell "not for this repo" from "your install
is broken" -- the two look identical from a shell.

**Step 10 used to be a sweep a person ran by hand, and it never ran.**
Until 2026-09-24 it pointed at a table in the migration document and said
which leftovers still mattered; every install that migrated before the table
existed was expected to come back and apply it. Measured that day in six
installs: `bestpractice-docs.yml`, retired three days earlier, was still in
all five that had it, and `bestpractice-upstream-sync.yml` in four. The
removers only deleted what a manifest had recorded, and the oldest installs
had recorded nothing. The table's own first row also kept the upstream sync
on purpose, "so a person can still run it by hand", after the hold that
reason served had ended on 2026-09-14. Morgan reversed that the same day and
asked for the cleanup to run on every update instead. The refresh now
recognises the old files by content, and this step makes the session finish
what the code will not.

**The phrase this began as is deliberately not here.** A keyword is one
person's preference, and a universal rule telling every adopting repository
to go invent a keyword of its own is exactly what got
`merge-authorization-keyword` retired on 2026-09-07. The procedure is
universal; the word that triggers it belongs in an individual set.

2026-10-02: Update Vendors lands its merge the way the repository lands
work, in plain words, since the ladder became a set a person brings
(spec/LADDER_OPT_IN_PLAN.md). That set keeps the runbook's earlier wording
under this slug for the people who bring it. Since 2026-10-06 that set adds
to this runbook in a practice of its own and repeats none of it
([no-duplication](no-duplication.md)), so a change here is made here only.

**2026-10-06: a stale view, a hook nobody wired, and a commit auto mode
held.** A consumer session reported a one-line content push refused because
a practice source had moved and every generated view was stale. It also
reported that the writing set's `dated-download-names` failed its own
check right after a clean sync, because nothing wired the hook it needs.
And it said an update touching hooks met auto mode only at the commit.
Reviewed, all three held. The push check now judges a stale view on what
the push brings, and the merge refreshes it. A practice declares its hooks
(`hooks:`, spec/PRACTICE_FORMAT.md) and the sync adds them. A change under
`.claude/` is a question for you, printed before anything is committed.
Morgan: *"Please fix all of these at their roots. Act"*. strength: decided.

**2026-10-08: upstream's version is the default.** Update Vendors had
been merging a consumer's quick fix to a file received from BestPractice
(BP) with upstream's newer version and keeping the result, and a section of
a consumer's instructions file kept in its own words asked only that
upstream's change be copied in around it. Either way a local
version outlived the upstream one it was a stand-in for, and nobody was
asked. Morgan: *"I want the vendored-in versions and the repo-local code to
be as close to (and unchanged from) the general precedent/BP as much as
reasonable/possible. And because we'll sometimes make local changes as
"quick fixes" before the fix goes upstream, I think it makes sense that:
once there is a fix upstream, to then REPLACE our fix with the upstream
fix, to replace our wording or version with the upstream version when we
have it *EXCEPT* in cases where there is a substantive difference, in which
case you should ASK THE SESSION USER or use your judgment (if it does
something different and important, then we keep it for example). So a
definite preference towards using the upstream wording."* Strength:
decided. The update now takes upstream's version and shows what it set
aside, rather than stopping for a call, so a run never stalls on it and
nothing is lost without being shown.

**2026-10-30: everything copied in, not only practices.** Five routes
copied files between Morgan's repositories, and Update Vendors drove only
Precedent's own; the other four were hand-run sync scripts. On 2026-10-29 a
consumer's copy of a voice repository's prompts sat behind while Update
Vendors said DONE, because nothing knew the copy was there. Morgan: *"Update
vendors, S at the end. Multiple vendors, all the vendors ... I want a strong
solution to this so it doesn't repeat."* Strength: decided. A source now
declares the files it exports, a consumer copies them through the same
refresh, record and freshness a copied-in set gets, and the full check
fails on a copy nothing declares.

**2026-09-18: CI workflow files start being refreshed.** Moved here whole
from the Rule on 2026-10-31, when the workflows it named had been retired:
before 2026-09-18 these files were written once, at initial install, and
never refreshed: a template fix landing after install -- the `concurrency:`
block `doc-lint.yml.template` gained on 2026-09-15, then
[spec/CI_MINUTES_PLAN.md](https://github.com/alex137/BestPractice/blob/staging/spec/CI_MINUTES_PLAN.md)'s
Phase C debounce-guard step the very next day -- reached an
already-installed `bestpractice-docs.yml` only if that repo happened to
reinstall from scratch. A repo vendored before that date had no
`ci_workflows_sha256` in its manifest; its first refresh records a baseline
hash for whichever of these files it has installed and prints a one-time
catch-up notice, but, unlike the hooks catch-up, does not rewrite the
file's content on that first run. A CI workflow is exactly the kind of file
a real repo hand-tunes (an extra job, a changed schedule, a repo-specific
secret), so overwriting an unrecorded one the first time this shipped would
have discarded that with no warning.

**2026-09-21: the refresh makes the clone current itself.** Moved whole from the Rule's step 1 on 2026-10-31:

Morgan, 2026-09-21 (strength: decided): *"would this force it to clone the
most updated version first thing? I think that's what we need."* A check
that merely refused on a stale clone was the first proposal, and the
measurement retired it — it would have fired on all four sources every
session for weeks and changed nothing, because nothing in the sequence was
ever going to make them current.

**2026-09-09: five healthy-looking repositories, not one failing check.** Moved whole from the Rule's step 9 on 2026-10-31:

Measured, 2026-09-09, across five repositories that each looked healthy:
one had no session-start instruction at all, so nothing ever fetched the
sources its config named; one had never declared `visibility`, and an
absent field counts as public, which silently excluded every
private-level source from its generated views; and three named their
sources in hand-written prose that went stale the day a shared set was
split by subject. **Not one produced a failing check.**

**2026-10-31: the Rule cut to what a session does, and the rest moved
here and to Detail whole.** Every `precedent_show.py vendor-update-runbook`
prints the whole Rule, and every Update Vendors runs one. The Rule had grown
to 9,301 words, counted that day, against a median Rule of about 150; the
2026-10-30 very deep check listed it first of the four longest. Morgan, on
seeing the list: *"Those sound huge like 9400 words is a lot, maybe we
should do a cleanup of the long rules?"*, then *"do your recommendations for
all"* (strength: assented), the pick being to split them by hand, this one
first. The Rule now holds the commands, the order and the refusals that stop
a run, in 1,773 words. Every paragraph it held before moved whole into
Detail, under a heading the Rule names, except two that were only history,
which are the two entries above. Nothing was deleted
([reduction-pass](reduction-pass.md), move 3).

**2026-11-02: Update Vendors stopped reaching past its own repository.**
In a voice-project session, Morgan said "update vendors". The update
reported DONE. Step 9 then had the session pass every repository the
account reaches, from `list_repos`, to the survey; most came back
`NOT ON DISK`, and the runbook said to attach and clone each one until
none was left. So the session tried to attach them all. The auto-mode
classifier refused one, the reach-or-ask hook blocked most of the rest,
and two were attached and cloned before anything stopped it. Morgan:
*"I asked you to update vendors IN [that repository]. Why are you
opening all these other repos?"*, and then *"When I update vendors it should just be
for the repo that the session is rooted in or that I explicitly ask to be
updated."* (strength: decided). The runbook had been telling sessions to
do the thing the hook existed to block. Three ways were weighed: survey
only what is on disk and say the rest in one line; ask before every
attach; or drop step 9 from Update Vendors. Asking would put an open
question to the person at every update, which the-boildown forbids, and
dropping the step would bring back the 2026-11-01 failure, an undeclared
set nobody ever looks for. So step 9 now reads only the sources in force
and the clones already here, attaches nothing, and says in its last line
what it did not look at; step 8 takes source names from `list_repos`
instead of attaching each source for push. The hook stays as the backstop.

**2026-11-27: who decided and when moved out of the Detail.** A practice's
Detail is an instruction too
([record-not-instruction](record-not-instruction.md)), so the names, dates
and quoted words this one carried are the paragraphs below, each naming the
Detail heading it stood behind. Nothing was deleted.

**2026-09-27, behind "The one command and the BestPractice clone" and "What
the command does, and its three outcomes":** the sequence became one
command on 2026-09-27. Morgan 2026-09-27, `strength: decided`: *"I love 3,
let's do it"* (spec/ONE_COMMAND_UPDATE_PLAN.md).

**2026-11-12, behind "Private copies are checked here, not at session
start":** Morgan, 2026-11-12, strength: decided: *"Option B
definitely!!!!!"*

**2026-11-19, behind "What the command does, and its three outcomes":**
that steps 7 to 9 still run when the update staged nothing: Morgan,
2026-11-19, strength: assented.

**2026-10-20, same heading:** that every copied-in set is refreshed on a
normal update, and a repository freezes one only by its own `"hold"`:
Morgan, 2026-10-20, strength: decided.

**2026-10-30, same heading:** that a new copy between repositories is added
only as a declared source: Morgan, 2026-10-30, strength: decided: *"The
whole point of vendoring in and update vendors is when the original one
changes and I run an update vendors in the repo, it gets the new version of
everything that's vendored in"*. That saying "Update Vendors" is the
go-ahead for a change it brings to his voice: Morgan, 2026-10-30, strength:
decided: *"1 yes it counts"*.

**2026-10-08, same heading:** that a repository may set
`"update_full_check": "after"`: Alex, 2026-10-08, decided.

**2026-10-14, behind "Upstream's version is the default":** Morgan,
2026-10-14, strength: decided: "the default action you take is to always
take the upstream version and keep only what is unique or necessary or
essential for this repo" -- "And not just for these but the general
principle".

**2026-09-29 and 2026-10-08, behind "Committed local edits to received
files":** the command has reviewed a committed local edit itself since
2026-09-29. An edit upstream changed elsewhere in the file has been
replaced by upstream's version since 2026-10-08; until then the two were
merged and kept without anyone judging it.

**2026-09-24, behind "Recording a difference kept on purpose":** Morgan,
2026-09-24: *"Every 'update vendors' should use that rule for every
conflicted file"*.

**2026-09-24, behind "Follow the upstream copy of this runbook":**
Incident, 2026-09-24: a consumer followed its own old copy of these steps
and missed a change to them that had already been published.

**2026-09-25, behind "Step 1 in full: making the source clone current":**
`main` has been the branch for every install since 2026-09-25. Morgan,
2026-09-25, `strength: decided`: *"Yes, switch all installs to main."* For
one day before that, 2026-09-24, installs had been split between `main` and
an older branch on an approval Morgan later called assent rather than a
decision; this move was made for every install at once so that cannot
happen again.

**2026-09-27, same heading:** step 3's refresh has written both pins itself
since 2026-09-27. A hand edit to the file that says which branch a repo
tracks is how a consumer update stopped halfway that day, engine on `main`
and catalogue on the older branch, asking a question nobody needed to
answer.

**2026-10-05, same heading:** one repo may follow `staging` instead, since
2026-10-05. Alex, 2026-10-05 (`strength: decided`), after measuring that a
change took about 25 minutes to reach `main` and a few to reach `staging`.

**2026-10-11, same heading:** since 2026-10-11,
[tools/precedent_update_driver.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_update_driver.py)
runs the update from a temporary
worktree of the newer commit when the clone's own code is behind.

**2026-09-21, same heading:** before 2026-09-21
`precedent_refresh_sources.py --apply` printed `applied.` and exited 0
however many sources it had declined, and four of them drifted 17 to 34
commits behind while every session start reported success.

**2026-09-14, same heading:** on not prefacing the sequence with a
`git switch` onto the pinned branch. Asked by Morgan, 2026-09-14 -- *"Maybe
it should even preface that command with `git switch
precedent-beta-v01`"* -- and answered no, for the reason that paragraph
gives.

**2026-09-15, behind "Step 3 in full: refreshing the engine":** since
2026-09-15 the refresh also covers `.claude/hooks/*.sh`. Before that date
the hook scripts were copied once at initial install and never refreshed
again, so a fix landing in one (the `freshness-guard.sh` shallow-clone
false-positive,
[its gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-09-13-on-a-shallow-clone-git-merge-base-between-two-different-bran.md),
is the incident that prompted this) never reached an already-vendored repo
no matter how many times "Update Vendors" ran. Until 2026-09-25 a hook a
declared source's adapters own (`commit-identity.sh`, `freshness-guard.sh`
from an individual source) was skipped, never recorded, and still counted
as missing, so the catch-up notice repeated on every refresh and every
engine file was rewritten.

**2026-09-25 and 2026-10-02, same heading:** since 2026-09-25 the refresh
adds the `HOOK_WIRING` entries a repo's `.claude/settings.json` lacks, and
since 2026-10-02 it also gives `freshness-guard.sh` the `base_branch`.
Since 2026-09-25 it also refreshes a consumer's `tools/bootstrap.sh`:
before this date nothing delivered a template change to an installed copy;
a real consumer ran two days without the session-start freshness check for
exactly that reason. Since 2026-09-25 it also refreshes the sections
`AGENTS.md` took from its template: before this date whatever the template
wrote at install was frozen: a template fix reached no installed repo, and
nothing said so.

**2026-09-27, same heading:** since 2026-09-27 a consumer's CI converges to
upstream and nothing is asked. Morgan, 2026-09-27 (strength: decided):
*"It should definitely definitely use the newer version from upstream ...
so it shouldn't ask. Asking creates doubt and confusion when there isn't
any."*

**2026-09-24 and 2026-09-19, same heading:** the refresh has covered a file
declared under `engine_paths` since 2026-09-24, and the check for a newly
vendored TODO migration tool or index generator has been part of it since
2026-09-19.

**2026-09-27, behind "Step 4 in full: the catalogue update":** until
2026-09-27 this step said "under a branch pin, the manual mirror" with no
exception for `main`, which sent a consumer session looking for a route it
did not need. `record` and `status` have read the source clone's committed
tree since 2026-09-27.

**2026-09-26, same heading:** a line upstream deleted itself is never
counted as lost, since 2026-09-26. The check used to read every line
upstream removed in between as dropped local work (301 of them on one
consumer, none real).

**2026-09-24, same heading:** on deciding every earlier decline again.
Incident, 2026-09-24: a dependent repo declined upstream's merge-keyword
practice as a duplicate of a personal rule. Upstream replaced it with a
broader one, two later syncs carried the old decline forward without
reading it, and a session refused a command the rule in force authorized.

**2026-11-02, behind "Steps 7 and 8 in full: reaching and naming the
sources":** until 2026-11-02 both the DONE output's line and step 8 said
"each declared source", and a session that followed them exactly in a
consuming repo saw the individual source and its shared set come back
`UNVERIFIED`. Until 2026-11-02 the step also told a session to attach every
source with access "push" first and fall back to `list_repos` only when the
attach was refused (Claude Code's auto-mode classifier refused 2 of 3,
2026-09-30); a push grant for a name check was always more reach than the
question needed.

**2026-11-01, same heading:** until 2026-11-01
[tools/precedent_source_names.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_names.py)
was in `CONSUMER_ENGINE_FILES` only, on the
reasoning that a set has no multi-source config, and step 8 told a session
in a set to skip the step; that day a session in a set that declares two
sources found the tool missing and ran it from the BestPractice clone.
Step 7's
[tools/precedent_source_credentials.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_credentials.py)
has always been in `ENGINE_FILES`.

**2026-09-14, same heading:** until 2026-09-14 the two tools' answers were
not about this repo, on the commonest consuming layout of all: an engine
vendored at `process/upstream/tools/` defaulted its root to the vendored
tree, which carries a `precedent.json` of its own, so step 7 named three
declared shared sources as missing at paths nothing had ever written to,
and step 8 left the same three `UNVERIFIED`. Both readings were specific
enough to be believed and both were about the wrong repository. Fixed at
the root rather than in the runbook, in `consuming_repo_root()`.

**2026-09-28 and 2026-10-06, behind "Step 9 in full: sources to add or
drop":** that the finding is never put to the person as an open question:
Morgan, 2026-09-28, strength: decided. That a declared set that is retired
is dropped by the update itself: Morgan, 2026-10-06, strength: decided.

**2026-09-24, behind "Step 10 in full: retiring legacy leftovers":**
Morgan, 2026-09-24 (strength: decided), *"this needs to be deleted from ALL
installs, the migration to the new precedent should [have] deleted this."*

**2026-09-28 and 2026-09-30, same heading, (c) and (d):** since 2026-09-28
the refresh repoints a renamed practice set itself, replaces the old
install's wrapper `tools/bootstrap.sh` when it carries nothing else, and
honours a difference recorded under `kept_template_divergences`.
`tools/bootstrap.local.sh` has held a repo's own steps since 2026-09-30.

**2026-10-31, same heading, (d):** since 2026-10-31 the reason alone is not
enough for a kept difference, and each block takes its own verdict.

**2026-10-07 to 2026-10-14, same heading, (d):** a change that is
formatting alone, or whose new wording the section already carries, re-pins
by itself since 2026-10-07: a consumer's two kept sections came back as
long lacks lists over links alone, and another stopped over a phrase it had
already adopted. So does a change that touches no line the section changed,
since 2026-10-08. `repin-kept --by-rule` since 2026-10-14, Morgan: "Let
repin-kept re-pin repo-specific differences without asking me". The reason
replaces the one from before the decision since 2026-10-13: a re-pin kept a
reason describing text that was gone.

**2026-09-25, same heading, (g):** Morgan, 2026-09-25: "In the migration
and updates, can we put a check explicitly for this?"

**2026-11-27: the dated asides left the Rule and the Detail.** What a
reader needs from each stayed there as a plain sentence; the incidents are
the paragraphs below, each naming the heading or step it stood behind. A
date still in the Detail is one a fact about Claude Code's auto mode, the
session's proxy or GitHub carries.

**2026-11-19, behind the Rule's NOTHING TO UPDATE outcome:** the sentence
that a landing branch ahead of `main` makes that move the next step carried
the tag "(2026-11-19)".

**2026-11-01, behind the Rule's paragraph on a copied-in set's files:**
the sentence that the first update with the engine adds what an older copy
lacked, one line per file, carried the tag "(2026-11-01)".

**2026-11-01, behind the Detail's opening definition of BP:** a quotation
that said "BP [BestPractice]" failed a Produce, and one repository had
added BP to its own glossary by hand.

**2026-10-13, behind "The phrase, the merge and auto mode":** a consumer:
the `--land` was refused, "Merge PR #N" had nothing to name, and the
person's own word for the step cleared it.

**2026-10-17 and 2026-10-08, behind "The one command and the BestPractice
clone":** the lowercase `../bestpractice` path came from a consumer's
session on 2026-10-17, where `../BestPractice` did not exist. The sentence
that the merge tool and the update's refusal of a vendored copy find the
clone by its origin carried the tag "(2026-10-08)".

**2026-10-09 and 2026-10-20, behind "What the command does, and its three
outcomes":** two sentences carried a date tag: that the update prints the
`git switch` command rather than switching itself, "(2026-10-09)", and that
a bare `--take` is refused with both flags named, "(2026-10-20)".

**2026-10-15, behind "Hook and settings changes need the person's own
words":** a consumer: "Yes approved" was refused, "Commit the
.claude/settings.json allow-list change" went through.

**2026-09-23, behind "Classic installs and unfinished migrations":** a
consumer took an update that left the repo classic on 2026-09-23 and still
had nothing in force.

**2026-10-20, behind "Step 3 in full: refreshing the engine":** the
passage saying a declaration under `local_ci_workflows` no longer keeps a
workflow in a consumer, and that `--keep-workflow` also drops the
declaration, carried the tag "(2026-10-20)". `precedent-beta-v01`, the
retired branch the same run lists, was retired on 2026-09-25.

**2026-09-15 to 2026-09-19, same heading:** on running the TODO migration
at the refresh that brings it in. This repo shipped both tools to every
consumer on 2026-09-15/16 and, once source sets turned out to need them
too, to every source set on 2026-09-19 -- and confirmed the same day that
most consumers had never run it, three or more days after it arrived.

**2026-09-14, same heading:** on noting the tip when one update goes into
more than one repo. A four-set rollout on 2026-09-14 ended a commit apart
with nobody having done anything wrong, and the one set left behind was
missing the reply gate the other three already had. Holding the others back
would have made all four miss it and removed the very difference that made
anyone look.

**2026-09-21, behind "Step 4 in full: the catalogue update":** that the
"restore it and re-record" move only works once the restore is committed
and pushed. Reported from a dependent repo that hit it twice in one hop,
2026-09-21, and verified here against the tool's own git calls rather than
taken on the report.

**2026-09-25, behind "Steps 5 and 6 in full: views and the landing branch's
check":** step 6 used to ask for the full check by hand, after a
regenerated AGENTS.md went out on 2026-09-25 with its version header
unbumped.

**2026-09-28 and 2026-09-30, behind "Steps 7 and 8 in full: reaching and
naming the sources":** that the tool alone leaves a public set `UNVERIFIED`
was measured 2026-09-28 and 2026-09-30.

**2026-09-20, behind "Step 10 in full: retiring legacy leftovers", (b):**
on never retiring a workflow by name alone. The 2026-09-20 sweep deleted nine
live checks by trusting names.

**2026-10-01, same heading, (d):** a consuming repository waived six
sections with one reason on 2026-10-01, and its copies lacked template
lines nobody had judged.

**2026-09-25, same heading, (d):** a fallback branch that names a person
"only when the individual source has not resolved yet" was tested
2026-09-25 on a scratch consumer with no individual source:
`commit-identity.sh` already set the right author from
`PRECEDENT_COMMIT_*` or the authenticated GitHub account; with neither, its
backstop refused the bot-authored commit rather than letting it through;
and with a second person's identity declared, the fallback overwrote it
with the named one.

**2026-10-01, behind "Steps 11 and 12 in full: verifying and
publishing":** on 2026-10-01 the merge went through and the very next
command, a read of the merged branch, was blocked as "Merge Without
Review", so a check left for after the merge never ran. The sentence that auto
mode refuses the merge itself carried the same date.

**2026-09-15, same heading:** an update replaced a consumer's hand-written
map and glossary under a message that named neither, and nobody noticed for
a month.

**2026-10-04 to 2026-10-09, same heading:** three consumers, 2026-10-04 to
2026-10-08, had even reads refused after auto mode refused the merge. A
consumer's merge failed on a 7-character expected head SHA on 2026-10-08
and started the same refusal. On 2026-10-09 a consumer's read-only
`git fetch` after a successful merge was refused as "Merge Without Review".

## Install
Before starting, name the layers this repo vendors and where each records
its provenance — usually a manifest per layer. If you cannot name them, you
cannot tell whether the update is complete, and step 2 is the step that
most often gets skipped.

Then run the sequence above, and report which layers moved and which did
not. "Updated" without naming the layers is the report that hides half a
job.

**Step 8 is the one nobody can discover from a failure**, because there is
never a failure to discover it from. Only the GitHub API answers it: it
carries the repository's current `full_name` in the response body, so a name
that has moved shows up as a mismatch against what this repo declares. Every
git operation follows the redirect silently and reports success.

Step 7 runs itself: [tools/precedent_vendor_engine.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_vendor_engine.py)
prints the same line after a `refresh` or a `status`, so an update made
without reading this file still surfaces a source nobody can reach
(practice: checkable-gets-checked). Asked for by Morgan, 2026-09-09, in the
thread that found a whole session running with no shared or individual
practices in force and no error anywhere.
