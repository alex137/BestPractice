---
slug:        session-bootstrap
title:       Session bootstrap is code, not memory
tier:        on-demand
severity:    default
applies_to:  [".claude/**", "**/hooks/**", "**/bootstrap*", "templates/harness/**"]
applies_to_why: "Session setup lives in hooks and bootstrap scripts. The tightest locus in this pass. Decided: phase 4 routing pass."
occasion:    "setting up a new repo's session start"
gates:       []
index_clause: "setup lives in a session-start hook, not in memory"
checked_by:  "tools/precedent_check.py"
defines:     []
status:      active
in_force_at: null
visible_to:  code-owners
supersedes:  []
overrides:   null
added:       null
approved_by: "BestPractice (pre-fork)"
source_practice_number: 13
---
## Rule
Environment setup that sessions need (packages, dependencies,
submodule init) lives in a session-start hook — idempotent, fast when cached,
warning loudly on failure. Routine safe commands the agent runs constantly go
in a permissions allowlist so sessions don't stall on prompts. Where the
harness also supports a hook at the *other* end of a turn, the same
discipline applies in reverse: don't rely on the agent remembering to check
its own git hygiene before stopping — a stop hook that blocks on
uncommitted, untracked, or unpushed work makes that guarantee automatic
instead.

**A change every session of a person inherits (a shared environment,
user-level settings) is proven on one throwaway session first, through a
restart, before it is proposed for all of them.** Running its tools in a
folder is not that proof ("Proving a shared change, in full").

## Detail
**A hook that needs privileged access the session must acquire for itself
is a stronger case of this rule, not an exception to it — and the
strength of the case is easy to misjudge.** Setup that only touches what's already
inside the container (installing a package, initializing a submodule) can
run once at session start and be done. A hook that clones a
**privately-scoped** source — an individual or shared practice repo the
session has no standing access to — depends on something outside its own
control: the session's own git read access, granted per session by the
agent's own `add_repo` tool call, in the agent's own turn. A
`SessionStart` hook runs *entirely to completion* before that turn starts
— confirmed, not assumed: Claude Code's own docs for this hook state that
synchronous mode "guarantees dependencies are installed before your
session starts." That is a strict ordering, not a race with variable
odds, and the distinction matters completely: **a retry loop inside the
hook itself cannot help**, at any attempt count or delay, because on a
genuinely fresh session every attempt it could ever make still runs before
`add_repo` can have been called even once. A first version of this Detail
said otherwise — that the hook retrying "instead of trying once and
giving up" was half of a two-part fix. A follow-up testing session proved
that false by direct test, not merely unconvincing in theory; see Story.

