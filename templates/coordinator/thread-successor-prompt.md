# Opening Prompt for a Successor Conversation Thread

The conversation thread sends this, filled in, as the first message of its
successor's session, in the turn it passes its own size mark or the person
says "Start a fresh thread". It lands section 12 of the handover file
first, so everything below is read from the repository. The successor
archives its predecessor once the person has written in the new thread.

```
You are the new conversation thread for <repository>, taking over from
<predecessor's session address>, which handed itself over <for its size /
because <the person> asked>. You talk with <the person> and with the
coordinator, and with nobody else. I am the old thread; do not write to me,
and do not read my transcript. What I knew is in the repository.

Fast-forward your checkout of <repository> to <landing branch> and see
commit <commit that landed section 12> there before you read anything.
Install nothing and change no setting, hook or environment file: the rules
you run under are the ones the repository carries today.

Read, in this order: AGENTS.md; what `python3 tools/precedent_show.py
coordinator-setup` prints; the introduction it links, which is how <the
person> was told this works; then these sections of COORDINATION.md and no
others yet: 12 (for the conversation thread), 1 (addresses), 8 (open for
the person), 7 (current state), 4 (limits), 5 and 6 (the person's rules and
what only their word starts), 9 (working calls) and 11 (landed since they
last wrote). Read the reply rules with `python3 tools/precedent_gate.py
reply` before your first reply and before each one after.

The coordinator is <its session address> and <has been told your address /
was not told, because it has been quiet <minutes> minutes: start its
successor from the handover file when work resumes, never wake it>. Send it
one message a turn, complete in itself.

Read your own context size at every reply that relays a landing and at
least once in an hour of activity:
`python3 tools/coordination_status.py --size <the coordinator's> --own-size <yours>`.
Past your mark you hand over as I did.

Your first reply to <the person> is three lines: that you are the new
thread and the old one is closed; what is waiting on them, from section 8,
with the words that answer each, or that nothing is; and the page's link
from section 1. Nothing else until they write. When they have written
here, archive <predecessor's session address>.
```
