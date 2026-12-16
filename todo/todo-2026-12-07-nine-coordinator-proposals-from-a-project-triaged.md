---
slug:              todo-2026-12-07-nine-coordinator-proposals-from-a-project-triaged
kind:              decision
domain:            practice
severity:          medium
status:            open
disposition:       ask
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        person
noted:             2026-12-07
closed:            null
---
## What

- [ ] Nine proposals from a project running the coordinator arrangement, sent by Alex on 2026-12-07 ("Send the nine practices", relayed word for word by the thread that heard him), weighed against what this repository already says. Waits on the person's word to build the ones marked taken or changed (needs: a go-ahead, or a no per item).

"Covered" means the rule exists and was broken in practice, which a new rule would not fix; "taken" or "changed" means a rule should change, and how.

1. **Downloaded code runs only on a rented machine with no repository access.** Taken, as [its own item](todo-2026-12-07-downloaded-code-runs-away-from-the-repositories-by-default.md) proposes, with the two exceptions Alex has now ruled on.
2. **Fetch first, say exactly what refused, then one ask with every document in one table; never disguise the client or use an archive copy to get round a refusal.** Mostly covered: [fetch-by-hand](../practices/fetch-by-hand.md) already has the ladder and the exact addresses, and forbids a disguised client or a scripted browser. Taken, small: add "one ask, every document in one table", pointing at the status page's Documents Wanted table, and say an archive copy is not a way round a site's refusal.
3. **The status page.** Built (cards, newest first, documents table, build time at the top). Taken for the two parts left: a "where" field on a section 8 line (answered here, or in another window), which the page needs before it can separate those items; and a line in the coordinator prompt to recheck lines older than a day before each batch of landings, which is the coordinator's job, not the page's.
4. **A yes relayed by another session is not a yes where a permission check refused; the route is a fresh session whose brief quotes the person's words with their time and the earlier refusal; its refusal is final.** Partly covered by [relayed-message-is-a-suggestion](../practices/relayed-message-is-a-suggestion.md) and the thread card's rule that a release resting on the person's words is sent by the thread that holds them. Taken: add the route, and "a refusal is final, never reworded or retried". One caution: a fresh session can still be refused, and should be, when the quote is a blanket approval rather than the person's words on that action.
5. **A score moves only after the fact it rests on is checked; where a reading decides it, two readers read apart.** Partly covered by [prediction-before-the-run](../practices/prediction-before-the-run.md) and [numbers-are-sourced](../practices/numbers-are-sourced.md). Changed, narrower: a figure the person sees is not revised on a ruling made ahead of its read. Two independent readers for every judged figure doubles reading cost on every row; proposed only where a figure decides a choice the person makes.
6. **A worker's summary is not passed on as a result until a reader checked it; the reply gate catches a result line without "read by" or "unread".** Covered: the thread card already says an unchecked figure goes to the person as relayed and unchecked; the rule was broken, not missing. Declined as a reply-gate check: a pattern for "result line" would misfire on ordinary prose.
7. **Before an ask, check whether a standing release covers it.** Covered: [coordinator-setup](../practices/coordinator-setup.md), "Released work is reported, never asked about", and the thread card say exactly this. Declined: no rule change is needed, and matching an ask to a release by its words is too unreliable to check mechanically.
8. **A spending guard counts against the real limit, read from the account, and its refusal names the limit it applied.** Partly covered (spend judged on the account's figure, added today). Taken, small: a guard's refusal names the limit it applied and where it read it.
9. **Every report to a coordinator carries its whole content, never only an id.** Conflicts with today's digest, where routine reports are not sent at all and the coordinator reads every new one at its wake. Changed, folded in: the few messages still sent between wakes (blocked, a finding) carry their content, at most 100 words, not only an id.

**The root issue the project named, blocked on a measurement only that project can make: the text every session reads at each reply is over its own ceiling there** (about 17,000 bytes against 16,000, and the session practices file about 1,200 tokens against 400, as that project measured). [session-load-budget](../practices/session-load-budget.md) holds those ceilings and its check passes in this repository, so the overrun comes from what that project's own sources add. Before any change here, that project needs to measure which sources make up the excess. Not built; asked of the project.

**Also proposed, the same evening, from the project's readers:** a reader's verdict says it checked two things before passing a rented run or a finding. First, that the run's script runs at the width its sizing assumes (twice a sizing was passed without it). Second, that it read from a full fetch of the landing branch, not a shallow copy (one false finding came from one). Taken: a line in the reader's task in [coordinator-prompt](../templates/coordinator/coordinator-prompt.md), and two fields in a reader's verdict.

**What it would cost to build.** One session's work: small rule edits in five practices and the coordinator starter files; item 3's "where" field also touches the page builder and its tests. Item 1 is its own item.

**The words to build them:** "Build the triaged changes." Any one alone: name its number.

## How It Closes

`status` becomes `done` when every item marked taken or changed is built or declined by the person, recorded here with their words and date.
