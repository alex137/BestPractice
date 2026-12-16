---
slug:              todo-2026-12-07-parallel-readers-and-a-batched-landing-queue
kind:              decision
domain:            practice
severity:          medium
status:            done
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          "build it (Alex, 2026-12-07 10:01 New York, relayed quoted by the conversation thread that heard it: \"build all three\")"
decision_strength: decided
waiting_on:        null
noted:             2026-12-07
closed:            2026-12-07
---
## What

- [x] Proposal, now built: several readers review at once, and the lander lands finished, reader-passed branches that share no file as one batch, checked once. Waits on the person's word (needs: a yes or no on the words at the end).

**The issue.** A project running the coordinator arrangement reported, on 2026-12-07, that branches land one at a time, each passing the full check on top of the last, that its full check takes several minutes (about twenty for a vendor merge), and that finished branches queued behind one reader, four of them waiting overnight. These are that project's figures, relayed and not measured here.

**What already exists.** [`tools/land_queue.py`](../tools/land_queue.py) keeps the queue and [`tools/land_next.py`](../tools/land_next.py) lands it oldest first, one branch at a time: merge the queued commit, run the repository's gates, resync the views, run the push check, push, and confirm the commit is on the trunk. A conflict confined to the generated lists the lander config names is rebuilt rather than failed. Nothing limits how many readers run; the [coordinator prompt](../templates/coordinator/coordinator-prompt.md) just tends to start one.

**Two problems, not one.** The overnight wait was behind the reader, not the lander. That half needs no new code.

**Options attacked.**

1. *A session decides how to group and order the queue.* Attacked: which branches touch which files is a fact `git diff --name-only` states; a session costs a seat and can be wrong about it. What is left to judgment, the order when a batch fails, follows a fixed rule. Rejected: a script.
2. *Batch anything reader-passed, and split on failure.* Attacked: almost every branch rebuilds the same generated files, so nothing would ever be disjoint, and a semantic clash between two branches that touch different files (one renames, one adds a caller) only shows up in the combined check. The first is fixed by leaving the declared generated files out of the overlap test and rebuilding them once per batch; the second is caught by the combined check, which tests the same final state the serial route reaches last.
3. *Check each branch alone, in parallel, then land them together.* Attacked: on one machine the checks compete for the processor, so it buys little wall time, and it still misses the clash that only the combination shows. Rejected.
4. *Parallel readers, plus a batch of up to four disjoint branches, checked once, split by halves on failure, serial after a failed batch.* Survived.

**The one that survived.**

- Section 4 of the [starter file](../templates/coordinator/COORDINATION.md) gets a limit for readers running at once; the coordinator starts one per finished branch up to it.
- `land_next.py --batch N`: take the oldest queued branches, in order, while each shares no file with those already taken (generated files from the lander config left out), up to N. Merge each queued commit, exactly as queued, into a scratch branch off the trunk tip; rebuild the generated files once; run the gates and the push check once; push the trunk to that tip. Each branch still lands the commit it queued, so the rule that the lander lands only what was queued holds.
- On a failed batch, split it in halves and check each half on the trunk; a half that passes lands, the other splits again. After any failed batch the next run is serial, so a bad day costs no more than today.

**What breaks, and the answer to each.**

- *A failing batch's cost.* One failure in four costs the batch check plus at most two more checks to find it, against four checks serially, so batching still wins while most branches pass. When many fail it loses, which is why it drops to serial after a failure and caps at four.
- *Generated-file conflicts.* Left out of the overlap test and rebuilt once on the combined tip, the same way the lander already rebuilds them on a conflict.
- *Attribution.* Bisection names the branch that fails alone. A failure that only appears in a combination is named as that pair, and both go back to their authors with the check's output; neither lands until one changes.
- *The single-base rule.* The project's merge script holds a landing to a single base (relayed; the rule's exact form was not read here). A batch is built on the trunk tip and lands as one push, so every branch in it has the same base, the trunk the batch started from; if the trunk moves while the batch is checked, the push is refused and the batch is rebuilt, as a single landing is today. The trunk's history keeps one merge per branch, and the merges in the middle of a batch were never checked alone; that is recorded in the batch's log rather than hidden.

**Prediction to record before building.** With most branches passing and four or more in the queue, time from reader pass to landing roughly halves; with one or two queued, nothing changes. Measure on the project's next busy day against its last one.

**What it would cost to build.** Reader limit: a line in section 4 and a sentence in the coordinator prompt, minutes. Batched landing: one session's work on [`land_next.py`](../tools/land_next.py), with its self-check extended to a passing batch, a failing one split down to its culprit, a pair that fails only together, and a moved trunk; then Update Vendors.

**The words to build it:** "Build parallel readers and the batched landing queue." Either half alone: "Just the parallel readers" or "Just the batched landing."

## Outcome

Alex, 2026-12-07 at 10:01 New York, answering an ask whose yes words were "Build all three", typed "build all three" (relayed word for word by the conversation thread that heard it). Built the same day: a "Readers at one time" limit in section 4, and `land_next.py --batch N` (or `"batch"` in the lander block). One change from the proposal: a failed batch goes back to the queue and the rest of the run lands one at a time, rather than splitting by halves. With a batch of four and one bad branch both cost five checks, and one at a time names the failing branch, pair failures included, by the route that already exists.

## How It Closes

`status` becomes `done` when the reader limit is in the starter file and `land_next.py --batch` is built and tested, or `dropped` when the person says no; a half built alone is recorded here and the item stays open for the other.
