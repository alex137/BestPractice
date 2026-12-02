---
slug:        push-source-never-empty
title:       A script that pushes computes its source once and refuses an empty one
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A moment, not a file: a session writing or changing a script that pushes, in any repository and any shell. The occasion index is the channel. Decided: 2026-12-02, when the practice was proposed."
occasion:    "writing or changing a script that pushes to a remote"
gates:       []
index_clause: "compute the push source once, refuse it empty, quote it; never inline it"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-12-02"
approved_by: "pending review"
---
## Rule
**A script that pushes computes the source of each push once, refuses to
go on when it is empty, and quotes it.** The source is never built from a
command substitution written inside the push itself.

- **Read the branch once, at the top,** into a variable, before the script
  builds, writes or pushes anything.
- **Stop when it is empty,** which is what a detached checkout gives, **or
  when it is the branch the script lands on.** The message says what to
  check out first.
- **Every push takes its source from that variable, quoted,** and checks
  just before it that the branch has not changed since the start.
- **A test proves it against a scratch remote,** never the real one, and
  something that runs with the repository's other checks runs that test. A
  guard nobody runs is no guard.

## Detail
In git, `git push origin :main` asks the remote to delete `main`: a refspec
with nothing before the colon means delete. So `git push origin
$(git branch --show-current):main` is a delete request whenever no branch
is checked out, and nothing on the screen says so. The same empty value in
`git push -u origin $(git branch --show-current)` sends a push with no
branch name at all.

The rule is about the script, not the remote. A protected branch may refuse
the delete, and should be protected; a script that relies on that has one
guard where it could have two, and the second is somebody else's setting.

## Why
The failure is silent until the remote answers, and what it asks for is the
loss of the one branch everything lands on. Computing the value once also
closes the smaller trap beside it: a branch that changes between a script's
first push and its last.

## Story
**2026-12-02, a consuming project's landing scripts.** They were run
from a detached checkout. The scripts wrote `$(git branch --show-current)`
straight into each push, so the last one reached git as `git push origin
:main`. GitHub refused it and nothing was lost; only the remote's own
protection stood between the run and a deleted `main`. The mend read the
branch once in a guard sourced as the first line of each script, stopped on
an empty value or on `main`, and quoted the source in every push. Its test,
run against the scripts as they had stood, failed 13 times. The same day
the test was claimed by a practice so the deep check would run it.

## Install
Nothing checks it mechanically. The occasion index carries the trigger, so
the line reaches every repository with its next catalogue refresh.
