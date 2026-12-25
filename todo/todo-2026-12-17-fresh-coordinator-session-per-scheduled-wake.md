---
slug:              todo-2026-12-17-fresh-coordinator-session-per-scheduled-wake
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

- [ ] Proposal, not built and not proven: a coordinating session that starts fresh at each scheduled wake, reads a state page, acts, and ends, so no conversation grows. Waits on the person's word (needs: a yes, a change, or a no).

**Where it came from.** Relayed on 2026-12-17 by another project's thread, alongside the change to [coordinator-setup](../practices/coordinator-setup.md) that keeps the coordinator on a timer and the direct line for held work. That thread offered it as an idea it had not tried.

**What it would replace.** Today a coordinator seat grows with every wake and is handed over at a declared size. A seat that starts empty each wake would never reach that mark, the way the hourly page rebuilder already does.

**What would have to hold first.** Everything the coordinator carries between wakes would have to live in the handover file and the messages branch, readable in one first read; a wake that found work mid-flight would need a lease so two wakes never act on the same item ([lease-in-flight-work](../practices/lease-in-flight-work.md)). Until a project runs it and reports, this stays a proposal.
