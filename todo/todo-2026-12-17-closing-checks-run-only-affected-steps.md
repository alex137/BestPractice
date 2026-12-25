---
slug:              todo-2026-12-17-closing-checks-run-only-affected-steps
kind:              decision
domain:            practice
severity:          low
status:            open
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        person
noted:             2026-12-17
closed:            null
---
## What

- [ ] Proposal, not built and not proven: closing checks that run only the steps a change affects, with the whole check run once at landing. Waits on the person's word (needs: a yes, a change, or a no).

**Where it came from.** Relayed on 2026-12-17 by another project's thread, as an idea not yet tried, from the same episode of coordinator seats wearing out.

**What it would change.** A turn's closing check runs in full on every turn, and on a seat woken often that is a fixed cost per wake. Running only the steps that read what the turn changed, with the full check kept at landing, would cut that cost.

**What it runs against.** [checks-read-only-the-work](../practices/checks-read-only-the-work.md) already scopes checks to the change, and [gates-fail-fast](../practices/gates-fail-fast.md) orders them; the question is whether a per-turn closing check can know which steps a change touches without reading more than it saves. Until that is measured, this stays a proposal.

## Pilot

Alex approved instrumentation and shadow-mode implementation on 2026-12-19,
not selective enforcement. The [preregistered pilot](../evals/coordinator/closing-checks/PREDICTION.md)
keeps existing enforcement authoritative. The proposal stays open pending
measured outcomes and a decision on whether to try selective execution.
