---
slug:        upstream-fix
title:       "Every fix removes its cause, lives where it survives, and reaches the origin and every copy"
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "About whatever fix is in front of the session, in any file -- no path narrows it, and whether a file is a copy is a fact about its history that no glob can see. Its work (finding the cause, choosing where the fix lives, fixing the origin and the copies) happens inline. Reached through the occasion index and the `review` and `reply` gates. Decided: 2026-09-24, when the practice landed; checked again 2026-10-01, when durable-fix and fix-the-original merged into it, and the glob still holds."
occasion:    "fixing anything, adding a check or exemption, or rewording for a check"
gates:       ["review", "reply"]
gates_why:   "`review` catches it while the fix is being chosen, the only moment the origin and the durable home are cheap to pick. `reply` catches the reporting half: a band-aid called one, every copy named, a check-only fix or a new exemption not presented as done."
index_clause: "fix the cause where it lives, and the origin and copies; name a band-aid"
index_required: true
checked_by:  "tools/precedent_check.py"
defines:     ["the origin artifact"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-09-24"
approved_by: "Morgan, 2026-09-24 -- coined the phrase and wrote its meaning
  himself: \"I'm asking you explicitly: 'The change you've recommended or
  that you did in this session, or are about to do -- in addition to fixing
  the issue now, will that change fix the core issue that caused this? If
  not, what will? For example, do any templates need to be changed, or
  anything in other repos that generate anything else need to be changed,
  particularly anything vendored in here? Let me know how you want to fix
  the root issue (or if you see fit do it); and if you need anything in a
  session rooted in a different repo, then just follow the 'prompt please'
  instructions to give those to me.'\" Authorized in the same message:
  \"Go update.\" Command phrase retired by Morgan, 2026-10-01: \"I think
  we should remove 'Upstream fix' and replace it with something else. I
  never use it ... now I'm instead trying to get you to do that all the
  time!\" durable-fix (Morgan, 2026-09-08) and fix-the-original (Morgan,
  2026-09-12, strengthened 2026-09-28) merged in, Morgan, 2026-10-01:
  \"Go, merge them, then Booked into pre-staging.\""
strength:    decided
---
## Rule
**Every fix a session reports answers this, without being asked: will it
stop the same cause producing the problem again?** A fix is not done when
the symptom goes away. It is done when the cause is gone, in a place that
survives, at the origin and in every copy. It is about the change in front
of the session: the one it recommended, made or is about to make. Looking
back over a whole session for causes upstream is
[root-issues](root-issues.md). Each point's full text is in Detail, under
"Points 1 to 6 in full", "Point 7 in full" and "Points 8 and 9 in full".

**Where the cause lives:**

1. **Say plainly whether the change fixes what produced the problem, or
   only this instance of it**, in the words
   [fix-says-cause-or-instance](fix-says-cause-or-instance.md) gives.
2. **If only the instance, look for the cause before answering**: a
   template the broken file was made from; a generator (a script, hook or
   build step, here or in another repo); something vendored in, which the
   next `Update Vendors` brings back broken; a practice or instruction that
   steered a session wrong.
3. **Fix the root yourself where you can reach it and the fix is sound.**
   Where it is a judgment call, say how you would fix it and why, and let
   the person decide.
4. **Hand a part that needs a session rooted in another repository back as
   a [Prompt Please](prompt-please.md)**, with no merge authorization unless
   the person gave one for this handoff. **First check that the thing lives
   there:** read that repository for the file or record the finding names.
5. **A check that catches the problem later is not the fix. Remove what
   made the mistake possible**: a second copy kept in step by hand, a manual
   step, a misleading instruction, a list someone must remember. Add a check
   only for the part that cannot be removed, and say which part.
6. **Any new exemption is a sign the root fix has not been made.** Teach
   the check if it can learn. Only when it cannot, add the exemption with a
   `root_fix`, hand off the root fix, and tell the person. **Rewording
   text a check flagged is an exemption too, when the text already does
   what the check's rule asks**: fix the check, never the text, and name
   any rewording made meanwhile as a band-aid.

**Where the fix lives:**

