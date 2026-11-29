---
slug:              todo-2026-11-29-prove-the-setup-script-through-a-restart-of-a-worker-session
kind:              verification
domain:            engine
severity:          high
status:            open
disposition:       ask
remind_on:         null
blocked_on:        null
batch:             null
decision:          null
decision_strength: null
waiting_on:        null
noted:             2026-11-29
closed:            null
---
## What

- [ ] **Restart one throwaway hosted session that began inside a repository, with the cloud setup script in its environment, and see that it keeps that repository's hooks.** [tools/precedent_run_repo_hooks.py](../tools/precedent_run_repo_hooks.py)'s `began_inside()` finds the repository a session began in from the transcript folders Claude Code keeps. It was checked against a live container that had been through such a restart, and it is tested on planted folders. It has not run in a session restarted with the script in place (needs: a person to make a separate environment holding the script, open one session inside a repository there, and restart it; a session cannot restart itself or change an environment).

What to look at after the restart, in that session: the session-start text names one repository, a prompt brings that repository's reply rules and no second list, and the end-of-reply check behaves as it did before the restart. Three things the test would also settle, none of them known today: whether the hook input after a restart carries the same `session_id`; whether `transcript_path` sits beside the earlier transcript folder; and whether the earlier folder survives when the restart lands on a new container.

Until this closes, [documentation/CLOUD_SETUP.md](../documentation/CLOUD_SETUP.md) says to keep the script out of an environment worker sessions share. The trap is in [the gotcha](../gotchas/gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository.md).

## How It Closes

`status` becomes `done` when a session restarted that way is seen to get only its own repository's hooks, the result is written into the gotcha, and CLOUD_SETUP.md's warning is replaced by what was seen. If the restarted session is treated as opened above its repositories, the finding goes in this item and the warning stays.
