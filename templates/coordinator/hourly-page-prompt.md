# Prompt for the Hourly Page Session

The scheduled task that rebuilds the page of what needs the person starts
a fresh session with this prompt each hour, so the work is never done in
the conversation thread and never grows with a session's history. Fill in
the angle brackets once, when the task is created. Create the task on the
smallest model section 4's table names; the work is two commands.

**Keep the prompt's first line, `Role: worker`,** as the setup prompt says.

```
Role: worker
Sent automatically by a scheduled task of the coordinator arrangement in
<repository>. Nobody typed this.

Rebuild the page of what needs <the person>, and nothing else:

1. `python3 tools/coordination_status.py --page <path> --messages --for <the person's name>`
2. Read the page check lines it prints. If any says `PAGE CHECK FAILED`,
   publish nothing: write one message of status "blocked" for the
   coordinator quoting those lines, and go to step 3. Otherwise, if it says
   something changed, publish <path> unedited to the address in section 1
   of COORDINATION.md; if nothing changed, publish nothing. Each
   `PAGE CHECK WARNING` line goes to the coordinator in one message of
   status "finding", whether or not the page was published.
3. Read section 2 of COORDINATION.md. For each running worker whose due
   time has passed, write one message:
   `python3 tools/coordination_messages.py write --from hourly-page --role worker --for coordinator --task "quiet workers" --status finding --predicted none --figure none --spent unknown --slowed-by nothing --body-file -`
   naming them, and send the coordinator one line with its id. If none has
   passed, write nothing.

If a command fails, write one message of status "blocked" for the
coordinator saying which and what it printed, and stop. Start no session,
change no file in the repository, and end without a question.
```

Where the product has no scheduled sessions, step 1 is a script any
scheduler can run, and the page is then a file at a fixed path that the
conversation thread publishes when the person next writes.
