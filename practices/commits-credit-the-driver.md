---
slug:        commits-credit-the-driver
title:       Commits are credited to the human driving the session
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment -- the first commit a session makes for a person. No path reaches it; the commit-identity hooks enforce the author where they are installed."
occasion:    "making the first commit of a session for a person"
gates:       []
gates_why:   "No gate runs before a commit; the commit-identity hooks are the mechanism, and this is the rule they carry out."
index_clause: "author each commit as the person; name yourself as co-author"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-10-31"
approved_by: "Morgan, 2026-10-31 (strength: decided): moved from the AGENTS.md template's Conventions section into a practice -- \"With all this approved, act booked.\"; Alex, 2026-12-08 (strength: decided), the identity set at session start and never inside a working command, relayed word for word by the thread that heard him: \"Let's adopt all four.\" and \"As best practices\""
---
## Rule
**Commits are credited to the human driving the session.** Author each
commit as the member, with their name and GitHub noreply email (ask
**before the first commit** if you don't know who you're working for:
`git commit --author="Name <ID+user@users.noreply.github.com>"`), and
name yourself in a `Co-Authored-By:` trailer. Where a platform forces its
own committer identity, the author field still records the human.

**The identity is set at session start, never inside a working command.**
A fresh session's first state-changing command is the plain command, a
landing run by itself. Where a session must set the identity, that is a
step of its own, alone, never chained with a write to a shared branch.

## Why
Hosted agent harnesses author commits as the agent unless told otherwise,
so a session that never asks mis-attributes silently, and authorship is
how [working-in-parallel](working-in-parallel.md) knows whose work a diff
reworks.

## Story
**A landing refused for its shape (2026-12-08).** In one project a
replacement session's first landing set the commit identity, checked out
the landing branch and ran the landing script in one command, and the
permission check refused it; the same landing, run plainly minutes earlier
by the session it replaced, had been allowed. The person adopted the rule
for every project: "Let's adopt all four." and "As best practices" (relayed
word for word by the thread that heard him).

*Observed 2026-08 on hosted Claude Code sessions; GitHub attributes by
author email, verified 2026-08.* The rule was a bullet in the AGENTS.md
template's Conventions section, the one bullet there that named no
practice. When that section was removed on 2026-10-31 (its other bullets
pointed at practices that load on their own), the bullet became this
practice, word for word (Morgan, strength: decided).

## Install
The commit-identity hooks Precedent installs set and check the author.
Nothing else to install.
