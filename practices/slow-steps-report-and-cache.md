---
slug:        slow-steps-report-and-cache
title:       A step that runs longer than a minute reports progress, and a heavy pure solve is memoized to disk
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "A property of how long something runs, not of where it lives -- a gate script, an audit and a heavy solve are all in scope and share no path. Reached through the occasion index. Decided: 2026-09-08, when the practice landed."
occasion:    "writing, running or reviewing a gate, audit, cache or heavy solve"
gates:       []
index_clause: "over a minute: report progress; save each unit as it ends; cache a heavy solve"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  ["gate-ledger"]
overrides:   null
added:       "2026-09-08"
approved_by: "Alex, 2026-09-08 — merged on main as catalogue entry 55, a check-in from dependent repo #1"
source_practice_number: null
---
## Rule
**A long wait is never blind, never unpriced, and never repeated for
nothing** ("The three mechanics in full"):

- **Price it before the start.** A tool whose run can take minutes prints,
  before its first slow step, how many units it will run, how long they
  took when last recorded and the slowest of them, so it records each
  unit's duration where its next run can read it (a gate ledger's fact).
  Read that line before waiting; propose a run priced past a few minutes
  rather than wait on it
  ([answer-first-ask-before-long-work](answer-first-ask-before-long-work.md)).
- **Report progress.** A step expected to run more than about a minute
  prints on its error stream items done, elapsed time and an estimated time
  remaining, and a chained gate script logs each step's elapsed seconds.
  Record those durations, dated, where the run instructions live.
- **A long run saves each unit as it finishes.** A run of more than a few
  minutes writes each finished unit's result to disk before it starts the
  next, and can be restarted to continue from there. Results held only in
  memory until a final step are lost with that step. A costly run also
  keeps what the next question would need, its inputs and the raw output
  of every case, and says before it starts if it will delete either. Before starting a
  second heavy job beside a running one, check that both fit in memory at
  their largest step.
