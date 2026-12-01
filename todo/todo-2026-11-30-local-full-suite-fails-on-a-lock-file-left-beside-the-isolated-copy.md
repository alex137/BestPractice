---
slug:              todo-2026-11-30-local-full-suite-fails-on-a-lock-file-left-beside-the-isolated-copy
kind:              analysis
domain:            engine
severity:          medium
status:            open
disposition:       wait
remind_on:         null
blocked_on:        "out of scope -- a session with time for it: each look costs a ten-minute suite run, and the session that found this was sent to get the test on main passing"
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-11-30
closed:            null
---
## What

- [ ] **Find the test that takes the shared writing set's clone lock during an isolated run, and stop it reaching outside the isolated copy.** The full suite run in a session reports failure after every test passes, so a session cannot get a passing local result before landing. (needs: out of scope -- found by a session sent to get main's test passing, whose time went to that; each look at this costs a ten-minute suite run)

What happens: [tools/verify_harness.py](../tools/verify_harness.py) run with `--as-ci --isolated` copies the tree to a temporary folder with no sibling clones, runs the three shards there, and afterwards compares the folder beside the copy with what was there before. All three shards finish with `0 failed` and the line `all 3 shard process(es) green`. The run then prints `NOT ISOLATED -- the run added .precedent-shared-writing.precedent-clone.lock beside the copy`, and [tools/precedent_push_check.py](../tools/precedent_push_check.py) records the step as failed. GitHub's test is not affected: it runs `--as-ci` without `--isolated`.

The lock's name comes from [tools/precedent_clone_lock.py](../tools/precedent_clone_lock.py), which puts a lock beside the path of a clone that is not there yet. Two tools take it: [tools/precedent_source_bootstrap.py](../tools/precedent_source_bootstrap.py), before it clones a declared practice set, and [tools/precedent_update.py](../tools/precedent_update.py). So some check in the suite runs one of them against the isolated copy itself, which declares the shared writing set, and the tool takes the lock for a clone beside the copy. Which check does that is not yet known. The address of the shared writing set was added to this repository's own list on 2026-11-30, the evening the finding first appeared, and that is the first place to look; it is a lead, not a finding.

How to reproduce, in a cloud session rooted in this repository with the shared writing set attached beside it:

```
python3 tools/precedent_branches.py --run-tests BRANCH
```

It takes about ten minutes. Seen twice on 2026-11-30, on commits `f6b2becf1960` and `1ae0da908dd1`; on the second every shard passed and the lock file was the only finding. A faster route once a suspect is named: run that one check with `PRECEDENT_CHECK_ONLY=NAME python3 tools/verify_harness.py --as-ci --isolated` and look for the same line.

## How It Closes

`status` becomes `done` when the check that takes the lock is named here, it no longer writes beside the isolated copy, and `python3 tools/precedent_branches.py --run-tests` on a branch whose tests all pass reports a pass in a session with the shared writing set attached.
