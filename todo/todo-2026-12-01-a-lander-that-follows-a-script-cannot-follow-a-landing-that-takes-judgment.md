---
slug:              todo-2026-12-01-a-lander-that-follows-a-script-cannot-follow-a-landing-that-takes-judgment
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
waiting_on:        null
noted:             2026-12-01
closed:            null
---
## What

- [ ] A lander is told to land through the one merge script and read nothing else. In a repository where a landing is a full rebuild with rules of its own, and where the merge script reports cases that take judgment, a lander that reads nothing else cannot follow them. The first project to move onto the practice had its worker rules tell a lander to stop and report in those cases. Not yet known: whether a reader that also lands costs less than a coordinator that lands itself, which is what the practice assumes (needs: external -- a project that has run both ways of landing and measured them).

## How It Closes

`status` becomes `done` when [coordinator-setup](../practices/coordinator-setup.md) says what a lander does when the merge script asks for a judgment, and either cites a measured comparison of the two ways of landing or says plainly that none exists.
