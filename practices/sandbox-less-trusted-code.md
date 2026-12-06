---
slug:        sandbox-less-trusted-code
title:       Less-trusted outside code may run in a disposable sandbox that holds nothing
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session about to run outside code that is not a well-known tool from its official source, in any repository. The occasion index is the channel. Decided: 2026-12-02, when the practice was written."
occasion:    "about to run less-trusted outside code, in a sandbox or on a rented machine"
gates:       []
index_clause: "holds nothing; public inputs up, data back; shuts itself down; cost first"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-02"
approved_by: "Alex, 2026-12-02, about 11:16: \"So let's have a BestPractice of it being ok to run less trusted code in a sandbox like Ec2.   And, so we can go ahead and do that with this code.\""
strength:    decided
---
## Rule
**Outside code that is not a well-known tool from its official source may
still be run, in a disposable sandbox,** such as a rented cloud machine,
when all of these hold:

- **the machine holds nothing of ours**: no credentials, keys or tokens, no
  repository access, and no cloud role or permission beyond running itself;
- **only public inputs go up**: nothing private, nothing from a private
  repository, nothing the person lists as private;
- **what comes back is data**: read and checked, never executed, installed
  or imported here;
- **the machine shuts itself down**: an automatic shutdown is set when it
  starts, and it is deleted when the work ends;
- **the person has been told the cost before it starts.**

**Renting the machine and spending the money still need the person's
word,** as [outside-code-needs-a-word](outside-code-needs-a-word.md) says.

## Detail
This practice settles what may run once that word is given; it gives no
word of its own.

**How the two practices fit.** outside-code-needs-a-word decides when a
session must ask: anything obscure, anything wanting a credential, any
rented machine. This one answers what the person can say yes to. A
less-trusted tool is no longer a flat no: it can be put on a machine built
to lose. The ask still happens, in one line: what the code is, where it
comes from, the machine, what it costs at most, and that the conditions
above hold. A well-known tool from its official source needs none of this
and runs where the work is.

**Holding nothing is checked, not assumed.** The machine is started without
an attached role or instance profile, with no keys copied onto it, and with
no clone that carries a token. If the code needs a credential to run at
all, it does not qualify here and goes back to the person.

**These terms are for outside code, and travel only with that reason.** A
machine that runs nothing but the repository's own code is not this case.
A term copied from here into such a task, no role on the machine for one,
blocks it for no gain: a restriction is written with the reason it applies
and copied into a new task only where that reason holds.

**Public inputs only** follows [outbound-privacy](outbound-privacy.md): the
machine is an outside service for this purpose. Code, data and prompts sent
up are the kind that could be published.

**Data back** means files read by our own scripts: numbers, logs, text. A
binary, a script or a package that comes back is not run here; if it needs
running, it runs on the sandbox.

**Its limits and its account** follow the rented-machine rules of
[coordinator-setup](coordinator-setup.md) where a coordinator runs the
work: limits read from the provider before it starts, the account's list
of machines read again after it ends.

**What streams back is counted.** Output sent back from the sandbox can
arrive short, so every sending closes with a count -- lines, rows or bytes
-- that the reading end checks, and a short delivery fails loudly instead
of being read as complete.

## Why
The danger of less-trusted code is what it can reach. On a fresh machine
with no credentials, no access and a timer, the worst it can do is waste
the machine and the money the person already agreed to. Refusing such code
outright left work undone that could be done safely; running it in a
session would put everything the session reaches at risk.

## Story
2026-12-02: a project needed a piece of outside code that was not a
well-known tool. Alex: "So let's have a BestPractice of it being ok to run
less trusted code in a sandbox like Ec2.   And, so we can go ahead and do
that with this code." The practice was folded into the consuming
repository's vendored copy on a feature branch, to be proposed upstream
with that repository's other accumulated changes, by practice-export-loop.

**2026-12-02: a short delivery.** Output streamed back from a disposable
machine arrived with part of it missing and nothing in the stream to say
so.

**2026-12-03: a term in the wrong task.** A renting prompt for a run of a
project's own code carried the no-role term meant for outside code, and the
session was blocked before any machine started until the prompt was
corrected.

## Install
Nothing checks it mechanically. The occasion index carries the trigger, so
the line reaches every repository with its next catalogue refresh.
