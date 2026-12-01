---
slug:              todo-2026-12-01-commit-hook-reads-the-repository-zone
kind:              analysis
domain:            engine
severity:          low
status:            open
disposition:       wait
remind_on:         null
blocked_on:        "out of scope -- the task that added the repository's declared zone was told to change no hook file, and the hook is where commits get their zone"
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-12-01
closed:            null
---
## What

- [ ] **Decide whether a commit's date follows the repository's declared zone, and if so teach the commit hook to read it.** (needs: out of scope -- the task that added the key was told to touch no hook file)

Since 2026-12-01 [tools/precedent_time.py](../tools/precedent_time.py) reads `timezone` in `precedent.json` first, ahead of the person's own zone ([timestamps-carry-offset](../practices/timestamps-carry-offset.md)). [tools/commit-identity.sh](../tools/commit-identity.sh) does not read that key: it still sets the session's zone from the person's `identity.json`, then `fallback_timezone`. Every repository declares one since the same day. In a repository that declares a `timezone` different from the zone of the person working there, a generated date and a "done around" time are in the repository's zone and that person's commits are dated in their own. Both carry their offset, so nothing is unorderable.

Two things to settle. First, whether a commit's date is a record of the repository (its zone) or of the person (theirs); the hook refuses a commit whose offset is not the person's declared one, which is a rule about the person. Second, if it follows the repository, the hook's ladder, its three copies' agreement and `check_person_zone_wins_in_a_shared_rooted_session` change together.

## Closes when

The hook reads the repository's declared zone and a test pins it, or a person decides commits stay in the person's zone and that is written into the practice.
