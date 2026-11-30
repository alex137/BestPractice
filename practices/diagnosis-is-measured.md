---
slug:        diagnosis-is-measured
title:       "A tool's named causes are hypotheses; measure before you relay one"
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Not a property of any file. It fires when a session READS a diagnostic -- a hook's stderr, a tool's error text, a guard's cause list -- which can happen in any turn touching any path, or none. Routed by the `reply` gate, since the obligation binds what the session may then assert. Decided: 2026-09-14, when the practice landed at universal."
occasion:    "a tool, hook or error message names the possible causes of a failure"
gates:       ["reply"]
gates_why:   "The cost lands in the reply: a relayed guess presented as a finding, and a recommendation built on it. That is what the gate has to catch."
index_clause: "a tool's named causes are hypotheses; measure one before you relay it"
index_required: false
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-09-14"
approved_by: "Morgan, 2026-09-14 -- \"Note the rule violation. Go merge.\", directing this incident be written up and landed;
  extended 2026-09-22, Morgan (strength: decided) -- \"File it that way, go
  update\" -- with the comparison-check case: a check names the two things it
  compares and never the inputs feeding them, so a stale clone is reported as
  a fault in the output, and re-running against older code rules out the code
  rather than the environment"
strength:    decided
source_practice_number: null
---
## Rule
**A guard's list of possible causes is a starting point, not a
diagnosis** ("Measuring in full"). Before it reaches the person:

1. **Measure one branch of it.** Look at the thing: `ls` the directory it
   says is missing, read the config, call the tool. One command is usually
   the whole cost.
