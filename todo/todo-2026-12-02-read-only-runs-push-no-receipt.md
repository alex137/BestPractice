---
slug:              todo-2026-12-02-read-only-runs-push-no-receipt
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
waiting_on:        "Morgan"
noted:             2026-12-02
closed:            null
---
## What

Should the deep check stop pushing a pass receipt by default from a run
that only reads? Today
[tools/precedent_push_check.py](../tools/precedent_push_check.py) pushes one
to the receipt branch on every pass unless `PRECEDENT_NO_SHARED_PASS=1` is
set, and [two-check-levels](../practices/two-check-levels.md) asks a reader,
a dry run or a scratch copy to set it.

**Proposed:** the push check pushes a receipt only when the current branch
has an upstream the session itself pushed to, and says so when it does not.

**Why:** on 2026-12-02 two read-only runs pushed one anyway, a reader's and
a worker's that was told to touch no branch but its own. A setting each
reader must remember is the kind of step
[upstream-fix](../practices/upstream-fix.md) asks to remove.

**Against:** a reader's pass then saves no other checkout a rerun of the
same tree.

This item closes when the default is changed, or kept with the reason here.
