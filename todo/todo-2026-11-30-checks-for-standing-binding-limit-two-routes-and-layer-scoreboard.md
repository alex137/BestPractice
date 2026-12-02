---
slug:              todo-2026-11-30-checks-for-standing-binding-limit-two-routes-and-layer-scoreboard
kind:              decision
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
noted:             2026-11-30
closed:            null
---
## What

- [ ] **Decide whether the engine's model audit should carry four checks that today exist only as prose, and build the ones it should.** Four rules written 2026-11-30 each say what a check could read, and none of the checks is built (needs: a decision on a registry convention the engine would have to read, since each check depends on fields only a project's own registry holds).

The four, each with the rule it serves:

1. **Standing** ([numbers-are-sourced](../practices/numbers-are-sourced.md), "Standing, in full"). Refuse a registry entry with no standing field, and a generated block that prints a figure whose computed standing is a stand-in or worse with no marker beside it.
2. **The binding limit** ([rate-is-the-least-of-its-limits](../practices/rate-is-the-least-of-its-limits.md)). In a script that prints a rate, assert that the figure equals the least of its listed limits and that the output names the one that binds.
3. **Two routes** ([verify-decomposition](../practices/verify-decomposition.md), "Two routes, in full"). Refuse a pair of routes declared in the registry that no script compares, and a comparison with no stated tolerance.
4. **The layer scoreboard** ([specify-a-layer-before-building-on-it](../practices/specify-a-layer-before-building-on-it.md)). Refuse a build that prints a higher-layer figure while the lower layer's scoreboard is short of full.

What has to be decided first: [tools/model_audit.py](../tools/model_audit.py) runs each script's own `self_check()` and knows nothing about a registry's shape. Checks 2 and 4 can be written today inside a project, as assertions in its own scripts and build. Checks 1 and 3 need the engine to know where a project's registry is and what its standing and route-pair fields are called, which is a convention nobody has chosen. The options are a declared registry path and field names in `precedent.json`, or leaving all four to each project's own audit and saying so in the four practices.

## How It Closes

`status` becomes `done` when each of the four is either built, with a planted violation in the harness showing it fires and `checked_by` set on its practice, or recorded here as left to the project's own audit with the reason, and the practice's Detail says which.