7. **Default to the fix that survives, and call anything less a band-aid.**
   The rungs: a committed file; a generated file committed with its
   generator; machine or container state; this session's memory. Below the
   first rung, say "band-aid", never report it as the fix, and record the
   durable fix as an open item naming what blocks it. **A local fix to a
   received file is allowed when it cannot wait**, with the upstream fix
   saved as a Prompt Please in a `todo/` item naming the file and given in
   the reply; upstream's own fix replaces it once it lands. **A check never
   skips a vendored file silently**: it reports the finding as upstream's.

**The origin and every copy:**

8. **Fix the origin first, then every copy, and name them all in the
   reply.** An origin in another repository is fixed there in the same turn:
   request access and open the pull request
   (`python3 tools/upstream_fix.py PATH`). That is never a `blocked-on`
   reason ([todo-is-a-handoff](todo-is-a-handoff.md)).
9. **When one gate passed what a later one failed, that difference is its
   own bug, and its fix ships with this one.**

## Detail
**The cause can be a process, not a file**: a generator that keeps writing
the bad output, a practice that keeps steering sessions wrong. That is the
case a search for the broken file alone never finds.

**"Upstream" means wherever the cause lives, not just the upstream repo.**
Most often the cause is in a template or engine file this repo takes from
the repo that vendors its practice layer to it. But the cause can equally
be a generator in this same repository, or a rule in this repository's own
practices. When the root fix changes what a repo ships to others,
[vendor-rollout-disclosed](vendor-rollout-disclosed.md) applies as well:
say whether the fix has to reach the repos vendoring this one, and whether
their next `Update Vendors` will actually carry it.

**Two cheap questions place a fix on the ladder in point 7**: *does this
survive a fresh container?* and *does a person who was not here get it
without being told?* A fix that fails either is on rung 3 or below. A
durable fix can be genuinely out of reach (it needs someone else's
approval, access that was requested and refused, a decision nobody has
made); that is a legitimate reason for a band-aid, and exactly the case
where saying which one you applied matters most.

**The case point 8 exists for is the instantiated copy**: a file born from
a template or copied between repos, that nothing regenerates and no
manifest tracks. It is a committed file, so point 7 passes it, and it is
not generated, so [generated-edit-goes-upstream](generated-edit-goes-upstream.md)
never fires on it. **"The same mistake" counts, not only the same file**: a
wrong argument copied into five hooks is one origin and five copies even
where the five files are otherwise unrelated. Points 2 and 8 together are
one search, and point 9 is one comparison: what the gate that passed had,
or lacked, that the gate that failed did not (a machine with a module
installed, a directory with the other clones beside it). A session that
cannot find an origin in one search says so and moves on.

**Before any edit, a different rule applies.** When the bug is upstream and
this repository only holds a copy,
[upstream-bug-stops-here](upstream-bug-stops-here.md) stops the local edit
and hands the fix to the owning repository. The points here are for the
fix that does get made.

**Doing the root fix follows the authorization already in force.** This
rule licenses making the root fix. It does not add a push or a merge
authorization of its own. When the person's go-ahead to land it covers the
work, the root fix lands with it. When nothing does, commit it and say it
is ready to land.

**It is not a licence to widen scope.** The durable fix to a one-line typo
is committing the one-line typo, not building a linter for it;
[checkable-gets-checked](checkable-gets-checked.md) decides when a rule
earns a mechanical check. **When there is no deeper cause, say so.** A
one-off typo has no upstream. Don't invent a template to blame, and don't
make a change just so the answer looks thorough
([no-invented-specifics](no-invented-specifics.md)).

The headings below from "The opening in full" on give the Rule in full. The Rule names each heading where it needs it.

### The opening in full

**Every fix a session reports answers this, without being asked.** "Will
this stop it happening again?" and "is that the real cause?" ask for it out
loud; the answer is owed either way. **A fix is not done when the symptom
goes away. It is done when the same cause cannot produce it again**, in a
place that survives, at the origin and in every copy. (Looking back over a whole session
for causes that live upstream is [root-issues](root-issues.md).)

It is about **the change in front of the session**: the one it recommended,
the one it already made, or the one it is about to make.

### Points 1 to 6 in full

**Where the cause lives:**

1. **Does that change also fix whatever produced the problem, or only this
   instance of it?** Say which, plainly. "Yes, the cause was here and this
   removes it" is a complete answer when it is true.
