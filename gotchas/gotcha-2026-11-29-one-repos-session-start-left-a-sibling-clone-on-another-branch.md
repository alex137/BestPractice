---
slug:            gotcha-2026-11-29-one-repos-session-start-left-a-sibling-clone-on-another-branch
status:          live
noted:           2026-11-29
severity:        notable
retired:         null
retires_when:    no repository beside a practice source carries an engine vendored before 2026-10-07
---
## Symptom

After `python3 tools/precedent_run_session_hooks.py` is run by hand in the
folder above several clones, the BestPractice clone is on `staging`, at an
old commit, where it had been on `main`. Nothing printed says so. Its
reflog shows `checkout: moving from main to staging`. Any session that then
reads rules from that clone reads old ones.

## Story

2026-11-29, while measuring what the user-level hooks cost
([the restart trap](gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository.md)).
Nothing was written from the clone before the move was noticed.

Reproduced in a copy of the folder, with a logging stand-in for `git` ahead
of the real one on the path. With the engine's clone alone under the
folder, it stayed on `main`. With its neighbors copied in, one run moved
it. The command was `git -C <the engine's clone> checkout --quiet staging`,
run by a dependent repo's own session-start hook: that repository declares
its universal source at `../BestPractice`, and its vendored copy of
[precedent_source_bootstrap.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_bootstrap.py)
predates 2026-10-07, when the engine
stopped moving any existing clone between branches. The runner did what it
is for. It ran each repository's own session start, and one of them still
carried the old behavior.

So the engine's own fix had not failed. It had not arrived. A fix that
lives in a vendored file is only as current as the last Update Vendors in
each repository that holds a copy.

## Fix

The runner now notes the branch of every repository under the session's
folder before any hook runs. After each repository's hooks, any other
repository found on a different branch is switched back when nothing
tracked is uncommitted there, and the line it prints names both
repositories and says to run Update Vendors in the one whose hook did it.
A repository with uncommitted tracked changes is left exactly where the
hook put it and named, with the command that moves it back
([repair-cannot-discard-work](../practices/repair-cannot-discard-work.md)).
Asserted in `check_session_hooks_put_back_a_repo_another_repos_hook_moved`.
Rerun on the copy, the clone ended on `main` and the line was printed.

This covers a run from above. A session opened inside a repository that
carries the old engine runs the same hook natively, with no runner in the
way, and still moves the sibling. Only Update Vendors in that repository
ends that
([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-29-an-engine-vendored-before-october-still-moves-a-sibling-clone.md)).

By hand: `git -C <clone> reflog -3` shows the move, and
`git -C <clone> checkout main` undoes it when the tree is clean.
