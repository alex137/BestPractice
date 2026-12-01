---
slug:        rule-scope-ask
title:       "A standing instruction goes to its home, and is tested for whether it should be a practice"
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A rule or a standing instruction is given in conversation before any file exists, so no path names the moment; the occasion index and the reply gate reach it."
occasion:    "a person gives an instruction meant to outlast the task, or a new rule is proposed"
gates:       ["reply"]
gates_why:   "The reply is where a session says what it did with the instruction it was given that turn; on 2026-12-01 a thread kept one local and only offered to send it upstream, and the occasion index alone had not stopped it."
index_clause: "home it this turn; true elsewhere, propose it upstream and say so"
index_required: true
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-10-05"
approved_by: "Morgan F, drafted 2026-10-05, moved from the shared set precedent-shared-repo-maintenance; merged in PR #880 on 2026-10-05. WIDENED 2026-12-01 to every standing instruction and every session, Alex, 2026-12-01: \"when you get a standing instruction, are you checking whether it should be a best practice.  If not, you should be as a bestpractice\" (strength: decided). Widening this rule rather than minting a new one, putting it on the reply gate and showing it to everyone rather than code owners only were the session's calls."
strength: decided
---
## Rule
**A standing instruction is a proposed rule, whether or not the person calls
it one.** When a person gives an instruction meant to outlast the task (how
to write to them, what never to do, how to pick something every time), the
session, in that same turn:

1. **writes it to its home,** where a later session will find it;
2. **asks whether it would be true for another team, another person or
   another repository**, the set test below;
3. **where it would, proposes it upstream** as a new practice or a change
   to an existing one, and the reply says so. It is never kept local in
   silence, and never only offered for later.

Where the answer to (2) is genuinely unclear, it asks, as below. This binds
every session, not only a conversation thread under a coordinator
arrangement ([coordinator-setup](coordinator-setup.md)).

When a rule is proposed and it's genuinely unclear whether it governs one document or the whole repo, ask -- once, in the moment, with a guess and the reason for it, so confirming costs a word rather than a paragraph.

**There are two axes, and this rule covers both.** Inside a repo: one document or all of them. Across a layered catalogue: which **set** -- repo-local, a shared set, an individual set, or universal. The second is the one with the longer reach, because a set decides which repositories ever see the rule at all.

**Decide the set by subject and reach, never by which repository the session can currently write to.** Access is not an argument about where a rule belongs, and treating it as one produces a rule filed where it happens to be landable rather than where it binds. The test parallels the document one: would the rule still be true for a different team? For a different person? For a repo whose subject is nothing like this one's? True for all of them, it is universal. True only given this team's subject, it is that team's. A statement about one person's own preference is theirs, in their own set. Where the answer is genuinely not obvious, ask -- with the guess and its reason, same as above.

## Detail
This is a carve-out from deciding small calls yourself: by that rule's own test (how hard a call is to undo), filing a newly proposed rule at the wrong layer looks cheap. It isn't -- the cost that matters is not undoing the mistake but noticing it. Both misfilings are silent: a rule that's really general, filed onto one document, ends up restated across several places in several phrasings, drifting; a rule that's really local, filed as a repo convention, quietly constrains every document in the repo.

The test: would the rule's own text still make sense applied to a different document? "Only short paragraphs" would, so ask. "Keep the Series A section under one page" names this document's own structure and is local on its face. "Use em dashes, not semicolons" is plainly house style and goes to the repo's conventions. Only the first case warrants stopping -- asking on all three trains the person proposing rules to wave the question through.

**Proposing upstream is not landing upstream.** Where the session can write
to the source the rule belongs in, it opens the change there as that
source's rules say; where it cannot, the reply carries the proposal ready to
send, and the open item is recorded where the work is. A mistake caught is
[mistakes-become-rules](mistakes-become-rules.md)'s; an instruction given is
this rule's.

## Why
The ask is nearly free while the rule is still in front of the person proposing it; the same question weeks later costs a full reload of the context that produced it.

## Story
**2026-12-01: an instruction kept local.** Alex told a conversation thread
"you should pick the model that makes sense for each task" and asked "Can we
have a practice of picking the right model for each thread?" The thread
recorded it in its own repository's file and only offered to send it
upstream. The one clause that said an instruction meant to last goes to its
home sat inside the coordinator practice and bound only a thread under that
arrangement; this rule asked about layers only once a rule had been
proposed, and it was shown to code owners alone. Alex's answer was the
widening: every standing instruction is checked for whether it should be a
practice.

Migrated here from RepoPersonalPreferences by the phase-3 private-set
migration. No dated incident was recorded; what was recorded is why this
rule is a deliberate carve-out from another one, which is the part worth
keeping.

By `small-calls`' own test -- how hard is it to undo -- filing a newly
proposed rule at the wrong layer looks cheap, so `small-calls` would say
decide and move on. The carve-out exists because the cost that matters here
is not undoing the mistake but noticing it, and both misfilings are silent.
A rule that is really general, filed onto one document, ends up restated
across several recipes in several phrasings, drifting, with nothing pointing
at it. A rule that is really local, filed as a repo convention, quietly
constrains every document in the repo and is never connected back to the one
file it was meant for. Neither announces itself.

The timing argument is the other half: the ask is nearly free while the rule
is still in front of the person proposing it, and the same question three
weeks later costs them a full reload of the context that produced it.

The test and the three worked examples are there to stop the rule
overfiring, which would defeat it -- asking on all three trains the person to
wave the question through. Only genuine ambiguity warrants stopping, and the
ask carries a guess and its reason so confirming costs a word.

**2026-09-12 -- the set axis, added after it failed, and the title had
promised it all along.** A session wrote eight operational rules about running
a fleet of sessions -- a platform refusal it had just hit, what a spawned
session should report, when to compact -- into THIS set's `AGENTS.md`, and
merged them. Morgan asked whether they were for him, for a team, or universal.
None of the three: `AGENTS.md` is not a practice file and materializes
nowhere, so they bound one repository, which was narrower than any level he
named. Six of the eight were facts about the platform and belonged at
universal; two were about how a session behaves toward a person and belonged
in the working-style set; the set they landed in owns neither subject.

**The session had this rule available and it would not have caught the
mistake.** The title said "which layer it belongs to", but the Rule and the
test underneath it only ever named one document versus the whole repo. The
axis that was actually wrong -- which set -- appeared nowhere, so consulting
the rule would have returned a confident "repo-wide, not one document", which
was true and irrelevant.

**Why it went wrong is worth keeping, because it is a general failure mode.**
The session picked the repository it could merge in. The level question was
never asked because the access question had already answered "where", and an
hour earlier the same session had argued against re-declaring a practice
locally on exactly those grounds. It also treated "no check could see this"
as "this is not catalogue material", which is wrong in a catalogue whose
on-demand tier is full of practices with `checked_by: null` -- and that
reasoning is what pushed the rules into prose, which is what confined them to
one repository.

## Install
No mechanical check: this is a live judgment call made while a rule is being proposed -- whether its scope is genuinely ambiguous by the rule's own test ("would the rule's own text still make sense applied to a different document?"). Nothing in committed content records whether that ask happened, or should have.