2. **If not, where does the cause live?** Look before answering, in at least
   these places:
   - **a template** the broken file was made from;
   - **a generator**: a script, a hook, or a build step that writes the
     broken output, whether in this repo or another one;
   - **something vendored in**: a file this repo copied from an upstream
     repo. Fixing the copy here leaves the upstream wrong, and the next
     `Update Vendors` brings the bug back;
   - **a practice or instruction** that told a session to do the wrong
     thing in the first place.
3. **Fix the root yourself where you can reach it and the fix is sound.**
   Where it is a judgment call, say how you would fix it and why, and let
   the person decide.
4. **For any part that needs a session rooted in a different repository,
   hand it back the way [Prompt Please](prompt-please.md) says**: one
   paste-ready block, with the seed root and the repos to attach said once
   more in plain prose outside it. Under that rule, the block carries a
   merge authorization only when the person gave one for this handoff.
5. **A check that catches the problem later is not the fix. Remove what
   made the mistake possible.** Ask what let it happen in the first place:
   a second copy of something that has to be kept in step by hand, a manual
   step no tool does, an instruction that steers the wrong way, a list
   someone has to remember to update. Remove that. Add a check only for the
   part that cannot be removed, and say which part that is. Example: new
   practices kept arriving without an entry in a second routing file, and a
   full check caught it later; the fix was to move the reason into the
   practice file itself, so there is no second file to forget.
6. **Any new exemption is a sign the root fix has not been made.** Before
   adding an exemption, allowlist or waiver entry to any check, ask why the
   check is wrong about this case, and teach the check if it can learn.
   Only when it cannot, or not in this session, add the exemption with a
   `root_fix` saying which, hand off the root fix with
   [Prompt Please](prompt-please.md), and tell the person either way.
   `precedent_check.py --only upstream-fix` refuses a new
   entry in a `precedent.json` exemption list without a `root_fix`. Once
   the root fix lands, the `not_binding` entry is named for removal: a
   `not_binding` check that would now pass or skip without its entry is
   printed as `STALE EXEMPTION` by `precedent_check.py --stale-exemptions`,
   by a full sweep or `--only` run, and in Update Vendors' warnings.

   **Rewording correct text to get past a check is the same move, made
   where nothing records it.** When a check flags text, first ask whether
   the text already does what the check's rule is for. If it does, the
   check is wrong: teach it, in the repository that owns it, in this
   session where you can reach it, or hand it off. A rewording made so
   the work can move meanwhile is a band-aid, said as one, with the
   check's fix filed in the same turn. A quotation is never reworded for
   a check at all: its words are the person's.

### Point 7 in full

**Where the fix lives:**

7. **Default to the fix that survives, and call anything less a band-aid.**
   Ranked by how long it lasts:
   1. **a committed file**, which reaches every machine, session and person;
   2. **a generated file** committed alongside its generator;
   3. **machine or container state** (a `git config`, a path outside the
      repo, an environment variable), which dies with the container;
   4. **this session's own memory**, gone when the session ends.

   Anything below the first rung is a band-aid, however correct. When only
   a band-aid is available right now, say so in those words, never report
   it as the fix, and record the durable fix as an open item naming what it
   is blocked on.

   **When it cannot wait, fix it here, and save the upstream fix as a
   [Prompt Please](prompt-please.md).** A local workaround to a file this
   repo receives (an engine file, a vendored copy) is allowed when the fix
   is urgent. In the same turn, write the upstream fix as a Prompt Please,
   save it in an open item under `todo/` that names the file (a
   `## Prompt Please` section, the block in a fence), and give it in the
   reply, so the person takes it upstream when it suits them.
   `precedent_check.py --only upstream-fix` refuses an edited engine file
   with neither that item nor one linking the upstream pull request.
   **The quick fix ends when upstream has its own**: from then on
   upstream's version replaces it, keeping only what is this repository's
   own, without asking ([vendor-update-runbook](vendor-update-runbook.md),
   "Upstream's version is the default").

   **A check never skips a vendored file silently.** What it finds there is
   upstream's to fix and never fails this repo, and it is still reported,
   as upstream's: a skip nobody sees is how a broken copy ships to every
   repository with nobody noticing.

### Points 8 and 9 in full

**The origin and every copy:**