**The one thing that actually closes the gap**: anything that later reads
what the hook was supposed to have written treats "the config is absent,
and this is a remote session" as "try the hook once more," not "nothing
is configured" —
[`tools/precedent_resolve.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_resolve.py)'s own
`load_config()` does exactly this before concluding an individual source
doesn't exist. This works precisely because that re-invocation happens
*inside* the agent's own turn, always after `add_repo` has already run —
the one point in the whole sequence where the hook's own single attempt
actually has the access it needs. An instruction telling the agent to
call `add_repo` first is still required — the self-heal has nothing to
succeed *into* without real repo access — but it, and any retry loop
riding on it, cannot make an agent's own tool call precede a hook the
harness already started running. Only re-running the hook *after* that
tool call, not more times *before* it, closes the gap.

**The matching gap is on the *read* side.** The self-heal above means a
source can resolve successfully in one session and still fail to resolve
in a later one (a genuinely unreachable individual repo, say). In a
consumer repo where `practices/` is a
[`tools/precedent_materialize.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_materialize.py)-produced snapshot, a clean Rule printout
from [`tools/precedent_show.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_show.py) proves only that a past materialize run
once worked, never that the source is working this session: "resolved
fresh, source confirmed live" and "reading old materialized bytes, source
status unknown this session" look the same. So the tool checks
the state actually wanted, not the read that succeeded
([verify-postcondition](verify-postcondition.md)): it probes
whether a materialized slug's own declared source is still reachable and
says so when it isn't, rather than silently reading whatever is on disk.
See `tools/precedent_show.py`'s own module docstring for the mechanism
and its deliberate limits (a cheap directory probe, not a full re-resolve
or a content-drift check).

**A third variant: a session scoped to several repos from the start.**
The Detail above covers a repo *attached mid-session* never getting its
SessionStart hook. The unrelated case: a session scoped to **more than one
repo from the very start**, every repo declared up front and none attached
later, still never gets any of their own
`.claude/settings.json` `env` blocks or hooks (`commit-identity.sh` among
them), for the session's *entire* duration, because a harness only loads a
repo's own settings for its *primary* project directory, and a multi-repo
session's primary directory is neither a git repository nor any one of the
repos it works in. Every commit made in any of them falls through to the
container's own bot identity instead of the declared one. Same family of gap as the two variants above (a hook
the harness's own timing model cannot guarantee runs), same fix in kind:
don't wait for the harness, run it by hand. See Install below.

**Proving a shared change, in full.** A shared change is one to an
environment's variables or setup script, or to user-level settings or
hooks. Running its tools in a folder shows what they do where they were
run, never what a live session does when it resumes, restarts or is
reopened somewhere else. The proof is one session nobody is
working in, started in the environment or with the settings as changed. It
does the kind of work the real sessions do, opened where they are opened,
and is then restarted. What is compared is what it receives before and
after: the session-start text, what arrives with a prompt, what the end of
a reply does. Only then is the change proposed for the environment the
other sessions share, with what was seen. A change that cannot be tried
this way, because there is no second environment to try it in, is proposed
with that said, and with how to take it back out.

## Why
The gotchas of [environment-gotchas](environment-gotchas.md), applied: writing the fix down is good;
having it apply itself is better. The hook is where "install the one package
whose absence cost two sessions" lives as code — and where "don't end a
session with unpushed work sitting in the tree" lives as code too, rather
than a habit the agent has to remember on its own each time.

## Story
Two independent adopters hit the identical failure within roughly a day of
each other, each running Claude Code Web against a repo that had wired an
individual source's `SessionStart` hook exactly as this practice's Install
section and INSTALL.md step 9 then recommended: a plain `AGENTS.md`
instruction telling the agent to call `add_repo` for the individual repo
"before running any bootstrap script." In both cases the hook ran, found
it had no read access yet, degraded on purpose rather than failing the
session, and never ran again. One session noticed only because a later
command failed with "unknown slug" and traced it back by hand; the other
noticed only because a stale freshness check looked clean with the
individual source silently absent — indistinguishable, from the outside,
from "this person genuinely has no individual set." Neither adopter's
`AGENTS.md`, hook, or install was wrong by its own stated rules; the rules
themselves assumed a `SessionStart` hook and an agent's own first tool
call could be ordered by instruction alone, and it took two independent
incidents to show that assumption false — an instruction cannot make a
tool call precede a hook the harness already started running. The first
fix landed in the engine
([`tools/precedent_source_bootstrap.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_bootstrap.py)'s
retry, [`tools/precedent_resolve.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_resolve.py)'s
lazy self-heal) rather than as a second, more emphatic instruction — this
practice's own Rule, applied to itself.

**Correction, 2026-09-06: half of that first fix was also wrong, and a
same-day mistake, not a separately-discovered one.** The retry half was
never tested against the actual mechanism it was meant to fix — every
verification at the time exercised `tools/precedent_source_bootstrap.py`
directly, against synthetic fixtures, never inside a real `SessionStart`
hook on a genuinely fresh Claude Code Web session. A follow-up testing
session ran that real test, twice, in a private consumer repo, and confirmed
directly: a `SessionStart` hook's execution window and the agent's own
first turn (and therefore its `add_repo` call) never overlap in time, so
retrying inside the hook is not a partial mitigation, it is inert — every
attempt, at any count or delay, runs before `add_repo` could possibly
have fired even once. It had also been quietly costing every cold session
real latency (up to ≈12 seconds) for that zero benefit. The lazy
self-heal half was unaffected and independently confirmed to work — it
runs from inside the agent's own turn, after `add_repo`, which is exactly
where the access exists. Fixed by defaulting
[`tools/precedent_source_bootstrap.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_bootstrap.py)
to a single attempt (retry stays available, opt-in, for an unrelated
genuine transient-network case — never claimed as a fix for this one) and
correcting every document, including this one, that had stated the retry
as a real, contributing half of the fix. The mistake this correction
encodes: a mechanism verified only against synthetic fixtures, never
against the real system whose timing model actually mattered, can pass
every planted-violation test in the harness and still be inert in
production — the harness proves the code does what the code says: it
cannot prove the premise about the outside world the code was written
against was true.

