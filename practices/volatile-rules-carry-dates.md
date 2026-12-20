---
slug:        volatile-rules-carry-dates
title:       Volatile rules carry their dates
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "The path identifies 'a rule is being written', which is necessary but not distinguishing -- the practice fires only when the rule depends on the OUTSIDE WORLD, and no path can see that. A glob on the rule locus surfaced it on 13 of 20 eval cases against 4 it applies to. Decided: phase 4 routing pass."
occasion:    "writing a rule that depends on the outside world, or making a plan, schedule or sizing that rests on a limit, quota or price an outside service sets"
gates:       []
index_clause: "it carries its date, inline; a plan reads an outside limit live, not a note"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork); the live read at plan time, Alex, 2026-12-18, relayed by a session of another project: \"You clearly can start threads that do BestPractice updates. You do it.\" (assented: the wording was that session's proposal, amended here); a self-set limit names who set it and the real limit under it, Alex, 2026-12-20, relayed by another project's thread under his standing word of 2026-12-18 (\"You clearly can start threads that do BestPractice updates. You do it.\"), after asking \"BestPractice or process things we need to fix?\" (assented: the findings were that thread's, the wording this change's)"
source_practice_number: 16
---
## Rule
A rule whose truth depends on the outside world — the behavior of
an external platform, an algorithm someone else changes, a tool quirk, a
price — carries an inline date: *as of `<date>`* when adopted, updated to
*verified `<date>`* whenever a session reaffirms it still holds. Optionally
add a review-by cadence for rules in domains known to shift. Stable internal
conventions don't need this; their origin story ([cite-the-incident](cite-the-incident.md)) is enough.

**A date says how old a figure is; it does not make the figure current.**
A plan, schedule or sizing that rests on a limit, quota, price or capacity
an outside service sets reads it from that service when the plan is made,
not from a note. Where it cannot be read, the plan gives the figure with
its date, says it is unread, and never narrows the work because of it. A
tool that reads the figure at the moment of action is not enough: the
planning step reads it too.

**A limit a session set for itself is not an outside fact.** A threshold a
session or a person chose -- a hand-over mark, a batch size, a budget --
names who set it and the real limit it sits under, and is read again
against that limit when it starts costing work.

## Detail
Three corollaries. **The date is the contributor's, not the session's:**
an agent stamping a date uses the human contributor's local calendar date
— the date they experienced when the fact was true or the decision was
made — not the agent session's system clock. The two disagree by a full
day near midnight in most timezones, and an agent's clock is often UTC or
otherwise unaware of where the contributor sits; ask when it isn't already
clear from context rather than defaulting to the session's own date.
**Durable rules earn a record, not just a date:** for a
rule whose age is its authority, capture the tenure and the exception
history inline — *in effect since `<date>`; N exceptions in that time, each
under `<circumstances>`* — because that survival record is institutional
memory that otherwise lives only in people's heads, and it is exactly what
tells a reader how seriously to take the rule. **Rules about model behavior
are the most volatile class of all:** a rule that encodes "the agent's
model handles X this way — route/decide/format accordingly" breaks
silently when the model is upgraded under you, so it carries not just a
date but the model it was verified against — *verified `<date>` on
`<model>`* — and a model change is itself a re-verify trigger, not a wait
for symptoms.

**Why the planning step, when a tool already reads it.** A tool that reads
a quota live when it starts a machine is right about that machine. The plan
was drawn hours earlier, and it decided how many machines to ask for. A
stale figure narrows the plan before any tool runs, and the live read later
only confirms the narrow plan works. Where the plan cannot read it -- no
access, no interface -- it says so in the plan, and plans for what the work
needs; the tool at the moment of action is then the one that finds out.

## Why
Age means opposite things in different domains. A convention that
has survived years of internal use is battle-tested; a rule about an
external platform that has sat untouched for a year may describe a world
that no longer exists — teams whose whole craft is tracking a
constantly-retuned external algorithm learn this the hard way, and their
hardest-won rules decay the fastest. The date is what lets a reader apply
the right lens. And it must be **inline**: version control does timestamp
every line, but sessions read file *content*, not commit metadata — in a
repo-is-the-memory system, a date that isn't in the text effectively
doesn't exist for the session reading the rule.

## Story
No dated incident was recorded. The rule rests on an asymmetry that is easy
to state and easy to forget: **age means opposite things in different
domains.**

A convention that has survived years of internal use is battle-tested by
that survival. A rule about an external platform that has sat untouched for
a year may describe a world that no longer exists -- and it looks exactly
as settled as the first one. Teams whose whole craft is tracking a
constantly-retuned external algorithm learn this the hard way: their
hardest-won rules are the ones that decay fastest.

The date is what lets a reader apply the right lens to a rule they did not
write.

**It must be inline, and that clause is load-bearing.** Version control does
timestamp every line, so the date exists -- but sessions read file content,
not commit metadata. In a system where the repo is the memory, a date that
is not in the text effectively does not exist for the session reading the
rule. The same reasoning is why `cite-the-incident` puts the origin story
inline rather than in a commit message.

**2026-12-18: a dated figure still narrowed the work.** A project that
rents machines had a runner that read the cloud account's processor quota
live at each machine start, as it should. The evening's schedule was drawn
hours earlier from a note about two weeks old that gave the quota as 64
processors. The owner had since had it raised to 128. The plan held the
work to four machines at once and told the owner so; one live read, made
only when the owner asked, showed room for eight. Asking why: four machines
because the note said 64; the note because the planning step had no live
read, only the start step did; and nothing required one, because this rule
asked only that a volatile figure carry its date, and the note did. A
dated stale figure passed the rule and still narrowed the work. The same
evening a chain of runs was held in sequence because an earlier plan said
so, and nobody re-read whether each run truly consumed the one before;
[ready-changes-land-together](ready-changes-land-together.md) carries that
half. Both were one failure: an old figure or assumption carried into a
new plan unread.


**2026-12-20: a self-set mark read as the window.** In one project a coordinator seat was handed over at 350,000 tokens, a mark a session had set for itself. The session's own record showed a window of 1,000,000 with compaction at 784,000. Each handover cost about 250,000 tokens in the middle of work, and nobody compared the mark with the limit it was meant to sit under.

## Install
A writing habit with a natural audit extension ([convention-to-audit](convention-to-audit.md)):
tag rules with a review-by date or a volatility marker and a small script
can flag overdue ones — the drift check's shape, applied to time instead of
content. The environment-gotchas section ([environment-gotchas](environment-gotchas.md)) is the most
decay-prone rule set most repos have; date its entries first.