8. **Who else has a copy?** Every other place the same file, or the same
   mistake, went. **Fix the origin first, then the copies, and name all of
   them in the reply.** An origin in another repository is fixed there in
   the same turn: request access if it is needed and open the pull request
   (`python3 tools/upstream_fix.py PATH` sets it up). Another repository,
   or access the session can request, is never a `blocked-on` reason
   ([todo-is-a-handoff](todo-is-a-handoff.md)); an open item about it only
   waits on that pull request, and links it -- or, for a fix that could not
   wait, holds the saved Prompt Please (point 7).
9. **What should have caught it earlier, and why didn't it?** When one gate
   passed what a later one failed (local green but GitHub red, one
   checkout's gate green and another's red), **that difference is its own
   bug, and its fix ships with this one.**

## Why
A fix that removes the symptom and leaves its cause behind costs the
person twice: once now, and again when the same thing breaks somewhere
else and nobody remembers it was already diagnosed. The diagnosis is the
expensive part, and a band-aid throws it away while looking like progress.

**The cost is paid in a different repository from the one that saves it**,
which is why no single session sees it. In a setup where
one repository vendors templates, hooks and practices into several others,
the cause of a problem is often in a different repository from the one
where it showed up, and the recurrence lands on someone else, months later,
looking like a new bug. A session that fixes only the local copy, or only
this container, has genuinely solved its own problem; only the person
watching the same issue arrive for the third time can see that nothing was
fixed.

## Story
**Three practices, merged 2026-10-01.** Each began as Morgan asking for the
same thing from a different side, and by the time they sat side by side
they opened with the same sentence and each paid for its own Why. He asked
whether they were redundant and approved the merge: *"Go, merge them, then
Booked into pre-staging."* Strength: decided.
`durable-fix` and `fix-the-original` keep their files, with their full stories, as merged stubs pointing here.

**Where the fix lives (point 7), 2026-09-08.** *"I prefer permanent fixes
... I dislike band-aids in which hours later the same issue reappears!"* A
session had found a stale clone of a practice source in one container,
repointed it, and reported the problem handled. It was handled for that
container only: the config naming the clone is per-container, so the next
one would start stale the same way. The durable fix was one merge on the
source's own default branch. Same problem, same session, two fixes an
order of magnitude apart in reach, and the cheaper one was reported first.

**The origin and every copy (points 8 and 9), 2026-09-12 and 2026-09-28.**
*"I often have to remind you, make this change not just in this file, but
in the original template that led to it."* `commit-identity.sh` had been
found one version behind in all five private practice sets, which is what
a template fix that never went back to the template looks like from
outside. Point 9 came on 2026-09-28, after a shared set's check crashed on
GitHub's runner for want of PyYAML while the local push check had passed
the same tree, because the local machine had the package and the consumer
CI template never installed it. Both times the bug that mattered was the
gap between a gate that passed and one that failed. Morgan: *"can we make
that practice stronger"* (strength: decided).

**Where the cause lives (points 1 to 4), 2026-09-24.** Coined as the
"Upstream fix" command, for a question he found himself asking in full
after fixes: will this fix the core issue, and if not, what will? He named
templates, generators in other repos and anything vendored in as the
places to look, and routed cross-repo work through
[Prompt Please](prompt-please.md). Strength: decided.

**Points 5 and 6 came from one session's own misses** (2026-09-29). Five new
practices failed a staging test for having no routing entry; the session
added the entries, and Morgan asked why the fix was a check and not the
cause: *"preventing that sort of issue is more important than just checking
later ... in addition to add checks to find it later, fix what actually
caused the problem originally."* The same session had also exempted a
set's whole root from the file-name separator check, when the check simply
did not know two names were fixed by engine tools. *"Maybe whenever we need
to add an 'exemption' of any sort anywhere, we always use that as an
example of a root fix opportunity."* Both root fixes shipped with the rule.

**Point 8's unreachable origin, 2026-10-06.** It used to end "an origin
this session cannot reach is a `blocked-on` item naming the repository",
and sessions read "cannot reach" as "has no push access yet": in one
consumer four such items sat for one to two weeks, each an hour's fix. S.
Alexander Jacobson: *"Then let's figure out how to make sure fixes are made
at commit time."* Point 8 now says to request the access and open the pull
request in the same turn, and doc_lint.py refuses an open item about an
upstream fix that links none ([todo-is-a-handoff](todo-is-a-handoff.md)).
Strength: decided.

