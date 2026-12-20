# Running the closing-check shadow pilot

This is an opt-in observation tool, not selective enforcement. The approved
[settings and prediction](PREDICTION.md) were committed before the fixtures ran.
The current reply check, close detector, advisory output, separate Git safety
hook, push and landing checks are authoritative and unchanged in every mode.
No selective mode exists; an unknown value uses the original full path.

## Run

1. Review the pilot branch and select one adopting project's controlled
   environment. Do not update other vendors or enable selective behavior.
2. Give the coordinator's hook environment
   `PRECEDENT_STOP_PILOT=baseline` for at least 40 scheduled wakes.
3. Without changing models, interval, source pins or the report protocol,
   change the hook environment to `PRECEDENT_STOP_PILOT=shadow` for at least
   100 scheduled wakes. Keep an external count of expected hook invocations
   and label workload strata in an operator-owned record.
4. Read the local metrics-only log at
   `$(git rev-parse --absolute-git-dir)/precedent-stop-pilot.jsonl`.
   In a fresh container the log may not survive. Collect each container's
   numeric records before it ends. Do not commit the live logs.
5. Unset `PRECEDENT_STOP_PILOT` to remove observation on the next Stop. There
   is no enforcement change to roll back. Do not replay the actual Stop hook
   on a production transcript: it may write its usual outcome records.

A Linux environment supporting `stat -Lc`, `timeout` and Bash 5's
`EPOCHREALTIME` is needed for complete measurements. Missing tools, no repository, Stop repair bypass,
a missing sidecar, a log write failure or a 30-second observation timeout may
mean a missing row or unknown measurements; reconcile the count. Missing
rows never qualify as successes.

## What is measured

- Actual incumbent reply, close and advisory step wall seconds and return
  codes. `-1` means the step was not executed; `null` means no reliable time.
  `stop_s` spans the measured portion after the shell resolved the repo
  and before telemetry; it does not include Git safety or initial setup.
- Shadow-only paired read-only replay: the six existing transcript views vs
  the same functions on one validated snapshot, after the real hook has run.
  The role resolution and live reply predicates are not replayed. The
  replay compares facts, not a second blocking verdict.
- Shadow close plan: resolve current declared predicates and reuse the
  detector's archive-phrase match. Only a proven nonmatch proposes an
  omission; compare that omission with the actual incumbent exit code.
  The full detector still runs, including any expensive signals. No
  advisory omission is proposed yet.
- `comparison: mismatch` blocks promotion. `match` means the proposed
  omission agreed with a zero exit, `retained` means the detector remains
  necessary (not an independent equivalence claim), and `unknown` means
  fallback. `facts_equal` is recorded when the replay completed. A
  configuration change during observation can make a comparison ambiguous;
  keep source pins fixed within a measurement period.
- `observation_s` is measured inside the telemetry process; it excludes
  the process's startup and final log append. Measure the entire hook
  externally as well before claiming any net savings. Wall clock changes
  can invalidate shell timings.

Collect provider spend, token categories, work counts and event-to-action
latency independently. The local telemetry has no coordinator session
identifiers or private messages, so the operator must maintain the mapping
to eligible scheduled wakes. Do not extrapolate savings from synthetic
fixtures, or compare unrelated workloads without matching strata.

## Tests and status

Run the focused synthetic tests:

```sh
python3 evals/coordinator/closing-checks/test_shadow.py -v
```

They are also registered as `check_closing_check_shadow_pilot` in the
verification harness. These fixtures use an isolated Git repository and
simulated subprocess exit codes to test the actual Stop adapter. The pure
reply and close-detector tests exercise the real modules. They are not live
agent product measurements.

The pilot does not yet test a real project's dirty tree, landing gates,
refusals, account spend or scheduling latency. Those existing checks are
untouched, and the preregistered live and failure cases remain to be run.
