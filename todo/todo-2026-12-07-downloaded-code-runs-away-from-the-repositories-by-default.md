---
slug:              todo-2026-12-07-downloaded-code-runs-away-from-the-repositories-by-default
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

- [ ] Proposal, not built: make a sandbox with no access to the repositories the default place for all downloaded code, not only the less-trusted kind. Waits on the person's word on the wording below and on two edges (needs: a yes, a change, or a no).

**What the person said.** Alex, 2026-12-07, relayed word for word by the conversation thread that heard him; "AWS" in his words is Amazon Web Services (AWS). About 17:45 New York: "the strong default is that everything involving downloaded code should not run in a place with access to the git repos. If a user wants to override they should say so. There is so much bad software out there. This is a basic good hygiene practice." About 17:33: "I am not approving running new code non-standard code outside of AWS. I perefer as much downloaded code to run within AWS as possible."

**Where the rules stand now.** [outside-code-needs-a-word](../practices/outside-code-needs-a-word.md) lets a session download and run a well-known open-source tool from its official source without asking, in the session itself, beside the repositories. [sandbox-less-trusted-code](../practices/sandbox-less-trusted-code.md) sends only the less-trusted kind to a disposable sandbox. Alex's rule flips the default: everything downloaded goes to the sandbox unless the person says otherwise for that case.

**Options attacked.**

1. *Every downloaded thing, with no exception.* Attacked: a session cannot reach a sandbox without the cloud provider's own client, and cannot run the repository's own checks without the packages the repository itself declares. With no exception, nothing works. Rejected as written.
2. *Keep today's split, and only tighten "well-known".* Attacked: it leaves well-known tools running beside the repositories, which is exactly what Alex said should not happen. Rejected.
3. *Sandbox by default; a short fixed list of exceptions; anything else beside the repositories only on the person's own words for that case.* Survives.

**Proposed wording** for the Rule of [outside-code-needs-a-word](../practices/outside-code-needs-a-word.md), with [sandbox-less-trusted-code](../practices/sandbox-less-trusted-code.md) becoming the description of that sandbox for all downloaded code:

> **Downloaded code runs in a disposable sandbox with no access to the repositories, by default, however well known it is.** Three things run where the repositories are without asking: the packages the repository itself declares in its own manifest or lockfile; the tools the session's environment installs for itself at start; and the client a session needs to reach the sandbox, from its official source. Anything else runs beside the repositories only when the person says so, in their own words, for that case. Renting the sandbox and its cost still need the person's word.

**The two edges, ruled on.** Alex, 2026-12-07 at about 17:49 New York, relayed word for word: "Yes to both exceptions". Both are exceptions: the cloud provider's own client a session needs to rent, check and shut down the sandbox, and the tooling a session's environment installs for itself at start. What remains for his word is the change itself. The edges as they were put: whether the cloud provider's client library counts as an exception (proposed: yes, from its official source, because without it the sandbox cannot be reached), and whether the environment's own setup tools do (proposed: yes, because they run before any session's judgment and are set by whoever owns the environment).

**What it would cost to build.** One session's work: the wording above in two practices, a line in each repository's environment notes, and a check of every practice and template that tells a session to install or run something, so none still says it may run downloaded code beside the repositories without asking.

**The words to build it:** "Make the sandbox the default for downloaded code, as proposed." A change to an edge: say which, and how.

## How It Closes

`status` becomes `done` when the two practices say the sandbox is the default for downloaded code with the exceptions the person settled, or `dropped` when the person says no, either recorded here with the person's words and date.
