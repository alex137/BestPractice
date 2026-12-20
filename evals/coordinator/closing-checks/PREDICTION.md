# Closing-check pilot: preregistered settings

Approved 2026-12-19 (Pacific time): instrumentation and shadow mode only.
Baseline engine: 326671349decf984e180f4906538aad55bd0940f.
Related decision: [selective closing checks](../../../todo/todo-2026-12-17-closing-checks-run-only-affected-steps.md).

## Prediction

Repeated transcript decoding and unneeded close detection account for a measurable share of the Stop hook overhead. Retaining the full reply, git safety and landing checks should retain every existing blocking verdict. The proposed candidate avoids close detection only when its declared archive predicates cannot match a complete transcript. It reuses a single transcript snapshot for pure reply facts. Advisory output and third-party gates stay unchanged until separately proven redundant.

## Protocol

- At least 40 baseline scheduled wakes, then at least 100 shadow wakes over at least two working days, in one adopting project. Keep model, interval, installed practice sources, workload strata and worker limits comparable. The operator labels scheduled/urgent, idle, routine, blocked, landing and archive cases outside the transcript.
- Full enforcement is authoritative in both arms. No selective enforcement, live adoption, worker dispatch, receipt writes or vendor rollout is approved here.
- Compare the reply fact values before any side effects and the proposed close-detector omission against the observed full close-detector return code. A proposed omission must correspond to an actual zero exit. Unknown input is a fallback, not evidence of equivalence. Do not re-run a side-effecting reply check against live state.
- Capture per-step wall time, telemetry overhead, selection cost, reply-fact replay times, refusals and fallbacks. Compare paired fact replay separately from the actual Stop wall time; counterfactual estimates are not realized savings. Obtain account-reported coordinator cost, tokens and action latency separately, without copying raw transcript or private account details into this repository.
- Redact records to metrics only. Do not commit live logs. Include timeout/failure observations and incomplete measurements; do not treat missing observations as passes.

## Acceptance criteria for a later decision

Zero missed blocking violations, false refusals in replay, omitted mandatory checks, or lost landing coverage. Every unknown input falls back. Median closing wall time at least 25% lower, net coordination overhead per wake at least 10% lower, p95 wake latency no more than 10% worse; include selection and instrumentation cost. These performance gates cannot be established by shadow projections alone. A mismatch blocks promotion, is diagnosed, and requires a new shadow run. Rollback must restore full checks before the next wake.

After successful shadow results, ask before a three-working-day live canary. Keep the fresh-session experiment separate.
