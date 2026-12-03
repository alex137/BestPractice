---
slug:              todo-2026-12-02-anchor-move-guard-in-the-basic-tier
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

Should the anchor-move guard run in the basic tier, the check a push to
`main` takes, as well as in the full check? Alex, 2026-12-02: "Yes" to
asking Morgan for this. Adding a check to that tier is Morgan's decision, and
each one carries his approval in `BASIC_CHECKS_APPROVED` in
[tools/precedent_push_check.py](../tools/precedent_push_check.py).

**What it is.** Since pull request #1679,
[tools/model_audit.py](../tools/model_audit.py) refuses an anchor whose recited
figure was changed or removed unless a commit on the branch carries
`Anchor-moved-by: <Name>, <date>: "<their words>"`. It runs inside the full
check (`scripts-assert-properties`), which GitHub runs after a push into
`main`. So a refit pushed straight to `main` is caught only afterwards.

**What it costs.** The guard alone took about 0.03 s here, and the whole
audit about 0.15 s, measured 2026-12-02 on this repository. That repository
has no anchors left now, so the cost is mostly in consumers that instrument
their own models.

**Against it.** Morgan closed the basic tier on 2026-10-16 to the bare
essentials and the leak gates. This guard protects a judgment that belongs
to the person, not the push's safety, and the full check already catches it
before the next Promote.

**The change, if yes:** a `model_audit_anchors` entry in
`BASIC_CHECKS_APPROVED` with his words and the measured time, running only
the guard (a `--anchors-only` mode), not the whole audit.

This item closes when Morgan answers either way.
