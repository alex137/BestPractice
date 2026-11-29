---
slug:              todo-2026-11-29-an-engine-vendored-before-october-still-moves-a-sibling-clone
kind:              manual
domain:            engine
severity:          medium
status:            open
disposition:       ask
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-11-29
closed:            null
---
## What

- [ ] **Run Update Vendors in each repository whose vendored engine predates 2026-10-07, so its own session start stops checking a sibling clone out onto another branch.** Reproduced on 2026-11-29 in a copy: a dependent repo that declares its universal source at `../BestPractice` ran `git -C <the engine's clone> checkout --quiet staging` from its vendored copy of [precedent_source_bootstrap.py](../tools/precedent_source_bootstrap.py), and left the engine's clone on an old commit. [tools/precedent_run_session_hooks.py](../tools/precedent_run_session_hooks.py) now switches such a clone back after a run from above; a session opened inside that repository runs the hook natively and nothing undoes it (needs: a session rooted in each such repository, since Update Vendors commits there; this repository cannot make a consumer run it).

To find them: in each repository beside a practice source, `grep -c "NEVER MOVED OFF ANOTHER BRANCH" tools/precedent_source_bootstrap.py` prints 0 for an engine that still moves a clone.

The reproduction and what the runner now does are in [the gotcha](../gotchas/gotcha-2026-11-29-one-repos-session-start-left-a-sibling-clone-on-another-branch.md).

## How It Closes

`status` becomes `done` when the grep above prints 1 in every repository the person works in beside a practice source, or the person says which are left on purpose.
