---
slug:            gotcha-2026-09-30-a-full-check-fails-on-author-identity-unknown-and-names-no-test
status:          live
noted:           2026-09-30
severity:        notable
retired:         null
retires_when:    null
---
## Symptom

`python3 tools/precedent_push_check.py` ends `FAILED -- verify_harness`, and
the report under it shows only a list of `SKIP (filtered out by
PRECEDENT_CHECK_ONLY/SKIP)` lines and timings. No test is named. Run again,
it may pass.

## Story

**2026-09-30, twice in one evening.** The push check runs the harness as
`--as-ci --isolated`: a fresh copy of the commit, with an empty `$HOME` and
no git identity, its shards running side by side in that one copy, and then
a short "not-applicable slice" run in place. The push check printed the
last 40 lines, which were the slice's skip list. The failure was further
up, in one shard: `verify_harness FAIL: could not create a scratch commit
... Author identity unknown`.

`_ref_including_worktree()` makes that commit only when the working tree
differs from HEAD. A fresh copy does not, unless another shard has just
written a file into the shared copy, and then it does for a moment. On a
person's own machine an identity exists, so the commit succeeded and the
stray file went into the snapshot unnoticed. In the isolated copy there is
none, so the run failed. Run on its own, the same shard passed and left
nothing behind, which is what pointed at the shards sharing the copy.

**2026-10-06, the same trap in a new fixture.** A Debut's isolated run
failed `check_harness_drops_inherited_git_repository_variables` with
`own=False`. Its child process imports `verify_harness`, which drops
`GIT_AUTHOR_*` on import, so the commit the fixture made had no author
where `$HOME` is empty. On a machine with a global git identity the commit
fell back to it, and the check passed everywhere but the isolated copy and
GitHub's runner. To reproduce one locally, run the check with an empty
home: `env -i PATH=$PATH HOME=$(mktemp -d) GIT_CONFIG_NOSYSTEM=1
PRECEDENT_CHECK_ONLY=<check> python3 tools/verify_harness.py`. The fixture
now names its author on the commit (`git -c user.name=... -c
user.email=... commit`). Any new fixture that commits should do the same.

**2026-12-25, the same race, a second time.** GitHub's test failed on `main`
([issue #1771](https://github.com/alex137/BestPractice/issues/1771)) with
`could not stage ... working tree onto a scratch index: fatal: unable to
stat 'render-titles-.../cable_sizing_model_v1.py'`. Two rendering checks made
their temporary folder inside the shared copy, and one deleted it while
another shard's `git add -A` was reading it. The September fix had closed
that one writer; any other check that writes into the copy reopened it.

## Fix

The scratch commit carries its own identity (it is never pushed or
checked out), so the snapshot no longer depends on the machine having one
(`check_worktree_snapshot_needs_no_git_identity`).

The push check's report now picks `SHARD FAILED` and a line like
`verify_harness FAIL: ...` as findings; it used to recognize only a line
that began with `FAIL`, so it showed nothing. **If a full check still fails
naming no test, read the isolated run itself:**
`python3 tools/verify_harness.py --as-ci --isolated`, and look for
`SHARD FAILED`.

The writer was the leak-probe check, which wrote `ZZ_leakprobe_fixture.md`
into the shared copy while its gate ran. Another session found it the same
night and moved those fixtures into a throwaway worktree (`3e7da369`), so
the race and its cause are both closed.

**Since 2026-12-25 the race itself is gone, whoever writes.** An `--as-ci`
run takes the snapshot once, before any shard starts, and hands it to every
shard (`WORKTREE_REF_ENV` in
[tools/verify_harness.py](https://github.com/alex137/BestPractice/blob/staging/tools/verify_harness.py)), so no shard reads the
shared copy's working tree while another writes to it. The two rendering
checks also keep their files outside the repository now.
