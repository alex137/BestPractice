---
slug:            gotcha-2026-12-02-isolated-suite-fails-beside-a-sibling-practice-set
status:          live
noted:           2026-12-02
severity:        null
retired:         null
retires_when:    null
---
## Symptom

The full suite reports every check passed and still fails, on one line from the isolated run: "NOT ISOLATED -- the run added .precedent-shared-writing.precedent-clone.lock beside the copy, so it no longer matches a runner with no sibling clones."

## Story

**On a machine where a shared practice set sits beside this repository, the
isolated run fails although every check passed.** On 2026-12-02 a cloud
session ran `python3 tools/precedent_branches.py --run-tests` three times on
branches that changed only practice text and one counted anchor, and each
time all the shards were green and the run failed on that line alone. The
session start of that container had cloned the shared writing set beside the
repository. Inside the isolated copy, a step that resolves declared sources
took the clone lock for that set beside the copy, and the isolation guard
found the new file. None of the branches touched the code that clones, and
GitHub's own run of the same suite on `main` was green the same day.

It cost three suite runs of about ten minutes each before the line was read
for what it was, and a report that had to argue the failure was the
machine's.

## Fix

Read the shard lines first. When all three are green and this is the only
failing line, the failure is this machine's, not the change's; say so in the
report with the shard counts. Not yet fixed at the cause: the step that takes
the lock inside an isolated copy should not reach for sibling clones there.