- **Cache an expensive pure solve to disk** when several gates re-derive
  it: under a gitignored directory, keyed by a hash of the code the solve
  can reach
  ([`tools/reach_key.py`](https://github.com/alex137/BestPractice/blob/staging/tools/reach_key.py)), never a timestamp or the caller's
  import set. Load it lazily at **every** entry point, and keep an
  environment switch that forces a fresh solve: the cache is an
  accelerator, never a dependency.

- **Keep a ledger of verified facts, one per unit, and skip a unit whose fact still holds.** A gate that re-runs a script to prove nothing changed spends nearly all its time on that proof. A fact records the fingerprint of the code the unit can reach (the same key as the memo above, from the unit's own entry point), the files the run actually read and the modules it loaded outside that closure, each by content hash and recorded by an audit hook in the process that did the work, never declared by hand, and the hash of the result. Content hashes, never timestamps: a checkout rewrites every file's time.

## Detail
The headings below from "The three mechanics in full" on give the Rule in full. The Rule names each heading where it needs it.

### Profiling, memo keys and fallbacks
**Profile before declaring the remainder "the next lever."** A two-minute
profile removed the whole remainder twice in the originating case.

**Lazily, at every entry point** is the half that gets missed. A cache loaded
only where it was first needed leaves every other caller paying full price,
and the run looks exactly as slow as it did before — which reads as the cache
not working rather than as the cache not being consulted.

**A memo is re-keyed only through a reproduction check.** When a source
edit moves the key, copying the stored results under the new key is allowed
only after re-evaluating every stored solution on the current code: a family
whose rows all reproduce is copied, a family with one row that does not is
re-solved. Any solve-side edit can change every stored answer, however
unrelated it looks, and a copied memo then publishes numbers the committed
code no longer produces. Two companions: a key that excludes a presentation
tail of the source must match its marker **at the start of a line** — the
marker's literal inside the key function itself is an earlier occurrence,
and matching the bare text truncates the hashed body there, so no edit below
that function ever moves the key; and a heavy search never runs from a
stdin or `-c` main under a process pool — a worker spawned from such a main
re-imports `<stdin>`, dies, and is respawned forever, which reads as "a task
that has been running for a long time".

**Follow a class a method at a time.** Reaching a class hashes its
shell (bases, decorators, fields); a method is hashed only when reached
code names an attribute of that name, and dunder methods always are.
Hashing the whole class ties a solve to every method of a shared record
type — in the originating repository, a change to one pricing method
re-keyed a geometry solve that never called it.

**Split a memo by what invalidates it.** When one solve produces an
expensive part (a geometry fit, a sizing search) and a cheap part computed
from it (a cost rollup, a ranking), memoize the expensive part's **state**
— enough to rebuild the solved object with one cheap evaluation — under a
key that stops at the cheap part, and recompute the cheap part every time
(or under a second memo keyed on everything). A memo that consumes another
memo's answer keys on **that answer**, not on the code that produced it
(early cutoff): an edit that re-solves the first without changing its
answer leaves the second warm. Verify the rebuild at solve time, against
the figure the solve itself computed, with a tolerance set by measuring
how much the solve's figure depends on what the process did before it; a
rebuild that is exact whatever came before is the better-defined figure.

**Count where a conservative fallback fires.** When a key cannot follow
something (a module loaded by a path it cannot name, a lookup it cannot
resolve), falling back to hashing more is sound. It is also silent: one
unresolved load can make a key cover the whole repository, and every
edit then re-solves. Ship the fallback with a census — scan every real
key and list where the fallback fired — and treat each firing as a gap
to close. The goal is zero firings in practice.

### The three mechanics in full
Three mechanics, one motive — a long wait must never be blind, never
started without being priced, and never repeated for nothing:

- **The cost before the start.** A tool whose run can take minutes prints,
  before its first slow step, what it is about to do and what that cost
  last time: how many units it will run, how long they took when last
  recorded, and the slowest of them. So it records each unit's duration
  where its next run can read it (a gate ledger's fact is the natural
  place). The session reads that line before waiting on the run, and a run
  priced past a few minutes is proposed, not waited on
  (answer-first-ask-before-long-work).

- **Progress with an estimate.** Any step expected to run for more than about
  a minute prints, on its error stream, a periodic line with items done,
  elapsed time, and an estimated time remaining computed from the rate so far
  — every N items, or on a timer — and a chained gate script echoes each
  step's elapsed seconds into its log so the next person can quote expected
  durations instead of rediscovering them. Record those durations where the
  run instructions live, dated.
- **Memoize the expensive pure function to disk.** When several gates (a
  self-check, a drift gate that spawns one subprocess per generated block, an
  audit) each re-derive the same expensive table, cache the solved result
  under a gitignored directory, keyed by **a hash of the code the solve can
  reach** — the syntax trees of the functions and constants it can run,
  followed from its entry points across the repository's modules
  (`tools/reach_key.py`), widening to a whole module wherever the reach
  cannot be followed — never a timestamp, never the calling process's
  import set (a caller-dependent key produces one entry per caller and
  never hits). Load the cache lazily at **every** entry point, not
  only the first one written, and keep an environment switch that forces a
  fresh solve: the cache is an accelerator, never a dependency.
- **A solve that reads another solve's memo re-keys when that solve's code
  changes.** A memo loader carries `# reach-key: io` so its plumbing is
  not in its own solve's key; when another solve calls it, the key follows
  its body, and so the upstream solve, by default. A loader that names
  what it returns -- `# reach-key: io returns _solve` -- is followed
  through that name alone, and `returns nothing` marks a writer whose value
  no solve uses.

## Why
A gate that takes twenty minutes gets skipped, run concurrently with its
siblings (halving both), or trusted from memory. And a wait with nothing on
the screen is indistinguishable from a hang, so the operator either kills a
healthy run or waits on a dead one.

## Story
The originating case ran an eleven-fold re-solve per gate pass — one per
subprocess, nothing persisted between them. The first cache keyed on the
process's imports and never hit. The self-check then still ran nine minutes,
because a serial block executed *before* the cache load. And the owner's
question — *"do you have an estimate of how long we should expect to
wait?"* — had no answer, because nothing had ever measured it.

The re-key rule came a week later, from the same repository. A term added
for one operating mode changed the result of every published row in the
other mode; the memos were copied across the key change, and the numbers in
the study no longer reproduced from the committed code — found only when the
next question needed a stored solution re-run. The same day, three models
turned out to have keys that had never covered anything below their own key
function, because the marker that trims the presentation tail was matched
as bare text, so their memos had gone stale unnoticed.

The key and the split came three weeks later, from one pricing edit that
cost two hours. A rate constant moved; the fingerprint then covered the
whole record class, so it re-keyed a sizing sweep of five hundred variants
(six minutes) and an engine sweep (eight) that never used the rate. The
sweeps stored their prices beside their sizes, so even a method-level key
could not spare them. Split into a sizing memo and a pricing pass that
rebuilds each variant from its stored state in seventeen milliseconds
(against three and a half seconds to size it), a pricing edit re-prices
in seconds. The solve-time check first disagreed at the fifth figure; the
measurement showed the rebuild exact in any order and after any other
work, and the solve's own figure dependent on what its worker had sized
before — the old memo's last digits had depended on how the pool
scheduled the variants.

**2026-10-31: the Rule cut to what a session does, and the rest moved to Detail whole.** The review of the longest quarter of active Rules listed this one at 379 words. Morgan asked for the longest Rules to be reviewed and shortened this way, and approved it (strength: assented); his words are in [todo-2026-10-30-very-deep-check-findings](https://github.com/alex137/BestPractice/blob/staging/todo/todo-2026-10-30-very-deep-check-findings.md). The Rule now holds the three mechanics, each as what to do, in 199 words (both counted with `wc -w` over the section). Every paragraph it held before moved whole into Detail, under a heading the Rule names. Nothing was deleted ([reduction-pass](reduction-pass.md), move 3).

**2026-11-05: absorbs `gate-ledger`**, whose rule is now a paragraph of this one (S. Alexander Jacobson, 2026-11-05 (strength: decided): "Actually apply your suggested rows", on the reduction pass of 2026-11-04).

**A run that kept its results in memory, 2026-11-18.** A simulation in a
dependent repo ran eleven conditions through a model for four and a half
hours, holding every condition's result in memory for a scoring step at
the end. A second heavy job was started beside it, the two together ran the
machine out of memory during that last step, and all eleven results were
lost. Other long scripts in the same session wrote their progress to disk
after each unit and lost nothing. The rule had covered caching a solve so
it is not repeated, and said nothing about a run saving its own progress.

**2026-10-08: a run says what it will cost before it starts.** Behind the
Detail's bullet on a slow run printing its cost before its first slow step:
Alex, 2026-10-08, decided: "should we have a practice of doing a quick
underwriting of how long a task should take and reconsidering it before
investing that time if it is long?", after a drift gate run without a
target spent many minutes re-solving every block whose facts were stale.

**2026-11-22: a reached memo loader is followed.** Behind the Detail's
bullet on a solve that reads another solve's memo: until 2026-11-22 a
reached loader was skipped: a consumer's published page kept a figure well
short of what the model computed, because the downstream memo never moved
when the upstream one was re-solved, and hosts carried the upstream memo's
file name in `extra` by hand to make up for it.

**2026-11-30: a costly run keeps its inputs and raw outputs.** Behind the
last sentence of the Rule's third point. One of the smaller lessons a
session brought from several days of work in a dependent repo, when Alex
asked what else that work should change here. The incident behind it was
not written down with the lesson, so none is told here.

## Install
Memoize the solve under a source-content key with a bypass switch; add a
progress line with an estimate to anything over a minute; run heavy gates
sequentially; record measured durations, dated, in the run instructions;
export the pattern to any other heavy model the moment it appears.
A memo on a container's disk dies with the container: to share it across
sessions, see [shared-result-cache](shared-result-cache.md).
