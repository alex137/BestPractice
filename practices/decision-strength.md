---
slug:        decision-strength
title:       A recorded approval says how firmly it was given
tier:        on-demand
severity:    default
applies_to:  ["practices/*.md", "local/practices/*.md", "decisions/*.md"]
applies_to_why: "The mark is written into the frontmatter of a practice file or a decision record, so those paths ARE the distinguishing condition: a file that records someone's approval. The reply gate carries the other half -- citing a past approval back to them -- which no glob reaches. Decided: 2026-09-09."
occasion:    "recording that someone approved a practice or a decision, or citing their past approval back to them"
gates:       ["reply"]
index_clause: "record `decided` or `assented`; unmarked means unknown, never \"you decided this\""
index_required: false
checked_by:  "tools/precedent_check.py"
defines:     ["decided", "assented"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-09-09"
approved_by: "Morgan, 2026-09-09; an approved choice names everything it changes, Alex, 2026-12-22, relayed by another project's thread (assented; the wording is this change's): \"Yes\" to \"BestPractice fixes: yes starts one session on the five above\""
strength:    decided
---
## Rule
Every recorded approval says **how firmly it was given**.

- **`decided`** — they asked for it, chose it from options you laid out, or
  pushed back and the thing landed where it landed.
- **`assented`** — you proposed it and they did not object. Not argued.

**An unmarked approval means unknown, never `decided`.** A session citing one
says *"this is recorded from `<date>`"*, never *"you decided this"*.

**A rule is called the person's only where their words are quoted beside
it.** A figure, a default or a paraphrase a session supplied stays that
session's working call, however long it has stood, and no note, ruling or
question calls it "their rule" or asks them to protect it. When the person
says a rule was never theirs, every place that says so is found and
reworded, and where it entered is traced.

**An approved choice names everything it changes.** The record of the
approval lists every script, run, model and document that must change to use
the choice, each with an owner or "done". Until every line is done, **a run
or build that omits the choice is refused, or says by name that it omits
it.**

## Detail
**The list is made in the turn the choice is approved,** by searching for
what uses the thing it replaces, never from memory. Where the project keeps
a registry of choices ([registry-source-of-truth](registry-source-of-truth.md)),
the list sits beside the choice there, and a script that reads the choice
from the registry is done the day it does. **A review checks the piece
against the approved design as well as against its own instructions:** a
piece can meet its instructions and still leave the choice out.

**Where it is written.** A `strength:` key in the frontmatter of a practice
file or a decision record, holding one of the two words and nothing else —
who approved it and when already live in `approved_by:` / `decided_by:`. For
an approval recorded in prose rather than frontmatter, an open item most
often, it is a line of its own inside the item, in
[open-item-disposition](open-item-disposition.md)'s grammar:

```
**Strength:** assented (2026-09-09, the person's name)
```

**The session writes it, and the session is the interested party.** You are
recording whether the person endorsed your own idea, which is the one
judgment you cannot be trusted to make generously. So: **write `decided`
only if you can quote them choosing it. A bare "ok" to your own proposal is
`assented`, written that way without asking them.** Unsure is `assented`.

**Approving a list is `assented` for every item on it.** When a session
lays out several things it means to do and the person says yes to the lot
-- "do both", "go ahead with all of that", one word to land a batch -- each
item is `assented`, however firm the yes sounded. They endorsed the batch;
they did not choose each piece, and a record that says they did hands the
next session a "you decided this" they never made. An item becomes
`decided` only where they singled it out, chose it from options, or asked
for it themselves.

**"Without asking them" covers the clean cases -- the table below is a
lookup, not a coin flip.** Where the register is genuinely ambiguous enough
that a different mark was plausible, say the read out loud in the reply
instead of writing it silently -- see [weak-yes](weak-yes.md)'s own worked
example. That is a disclosure riding along with the mark, not a question
that waits on an answer before the mark gets written.

**Read the words, not the fact of agreement.** Agreement arrives in language
that carries its own strength, and the mark follows the language:

| They said something like | Write |
|---|---|
| "let's try it", "as an experiment", "let's see how it goes", "ok", "sure", "fine" | `assented` |
| "I love it", "great", "yes, exactly", "do that" | `decided` |
| They picked one of the options you offered, or argued you down to this one | `decided` |
| Silence, or answering a different question | nothing — leave it unmarked |

The table is a guide to their register, not a lookup. **Provisional framing
is the tell for `assented`**: a test, a trial, a see-how-it-goes is
explicitly a thing they have not committed to. **Enthusiasm is the tell for
`decided`**, and so is any sign they did the choosing.

**What the mark then does**, or it is decoration:

- **`assented` is reopenable.** Any session may argue against it, or bring
  evidence that it is not working, without asking permission first.
- **`decided` is not relitigated.** A session that disagrees writes an open
  item under [todo-is-a-handoff](todo-is-a-handoff.md); it does not reopen the
  argument in the thread.
- **Unmarked is neither.** It may be cited as what the repository records,
  and not as what the person wanted.

**None of the three is a reason to leave a command undone.** The mark
decides how hard a session may argue for reconsidering a rule, and that
argument comes *after* doing what the rule in force says
([current-rule-governs](current-rule-governs.md)).

**An answer that changes the figure offered is recorded with its question.**
When the person is asked "raise it to X?" and answers with a different
figure, the record quotes both, and the strength is read from the pair:
they chose a figure, in answer to a question a session raised. Recorded
alone, the answer reads as an instruction they gave unprompted.

**Nothing is backfilled.** An approval already recorded without a `strength:`
stays without one. Guessing which past "ok" was enthusiastic is exactly the
invention [no-invented-specifics](no-invented-specifics.md) forbids, and it
would be guessing about someone's state of mind months later. The field is
optional forever, in every source, so an unmarked catalogue keeps working
unchanged.

## Why
**A weak "ok" gets laundered into doctrine.** The whole design of this
repository is that a recorded thing binds: a session reads
`approved_by: Morgan` and treats the rule as settled, because that is what
the field is for. So a proposal the person merely tolerated acquires, in one
write, the same authority as one they fought for — and no later session will
ever reopen it, since nothing in the file says it was ever in doubt. The
record does not merely lose the strength of the decision; it **manufactures**
strength that was never there.

**The two errors do not cost the same.** A wrong `assented` costs one
correction — the person says "no, I meant that", and it is fixed in a word. A
wrong `decided` is invisible: nobody ever finds out, because the thing it
suppresses is a question nobody asks. That asymmetry is why unsure resolves
downward, and why absence cannot default to the strong value.

**It also protects the person from their own agreeableness.** Saying "ok, fine"
to move a conversation along is normal and costs nothing at the time; being
quoted six weeks later as the author of a rule you shrugged at is a different
thing entirely.

The same idea runs through the rest of the project -- a routing reason, an exemption's reason, an open item marked `ask` -- and is written down once as [a choice made on purpose should look different from one nobody made](https://github.com/alex137/BestPractice/blob/staging/philosophy/OUR_PHILOSOPHY.md#on-purpose-looks-different) (Morgan, 2026-09-29: "this is an important part of precedent, our difference between 'Decided' and 'Assented'").

## Story
**2026-12-22: a fix approved and never built in.** In a dependent project a
design fix was approved on one day. Two weeks of runs were then built,
reviewed and paid for without it. Every review passed, because each checked
its piece against that piece's own instructions and none against the
approved design. Nothing had listed what the approval changed, so nothing
was missing from any list.

**Morgan, 2026-09-09**, on how this repository was recording his approvals:
*"Sometimes in our conversations, you refer to me having made a decision I
made. MANY times, that's only half-true: it's something you insist on, and I
say 'ok' or something similar, but it's more 'okay claude wants it, let's try
it, but I'm not really convinced, let's see.'"*

At that point `approved_by:` carried a name and a date and nothing else on
every practice in the catalogue — most of them his name — with no way to tell
one he had asked for from one he had not blocked. A handful of entries
happened to record the manner in free prose (*"asked for the phrase, chose
this one"*), which was a session being unusually careful rather than a
convention.

The cue table is his, from the same thread: *"if I say things imply it's a
test or experiment or 'let's see how it goes', all of those as equivalent to
the assented/weak-yes. While enthusiasm or 'I love it' or 'Great' are phrases
to indicate more decided."*

A scale of three or five levels was considered and rejected in the same
conversation: more resolution than the evidence supports, and an invitation
for a session to split hairs about someone's state of mind — which is the
invention this rule exists to stop.

**Extended 2026-09-16, on Alex's design point and Morgan's decision**, the
same conversation that revised `go-update` and
[weak-yes](weak-yes.md): a genuinely ambiguous read gets said out loud
rather than filed silently, per Morgan's *"use your judgment and ASK the
person if you have doubt."* The clean-case table below is unaffected — this
is for the read that is actually a coin flip.

**Extended 2026-10-05, Morgan (strength: decided):** *"when you give me a
laundry list of stuff and I approve it, that should be 'Assented' not
'decided'."* Found when a session told him a routing change carried his
`decided` from 2026-10-01; the record traced back to one yes over a batch
of items ("do both Tier 2 items"), and he did not remember making that
call at all.

**2026-12-02, a consuming project: a working choice had become "his
rule".** A design figure a session had chosen early was listed among the
person's rules without his words. When the list was split into his rules
and the sessions' calls it moved to the calls, but later rulings, and the
record of a run he released, still called it his rule and said it was left
unchanged. Alex said he had no such rule: *"That is something that came
from you."* A worker then found a couple of dozen places that said so. The check on the list tests each entry for quoted words; nothing
tested prose elsewhere that leaned on the entry.

## Install
The word the person can say to mark an approval weak at the moment they give
it is [weak-yes](weak-yes.md).

`python3 tools/precedent_check.py --only decision-strength` enforces the
grammar: a `strength:` that is present holds one of the two words, and the
file it sits in also records who approved it. It cannot check that the word
is the *right* one — no mechanism can read the conversation the approval
happened in — which is why the rule about quoting is written as a rule and
not as a gate.

[tools/precedent_land.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_land.py) takes `--strength` when
it writes a new practice file, so a practice landed through the pipeline
carries the mark from its first commit.
