---
title:         Practice Packages by Role
kind:          proposal
status:        accepted
opened:        2026-12-03
closed:        null
superseded_by: null
supersedes:    []
audience:      contributor
summary:       "Measures what each kind of session loads before its first reply and proposes that the reply gate and its per-prompt summary give a session only the rules its role can meet, with the full set wherever no role is declared. Nothing is reorganized yet; it ends with the decision for Alex."
---
# Practice Packages by Role

*Abstract.* Every session in a repository that uses Precedent loads the
same practices, whatever it was started to do. This document measures what
that costs for each kind of session, works out which rules can bind each
kind, and tests the assumption that a conversation thread needs every
practice. Then it proposes how a session would declare its role and how the
tools would select a package from that. The measurements show the saving
sits almost entirely in the reply gate, and almost entirely for workers,
readers and coordinators. A conversation thread needs nearly everything
it loads now. What made its first turn heavy was the handover file, not the
practices, and that part was shortened separately on 2026-12-03.

**Contents:** [Where the numbers come from](#where-the-numbers-come-from) ·
[What each session loads today](#what-each-session-loads-today) ·
[Which rules can bind which role](#which-rules-can-bind-which-role) ·
[The assumption about conversation threads](#the-assumption-about-conversation-threads) ·
[Design](#design) · [Risks](#risks) · [Size](#size) ·
[Steps, each landing alone](#steps-each-landing-alone) ·
[The decision](#the-decision)

## Where the Numbers Come From

Token counts are rough: words × 1.3, the repository's own convention
(`tools/build_views.py:_approx_tokens`). They were measured in this
repository on 2026-12-03 by
[`tools/role_package_measure.py`](../tools/role_package_measure.py), which
reads AGENTS.md, the session practices file and what
`python3 tools/precedent_gate.py reply` prints, and applies the grouping
below; the gate's output moves by a few tokens between runs. **The grouping is a choice made for this proposal, open to review,
not a finding.** The agent product's own system prompt and tool definitions
are in no file and were not measured. The count of sessions started in a
day comes from the account's session list for 2026-12-03 (UTC), read by
their `role:` tags. The figure of about 128,000 tokens for a host
repository's conversation thread is that thread's own reading, relayed and
not checked here.

## What Each Session Loads Today

Every kind loads the same, because nothing in the loader, the gates or the
hooks knows what a session is for.

| Loaded | When | Tokens |
|---|---|---|
| AGENTS.md: resident block, occasion index, the rest | session start | 4,893 |
| Session practices file (shared and individual sets) | session start | 842 |
| Reply gate, `precedent_gate.py reply`, 36 practices plus the closing section's requirements | before the first reply (AGENTS.md says before every reply) | 16,167 |
| The reply gate's summary, printed by the prompt hook | every prompt the session receives, a coordinator's message included | about 2,500 |
| Merge gate | at a merge | 7,374 |
| Push gate | at a push | 3,796 |
| Review gate | at a review | 3,610 |
| File-path practices, printed by the write hook | at a write to a matching file | varies with the file; one write here printed about 12 kilobytes |

So before its first reply, any session here carries about 21,900 tokens of
practice text, three-quarters of it the reply gate. A host repository that
also takes in shared and individual sets carries more. One host's
conversation thread reported a reply gate of 44 kilobytes and 56 to 58 rules
(relayed).

## Which Rules Can Bind Which Role

Each rule the reply gate prints falls into one of five groups:

| Group | What is in it | Tokens |
|---|---|---|
| Spoken commands answered to the person | administrator-requests, prompt-please, my-options, three-things, plain-words, vocabulary, archive-status-check, root-issues | 3,900 |
| Spoken commands that change the record | park-it, weak-yes, todo-reminder, decision-strength | 998 |
| How a reply to the person is laid out | the closing section's four requirement blocks, the-boildown, show-what-you-point-at, branch-delete-links, fence-block-for-paste, disclose-landing, inner-workings-for-code-owners, declared-default-is-applied, reply-links-files, declared-pronouns, undeclared-reader-is-not-technical; and one rule from a shared set, which its set would group | 5,823 |
| Creating sessions | session-tags | 363 |
| Every session that writes anything | write-like-a-human, upstream-fix, rule-scope-ask, mistakes-become-rules, diagnosis-is-measured, verdict-not-mechanism, todo-is-a-handoff, repo-is-memory, findings-return-through-repo, no-invented-specifics, verify-postcondition, open-item-disposition | 5,083 |

Which groups each role can meet:

- **A conversation thread** talks with the person, so it meets every group.
  It builds, merges and runs nothing under the thread card, so the
  occasion index's 34 rules about building a table, a cache, a gate or a
  model cannot bind it. It does push its own section of the handover file
  when it hands over, so the push gate still binds it then.
- **A coordinator** never writes to the person. It writes to the thread.
  It does keep the record, so it acts on "Drop it", "Weak yes" and
  "Todo reminder" when the thread relays them, records decision strength,
  and creates sessions. It never answers "Three Things" or "My options"
  itself.
- **A worker, reader or lander** reports once, in 150 words, to whoever
  tasked it. No spoken command reaches it, and it writes no reply that the
  person reads: its last turn's text is read by nobody, and its report goes
  by message. It still writes commit messages and documents, so the
  writing and evidence rules bind it.
- **A small helper** (a size or spend reading, a digest) builds nothing,
  so it drops the building entries as well.

| Role | AGENTS.md block | Session practices | Reply gate | Total at start | Saving |
|---|---|---|---|---|---|
| No role declared (the full set) | 4,893 | 842 | 16,167 | 21,902 | none |
| Conversation thread | 4,290 | 842 | 16,167 | 21,299 | 603 |
| Coordinator | 4,565 | 842 | 6,444 | 11,851 | 10,051 |
| Worker, reader, lander | 4,565 | 842 | 5,083 | 10,490 | 11,412 |
| Small helper | 3,962 | 842 | 5,083 | 9,887 | 12,015 |

The AGENTS.md column shows what a role-filtered index would cost. The
design below leaves AGENTS.md as it is, so in practice that column's saving
is not taken.

## The Assumption About Conversation Threads

Alex's assumption, 2026-12-03: "I assume conversation threads get all
practices, but these other threads might need less." **Measured, it holds
for what a thread loads at start, and the second half holds strongly.** A
conversation thread can meet every reply-gate rule, and those are 74% of
what it loads. The only rules it can never meet are the occasion index's
building entries, 603 tokens, or 3% of its load. It also never reaches the
merge and review gates, but those load only at a merge or a review, which
it does not do, so it pays nothing for them today.

**The finding that differs:** packaging would not have fixed the thread's
expensive first turn. Of the roughly 128,000 tokens that host's thread
reported, the practices measured here come to about 22,000. Most of the
rest was the handover file read section by section, which
`coordination_status.py --brief` now replaces. The sessions that would
gain from packages are the ones started many times a day: workers and
readers each carry about 11,400 tokens of rules they cannot meet.

## Design

**How a session declares its role.** Three sources, in this order:

1. `PRECEDENT_ROLE` in the environment, for a harness that sets one.
2. A line `Role: <role>` as the first line of the session's opening
   prompt. The prompt hook sees the first prompt and writes it to
   `.precedent/ROLE`, which is untracked and set once per session.
3. Nothing: the full set.

The `role:` session tag ([session-tags](../practices/session-tags.md))
stays the place a person or a list reads the role from. It is not the
source here, because a hook cannot read the session's own tags without the
product's tools. The creating session writes the tag and the prompt line
from one template, so they agree. The coordinator, worker, reader and
successor prompts under `templates/coordinator/` gain the line. The tag's
values grow from coordinator, worker and watch to also include
conversation, reader, lander and helper.

**How a practice declares its roles.** An optional frontmatter field,
`roles: [conversation, coordinator]`. **A practice with no `roles:` applies
to every role.** Only the 24 reply-gate practices outside the "every session"
group need the field. The other 195 in the catalogue need nothing. A shared or
individual set uses the same field, and the loader treats it the same way.
A host repository's own practices may use it too.

**What selects a package.**

- `precedent_gate.py reply|merge|push|review` reads the role and prints only
  the rules whose `roles:` include it. It ends with one line naming how
  many rules it held back and the command that shows them all
  (`--role full`). With no role it prints everything, exactly as today.
- The prompt hook's summary filters the same way.
- **AGENTS.md is not filtered.** It is one committed file that every
  session in the repository loads, so it cannot differ by session. Its
  saving would be about 330 tokens for a worker. That is not worth a second
  way of generating it.
- The session practices file is written at session start, before any
  prompt arrives, so it stays full. It is 842 tokens.
- The end-of-reply check is the one place where the role changes what is
  enforced and not only what is shown. For a worker, reader, lander or
  helper, the closing-section requirements would give way to the report's
  own requirements: 150 words at most, ending "Question for the person:".
  That is step 5 below, and it can be left out.

**The default stays the full set.** With no declared role, an unknown role,
or `.precedent/ROLE` unreadable, every tool behaves exactly as it does
today. This is the reverse of `visible_to: code-owners`, which hides a rule
when in doubt. Here, when in doubt, everything is shown.

## Risks

- **A rule silently not loaded for a session that needed it.** A package is
  a statement that a role can never meet a rule, and the grouping above is
  a judgment. Two guards: the gate's closing line names what it held back,
  and **a prompt typed by a person, not sent by another session, restores
  the full set for the rest of that session.** The harness already marks
  messages that come from another session. A worker the person talks to
  directly becomes a full session.
- **A session mis-declaring its role.** A conversation thread declared as
  a worker would lose the person-facing rules. That is the expensive
  direction, and the same guard covers it, since a thread's prompts come
  from the person. A worker declared as a conversation thread only costs
  tokens.
- **The cost of the field.** 24 practices carry it at the start. A new
  practice that leaves it out applies to everyone, so forgetting the field
  costs tokens and never drops a rule. The deep check refuses a value
  outside the known roles.
- **Drift between tag and prompt line.** They come from one template. A
  session that can read its own tags may compare the two once and say so
  when they differ.

## Size

**Per session**, on this repository's measured figures: a coordinator saves
about 10,000 tokens before its first reply, and a worker, reader or lander
about 11,400. The prompt hook saves a share of its roughly 2,500 tokens at
every later prompt, in the same proportion. A conversation thread and a
session the person starts saves nothing, by design.

**Per day**, on 2026-12-03's sessions (UTC, by tag): 15 workers, 10
readers, 2 coordinators, 1 conversation thread and 3 sessions the person
started. At the first reply alone that is 25 × 11,412 plus 2 × 10,051,
about 305,000 tokens. Later prompts add to that. In a host repository whose
reply gate is larger, the saving is larger too, by an amount not measured
here.

## Steps, Each Landing Alone

1. **The field.** `roles:` in the practice format and the loader, absent
   meaning every role. The deep check refuses unknown values. No practice
   uses it yet, so behavior is unchanged.
2. **The role.** a new tool, precedent_role, resolves it from the
   environment, then `.precedent/ROLE`, then none. The prompt hook writes
   the file from a first-line `Role:`, and a person's typed prompt clears
   it. The coordinator's templates carry the line and the tag values grow.
   Behavior is still unchanged.
3. **The gates filter.** [`precedent_gate.py`](../tools/precedent_gate.py) and the prompt hook select by
   role and name what they held back. Tests cover: no role gives the full
   set, an unknown role gives the full set, a person's prompt restores the
   full set, and the held-back line is printed.
4. **Tag the 24 practices** in the grouping above, after a reviewer reads
   the grouping. Re-run [`tools/role_package_measure.py`](../tools/role_package_measure.py) and record the
   figure in [tools/session_load_budgets.json](../tools/session_load_budgets.json).
   **Measured after tagging:** 11 practices carry `roles:`. Seven are for
   conversation threads only, and four are for threads and coordinators.
   Every rule the end-of-reply check enforces stays for every role, because
   step 5 was not chosen. So does a rule a worker's commit or document can
   meet (reply-links-files, branch-delete-links, declared-default-is-applied,
   undeclared-reader-is-not-technical, decision-strength). The reply gate
   prints 16,318 tokens to the full set, 13,861 to a coordinator and 12,687
   to a worker, reader, lander or helper.
5. **Optional: the report form.** The end-of-reply check holds a worker,
   reader, lander or helper to the report's requirements in place of the
   closing section's.

Steps 1 to 3 are mechanism with tests, roughly one session each. Step 4 is
a reading pass. Step 5 touches enforcement, so it waits until 1 to 4 have
run for a while.

## The Decision

**Alex, should the reply gate give each kind of session only the rules its
role can meet?**

- **"Packages for workers, readers and coordinators"**: steps 1 to 4. A
  session with no role, a conversation thread and any session you type into
  keep the full set. Saves about 300,000 tokens a day on today's count.
  Enforcement does not change. **My pick:** the saving lands where sessions
  are started dozens of times a day, and the full set stays wherever a
  person is reading.
- **"Packages, and the report form too"**: steps 1 to 5. The same, and a
  worker's last turn is checked as a report and no longer for the closing
  section. Saves a little more, but changes what is enforced.
- **"Keep one set for everyone"**: nothing is built. The conversation
  thread's first turn is already shortened by the first-read tool, and
  every session keeps paying about 22,000 tokens of practice text.
