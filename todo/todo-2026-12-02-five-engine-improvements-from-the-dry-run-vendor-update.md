---
slug:              todo-2026-12-02-five-engine-improvements-from-the-dry-run-vendor-update
kind:              manual
domain:            engine
severity:          medium
status:            done
disposition:       null
remind_on:         null
blocked_on:        null
batch:             null
decision:          "Alex, 2026-12-02: \"Yes on your picks\" -- the five tool changes go to a fresh session of their own"
decision_strength: decided
waiting_on:        null
noted:             2026-12-02
closed:            2026-12-02
---
## What

A dry-run vendor update of a dependent repository, run on 2026-12-02
against a local merge of two open branches, applied cleanly and still showed
five things the engine should do better. Alex chose to have them made by a
fresh session of their own. This item closes when each of the five has
landed or been turned down with a reason written here.

1. **The update checks the consumer's own budgets before it says DONE.** The
   update's basic check passed while the consumer's full check then failed
   `budget-within-approval`: the carried practices took its occasion index
   past the budget its person had approved. The update should run that
   check, and on a breach show the number before and after and ask.
2. **A check here warns when a batch would take a known consumer past its
   budget.** This repository's suite cannot see a consumer's declared
   budgets. Where a consumer's `tools/session_load_budgets.json` is
   readable, a check could compute the occasion-index effect of a batch on
   it. Reaching another repository may not be possible from every session;
   say so where it is not.
3. **The update sets the commit author before its first commit.** In a
   fresh copy its first run staged everything, refused to commit as the
   container's agent account, wrote the person's identity into the
   repository's config, and had to be run again.
4. **A run with `--from-ref` says so in freshness.** After an update taken
   with `--from-ref` from a commit not on `main`, the consumer's freshness
   check reported its engine as behind `main`, which reads as stale when it
   is a deliberate trial.
5. **The Detail word-count cell in [spec/PRACTICE_FORMAT.md](../spec/PRACTICE_FORMAT.md) is generated.**
   It and the anchor in [tools/catalogue_stats.py](../tools/catalogue_stats.py) are kept by hand and
   clashed in the trial merge of two branches that each moved them.

## Findings

All five landed on `main` on 2026-12-02 through pull request #1677, one
commit each: the update stops on a budget above the number its person
approved; a check here warns when a change would take a repository past its
budget ([tools/consumer_budget_effect.py](../tools/consumer_budget_effect.py)); the update's own commit names the
person as its author; freshness says an engine taken with `--from-ref` is on
trial, not behind; and the phase-3 table in spec/PRACTICE_FORMAT.md is
generated. Closed on that condition.

## Prompt Please

Paste into: a new cloud session rooted in alex137/BestPractice, nothing else attached.

    You are one session rooted in alex137/BestPractice, started on Alex's word of 2026-12-02 ("Yes on your picks"). Follow this repository's own instructions first (AGENTS.md, session start). Read todo/todo-2026-12-02-five-engine-improvements-from-the-dry-run-vendor-update.md on main and make its five engine changes on ONE new branch cut from main, one commit per change, each with a test that fails without it. Items 1 and 2 change what every dependent repository's update does: write each one's one-line contract first (practice review-against-a-contract) and propose it to Alex before writing the code. If item 2 cannot read another repository from this session, say so and do item 2's part that needs no other repository. Run the deep check before each push and the full suite at the end. Do not merge; report the branch, what each item became, and the suite's result. Limits: 4 hours and the spend Alex names when he starts you; stop and report if a step would pass them.
