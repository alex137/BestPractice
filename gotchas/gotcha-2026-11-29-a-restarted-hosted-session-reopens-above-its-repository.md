---
slug:            gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository
status:          live
noted:           2026-11-29
severity:        severe
retired:         null
retires_when:    a hosted session that began inside a repository has been restarted with the cloud setup script in its environment and got only that repository's hooks afterwards
---
## Symptom

A hosted session that was opened inside one repository starts behaving like
a session opened above several, partway through its life:

- the whole session-start text arrives a second time, for every repository
  in the folder;
- a list of reply rules, 10,000 to 13,000 characters, arrives on some turns;
- the end-of-reply check refuses replies it never refused before, each
  refusal costing about 2,500 characters and one more turn.

The session fills its context in an hour or less. Nothing says why, and the
session's own files are all where they were.

## Story

2026-11-29, a dependent repo.
[documentation/CLOUD_SETUP.md](../documentation/CLOUD_SETUP.md) recommends
pasting a setup script into a hosted environment. It writes user-level
hooks, so that a session opened above its repositories still gets each
repository's own hooks: session start through
[precedent_run_session_hooks.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_run_session_hooks.py),
and each prompt, tool call and end of reply through
[precedent_run_repo_hooks.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_run_repo_hooks.py).
Both do nothing in a session opened inside a repository.

A session added the script to an environment that every session of one
person shares. It had tested it first, in three folders: inside a
repository, where it did nothing in about 0.06 seconds; above the
repositories; and somewhere else. All three behaved as the page says.

**What the folders could not show: a hosted session that starts in
`/home/user/<repo>` and later restarts is reopened in `/home/user`, above
the repository.** From that moment both tools read a worker session as a
session opened above its repositories. Session start ran again for every
repository. A prompt whose folder was in no repository fell back to the
engine repository's reply rules. The end-of-reply check, written for a
thread that talks with a person, refused 9 of one coordinating session's
first 12 replies. Two coordinating sessions filled their context in about
an hour or less, where the one before them had lasted five and a half
hours. The script was taken out of the environment about two hours later.

The restart is visible on disk. Claude Code keeps one transcript folder for
each folder a session has run in, named for that folder with every
character that is not a letter or digit turned into a hyphen. On the
container where this was investigated, one session id has a transcript
under the folder named for the repository, which stops on the day the
session began, and another under the folder named for `/home/user`, which
carries on from there. The session id did not change.

## Fix

A session that began inside a repository stays that repository's.
`began_inside()` in precedent_run_repo_hooks.py looks for a transcript of
the session's own id in the transcript folder named for a repository under
the session's folder. When it finds one, session start runs that one
repository's hooks, every prompt and tool call runs that repository's hooks
and no other's, and the end of a reply runs that repository's reply check
alone. A session with no such transcript is treated as before. Asserted in
`check_a_restarted_session_keeps_the_repo_it_began_in`.

**Not yet proven through a real restart.** The detection was run against
the live container described above, where it named the right repository. No
hosted session has been restarted with the fixed tools and the script in
place. Until one has
([the open item](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-11-29-prove-the-setup-script-through-a-restart-of-a-worker-session.md)),
the script stays out of any environment worker sessions share, and
CLOUD_SETUP.md says so.

If it happens before then: take the script out of the environment's setup
script and remove the hooks it wrote from the user-level settings of any
container still running. A new session started without them is unaffected.

The rule that would have caught it is in
[session-bootstrap](../practices/session-bootstrap.md): a change every
session of a person inherits is proven on one throwaway session, through a
restart, before it is proposed for all of them.
