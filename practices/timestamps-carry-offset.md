---
slug:        timestamps-carry-offset
title:       Every timestamp carries its offset, and one module writes them all
tier:        on-demand
severity:    default
applies_to:  ["**/*.py", "**/*.sh", "precedent.json"]
applies_to_why: "Routed by locus, not by '**': a moment is stamped into a file by CODE, so the trigger is opening a script -- .py for the engine's own emitters, .sh for a hook that resolves or applies the session zone, and precedent.json because that is where the repo's fallback_timezone is declared. Prose that merely mentions a date is volatile-rules-carry-dates' business, not this one's, which is why **/*.md is deliberately absent. Decided: 2026-09-09."
occasion:    "writing code that stamps a date or a time into a file, a record or a document"
gates:       []
index_clause: "a stamp carries its offset; never a bare date.today()"
checked_by:  "tools/precedent_check.py"
defines:     ["declared fallback zone"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-09-09"
approved_by: "Morgan; the repository's declared zone ahead of the person's, and the one question when nothing is declared: Alex, 2026-12-01: \"Timezone should be repo specific.\" (strength: decided); every repository declares one, the same day, as relayed by the thread he was talking to: \"all repos need a timezone because work needs to be coordinated across their users.\" (strength: decided)"
strength:    assented
---
## Rule
**A moment written into a file carries the offset it was written at, and
every emitter of one goes through a single module.** Never a bare
`datetime.date.today()`, `datetime.now()` with no zone, or an inline
`strftime` in a caller: each is a private copy of a policy, and each
silently resolves to whatever zone the machine happens to be on — which,
in a hosted container, is UTC.

The module resolves **whose** zone in a fixed ladder, most specific first,
and **its last rung is a real zone, never UTC-because-nobody-said**:

1. an explicit override in the environment;
2. the repository's own `identity.json`, when the repo *is* somebody's
   individual practice source;
3. that person's individual practice source's `identity.json`;
4. `TZ` in the environment;
5. the repository's **declared fallback zone** — `fallback_timezone` in
   `precedent.json`;
6. the engine's own last resort.

**Every repository declares one time zone, because its users coordinate
on one clock.** The declaration is `timezone` in `precedent.json`, read
straight after the explicit override and ahead of every person's own zone.
**Where a repository declares none,** the stamp still carries an offset,
from rungs 2 to 6 as numbered, and the session asks the person once which
zone the repository's users coordinate on and writes the answer with
`python3 tools/precedent_time.py --declare Area/City`. A person's own zone
or a fallback keeps stamps orderable meanwhile; neither stands in for the
declaration. **A zone is never guessed** from a name, an address or the
hour a message arrived.

**The fallback is applied and never enforced**, and the two halves have
different reasons. Applied, because the alternative is not "no zone", it is
the container's UTC — so a person the project could not identify still
produces orderable records. Not enforced, because refusing somebody's
commit over a zone *they* never declared would block real work on a value
they never saw. Declaring a zone in your own `identity.json` is what turns
the applied default into a checked fact.

## Detail
**A date is a timestamp too, and it is the one people forget.**
`date.today()` looks zone-free and is not: it is computed in the machine's
zone, so for part of every day a container on UTC writes tomorrow's date
into a record somebody dated by hand as today. Route it through the module
like everything else.

**A field whose name already says UTC is not the failure this prevents.**
`generated_at_utc: 2026-09-09T16:53:36+00:00` is honest and orderable.
It still comes from the same module — one kind, one module
([one-formatter-per-quantity](one-formatter-per-quantity.md)) — but it does
not have to become local to be correct. What must never survive is a stamp
that *does not say* which of the two it is.

**Where each rung's value lives is a layering question, not a taste
question** ([layered-practice-packs](layered-practice-packs.md)). The zone a
repository's records and replies carry is the repository's to say, as
`timezone` in its `precedent.json`, and every repository says it. A
`fallback_timezone` alone is applied to the stamp and does not answer the
question. A
person's zone is person-level and belongs in their `identity.json`. The
fallback for a person the project could not identify is repo-level and
belongs in `precedent.json`, so an adopting repo sets its own without
editing vendored code ([registry-source-of-truth](registry-source-of-truth.md)).

## Why
**An unlabelled time is a lost fact, and no later reader can recover it.**
Two records say "Morgan 19:00" and "John 18:00" and nobody can order them
— not by looking harder, not by checking the file, not ever. Every other
formatting defect degrades a reader's experience; this one destroys
information at the moment of writing.

**The offset is what makes records from different people comparable at
all**, which is why the fallback is a real zone. UTC would also be
orderable if it were *chosen*; the state being replaced is UTC arrived at
by nobody configuring anything, which is indistinguishable from a genuine
UTC contributor and is wrong for whoever actually wrote the record.

**And this is a mechanism problem, not a care problem.** The wrong answer
is what a careful person gets by writing the obvious line, in every file,
forever. That is the shape of defect a module fixes and a reminder does
not ([upstream-fix](upstream-fix.md)).

## Story
**Origin.** 2026-09-09. Morgan, after the same wrong-offset problem had
surfaced repeatedly across sessions: *"I want to avoid timestamps that say
'Morgan 7pm' but then that's meaningless because there's another change
from 'John 6pm' and we don't know which was first because we don't know
their timezones"*, and — for the case where nobody's zone can be found —
*"if you can't find/get my timezone then use buenos aires timezone."*

**What the sweep found.** Fourteen call sites across `tools/` stamped
moments three different ways: `date.today()` (six sites, the container's
zone — UTC), `datetime.now(timezone.utc)` (five, honest but not the
person's), and one `utcfromtimestamp()`, which is both deprecated and
returns a naive datetime. Nothing in any output said which of the three it
was.

**Why it kept coming back.** The commit hook already resolved a person's
zone correctly, and deliberately refused to *apply* a zone it had merely
defaulted to — on the reasoning that changing a container's clock on a
guess is worse than a warning. That weighed the wrong pair: the
alternative to applying a default was never "leave the clock alone", it
was "leave it on UTC". Since the individual practice source is a private
repository a session is often refused access to, most sessions took that
branch, and every commit and every generated date came out `+0000`. The
same session that found this had already been bitten by the missing global
commit backstop, whose install gate is the identical
`declared`-versus-inferred distinction.

**2026-12-01: the repository's own zone comes first.** A session had listed
"New York time" among one person's preferences, to be carried from thread to
thread. Alex: "Timezone should be repo specific." Until then a repository
could declare only a fallback, read after the person's zone (Morgan,
2026-09-25, above), so the times in one repository's records moved with
whoever was working there. The new key sits ahead of the person's zone and
the fallback stays where it was, so a repository that declared only a
fallback stamps as before. Asked whether this repository should declare
New York, he answered for all of them: "all repos need a timezone because
work needs to be coordinated across their users." So the declaration is
owed everywhere, the session check fails a repository without one, and
this repository declares New York. That narrows two earlier decisions of
Morgan's, both still applied to the stamp itself: the person's zone ahead
of a repository's fallback (2026-09-25), and a zone default applied without
asking ([declared-default-is-applied](declared-default-is-applied.md),
2026-09-14). The commit hook still dates commits by the
person's zone; bringing it into line is
[todo-2026-12-01-commit-hook-reads-the-repository-zone](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-12-01-commit-hook-reads-the-repository-zone.md).

## Install
**A repository with no `timezone` in its `precedent.json`** fails one row
of `python3 tools/precedent_session_check.py`, "this repository declares
its time zone", from its next catalogue refresh. The remedy is the row's
own: ask the person once, then
`python3 tools/precedent_time.py --declare Area/City`.
`check_repo_declared_zone_comes_first` pins it.

**Engine.** [tools/precedent_time.py](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_time.py) — the
ladder, plus `today()`, `now()`, `stamp()`, `stamp_iso()`, `compact()`,
`utc_iso()`, `from_unix()` and `date_from_unix()`. Run it directly
(`python3 tools/precedent_time.py`) and it prints the current moment **and
which rung answered**, because "declared in your identity.json" and
"nobody said, so the fallback" produce the same offset on a good day and
mean opposite things.

**The session half.** [.claude/hooks/commit-identity.sh](https://github.com/alex137/BestPractice/blob/staging/.claude/hooks/commit-identity.sh)
resolves the same ladder at session start, repoints the container's system
zone, and writes `TZ` into the harness `env` block — so `git`, `git merge`
and every tool that asks the clock get the right offset without anybody
retyping a `TZ=` prefix. Its `DEFAULT_TZ` and the engine's `FALLBACK_TZ`
are asserted equal by the check below; they cannot drift.

**Checked.** `tools/precedent_check.py --only timestamps-carry-offset`
fails on a bare `date.today()` / naive `datetime.now()` /
`utcnow()` / `utcfromtimestamp()` in any tracked `.py` outside the time
module itself, and on the three ENGINE fallback values disagreeing — the
time module's `FALLBACK_TZ` and both copies of the hook's `DEFAULT_TZ`. Not
on a repo's own `fallback_timezone`: rung 5 exists to override the engine, so
a repo declaring a different zone there is the mechanism working. Comparing
it as a fourth copy made the documented override a red check, and did until
2026-09-14.

**Related.** [one-formatter-per-quantity](one-formatter-per-quantity.md)
(this is that rule applied to the kind "a moment in time");
[volatile-rules-carry-dates](volatile-rules-carry-dates.md) (a date in a
document is the contributor's, not the agent's clock — this is the
mechanism that makes it so); [upstream-fix](upstream-fix.md).
