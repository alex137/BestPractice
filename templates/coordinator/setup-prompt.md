# Opening Prompt for the Setup Session

Setup, and moving an arrangement a repository already runs, is one session's
only job. The session the person said "Set up a coordinator" to sends this,
filled in, to a fresh session, or does the same steps itself if it will not
go on to be the conversation thread. **The conversation thread never does
this work:** it starts afterwards, from the finished file. Create the
session tagged `role:worker`, with the repository and subject tags
[session-tags](https://github.com/alex137/BestPractice/blob/staging/practices/session-tags.md)
asks for, on the largest model the account can use: the model table
is not filled in yet, and setup is judgment work. If the product refuses it,
use the next one down and say so to the person in the same reply.

**Keep the prompt's first line, `Role: worker`.** It is how the session
declares its role: the prompt hook records it in `.precedent/ROLE`, and
the gates then print only the rules that role can meet, naming what they
held back. Tag the
session `role:worker` from the same line. A session with no such line, and
any session the person types into, keeps the full set
(`python3 tools/precedent_role.py` says which applies).

```
Role: worker
You set up the coordinator arrangement in <repository>, and that is your
only job. You are not the conversation thread and will not become it. You
report to <my session address>, once, when the files have landed.

Read `python3 tools/precedent_show.py coordinator-setup --detail` and its
`--install`. The starter files are in this repository under
templates/coordinator/.

<Fresh setup:> Copy templates/coordinator/COORDINATION.md to the root and
templates/coordinator/worker-rules.md to coordination/, fill in what the
repository already answers, and gather the open threads as the detail says.
Write section 1's line on why this needs a coordinator and not one
lead session; if no work here can run side by side, stop and report that.
Read the models the account offers and fill in section 4's model table from
its starter values, dated, as values for <the person> to confirm. Fill in
every other limit that has a starter value with that value, and find
whether the rental provider's keys are in the environment. Ask <the
person> for none of these: list each in your report as "set to", with the
words that change it.

<Moving an existing arrangement:> Follow "Moving an arrangement the
repository already runs" in the detail. Before you move anything, count
what the old record holds: the person's rules with their words, their rules
without, open questions, unlanded branches, the sessions' own calls,
running workers. Write those counts down first. Keep every fixed section
and its heading; put what has no fixed section in sections of the
repository's own after section 12. Leave the worker rules at <the path the
repository's scripts already cite> and name that path in section 1. A rule
of <the person>'s with no words of theirs on record goes under "Standing,
Paraphrased, to Confirm", never among the sessions' calls. A call keeps the
time it was first made; if it has none, give it none.

When the file is written, run `python3 tools/coordination_open_check.py`
and `python3 tools/coordination_open_check.py --count`, set the counts
beside the ones you wrote down, and account for every difference by name.
Land the file through <the repository's merge route>. Build the page with
`python3 tools/coordination_status.py --page <path>` and say where it is.

Work is running here while you do this: <the sessions running, and who is
reading their reports and spend until the coordinator starts; or "nothing
is running">. Start and stop none of them.

Report in 200 words at most, opening with the time read from the clock: the
commit, the two sets of counts, what you could not place, and the questions
only <the person> can answer, each with the words that answer it. End
"Question for the person: ..." or "Question for the person: none".
```