**Retired as a command, 2026-10-01.** Morgan had stopped saying "Upstream
fix": he wanted the root fixed every time, and asking for it one fix at a
time had become the wrong shape. What he did keep asking, by pasting the
same paragraph into session after session, was whether anything the
session had run into should go back upstream; that became
[root-issues](root-issues.md). Points 1 to 4 became standing rules here the
same day. Strength: decided.

**Silent skips and saved prompts, 2026-10-08.** 320 links in the catalogue
copy every consumer receives pointed at files the copy leaves out. Nothing
reported them: BestPractice's own check judged the copy by a stale rule,
and every consumer's link check skipped vendored files on purpose, so the
one place the breakage showed was a consumer's hand-written light check.
Asked how to enforce root fixes more strongly, Morgan took the first half
of the proposal and replaced the second: *"(a) yes let's do it and (b) no
because sometimes it's urgent and you need to do how about this idea: what
if they can fix it BUT they also must do a prompt please so the user can
easily bring it upstream at his convenience later."* So a vendored file's
findings are reported, never failed and never hidden, and a local
workaround to an engine file is allowed with a saved Prompt Please beside
it. Strength: decided.

**2026-10-31: the Rule cut to what a session must do.** The Rule had grown to 1,006 words; it now holds the nine points, each in a sentence or two, in 523 words (both counted with `wc -w` over the section). Every paragraph it held moved word for word into Detail, under the headings the Rule names; nothing was deleted. Morgan asked for the longest Rules to be reviewed and shortened this way, and approved it (strength: assented); his words are in [todo-2026-10-30-very-deep-check-findings](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-30-very-deep-check-findings.md).

**2026-11-01: rewording for a check is an exemption.** The acronym check
accepted only the rule's own example form, *long form (ACRONYM)*, from the
day it was written. For three months every session it flagged reworded
the text instead: five documents here came to say "BestPractice (BP)",
one session glossed an abbreviation beside Morgan's quoted words in an
approval record, and a consumer added the term to its own glossary by
hand. None of it read as "fixing", so this practice never loaded. Asked
why the mistake happened and how to stop it, Morgan approved the fix:
*"Also, act on the plan, including booked."* Strength: decided.

**2026-11-05: the index line was shortened** to the wording a reduction pass proposed, same meaning (S. Alexander Jacobson, 2026-11-05 (strength: decided): "Actually apply your suggested rows", on the reduction pass of 2026-11-04).

**2026-12-02, a finding sent to the wrong repository.** A finding about
stale counts went to a shared set, and the person was asked to start a session to
fix it there; the counts were in the consuming repository's own registry
and had never been in the set. Step 4's check that the thing lives there
answers it.

## Install
**Where the answer goes: [The Boildown](the-boildown.md)'s fix line**,
which opens with "Root fix:" or "Band-aid:" whenever a reply made or
recommended a fix and names the root fix beside every band-aid. Point 7
decides which label is true; then apply
[verify-postcondition](verify-postcondition.md) to the durable claim
itself: not *"the command succeeded"* but *"a fresh checkout gets this"*.

**Finding the origin** is `grep -rl "<a distinctive line from the file>"`
across the repo and any attached sources, or a look for a `templates/` copy
of the same basename. A fix that touched an origin and three copies is four
entries in the reply's files list ([reply-links-files](reply-links-files.md)).

**What is checked.** Point 6: `precedent_check.py --only upstream-fix`
compares each exemption list in `precedent.json` (every `*_exempt` key, and
`not_binding`) with the base branch, and refuses an entry that is new there
and has no `root_fix`. Entries that were there before are left alone until
someone touches them. The rest is a judgment about the problem, not a
property a script can see in the diff. A check for drifted copies was built
and run on 2026-09-12 and declined: same-basename divergence fired on a
hundred correct files, and template-to-copy similarity was red on two
copies that legitimately differ and say why in their own headers.
**Divergence is not the signal; a provenance stamp would be**, and that
design is filed in [todo/TODO.md](https://github.com/alex137/BestPractice/blob/staging/todo/TODO.md).
All nine points reach every fix through the `review` and `reply` gates.