**A start-up guard whose subject is the checkout itself must repair, not
report — because the guard is delivered by the very thing it guards.** The
ordinary bootstrap entry installs a package or initializes a submodule, and
warning on failure is the right shape: the session can act on the warning.
A *freshness* check is not that shape. It ships inside the checkout, so a
container stale enough to need it is stale enough to be missing it, and the
instructions file that documents the problem arrives equally stale — the
session is told nothing, by a guard that is present in the repository and
absent from the disk. Verified here 2026-09-06: a session came up 366
commits behind on a six-day-old container, the hardened freshness block ran,
and it could not help, because that container predated the block. Warning is
also too late even when it does fire: the harness hands the session its
instructions file before the session can act on any warning. So the check
fast-forwards a clean, strictly-behind checkout itself and says what it did,
which makes the harness re-read the instruction files.
**Confine the repair to the unambiguous case.** Clean tree, strictly behind,
pure fast-forward. Diverged, no-shared-history, and dirty-tree states warn
and change nothing: a hook that discards work is worse than any stale
checkout, and the distinction is not cosmetic — the previous warn-only
version printed `git checkout -B <branch> origin/<branch>` for a *diverged*
branch as well as a behind one, advice that silently destroys the local
commits, because it never separated "behind" from "behind and ahead".
**And gate only what genuinely needs gating**: the freshness check here sat
behind the same `CLAUDE_CODE_REMOTE=true` test as the `pip install`, so it
never ran on a local machine at all. The reason to gate a package install —
do not touch a developer's own environment — does not extend to reading and
repairing git state.

**Continuation, 2026-09-06: the same follow-up testing pass found the
matching gap on the *read* side**, the Detail's read-side paragraph. The
self-heal meant a source could now resolve successfully in one session and
still fail to resolve in a later one (a genuinely unreachable individual
repo, say), and [`tools/precedent_show.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_show.py), in a consumer repo where
`practices/` is a [`tools/precedent_materialize.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_materialize.py)-produced snapshot, had
no way to tell a caller "resolved fresh, source confirmed live" from
"reading old materialized bytes, source status unknown this session." A
clean Rule printout read as proof the source was working, when it only
proved a past materialize run had once worked. Fixed the same way as the
write side, by having the tool probe whether a materialized
slug's own declared source is still reachable and say so when it isn't.

