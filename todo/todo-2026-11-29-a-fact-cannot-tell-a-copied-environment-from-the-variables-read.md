---
slug:              todo-2026-11-29-a-fact-cannot-tell-a-copied-environment-from-the-variables-read
kind:              decision
domain:            engine
severity:          medium
status:            open
disposition:       wait
remind_on:         null
blocked_on:        "the next change that has to edit READS_HOOK in tools/fact_ledger.py"
batch:             null
decision:          "later: ship it with the next change that has to touch the recorder anyway (Alex, 2026-11-30, to the session's own pick: \"merge and your picks.\")"
decision_strength: assented
waiting_on:        null
noted:             2026-11-29
closed:            null
---
## What

- [ ] **A ledger fact records a script that copies its whole environment as a read of every variable then set, and of none that was unset.** Found 2026-11-29 while fixing a gate run that rewrote a tracked ledger ([fact_ledger.py](../tools/fact_ledger.py), `Ledger.put`). Two things follow, both reproduced in a scratch project. First, such a block is emitted again at every doc_sync run on every machine: the gate sets `EMIT_WORKERS` in the child's environment, the copy records it, and the gate that later tests the fact runs without it, so the fact can never hold. A consumer's ledger has 19 such facts out of 1,605. The same is true of any model that reads `EMIT_WORKERS` on purpose, which is what the variable is for. Second, the obvious repair, leaving `EMIT_WORKERS` out of the recorded reads, was tried and taken back: the fact then holds, and a script that copies its environment and reads a variable from the copy is skipped when that variable is newly set and its output would differ. Today that wrong skip is prevented only by the accident above, and not at all where a child is started without `EMIT_WORKERS` (the owned-figures read in [doc_sync.py](../tools/doc_sync.py), the audit in [model_audit.py](../tools/model_audit.py)). Alex chose to do it later, with the next change that touches the recorder (2026-11-30, strength: assented). (needs: the next change to the recorder)

## The fix, and what it costs

The recorder (`READS_HOOK` in [fact_ledger.py](../tools/fact_ledger.py)) has to record a walk of the environment as a walk, so that a fact taken from one holds only while the set of variables is the same, and has to leave out the variables the gate itself sets. The recorder's text is every fact's version stamp, so changing it makes every fact in every consumer stale once: one full re-emit each. The consumer above records 441 minutes of compute across its facts, less on several cores. So the choice is when to pay that, not whether the fix is right; this session's pick is to ship it with the next change that has to touch the recorder anyway, and until then to leave the accident in place, which is what the code does today.

## How It Closes

`status` becomes `done` when the recorder tells a walk from a read, with a test in which a newly set variable read from a copy is DRIFT and never a skip, or when Alex says to leave it.