2. **Say which you have:** a finding (*"I looked; the directory is
   genuinely not there"*), a hypothesis (*"the message suggests this; I have
   not checked"*), or a relay (*"the guard says this and I am passing it on
   unexamined"*). Never let the second or third be read as the first.
3. **Never build a recommendation on an unmeasured cause**, above all one
   that tells the person to delete something.

**A check that compares two things cannot see the inputs feeding them**
("Comparing checks and stale inputs"). Where a run was told anything is
stale, behind or diverged -- a source clone, a cache, a generated tree --
that notice is an input to every check after it, and a mismatch may be that
input rather than the file it names. **Reproducing a finding against older
code rules out the code, not the environment**: both runs read the same
input.

**Ruling one thing out is not ruling the rest in** ("Ruled out is not
ruled in"), however finished the message sounds.

**A result that overturns something is reported as two things: the result,
and what is being recounted because of it** ("What a result overturns").
What else it changes is not stated until that recount is in.

## Detail
The headings below from "Measuring in full" on give the Rule in full. The Rule names each heading where it needs it.

### Looking again, and where the time went
**Absence at the moment you looked is not absence.** A great many of these
messages fire because something was read before the thing that writes it had
finished: a clone still running, a generated file not yet built, a hook that
has not reached the step. The guard cannot tell "not there" from "not there
*yet*", and almost none of them list the timing branch among their causes,
because the author was thinking about steady state.

**So the cheapest measurement is usually to look again.** Where something is
reported missing, re-reading it a moment later separates a race from a real
absence, and it costs one command.

**This narrows nothing and adds nothing to
[fail-gracefully](fail-gracefully.md).** That rule governs the guard's own
telling -- how loudly a tool reports a part that could not run. This one
governs the *reader*: what a session may assert on the strength of having
read it.

**"Where did the time go?" is a measurement too.** Asked why a piece of
work was slow, read the timestamped record — the session's own log of
commands and results, each stage's echoed elapsed seconds — and build the
timeline before explaining it. The recollection names the solve that felt
long; the timeline, in the case that added this paragraph, showed two
ten-minute gaps that were a merge gate's harness check, a check that had
already reported the failure before the merge was tried, and two
regenerations a one-minute trial would have saved.

### Measuring in full
**A message that lists what might have gone wrong has not diagnosed
anything.** A guard reports the condition it can see, then names the causes
its author thought of. That list is a starting point for an investigation,
not the result of one -- and the real cause is regularly not on it.

So before that list reaches the person, **measure one of its branches.** Look
at the thing. `ls` the directory the message says is missing, read the config
it says is wrong, call the tool it says refused you. One command is usually
the whole cost.

**Then say which of the three you have.** A finding (*"I looked; the
directory is genuinely not there"*), a hypothesis (*"the message suggests
this; I have not checked"*), or a relay (*"the guard says this and I am
passing it on unexamined"*). Never let the second or third be read as the
first.

**Never build a recommendation on an unmeasured cause.** This is the line
that does the damage. Repeating a guard's guess costs the person a moment;
telling them to act on it costs them an afternoon -- and where the
recommended action is to **delete** something, an unmeasured cause can talk
them into destroying working configuration to fix a problem that was never
there.

### Comparing checks and stale inputs
**A check that COMPARES two things names those two things, and never the
inputs feeding them.** This one has no cause list at all -- it reports a
fact, and the fact is true: the document does not match what its script
produces. What it cannot say is that the script read a stale clone, because
the clone is not one of the two sides being compared, it is an input to one
of them. So a stale input is reported, correctly and unhelpfully, as a fault
in the output, and the finding points at the wrong file **by construction**.
Where a run has been told anything is stale, behind, or diverged -- a source
clone, a cache, a generated tree -- that notice is an input to every check
that follows it, not housekeeping to read past.

**And reproducing a finding against older code rules out the code, not the
environment.** Re-running with the previous version and getting the same
result feels like the decisive test and is not: both runs read the same
stale input. It answers *"did my change cause this"*, which is worth
knowing, and it is silently mistaken for *"what caused this"*.

### Ruled out is not ruled in
**The most dangerous message is the one that has already eliminated
something.** *"A credential IS set, so a missing credential is not the
explanation"* reads as the output of a completed investigation, and it is
still only the causes one author enumerated. **Ruling one thing out is not
the same as having ruled the rest in.**

### A cause you write yourself

The same holds when the explanation is your own and it is going into a
document. "This fails because the signals are too large" reads as a finding
whoever wrote it and however it was reached. Before a cause is written into a
report, a brief or a research note, either measure it or mark it as a guess in
the same sentence, and name the measurement that would settle it. A guess that
later turns out wrong is corrected where it was published, saying that it was
a guess. An explanation written as fact without the measurement can be the
reverse of the truth, and nothing on the page says so.

### What a result overturns

A first reading of a run arrives with its consequences half drawn already:
if this figure is wrong, then that count, that comparison and that
conclusion must be wrong too. The chain is an inference about figures
nobody has recomputed yet, and it reads as part of the finding.

- **Report what the run showed**, and that it is a first reading where it
  is one.
- **Name each thing being recounted because of it**, and when the recount
  is due.
- **Say nothing about how those will come out.** "This may also change X"
  is already a claim about X. "X is being recounted" is not.
- **When the recount lands, report it whichever way it went.**

This binds hardest between sessions and toward the person: a coordinator
reports only figures a script printed, and only settled ones
([coordinating-sessions-through-models](coordinating-sessions-through-models.md)).

## Why
**A guard's cause list is written from the author's imagination, and the
failures that actually happen are the ones nobody imagined.** A condition
worth guarding is a condition somebody thought through; the causes beside it
are what occurred to them at the time. Those are two different qualities of
information printed in the same typeface, and the second is much weaker than
it looks.

**The phrasing makes it worse.** These messages are written to be helpful, so
they sound decided -- they eliminate, they instruct, they name remedies. A
session reading one is handed a confident paragraph and asked, implicitly, to
forward it. Forwarding is free; checking is one command. The default is
wrong, which is why it needs a rule.

**What it costs the person is not a wrong sentence, it is a wrong errand.**
They cannot re-run the measurement -- they were not there. They take the
recommendation at face value, go looking for a problem that does not exist,
and the session that sent them has spent their attention on nothing.

## Story
**2026-09-22, in this repository.** A session ran [`precedent_check.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_check.py) and
got one violation: `computed-numbers-in-scripts`, reporting that a generated
vocabulary block in a document no longer matched what its script emits. The
finding named the document and the script, which are the two things it
compares.

The session read that as a standing drift in the document, decided
regenerating it would publish a private practice's command into a public
file, declined to touch it -- correctly -- and moved on. Then, to be sure
the violation was not its own doing, it checked out the previous version of
the checker and ran it against the same tree. Identical result. It treated
that as settled and wrote the diagnosis into a commit message and a pull
request body.

**The cause was neither the document nor the script.** One of the practice
source clones on the container was twenty commits behind its origin, and the
fix for this exact drift had already landed there -- the offending row was
never a vocabulary command and had lost its `command:` field at the source.
The script was faithfully emitting a row that no longer existed upstream.
The check was right; the reading of why was wrong.

It surfaced by accident: the session reset that clone for an unrelated
reason and the violation vanished. **The session-start output had named the
stale clone on the first turn**, and it was read as housekeeping rather than
as an input to every check the session was about to run. Morgan, 2026-09-22,
on being shown the sequence: *"File it that way, go update"* (strength:
decided).

**2026-09-14, in this repository.** A session was asked for the standing
command list. Its private practice sources -- three team sets and one
individual set -- are cloned onto the container by a SessionStart hook, and
on that first turn the clone had not finished. Every source read as missing.

The stop hook printed what it was designed to print: three sources did not
resolve, **a credential IS set -- so a missing credential is not the
explanation**, therefore look for a refused credential or a retired
repository, and *"if so the fix is to remove that declaration, not to
configure access."*

The session repeated that, and then went further: it recommended checking
whether the three repositories still existed and dropping them from
[precedent.json](https://github.com/alex137/BestPractice/blob/staging/precedent.json)
if they did not. It had run no command against any of them.

**Neither named cause was the cause.** The credential was fine and no
repository was retired. A single `ls` would have settled it. On the next turn
the hook's clone completed -- `clone: from .../precedent-team-writing`,
timestamped seconds earlier -- all four sources resolved, and 171 practices
loaded from six sources. **The real cause, "the clone has not happened yet",
was not among the two the guard offered**, and could not have been: the guard
was written to explain a steady-state failure.

Had the person acted on the recommendation, they would have gone hunting for
three deleted repositories that were all alive, on their way to deleting
three correct declarations from a working config file. Morgan's reply was
*"I don't understand, explain it plainly"* -- twice -- which is what an
unmeasured diagnosis actually produces: not a wrong answer the reader can
catch, but a confident one they cannot.

**2026-10-31: the Rule cut to what a session does, and the rest moved to Detail whole.** The review of the longest quarter of active Rules listed this one at 467 words. Morgan asked for the longest Rules to be reviewed and shortened this way, and approved it (strength: assented); his words are in [todo-2026-10-30-very-deep-check-findings](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-30-very-deep-check-findings.md). The Rule now holds the three steps, the comparing-check trap and the ruled-out trap, in 221 words (both counted with `wc -w` over the section). Every paragraph it held before moved whole into Detail, under a heading the Rule names. Nothing was deleted ([reduction-pass](reduction-pass.md), move 3).

**2026-11-19, a cause you write yourself.** Behind the Detail's section of that name. Seen 2026-11-19 in a dependent repo: three explanations written as fact, two in the project's main report and one in a research note, were each overturned within hours by a measurement nobody had made before writing them. One of the three was the reverse of the truth.

**2026-11-30: what a result overturns.** In a dependent repo, in the days
before, a session relayed a first reading of a run to the person together
with its own inference about what else was now wrong. A count twenty
minutes later showed the inference false. The reading was a finding; the
inference was a guess about figures nobody had recounted, and it went out
in the same breath. Brought as one of five lessons when Alex asked a
session what else that work should change here; the wording is the
session's.

## Install
No mechanical check, and the reason is specific rather than a shrug:
**whether a session measured before asserting lives in the conversation**,
where no repository-scoped script can see it. The tree after the fact is
identical either way -- a session that checked and one that guessed leave the
same files behind. This is the same blind spot every reply-shaped practice
here has, and it is why this one is written as a rule rather than a gate.

What *is* mechanically visible is the guard text itself. A guard whose
message enumerates causes should say that is what it is doing -- *"most
often one of:"* rather than a flat therefore -- so the next reader is not
invited to treat the list as a conclusion. That is a change to the guards,
one at a time, as each is touched.
