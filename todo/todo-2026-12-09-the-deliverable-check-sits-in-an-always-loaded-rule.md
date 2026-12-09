---
slug:              todo-2026-12-09-the-deliverable-check-sits-in-an-always-loaded-rule
kind:              decision
domain:            catalogue
severity:          low
status:            done
disposition:       wait
remind_on:         null
blocked_on:        null
batch:             null
decision:          "yes to the move and yes to the check before a push (Alex, 2026-12-09: \"Your picks.\", then \"Yes your picks.\")"
decision_strength: assented
waiting_on:        null
noted:             2026-12-09
closed:            2026-12-09
---
## What

- [x] **The deliverable check sits in an always-loaded rule, with no record of why.** Pull request #1734 added a paragraph to [repo-is-memory](../practices/repo-is-memory.md): before a reply gives a new conclusion that affects a project decision, open the document the decision-maker reads and check the conclusion, its support and its limits are in it. Alex asked a second session, the same day, whether it agreed with the change and whether it was done properly. The review's answer: the rule is sound and fills a gap, and three things about how it landed are open. (needs: decision -- Alex)

**1. Where it lives.** `repo-is-memory` is one of the rules loaded into every session of every repository that installs Precedent. Its Rule had been held at exactly 150 words, the mark the catalogue counts against; the paragraph took it to 211, and the always-loaded block from about 802 tokens to about 881 of its 1,750 cap. The check is needed at one moment, the end of a turn that reports a conclusion. The alternative is a practice of its own, gated on the reply and listed in the occasion index, which costs one index line instead of the full paragraph. What that gives up: a session whose harness runs no end-of-reply hook sees an on-demand rule only if it loads it, which is the reason the pull request gave for putting it where it is. The reviewing session's pick: move it, and restore `repo-is-memory` to 150 words.

**2. What prompted it.** The practice's Story and Detail say nothing about the paragraph. Every other clause of that rule has its dated incident. The session that wrote it, or Alex, has the incident; the reviewing session does not and did not invent one.

**3. The check before a push did not see it.** The paragraph moved three generated tables in the spec, nobody regenerated them, and main's test failed (issue #1735; repaired by pull request #1736). A landing on `main` runs only the quick publication checks before the push, by an earlier decision to keep that check to seconds. The comparison that would have caught this takes about half a second, and even where it runs it fires only when a practice is added or its header changes, never when only its Rule text does ([tools/precedent_push_check.py](../tools/precedent_push_check.py), `changed_files_check`). The reviewing session's pick: run that comparison before any push that changes a practice file, on every landing branch.

## How It Closes

`status` becomes `done` when Alex has answered 1 and 3 and each yes is landed or each no is recorded here, and when the practice's Story carries the incident behind the paragraph or this item records that there is none to tell.

## Notes

- 2026-12-09: the tables were regenerated and main repaired in pull request #1736. No rule text was changed by the reviewing session.
- 2026-12-09, point 1: Alex said yes to the move ("Your picks.", strength: assented). The paragraph is now [conclusion-reaches-the-deliverable](../practices/conclusion-reaches-the-deliverable.md), loaded at the reply, and `repo-is-memory`'s Rule is back to 150 words.
- 2026-12-09, point 2: Alex gave the incident: "Happened because I noticed it was not updating our report that we were writing". It is in the new practice's Story.
- 2026-12-09, point 3: Alex's "Your picks." covered this too, but the question had said the comparison takes about half a second, a figure read from a comment in the code. Measured the same day, three runs in a cloud session, it takes about 1.3 seconds. Adding a check before a push takes the person's yes to its measured time ([quick-tier-is-closed](../practices/quick-tier-is-closed.md)), so nothing was added and the question went back to Alex with the right figure.
- 2026-12-09, point 3, asked again: told 1.3 seconds, that GitHub's test catches the same thing after the merge, and that the rule urges leaving it there, Alex said "Yes your picks." (strength: assented). The comparison now runs before every push to this repository; with one table figure changed by hand, the check before a push refused it. It runs over the whole tree on every push, which is wider than "whenever a rule file changes" and costs the same 1.3 seconds.
- Closed on its condition: 1 and 3 are answered and landed, and the practice's Story carries the incident.