**The third variant, found 2026-09-18, working across this repo and two
private consumer repos in one session** (not named here: which private
repo hit this is not this file's business to carry; see
[environment-gotchas](environment-gotchas.md)'s own convention for why).
Every repo in that session was declared up front, none attached later, and
none of them got its own settings or hooks. Every commit made in any of
them fell through to the container's own bot identity instead of the
declared one, confirmed directly against `~/.gitconfig`, not guessed at.
`commit-author`'s own check caught it in one repo before a bad commit
reached its trunk; in another it did not, and the wrong-author commit had
to be grandfathered by SHA rather than rewritten
(`no-rewrite-for-warnings`). See that repo's own `identity.json` for the
accounting, private and not this file's to link.

**A setup script tested in three folders, and not through a restart**
(2026-11-29, a dependent repo). A session added the user-level hooks that
[documentation/CLOUD_SETUP.md](https://github.com/alex137/BestPractice/blob/staging/documentation/CLOUD_SETUP.md)
recommended to an environment every session of one person shared. It had
run the tools inside a repository, above the repositories and in a third
folder, and each did what the page said. A hosted session that began inside
a repository is reopened one folder up when it restarts, and no folder test
can show that. The worker sessions were then treated as sessions above
their repositories: the end-of-reply check refused 9 of one coordinating
session's first 12 replies, and two sessions filled their context in about
an hour where the one before had lasted five and a half. The script came
out about two hours later. One throwaway session, restarted once, would
have shown all of it before anyone else inherited it
([the gotcha](https://github.com/alex137/BestPractice/blob/staging/gotchas/gotcha-2026-11-29-a-restarted-hosted-session-reopens-above-its-repository.md)).

## Install
[templates/bootstrap.sh](https://github.com/alex137/BestPractice/blob/staging/templates/bootstrap.sh) →
`tools/bootstrap.sh` (harness-neutral; all real setup lives here), wired in
per-harness via [templates/harness/](https://github.com/alex137/BestPractice/blob/staging/templates/harness/README.md): a hook
that runs it automatically where the harness supports one (hard guarantee),
an instructions-file directive where it doesn't (soft guarantee), plus a
permission allowlist where the harness has that concept. Where the harness
also supports a blocking stop/teardown hook (Claude Code does; see
[templates/harness/claude-code/hooks/stop-git-check.sh](https://github.com/alex137/BestPractice/blob/staging/templates/harness/claude-code/hooks/stop-git-check.sh)),
install that too — some managed environments already provide an equivalent
check outside the repo, but this makes the same guarantee travel with the
practice layer for the ones that don't.

**A multi-repo session (Detail's third variant, above) gets neither
guarantee for any repo but its harness's primary one — run
`bash tools/bootstrap.sh` by hand, once per repo, before that repo's first
commit.** [templates/AGENTS.md.template](https://github.com/alex137/BestPractice/blob/staging/templates/AGENTS.md.template)'s
own Session start section says so directly, for a fresh install; an
already-installed repo gets the same instruction by reading this
practice's own materialized copy, which is why it lives here and not only
in the template.

**The bootstrap also checks upstream freshness — detection automated, the
take deliberate.** A dependent repo learns its practice layer is stale only
when someone remembers the periodic check-in, so the hook runs
`checkin.py fresh`: one clone-free `ls-remote` of the public upstream against
the manifest's recorded base, printing a single notice line only when
upstream has moved (silent when current or offline; never a gate).
*Applying* the update stays a deliberate step (INSTALL.md §2): installs are
adaptive, and unattended mirrors are the mechanism class that loses content —
the carry gate exists because even attended ones did.

**A privately-scoped source's own bootstrap hook is a separate template,
for the reason in Detail above.**
[`templates/harness/claude-code/hooks/individual-source-bootstrap.sh.template`](https://github.com/alex137/BestPractice/blob/staging/templates/harness/claude-code/hooks/individual-source-bootstrap.sh.template) →
`.claude/hooks/precedent-individual-bootstrap.sh` in the *consuming*
project (never in the individual repo itself — a brand-new container has
no `$HOME` yet, so the hook that populates `$HOME` cannot live there),
instantiated by
`python3 tools/precedent_bootstrap_source.py --write-session-hook ...`
rather than hand-copied (see
[spec/BOOTSTRAP_NEW_SOURCES.md](https://github.com/alex137/BestPractice/blob/staging/spec/BOOTSTRAP_NEW_SOURCES.md)). It
delegates to the vendored
[`tools/precedent_source_bootstrap.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_source_bootstrap.py),
so an improvement to the mechanism — the self-heal `tools/precedent_resolve.py`
relies on, above — reaches every adopter through the ordinary
`process/upstream/` sync instead of a hand-edit repeated per repo.
