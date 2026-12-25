#!/usr/bin/env python3
"""The reply gate's BLOCKING half — refuses a stop when the reply missed what a source's reply_check.json requires

precedent_reply_check.py — the reply gate, made BLOCKING.

WHAT THIS IS FOR. Every other channel in this engine is advisory: the
resident block, the occasion index, the path triggers and
tools/precedent_gate.py all put a rule in front of a session and hope. For
rules about how a REPLY is written that hope is measurably thin, because the
one artifact they govern -- the conversation transcript -- is the one thing
no repo-scoped check has ever read. Morgan, 2026-09-13, on the closing
Next Steps list his own individual set has required since 2026-09-04: *"I
feel like it sometimes does that, sometimes doesn't, how can we force
that?"*

It is forceable, and the reason nobody had forced it was a false premise
written into the practice's own `## Install` section: that the transcript is
unreachable. It is not. Claude Code hands a Stop hook a JSON payload on
stdin carrying `transcript_path`, and that file is the session's own JSONL
log, final assistant message included, on disk, before the hook runs
(measured here that day). A Stop hook exiting 2 sends its stderr back to the
model and the turn continues -- so a reply that broke the rule is rewritten
before the person ever sees it. That is enforcement, not a reminder.

WHAT IT CHECKS, AND WHY NOT ONE WORD OF IT IS IN THIS FILE. Nothing here
says how a reply should end. The engine ships the MECHANISM, and every
source declares its own requirements, in a `reply_check.json` at the source
root. The shape, with an invented requirement so the example is not
mistaken for a live declaration:

    {
      "practice": "<the slug this enforces>",
      "require_heading_matching": "what I need from you",
      "require_one_of": ["Nothing is blocked", "Blocked on:"],
      "require_no_contradiction": [
        {"if_says": "Nothing is blocked",
         "must_not_say_matching": "still (waiting|open|pending)"}
      ],
      "require_no_bare_pattern": [
        {"pattern": "\\bPR #\\d+\\b",
         "why": "a pull request number names a page with a destination"}
      ],
      "why": "<what goes wrong when the reply omits it>"
    }

`require_no_contradiction` is a narrower kind of check than the other two --
it never judges whether a verdict sentence is the RIGHT one (unreachable
from a repo-scoped script, per the-boildown's own Install section), only
whether the reply asserts it in the same breath as a plain-language phrase
that means the opposite. Added 2026-09-20 after exactly that: a reply said
"nothing is blocking" and then closed with "Don't archive this session".

A `require_no_contradiction` pair may also carry `unless_sentence_matching`:
a match whose own sentence matches it is skipped, so a report about
ANOTHER session, window or repository ("your Planning window says
it's blocked on an upstream bug") is not read as this session's state.
Added 2026-10-01; an older engine ignores the key.

It may carry `unless_reply_matching`: when the whole reply matches it (a
line anywhere, multiline), the pair is not checked, because another
requirement judges that line instead. Added 2026-10-30 for "Don't archive"
beside "nothing for you", which is true when the What's blocking line names
what is running (require_hold_names_what_runs). An older engine ignores the
key, the stricter way.

It may carry `unless_line_matching` too: a match whose whole LINE matches it
is skipped, for a Boildown line of several sentences whose opening words say
what it is. Added 2026-10-17: a due reminder's line ("A reminder you asked
for, due since ...: ... It still needs your answer.") refused a correct "You
can archive this session", though the reminder lives in todo/ and archiving
loses nothing. An older engine ignores the key, the stricter way.

A `require_in_fence_paired_with` pair may carry
`narration_exempt_if_block_matches`: in a fenced block that matches it,
a clause that narrates what a session, tool or check did or was told, in
the past tense and never to "you", is not read as an instruction to the
receiving session (see _narrated_clauses). Added 2026-10-08; an older
engine ignores the key and judges every clause, the stricter reading.
Since 2026-10-10 the pair may also say `narration_exempt: true`: on every
block, a past-tense report of a done thing ("the update merged into staging")
is never an instruction, whether or not the block stops at Act; a report of
what somebody was told still needs the stop. An older engine ignores it, the stricter way.

The same pair may also carry, since later on 2026-10-08:

- `also_if_matches`: a list of further triggers, judged exactly like
  `if_matches`. It is how a rule lists the other ways a block can say
  the same thing -- "make it live", `gh pr merge`, a stage word -- as data
  rather than one unreadable alternation. `if_matches` itself may now be a
  list too. An older engine ignores `also_if_matches` and enforces only
  `if_matches`, so a source keeps its core trigger there.
- `negation_exempt_if_clause_negates`: a negator regex, or
  {"before": regex, "object": regex}. A clause is forgiven only when a
  negator governs the landing verb in that clause: within the few words
  before it ("don't merge into main", "do not open a PR to main"), or as
  its object right after it ("merge nothing into main"). A negator
  anywhere else on the line governs something else ("Merge it into main,
  no questions asked"), and the clause is judged. See _negated_clauses.
  An older engine ignores the key, so a source that drops its old
  line-level lookahead is stricter there, never looser.
- `description_exempt_if_clause_preceded_by` (2026-10-10): a regex that
  must end the clause's text just before each landing phrase in it -- a
  preposition and an article, "on a", "after every". A clause where every
  landing phrase is such an object describes an event or a condition
  ("the step fires on a pull request into main") and is forgiven; the verb
  is what makes an order, so "Open a PR into main" is still judged. See
  _described_clauses. An older engine ignores the key, the stricter way.

`require_no_bare_pattern` checks a different practice family entirely --
rule-links and branch-links, both of which say a mentioned destination (a
PR, a session, a branch, a rule) gets a link the first time it is named, and
neither of which had a mechanical check before this. Each entry is a
`{pattern, why}` pair; every markdown link (`[text](url)`) in the reply is
stripped out FIRST, and each pattern is then tested against what remains --
a match there is a mention that never appeared inside a link at all. A
match whose name appears inside any link in the reply is covered, so a thing
linked on its first mention may be named bare again later (rule-links asks
only for the first). Every distinct bare name is listed in the finding, and
a requirement's own `repair` says how to correct it. Added 2026-09-20 after
a bare "PR #21" in a chat reply went unlinked and uncaught in a downstream
consumer; declared advisory then, because a linked-then-repeated name still
matched, and so never seen by anyone. Blocking since 2026-10-19, when that
was fixed and branch and file names were added.

A source may declare one requirement (an object) or several (a list). Add
`"advisory": true` to a requirement and an unmet one is still detected and
named (by `violations()`, to whoever reads `--explain` or calls this
programmatically) but never enters the blocking set `main()` acts on --
so it can never refuse a turn. That is the one way this file's mechanism
stops being "enforcement, not a reminder" for a specific requirement,
deliberately: a source declares `advisory` when it wants the SHAPE of a
recommendation -- reviewed, stated one way or the other -- without the
gate that gave next-steps-after-commit its teeth. (the-boildown's own
compact-check and archive-line requirements are the first to use it,
2026-09-17.)

THAT SPLIT IS STILL THE POINT, AND ONE REQUIREMENT HAS SINCE CROSSED IT.
`next-steps-after-commit` -- the closing `## Next Steps` heading and one of
two session-disposition sentences -- was an INDIVIDUAL practice when this
file was written, and this docstring used it as the worked example of
something the engine must not compile into itself: binding every adopter of
Precedent to one person's reply convention is exactly the reach mistake
practices/rule-level-by-reach exists to stop. Morgan moved it to universal
on 2026-09-14 (*"I think we should move the next steps at the end to be
universal"*), so it is now declared in THIS repository's own
reply_check.json and does bind every adopter -- deliberately, and said out
loud in the pull request that moved it rather than left to be discovered.
It reaches an adopter beside the universal catalogue
(precedent_update.CATALOGUE_COMPANIONS), at <universal source>/reply_check.json,
since 2026-10-31; before then only the retired process/upstream/ layout
carried it, and a newer install declared no reply requirements at all.

That changes which source declares one requirement. It changes nothing
about the mechanism: this file still has no requirement of its own, reads
every source's declaration the same way, and a repo where no source
declares one checks nothing and says nothing. A source that wants different
wording than the universal declaration has no override key yet; that is
real follow-up work, not a property of the split.

WHAT A REQUIREMENT MAY BE CONDITIONED ON. `require_when_context_grew_tokens`
makes a requirement fire only once the conversation has grown by that many
tokens since the sentence was last said -- which is how the universal
compaction offer is enforced without becoming a line on every reply. The
size is read from the transcript's own `usage` records, and it decides
WHETHER THE OFFER IS OWED, never anything about compacting: the person still
answers it. That is deliberate, and it is the clause
practices/session-spend-follows-the-task.md already carried -- how full the
context is picks which boundary you speak at, never whether the choice is
yours to take.

A repo where no source declares one checks nothing and says nothing. That is
the honest default: this file enforces rules somebody wrote down, and has no
opinion of its own about how a reply should end.

Run:
  <stop hook> | python3 tools/precedent_reply_check.py     # the real path
  python3 tools/precedent_reply_check.py --text FILE       # check a file
  python3 tools/precedent_reply_check.py --explain         # what is declared
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.parse

_ENGINE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_ENGINE_DIR))

# The name comes from the one registry of per-set files, which a copy of a
# set is built from (spec/SET_COPY_CARRIES_WHAT_THE_ENGINE_READS_PLAN.md).
# precedent_set_files imports nothing, so this costs the stop hook nothing.
from precedent_set_files import set_file as _set_file  # noqa: E402
CONFIG_NAME = _set_file('reply_check')


def declared_requirements(repo):
    """-> (requirements, notes). Every source's reply_check.json, in
    precedence order as the resolver returns them. A source that does not
    declare one contributes nothing; an unresolvable source is a note, never
    a failure (practice: fail-gracefully -- a reply check that refuses to run
    must not also refuse the turn)."""
    notes, reqs = [], []
    try:
        import precedent_resolve as pr
    except ImportError:
        return reqs, ['precedent_resolve.py is not beside this script']
    try:
        sources = pr.load_config(repo)
    except Exception as e:                                   # noqa: BLE001
        return reqs, [f'no source set could be read ({e})']
    sources = _with_own_set(pr, repo, sources)
    for s in sources:
        root = pathlib.Path(s['path'])
        cfg = root / CONFIG_NAME
        # A SOURCE THAT IS NOT THERE IS A NOTE; a source that is there and
        # declares nothing is silence. Until 2026-09-21 both took the same
        # `continue` and this function's own docstring claimed otherwise.
        #
        # The distinction is the whole point. Most sources genuinely have no
        # reply_check.json, and saying so every turn would be noise. But a
        # source whose CHECKOUT is missing declares its requirements
        # somewhere this session cannot read, and "no requirements" and
        # "requirements I could not reach" must never look the same --
        # the same rule this repo applies to its own check suite, where a
        # skip is not a pass. A set whose sibling BestPractice clone is
        # absent gets none of universal's blocking reply rules, and before
        # this it got no hint of that either.
        if not root.is_dir():
            notes.append(f"{s['level']}/{s['name']} is not on disk at "
                         f"{s['path']!r}, so any reply requirement it "
                         f"declares is NOT in force here -- unknown, not "
                         f"absent")
            continue
        if not cfg.is_file():
            continue
        try:
            d = json.loads(cfg.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as e:
            notes.append(f"{s['level']}/{s['name']}'s {CONFIG_NAME} is unreadable ({e})")
            continue
        # A source may declare ONE requirement (an object, the original shape)
        # or SEVERAL (a list). The list arrived when the universal source
        # needed a second requirement that fires on a different condition from
        # its first; an object is still read exactly as it was.
        items = d if isinstance(d, list) else [d]
        for item in items:
            if not isinstance(item, dict):
                notes.append(f"{s['level']}/{s['name']}'s {CONFIG_NAME} has an "
                             f"entry that is not an object; it is skipped")
                continue
            item['_source'] = f"{s['level']}/{s['name']}"
            reqs.append(item)
    reqs = _settle(reqs, repo)
    if _form_refuses(repo):
        reqs = [dict(r, advisory=False) if r.get('advisory') == FORM else r
                for r in reqs]
    return reqs, notes


# MATTERS OF FORM ARE NOTES (Alex, 2026-12-22, strength: assented). In one
# shift 8 of 10 refusals changed no fact, by that session's own count, and
# each put a second message in front of a person who had read the first. So a
# requirement about shape carries `"advisory": "form"`: an unmet one is named
# at the next turn's start and never refuses. What misleads the reader or
# loses work still refuses. A repository that must keep the refusals as they
# were -- one measuring them -- sets `"reply_form": "refuse"` in its
# precedent.json. practice: the-boildown
FORM = 'form'


def _form_refuses(repo):
    """-> True when the repository's precedent.json says matters of form
    still refuse. Unreadable or unset: they are notes."""
    try:
        d = json.loads((pathlib.Path(repo) / 'precedent.json').read_text(encoding='utf-8'))
        return d.get('reply_form') == 'refuse'
    except (OSError, ValueError, AttributeError):
        return False


# WHAT A STANDING SESSION IS STILL HELD TO (S. Alexander Jacobson,
# 2026-10-20, strength: decided). A standing session -- a repository's master
# maintainer, or another job it lists -- reports to nobody in real time, and
# over 2026-10-18 to 2026-10-20 most refusals its replies drew were about
# their format, not their work: each one cost a follow-up message that said
# nothing new. So the reply-format requirements stand aside for it. These
# three stay, because each guards work rather than wording: no "you can
# archive" while anything is unsaved, unlanded, or a plan is unfinished.
# Not leaving uncommitted work behind is the stop hook's, untouched here.
STANDING_KEEPS = ('require_container_safe_if_says', 'require_landed_if_says',
                  'require_plan_done_if_says')


def standing_session(repo):
    """-> True when this session is one the repository names as standing:
    `maintainer.session` or an entry of `standing_sessions` in its
    precedent.json (practice master-maintainer). False outside a remote
    session, and on anything unreadable."""
    try:
        import precedent_detect as _pd
        sid = _pd.this_session_id()
        d = json.loads((pathlib.Path(repo) / 'precedent.json').read_text(encoding='utf-8'))
    except Exception:                                         # noqa: BLE001
        return False
    if not sid:
        return False
    named = [(d.get('maintainer') or {}).get('session')] + list(d.get('standing_sessions') or [])
    return sid in [n for n in named if isinstance(n, str)]


def for_this_session(reqs, repo):
    """-> `reqs`, less the reply-format requirements when this is a standing
    session (STANDING_KEEPS says what stays)."""
    if not standing_session(repo):
        return reqs
    return [r for r in reqs if any(k in r for k in STANDING_KEEPS)]


def _with_own_set(pr, repo, sources):
    """-> `sources`, plus the repository itself when it is a practice set
    the resolver left out.

    load_config() leaves a set out of its own checkout on purpose
    (is_repository_itself), so the set is never loaded twice. But that
    meant a paste block written while working in the ladder set was judged
    by universal's copy of the landing rule alone, never the set's own
    (2026-10-20, todo/todo-2026-10-20-root-issues-from-ladder-landing-check.md,
    item 4). Its reply_check.json is read once here, at the set's own
    level; a repository that already declares itself is left as it is."""
    root = pathlib.Path(repo).resolve()
    own = pr._own_set_name(root)
    if not own or any(s.get('name') == own
                      or pr._same_repository(s['path'], root) for s in sources):
        return sources
    if pr.no_ladders() and pr.LADDER_CAPABILITY in pr.source_provides(root):
        return sources
    try:
        level = json.loads((root / pr.SOURCE_MANIFEST).read_text(
            encoding='utf-8')).get('level')
    except (OSError, ValueError, AttributeError):
        level = None
    out = list(sources) + [{'level': level or 'repo-local', 'name': own,
                            'path': str(root)}]
    out.sort(key=lambda s: pr._precedence_rank(s['level']))
    return out


def _inherit_pair(earlier, pair):
    """-> `pair` merged over the `earlier` pair it inherits from, key by key.

    Two keys let a set keep universal's triggers instead of restating them
    (2026-10-20). Before them the ladder set's landing pair copied every
    trigger universal has, only to name staging beside main, and the two
    copies drifted: universal learned to read a verb only where it is
    addressed to the reader, and the ladder copy did not, until it was
    fixed by hand.

    `landing_branches` (the set's pair): the branches the set lands on, as a
    regex alternation ("staging|main"). In every trigger the set inherits
    rather than states, each span the earlier pair names in
    `landing_branches_pattern` is replaced by "(?:<landing_branches>)".

    `adds_if_matches` (the set's pair): triggers added to the inherited
    `also_if_matches`, for orders only the set knows (its stage words).

    An engine older than this ignores both keys, so a set states its own
    triggers until every repository that brings it runs this engine."""
    merged = {**earlier, **pair}
    branches = pair.get('landing_branches')
    spans = earlier.get('landing_branches_pattern') or []
    if isinstance(spans, str):
        spans = [spans]
    if isinstance(branches, str) and branches and spans:
        def widen(rx):
            for span in sorted(spans, key=len, reverse=True):
                rx = rx.replace(span, f'(?:{branches})')
            return rx
        for key in ('if_matches', 'also_if_matches'):
            if key in pair or key not in earlier:
                continue
            val = earlier[key]
            merged[key] = ([widen(x) for x in val] if isinstance(val, list)
                           else widen(val) if isinstance(val, str) else val)
    adds = pair.get('adds_if_matches')
    if adds:
        base = merged.get('also_if_matches') or []
        base = [base] if isinstance(base, str) else list(base)
        merged['also_if_matches'] = base + ([adds] if isinstance(adds, str) else list(adds))
    return merged


def inherit_requirement(earlier, r):
    """-> `r` merged over the `earlier` requirement it replaces with
    "inherits": true: every key of `earlier` that `r` does not set, and each
    require_in_fence_paired_with pair merged with the earlier pair at the
    same position (_inherit_pair), and each requirement whose value is a
    mapping in both merged key by key.

    THE MAPPING MERGE (2026-10-31). A set that adds one trigger to a
    universal requirement -- the ladder's "step 1 of 5, Consider" line for
    require_finished_plan_asks_to_act -- would otherwise restate every key
    of it, the copy-and-drift _inherit_pair exists to end; and the trigger
    could not stay in universal, which a person who does not bring the
    ladder reads (precedent_check's set-words-stay-in-their-set)."""
    merged = {**earlier, **r}
    for k, v in r.items():
        if (k.startswith('require_') and isinstance(v, dict)
                and isinstance(earlier.get(k), dict)):
            merged[k] = {**earlier[k], **v}
    key = 'require_in_fence_paired_with'
    if isinstance(earlier.get(key), list) and isinstance(r.get(key), list):
        merged[key] = [
            _inherit_pair(earlier[key][i] if i < len(earlier[key]) else {}, pair)
            for i, pair in enumerate(r[key])]
    return merged


def inherited_from(repo, rid):
    """-> the requirement with id `rid` that `repo`'s own requirement of that
    id replaces: the last one declared by a source weaker than `repo` itself,
    or None when no such source declares one or none can be read.

    A set's requirement that says "inherits": true is only whole merged over
    this one, so a check that tests the set's requirement by its examples
    needs it too (2026-10-29: the ladder set's landing pair, trimmed to what
    it adds, let its own refused example through when tested alone)."""
    try:
        import precedent_resolve as pr
        root = pathlib.Path(repo).resolve()
        sources = _with_own_set(pr, repo, pr.load_config(repo))
    except Exception:                                       # noqa: BLE001
        return None
    found = None
    for s in sources:
        if pr._same_repository(s['path'], root):
            break
        try:
            d = json.loads((pathlib.Path(s['path']) / CONFIG_NAME).read_text(
                encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for item in (d if isinstance(d, list) else [d]):
            if isinstance(item, dict) and item.get('id') == rid:
                found = item
    return found


def _settle(reqs, repo):
    """Two generic keys a requirement may carry (spec/LADDER_OPT_IN_PLAN.md
    D11, 2026-10-02):

    `id`: a later source -- the resolver's order is weakest first, so a
    shared or individual set comes after universal -- that declares the same
    id REPLACES the earlier requirement rather than adding a second one.
    That is how a set states the same rule in its own words (the ladder
    set's Boildown first bullet names the step; universal's names only the
    branch) without the person seeing two.

    `requires`: a list of capabilities (precedent_resolve.LADDER_CAPABILITY
    is the one named today). The requirement is in force only while every
    one is -- a person's own ladder rule goes quiet in a session started
    with PRECEDENT_NO_LADDERS, or once they stop bringing the set."""
    # The replacement takes the FIRST declaration's place in the list, so a
    # person reads their requirements in the order they always did.
    last, first = {}, {}
    for i, r in enumerate(reqs):
        rid = r.get('id')
        if isinstance(rid, str) and rid:
            last[rid] = r
            first.setdefault(rid, i)
    # `inherits` (2026-10-10): a replacing requirement that says
    # "inherits": true keeps every key of the one it replaces that it does
    # not set itself, and each require_in_fence_paired_with pair merges with
    # the earlier pair at the same position. The ladder set's landing rule
    # restated universal's exemptions word for word, and on 2026-10-10 one
    # exemption had to be added to both; now the set states only what
    # differs (its branches, the word it wants quoted). An engine older than
    # this replaces outright and lacks the inherited exemptions: stricter,
    # never looser.
    for rid, r in list(last.items()):
        earlier = next((x for x in reqs if x.get('id') == rid), None)
        if r.get('inherits') is True and earlier is not None and earlier is not r:
            last[rid] = inherit_requirement(earlier, r)
    kept = []
    for i, r in enumerate(reqs):
        rid = r.get('id')
        if isinstance(rid, str) and rid:
            if first[rid] == i:
                kept.append(last[rid])
            continue
        kept.append(r)
    needs = [r for r in kept if r.get('requires')]
    if needs:
        try:
            import precedent_ladder as pl
            ladder = pl.ladder_in_force(repo)
        except Exception:                                   # noqa: BLE001
            ladder = False
        have = {'ladder'} if ladder else set()
        kept = [r for r in kept
                if not r.get('requires')
                or set(r['requires']) <= have]
    return kept


def last_assistant_text(transcript, *, records=None):
    """The text of the most recent assistant message in a Claude Code JSONL
    transcript -- every text block of it, joined.

    Tool-use turns carry no text block at all, which is why this returns ''
    rather than raising: a turn that said nothing has no closing line to
    check, and blocking one would be a gate firing at a moment its practice
    never named."""
    try:
        if records is not None:
            lines = records
        else:
            lines = [json.loads(l) for l in
                     pathlib.Path(transcript).read_text(encoding='utf-8').splitlines() if l.strip()]
    except (OSError, json.JSONDecodeError):
        return None
    for d in reversed(lines):
        if d.get('type') != 'assistant':
            continue
        msg = d.get('message')
        if not isinstance(msg, dict):
            continue
        content = msg.get('content')
        if not isinstance(content, list):
            continue
        text = '\n'.join(b.get('text', '') for b in content
                         if isinstance(b, dict) and b.get('type') == 'text')
        if text.strip():
            return text
    return ''


def assistant_timeline(transcript, *, records=None):
    """-> [(context_tokens, text), ...] for every assistant message in the
    transcript, oldest first, or None if the transcript could not be read.

    `context_tokens` is how big the conversation was when that message was
    produced: the whole input the model was handed, which is
    `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`.
    Most of a long session is cache READS, so a size taken from
    `input_tokens` alone reads as ~2 tokens on a 150,000-token thread --
    measured here 2026-09-14, and the reason this sums all three.

    Transcript bytes were the obvious proxy and are a bad one: the JSONL
    repeats every system reminder on every line, so it grows with turn COUNT
    as much as with context. The usage record is the actual quantity, already
    on disk, written by the harness (practice: no-invented-specifics -- this
    is read, not estimated).
    """
    try:
        if records is not None:
            lines = records
        else:
            lines = [json.loads(l) for l in
                     pathlib.Path(transcript).read_text(encoding='utf-8').splitlines()
                     if l.strip()]
    except (OSError, json.JSONDecodeError):
        return None
    out = []
    for d in lines:
        if d.get('type') != 'assistant':
            continue
        msg = d.get('message')
        if not isinstance(msg, dict):
            continue
        u = msg.get('usage') or {}
        ctx = sum(int(u.get(k) or 0) for k in
                  ('input_tokens', 'cache_creation_input_tokens',
                   'cache_read_input_tokens'))
        content = msg.get('content')
        text = ''
        if isinstance(content, list):
            text = '\n'.join(b.get('text', '') for b in content
                             if isinstance(b, dict) and b.get('type') == 'text')
        out.append((ctx, text))
    return out


# What a background job's start and finish look like in the transcript.
# A Bash command started with run_in_background answers "Command running in
# background with ID: X"; when it ends, the harness wakes the session with a
# user row whose `origin.kind` is "task-notification" and whose text is a
# <task-notification> block carrying that id and a <status>. A Monitor's
# events arrive the same way but carry no <status>: an event is progress,
# never the end of anything.
_BG_STARTED_RE = re.compile(r'Command running in background with ID:\s*([A-Za-z0-9_-]+)')
# Where the harness says that job's output goes, on the same line.
_BG_OUTPUT_RE = re.compile(r'Output is being written to:\s*(\S+?)\.?(?:\s|$)')
# A helper launched with the Agent tool answers "Async agent launched
# successfully" and names its agentId; its end is a <task-notification>
# carrying that id as the task-id, the same as a command's.
_AGENT_STARTED_RE = re.compile(
    r'Async agent launched successfully.*?\bagentId:\s*([A-Za-z0-9_-]+)', re.S)
_NOTIFICATION_RE = re.compile(r'<task-notification>(.*?)</task-notification>', re.S)
_TAG_RE = r'<{0}>(.*?)</{0}>'
_STOPPED_TASK_RE = re.compile(r'\(task ([A-Za-z0-9_-]+)\)')
# A finished job counts as failed on a non-zero exit code; a progress event
# counts as one when its text names a failure. Over-matching here only lets
# the session speak, which is the safe direction.
_EXIT_FAILED_RE = re.compile(r'\bexit code [1-9]\d*', re.I)
_EVENT_FAILED_RE = re.compile(
    r'\bexit(?: code)?:? [1-9]\d*|\b(?:fail(?:ed|ure|s)?|error|traceback|killed|timed out)\b',
    re.I)


def _row_text(d):
    """Every piece of text in one transcript row, tool results included."""
    msg = d.get('message')
    content = msg.get('content') if isinstance(msg, dict) else None
    if isinstance(content, str):
        return content
    out = []
    for b in content if isinstance(content, list) else []:
        if not isinstance(b, dict):
            continue
        if isinstance(b.get('text'), str):
            out.append(b['text'])
        c = b.get('content')
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, list):
            out.extend(x.get('text', '') for x in c
                       if isinstance(x, dict) and isinstance(x.get('text'), str))
    return '\n'.join(out)


def _is_prompt_row(d):
    """A user row that starts a turn: not a tool result, not a meta row."""
    if d.get('type') != 'user' or d.get('isMeta'):
        return False
    msg = d.get('message')
    content = msg.get('content') if isinstance(msg, dict) else None
    if isinstance(content, list) and content and all(
            isinstance(b, dict) and b.get('type') == 'tool_result' for b in content):
        return False
    return True


def turn_text_count(transcript, *, records=None):
    """-> how many assistant rows with prose this turn has written so far
    (the rows after the last prompt row), or None when the transcript cannot
    be read or shows no prompt row to count from. previous_section() skips
    that many: a reply is never compared with any part of its own turn."""
    try:
        if records is not None:
            rows = records
        else:
            rows = [json.loads(l) for l in
                    pathlib.Path(transcript).read_text(encoding='utf-8').splitlines()
                    if l.strip()]
    except (OSError, json.JSONDecodeError):
        return None
    count = None
    for d in rows:
        if _is_prompt_row(d):
            count = 0
        elif count is None:
            continue
        elif d.get('type') == 'assistant':
            content = (d.get('message') or {}).get('content')
            if isinstance(content, list) and '\n'.join(
                    b.get('text', '') for b in content
                    if isinstance(b, dict) and b.get('type') == 'text').strip():
                count += 1
    return count


def turn_written_paths(transcript, *, records=None):
    """-> the file paths this turn created with the Write tool (the rows
    after the last prompt row), or [] when the transcript cannot be read.
    require_finished_plan_asks_to_act reads it: a plan file written this
    turn is a plan finished this turn. Write only, never Edit -- touching
    an existing document is not making a plan."""
    try:
        if records is not None:
            rows = records
        else:
            rows = [json.loads(l) for l in
                    pathlib.Path(transcript).read_text(encoding='utf-8').splitlines()
                    if l.strip()]
    except (OSError, json.JSONDecodeError):
        return []
    paths = None
    for d in rows:
        if _is_prompt_row(d):
            paths = []
        elif paths is None or d.get('type') != 'assistant':
            continue
        else:
            content = (d.get('message') or {}).get('content')
            for b in content if isinstance(content, list) else []:
                if (isinstance(b, dict) and b.get('type') == 'tool_use'
                        and b.get('name') == 'Write'):
                    p = (b.get('input') or {}).get('file_path')
                    if isinstance(p, str):
                        paths.append(p)
    return paths or []


def last_prompt_text(transcript, *, records=None):
    """-> the text of the prompt that started this turn (the last user row
    that is not a tool result or meta row), or '' when the transcript cannot
    be read. What the person sent, a message relayed from another session
    included -- which is how a reply knows where its paste block goes."""
    if records is not None:
        return next((_row_text(d) for d in reversed(records)
                     if isinstance(d, dict) and _is_prompt_row(d)), '')
    last = ''
    try:
        with open(transcript, encoding='utf-8') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict) and _is_prompt_row(d):
                    last = _row_text(d)
    except OSError:                              # practice: fail-gracefully
        return ''
    return last


# No background command outlives this: the harness stops one at two hours
# (its longest timeout, read 2026-12-22). A start older than that whose end
# never reached the transcript is a lost notice, not a running job -- a reply
# was told it owed one line because of jobs that had ended long before. A
# helper has no such limit; judging one done early only lets the session
# speak, the safe direction.
BG_MAX_AGE_HOURS = 2


def _started_too_long_ago(row, wake, hours):
    """True when `row` is stamped over `hours` before `wake`. False when
    either carries no readable time, or `hours` is None."""
    if hours is None:
        return False
    import datetime
    try:
        a, b = (datetime.datetime.fromisoformat(
            str(x['timestamp']).replace('Z', '+00:00')) for x in (row, wake))
        return (b - a).total_seconds() > hours * 3600
    except (KeyError, TypeError, ValueError):
        return False


def _output_is_gone(started_text):
    """True when the started line names an output file this machine does
    not have: the job ran in a container that has since been replaced (a
    worker restart, a resumed session), so it is not running here and its
    end will never be reported.

    WHY (2026-10-31, the 2026-10-30 very deep check's session). Its first
    full test run started at 01:19 UTC; the worker restarted in the first
    hour, the job died with the old container, and no notification ever
    came. The gate counted it as running for the rest of the day and
    refused about fifteen turns, over eight hours, for one waiting line.
    A started line with no output path is counted as before."""
    m = _BG_OUTPUT_RE.search(started_text)
    if not m:
        return False
    path = m.group(1)
    return path.startswith('/') and not os.path.exists(path)


def turn_wake(transcript, *, records=None, max_age_hours=BG_MAX_AGE_HOURS):
    """What started this turn, when a background job did -> dict, else None.

    None for a turn a person started, and for a transcript that cannot be
    read: only a turn the transcript plainly shows a job woke is judged here.
    Otherwise:

        {'quiet_owed': bool,   # nothing to say yet: say nothing
         'running':    [ids],  # background commands started, not yet ended
         'failed':     bool,   # this wake reports a failure
         'text':       str}    # the prose of THIS turn's reply

    Morgan, 2026-10-05 (strength: decided), after four Debuts run one after
    another reported themselves one at a time, each reply with its own
    Boildown: a reply to a job finishing gets no Boildown unless the job is
    done, and a batch reports once -- when the whole batch is done or
    something fails.

    QUIET IS OWED when the wake is progress only (a Monitor event, which has
    no <status>), or when a job finished while another background command
    from this session is still running -- unless this wake reports a
    failure, which is always worth saying at once.

    `text` is read from the assistant rows AFTER the wake, never the last
    assistant text in the file: a turn that said nothing must not be judged
    by the previous turn's words.

    What marks a job as started: a Bash command's own "running in
    background" line, and a helper's "Async agent launched successfully"
    with its agentId (2026-10-31: four helpers running and no shell job,
    and a "(Waiting on four helpers.)" line was refused for want of a
    Boildown). A command whose output file this machine does not have is
    not counted: it died with an earlier container (`_output_is_gone`).
    A job launched any other way is not counted as running, so its batch
    is judged done early -- the session may then speak, which is the old
    behavior, never a wrong refusal.
    """
    try:
        if records is not None:
            rows = records
        else:
            rows = [json.loads(l) for l in
                    pathlib.Path(transcript).read_text(encoding='utf-8').splitlines()
                    if l.strip()]
    except (OSError, json.JSONDecodeError):
        return None
    wake_at = None
    for i, d in enumerate(rows):
        if _is_prompt_row(d):
            wake_at = i
    if wake_at is None:
        return None
    wake = rows[wake_at]
    wake_text = _row_text(wake)
    origin = wake.get('origin') if isinstance(wake.get('origin'), dict) else {}
    # ANY TURN NOBODY TYPED (2026-12-10, Alex: a conversation thread's own
    # timer woke it about every half hour and each wake was refused for a
    # closing section the person never asked for). The harness marks a
    # prompt it sent rather than a person typed -- a scheduled task firing,
    # another session's message, a job's notification -- with
    # `textNotTyped` or `promptSource: "system"`; the same marks
    # precedent_role._sent_by_a_session reads. practice: the-boildown
    if not (origin.get('kind') == 'task-notification'
            or wake.get('textNotTyped') is True
            or wake.get('promptSource') == 'system'
            or wake_text.lstrip().startswith('<task-notification>')):
        return None

    def tag(name, block):
        m = re.search(_TAG_RE.format(name), block, re.S)
        return m.group(1).strip() if m else None

    # Read only where the harness itself writes: a tool result that OPENS
    # with the started line, and a notification delivered as a turn's prompt,
    # as an `attachment` (one that ended mid-turn), or as a `queue-operation`.
    # Never any other tool output -- a command that prints a transcript would
    # otherwise start and end jobs that are not this session's.
    started, ended = [], set()
    for d in rows[:wake_at + 1]:
        notices = []
        if d.get('type') == 'user':
            content = (d.get('message') or {}).get('content')
            for b in content if isinstance(content, list) else []:
                if isinstance(b, dict) and b.get('type') == 'tool_result':
                    c = b.get('content')
                    c = c if isinstance(c, str) else '\n'.join(
                        x.get('text', '') for x in (c or [])
                        if isinstance(x, dict) and isinstance(x.get('text'), str))
                    if _started_too_long_ago(d, wake, max_age_hours):
                        continue
                    m = _BG_STARTED_RE.match(c.lstrip())
                    if m and m.group(1) not in started \
                            and not _output_is_gone(c):
                        started.append(m.group(1))
                    m = _AGENT_STARTED_RE.match(c.lstrip())
                    if m and m.group(1) not in started:
                        started.append(m.group(1))
            if _is_prompt_row(d):
                notices.append(_row_text(d))
        elif d.get('type') == 'attachment':
            a = d.get('attachment')
            if isinstance(a, dict) and isinstance(a.get('prompt'), str):
                notices.append(a['prompt'])
        elif d.get('type') == 'queue-operation' and isinstance(d.get('content'), str):
            notices.append(d['content'])
        for t in notices:
            for block in _NOTIFICATION_RE.findall(t):
                if not tag('status', block):
                    continue
                if tag('task-id', block):
                    ended.add(tag('task-id', block))
                else:
                    # A container restart's notice carries a status and no
                    # task-id: it names each job it stopped as "(task <id>)"
                    # in its summary (2026-10-31: b56bp2nvb, killed by a
                    # restart, was held "still running" for the rest of the
                    # session, its old output file still on disk).
                    ended.update(_STOPPED_TASK_RE.findall(tag('summary', block) or ''))
    running = [i for i in started if i not in ended]

    blocks = _NOTIFICATION_RE.findall(wake_text)
    failed, progress_only = False, bool(blocks)
    for block in blocks:
        status = tag('status', block)
        if status:
            progress_only = False
            if status.lower() != 'completed' or _EXIT_FAILED_RE.search(
                    tag('summary', block) or ''):
                failed = True
        elif _EVENT_FAILED_RE.search(tag('event', block) or ''):
            failed = True

    text = '\n'.join(
        b.get('text', '') for d in rows[wake_at + 1:] if d.get('type') == 'assistant'
        for b in ((d.get('message') or {}).get('content') or [])
        if isinstance(b, dict) and b.get('type') == 'text')
    return {'quiet_owed': not failed and (progress_only or bool(running)),
            'running': running, 'failed': failed, 'text': text}


def offer_is_due(timeline, every, phrases):
    """Has the conversation grown by `every` tokens since one of `phrases`
    was last said? -> (bool, current_context_tokens, tokens_since).

    This is the whole of the size-aware channel, and what it deliberately
    does NOT do is decide anything about compacting. It decides only WHETHER
    THE OFFER IS OWED, which is the clause
    practices/session-spend-follows-the-task.md already carries: how full the
    context is picks which boundary you speak at, never whether the choice is
    yours. The person still answers it.

    Stateless on purpose -- the transcript is the state. The alternative was a
    counter file somewhere, which goes stale the moment a session is resumed
    in a fresh container (practice: upstream-fix).
    """
    # The BASELINE is where the session started, not zero. A session in this
    # repository opens at ≈97,000 tokens before anybody types anything --
    # measured 2026-09-14 -- so counting from zero would owe an offer within
    # two or three turns of every session, in a repo whose always-loaded files
    # happen to be large. Counting from the floor makes `every` mean what it
    # says: how much CONVERSATION has accumulated.
    # ctx_now is the LATEST context, never the high-water mark. A compaction
    # is exactly the event that makes those two differ -- the context drops and
    # the historical maximum does not -- so a `max()` here would go on demanding
    # the offer from a session that had just taken it, which is the one session
    # that owes nothing. Caught by reading this function's own diff before
    # committing it, not by a test.
    ctx_now = next((c for c, _ in reversed(timeline) if c), 0)
    ctx_at_last_offer = next((c for c, _ in timeline if c), 0)
    for ctx, text in timeline:
        if any(_norm(ph) in _norm(text) for ph in phrases):
            ctx_at_last_offer = max(ctx_at_last_offer, ctx)
    since = ctx_now - ctx_at_last_offer
    return since >= every, ctx_now, since


def _norm(s):
    # A typed apostrophe and a rendered one are the same sentence to the
    # reader and two different strings to `in`. Fold both, and case, before
    # matching -- a check that fails on "Don't" vs "Don’t" would block a
    # reply that followed the rule, which is the one failure a blocking gate
    # may never have.
    return s.replace('’', "'").replace('‘', "'").lower()


# Double-quoted spans only, never single -- a single quote or curly
# apostrophe is the same character English contractions use constantly
# ("Don't", "it's"), so treating it as a span delimiter would eat
# unpredictable stretches of ordinary prose. Double quotes carry no such
# collision, and this repo's own convention already uses them (never single
# quotes) to cite an exact phrase in running prose (this file's own
# docstring, reply_check.json's `why` fields, every *"..."* quote in the
# practice files). practice: the-boildown, cite-the-incident.
_DQUOTE_SPAN_RE = re.compile(r'"[^"]*"|“[^”]*”')


def _sentence_at(text, pos):
    """The sentence (or list item, or line) of `text` that holds `pos`."""
    start = max(text.rfind(c, 0, pos) for c in ('.', '!', '?', '\n')) + 1
    ends = [i for i in (text.find(c, pos) for c in ('.', '!', '?', '\n')) if i != -1]
    return text[start:min(ends) if ends else len(text)]


def _line_at(text, pos):
    """The line of `text` that holds `pos`."""
    start = text.rfind('\n', 0, pos) + 1
    end = text.find('\n', pos)
    return text[start:end if end != -1 else len(text)]


def _strip_quoted_spans(s):
    """Blank out every double-quoted span in `s`. A reply that CITES a
    phrase as a string -- describing a rule, quoting what a check refuses --
    is not ASSERTING that phrase, and require_no_contradiction's job is to
    catch the second, never the first. (2026-09-20: a reply explaining this
    very check quoted both trigger phrases and both contradiction patterns
    in the same paragraph, in single quotes -- which _norm() already folds
    to a bare apostrophe, so nothing distinguished them from the real
    thing, and the check refused the reply that had just shipped it. Fixed
    by stripping quoted citations before matching, and by this file's own
    convention -- double quotes, not single -- for citing these phrases
    from here on.)"""
    return _DQUOTE_SPAN_RE.sub(' ', s)



_CODE_SPAN_RE = re.compile(r'`[^`\n]*`')


def unexplained_gaps(text, gap, reason):
    """-> the lines of `text` that admit work left undone (`gap`) with no
    reason on the same line (`reason`). Fenced blocks, code spans and
    double-quoted spans are left out: a pasted prompt, a command or a
    quoted phrase is not the writer saying what they left.

    One function for both places the rule is read: a reply, through
    require_reason_on_gap_line, and a line added to an open item, through
    precedent_check's gap-names-its-reason (practice: todo-is-a-handoff:
    an item is queued only for a stated reason)."""
    out = []
    for line in _without_fenced_blocks(text).splitlines():
        bare = _strip_quoted_spans(_CODE_SPAN_RE.sub(' ', line))
        if re.search(gap, bare, re.I) and not re.search(reason, bare, re.I):
            out.append(line.strip())
    return out

# A markdown link's text may itself look like the thing require_no_bare_pattern
# is hunting for ("[PR #21](https://...)"), so the whole `[text](url)` span
# is blanked out, not just the URL -- otherwise the pattern would still match
# inside the display text of a link that already satisfies rule-links (a
# shared-set practice this repo's own catalogue does not carry, so this is
# named without the anchored `practice:` form -- see
# todo-2026-09-07-universal-code-cites-team-slug for why, in the fail-gracefully
# citations that were in exactly this spot until they were promoted).
#
# The destination never crosses a line break (`[^)\n]`, not `[^)]`): a URL
# holds no newline, and the looser class lets a stray "(" pair with a ")"
# lines further on and blank out everything between -- mentions included,
# which then pass as linked. Same shape as a consumer's link checker that
# reported a broken link across two todo rows, 2026-09-25.
_MD_LINK_RE = re.compile(r'\[[^\]]*\]\([^)\n]*\)')


def _strip_markdown_links(s):
    """Blank out every markdown link in `s`. What is left is prose that was
    never wrapped in a link at all -- exactly what require_no_bare_pattern
    tests its patterns against, since a mention already linked is not a bare
    one, whatever text the link displays."""
    return _MD_LINK_RE.sub(' ', s)


# A NAME THAT IS NOTHING HERE HAS NO PAGE (2026-10-30). A reply naming
# `MANIFEST.json` -- a consumer's file, which BestPractice does not have --
# was refused as an unlinked file, and the repair's fallback, "give its
# absolute path", had nothing to point at either. A name shaped like a file
# (it ends in an extension) that is no file in any repository this session
# holds -- working tree or landing branch -- and no branch there either is
# not a mention of anything a link could reach, so it is not counted.
# Anything that cannot be looked up is counted, the stricter way.
_FILE_SHAPED_RE = re.compile(r'^[^\s`]*[\w-]\.[A-Za-z0-9]{1,6}$')


def _session_names():
    """-> (paths, branches): every file path in the working tree and on the
    landing branches of each repository this session holds, and every
    branch name there, local or on origin; None when none could be read."""
    global _SESSION_NAMES
    if _SESSION_NAMES is not False:
        return _SESSION_NAMES
    _SESSION_NAMES = None
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_gate as _pg
        roots = _pg._session_roots(os.environ.get('CLAUDE_PROJECT_DIR') or '.')
    except Exception:                                         # noqa: BLE001
        return None

    def git(repo, *args):
        try:
            r = subprocess.run(['git', '-C', str(repo), *args],
                               capture_output=True, text=True, timeout=20)
        except Exception:                                     # noqa: BLE001
            return None
        return r.stdout.splitlines() if r.returncode == 0 else None

    paths, branches, read = set(), set(), False
    for repo in roots:
        try:
            landing = {'main', 'staging', json.loads(
                (pathlib.Path(repo) / 'precedent.json').read_text(
                    encoding='utf-8')).get('landing_branch')}
        except (OSError, ValueError, AttributeError):
            landing = {'main', 'staging'}
        files = git(repo, 'ls-files', '--cached', '--others', '--exclude-standard')
        refs = git(repo, 'for-each-ref', '--format=%(refname)',
                   'refs/heads', 'refs/remotes/origin')
        if files is None or refs is None:
            continue
        read = True
        paths.update(files)
        for ref in refs:
            name = re.sub(r'^refs/(?:heads|remotes/origin)/', '', ref)
            branches.add(name)
            if ref.startswith('refs/remotes/origin/') and name in landing:
                paths.update(git(repo, 'ls-tree', '-r', '--name-only', ref) or [])
    if read:
        _SESSION_NAMES = (paths, branches)
    return _SESSION_NAMES


_SESSION_NAMES = False


def _names_no_file_or_branch(name):
    """True for a file-shaped `name` that is no file (by its path or as the
    tail of one) and no branch in any repository this session holds."""
    if not _FILE_SHAPED_RE.match(name):
        return False
    found = _session_names()
    if found is None:
        return False
    paths, branches = found
    if name in branches or name in paths:
        return False
    tail = '/' + name
    return not any(p.endswith(tail) for p in paths)


def _linked_spans(s):
    """Every markdown link in `s`, text and destination, joined: a name
    found in here was linked somewhere in the reply, so a later bare
    mention of it is covered."""
    return '\n'.join(m.group(0) for m in _MD_LINK_RE.finditer(s))


# practices/the-boildown.md (practice: the-boildown) names one fixed template
# for a turn where nothing happened that is visible, or non-trivial, to the
# person -- "Unchanged since the last update: <what it's still waiting on>."
# -- and says that turn does not owe a fresh Boildown reworded from scratch.
# Widened 2026-09-20 (Morgan,
# direct instruction) from "a scheduled wakeup, a reminder firing, or a
# background-task notification" to any turn that shape fits, including one
# the stop hook itself forces -- a practice-candidate detector rechecking its
# own prior false positive is the incident that prompted the widening, and it
# produced two closing headings in a row with nothing between them but "still
# not a rule." The practice's own prose changed that day; this is the other
# half, so the gate matches what the practice now actually says.
#
# Matched at the START of the stripped reply, case-insensitively, allowing
# the phrase to open under light emphasis markup (`**Unchanged...**`) since a
# session bolding its own lead phrase is expected, not a different sentence.
# This is a literal, narrow match on the fixed template -- not a heuristic
# about length, tone, or how "trivial" a reply feels -- because a fuzzy
# trigger is a fuzzy exemption from a rule declared as blocking, and reads
# every reply as a candidate for skipping its own gate.
_TRIVIAL_CHECKIN_RE = re.compile(r'^[\s*_]*unchanged since the last update:', re.I)


# require_references_shown (Morgan, 2026-11-20, strength: decided: "how do
# we solve the general problem that you keep on referencing things that I
# have no idea what you're referencing since you don't put it there or link
# it"). A reply pointed at "Five new rule and process candidates from last
# night" and never listed the five. Everything a reply points at -- a
# counted set, a numbered item, a named question, something said earlier --
# is in the reply, or linked from the line that points at it.
# practice: show-what-you-point-at
_NUMBER_WORDS = ('two|three|four|five|six|seven|eight|nine|ten|eleven|twelve')
_WORD_TO_INT = {w: i for i, w in enumerate(_NUMBER_WORDS.split('|'), start=2)}
_LIST_ITEM_RE = re.compile(r'^(\s*)(?:[-*+]|\d{1,2}[.)])\s+\S')
_URL_RE = re.compile(r'https?://\S|\]\([^)\s]+\)')
_PLAIN_ADJECTIVES = frozenset(
    'full narrow actual right wrong hard harder easy key central obvious whole '
    'general broader wider deeper real underlying honest interesting important '
    'good better best simple fair legitimate natural same'.split())


def _reference_lines(text):
    """-> [(index, original line, matchable text)] for each prose line of
    `text`: fenced blocks and blockquotes left out, code spans and
    double-quoted citations blanked, link text kept and emphasis dropped."""
    out = []
    for i, line in enumerate(_without_fenced_blocks(text).split('\n')):
        if not line.strip() or line.lstrip().startswith('>'):
            continue
        s = _CODE_SPAN_RE.sub(' ', line)
        s = _strip_quoted_spans(s)
        s = re.sub(r'\[([^\]]*)\]\([^)\n]*\)', r'\1', s)
        out.append((i, line, _strip_markdown_emphasis(s)))
    return out


def _list_blocks(text):
    """-> [set of line indexes] -- each list of `text` (bullets or numbered
    items at one indent under one parent) and each table's body rows. A
    heading or an unindented paragraph line ends a list."""
    blocks, open_ = {}, []          # open_: stack of (indent, key)
    table, out = [], []
    for i, line in enumerate(_without_fenced_blocks(text).split('\n')):
        if line.strip().startswith('|'):
            if not re.match(r'^\s*\|[\s:|-]+\|?\s*$', line):
                table.append(i)
            continue
        if table:
            out.append(set(table[1:]))   # the first row is the header
            table = []
        if re.match(r'^#{1,6}\s', line):
            open_ = []
            continue
        m = _LIST_ITEM_RE.match(line)
        if not m:
            if line.strip() and not line.startswith((' ', '\t')):
                open_ = []
            continue
        ind = len(m.group(1).expandtabs())
        while open_ and open_[-1][0] > ind:
            open_.pop()
        if open_ and open_[-1][0] == ind:
            key = open_[-1][1]
        else:
            key = i
            open_.append((ind, key))
        blocks.setdefault(key, set()).add(i)
    if table:
        out.append(set(table[1:]))
    return out + list(blocks.values())


def _block_of(blocks, i):
    return next((b for b in blocks if i in b), set())


def _questions_outside(lines, i, words=(), after=None):
    """-> how many questions (sentences ending in "?") the reply's prose
    asks outside line `i` -- plus, given `after`, those on line `i` past
    that offset ("Ask three questions of it. Does it ...?") -- counting
    only those that contain one of `words` when given."""
    n = 0
    for j, _, s in lines:
        if j == i:
            if after is None:
                continue
            s = s[after:]
        for q in re.findall(r'[^.?!]*\?', s):
            if words and not any(re.search(r'\b' + re.escape(w), q, re.I)
                                 for w in words):
                continue
            n += 1
    return n


def unshown_references(text, spec):
    """-> [(line, what it points at, why it is not shown)] for each pointer
    in `text`'s prose that the reply neither shows nor links. See
    reply_check.json's `boildown-references-shown` for `spec`'s keys."""
    lines = _reference_lines(text)
    blocks = _list_blocks(text)
    found = []
    count_nouns = spec.get('count_nouns')
    numbered_nouns = spec.get('numbered_nouns')
    named = spec.get('named_nouns')
    thread_ptr = spec.get('thread_pointers')
    above_ptr = spec.get('in_reply_pointers')
    # A count is two to twelve, standing alone (never a piece of a date,
    # a version or a time: "2026-09-22 it also ..."), then up to four
    # modifiers that are not function words, then a PLURAL set noun:
    # "Five new rule and process candidates" -- never "the three private
    # practice sets", whose noun is "sets". Larger counts are statistics
    # ("81 findings"), not a set the reader is asked to look at.
    count_re = (re.compile(
        r'(?<![\w./:#$£€-])(?<!\bof )(' + _NUMBER_WORDS + r'|[2-9]|1[0-2])(?![\w./:%-])\s+'
        r'(?:(?!(?:for|of|in|a|an|the|to|from|with|on|at|by|is|are|was|were|it'
        r'|its|that|this|than|per|or)\b)[\w-]+\s+){0,4}?('
        + count_nouns + r')\b(?![\w-])', re.I) if count_nouns else None)
    num_re = (re.compile(
        r'\b(?i:(' + numbered_nouns + r'))\s+(?:#\s*|no\.\s*)?(\d{1,2}|[A-H])\b(?!\s*of\s+\d)')
        if numbered_nouns else None)
    named_re = (re.compile(
        r'\bthe\s+((?:[\w\'-]+\s+){0,3}?[\w\'-]+)\s+(?:' + named + r')\b(?!\s*[:?])', re.I)
        if named else None)
    generic = {'open', 'last', 'next', 'same', 'other', 'one', 'first', 'second',
               'third', 'earlier', 'previous', 'big', 'main', 'real', 'remaining',
               'outstanding', 'pending', 'old', 'new', 'only', 'final'}

    def linked(line):
        return bool(_URL_RE.search(line))

    def listed_inline(s, end, n):
        rest = s[end:]
        m = re.match(r'\s*(?:\([^)]*\)\s*)?(?:[:(]|\s[—–-]{1,2}\s)(.*)', rest)
        if not m:
            return False
        body = m.group(1)
        if n <= 1:
            return bool(body.strip())
        seps = len(re.findall(r'[,;]|\s(?:and|or)\s|\s\d[.)]\s', body))
        return seps >= n - 1

    def list_elsewhere(i, n, before=None):
        own = _block_of(blocks, i)
        for b in blocks:
            if i in b or b == own or len(b) < n:
                continue
            if before is True and min(b) > i:
                continue
            if before is False and max(b) < i:
                continue
            return True
        return False

    for i, line, s in lines:
        if linked(line):
            continue
        if count_re:
            for m in count_re.finditer(s):
                word = m.group(1).lower()
                n = _WORD_TO_INT.get(word) or int(word)
                # A NUMBER WITH A UNIT IS A MEASURE, NOT A SET (2026-12-09).
                # "6 points" is a score and "$0.26" a price; neither asks the
                # reader to look at six things. Written in digits, a noun the
                # source names in `unit_nouns` is read as a unit. "Three
                # points", in words, is still a set of arguments.
                if word.isdigit() and spec.get('unit_nouns') and re.fullmatch(
                        spec['unit_nouns'], m.group(2), re.I):
                    continue
                if listed_inline(s, m.end(), n):
                    continue
                # an enumeration in prose after it -- "(a) ... (b) ..."
                rest = s[m.end():] + '\n' + '\n'.join(
                    t for j, _, t in lines if j > i)
                if len(re.findall(r'\((?:[a-l]|[1-9]|i{1,3}|iv|vi{0,3})\)', rest)) >= n:
                    continue
                if re.match(r'questions?$', m.group(2), re.I) and \
                        _questions_outside(lines, i, after=m.end()) >= n:
                    continue
                if list_elsewhere(i, n):
                    continue
                found.append((s.strip(), m.group(0),
                              f'names {n} things and the reply lists no {n} of them'))
        if num_re:
            for m in num_re.finditer(s):
                ident = m.group(2)
                if listed_inline(s, m.end(), 1):
                    continue
                mark = re.compile(
                    r'^\s*(?:[-*+]\s+|#{1,6}\s+)?(?:(?i:' + numbered_nouns
                    + r')\s+)?#?' + re.escape(ident) + r'\s*(?:[.):—–-]|$)')
                if mark.match(s) or any(j != i and mark.match(t) for j, _, t in lines):
                    continue                 # this line is the item itself
                found.append((s.strip(), m.group(0),
                              'points at a numbered item the reply never shows'))
        if named_re:
            for m in named_re.finditer(s):
                if '?' in s[m.end():] or listed_inline(s, m.end(), 1):
                    continue
                head = m.group(1).split()
                # "the full question", "the reader's question": a kind of
                # question, not a pointer to one. A person's own question
                # ("Morgan's question") still points.
                if any(w.lower() in ('a', 'an', 'the', 'one') for w in head) or (
                        len(head) == 1 and head[0].lower() in _PLAIN_ADJECTIVES) or (
                        head[-1].lower().endswith(("'s", "’s")) and head[-1][:1].islower()):
                    continue
                words = [w for w in re.findall(r"[\w'-]+", m.group(1))
                         if len(w) >= 4 and w.lower() not in generic]
                if not words and m.group(1).lower() in (
                        'a', 'an', 'this', 'that', 'your', 'my', 'his', 'her'):
                    continue
                if _questions_outside(lines, i, words) >= 1:
                    continue
                found.append((s.strip(), m.group(0),
                              'names a question the reply never asks'))
        if thread_ptr:
            for m in re.finditer(thread_ptr, s, re.I):
                if listed_inline(s, m.end(), 1):
                    continue
                found.append((s.strip(), m.group(0),
                              'points back into the thread, with no link and '
                              'nothing shown'))
        if above_ptr:
            for m in re.finditer(above_ptr, s, re.I):
                below = 'below' in m.group(0).lower()
                if re.search(r'question', m.group(0), re.I):
                    ok = any(('?' in t) and ((j > i) if below else (j < i))
                             for j, _, t in lines)
                elif re.search(r'\b(?:items?|list|options?|candidates?|points?|reasons?)\b',
                               m.group(0), re.I):
                    # a named set above or below is a list there, never a
                    # sentence: "approve the items above" under one line of
                    # prose points into the thread
                    ok = list_elsewhere(i, 1, before=not below)
                else:
                    ok = list_elsewhere(i, 1, before=not below) or any(
                        ((j > i) if below else (j < i)) for j, _, t in lines
                        if not _LIST_ITEM_RE.match(t) and j not in _block_of(blocks, i)
                        and not re.match(r'^#{1,6}\s', t))
                if not ok:
                    found.append((s.strip(), m.group(0),
                                  'points ' + ('below' if below else 'above')
                                  + ' at something this reply does not hold'))
    return found


def _strip_markdown_emphasis(s):
    """`**The work**` reads as `The work` -- bold and code marks are
    formatting, not wording, so a pattern should never have to allow for
    them."""
    return re.sub(r'[*_`]', '', s)


def first_item_under_heading(text, pattern):
    """-> the text of the first non-blank line under the first markdown
    heading matching `pattern`, with its bullet marker removed, or '' when
    that line is not a bullet. None when no such heading exists, so the
    caller can leave that case to the heading check."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'^#{1,6}\s+(.*\S)', line)
        if not (m and re.search(pattern, m.group(1), re.I)):
            continue
        for nxt in lines[i + 1:]:
            if not nxt.strip():
                continue
            b = re.match(r'^\s*(?:[-*+]|\d+[.)])\s+(.*)', nxt)
            return b.group(1) if b else ''
        return ''
    return None


def item_units_under_heading(text, heading, item):
    """-> the bullet under the first heading matching `heading` whose text
    matches `item`, and each bullet nested under it, one string apiece with
    continuation lines joined on. None when no such heading exists; [] when
    the heading has no such bullet. Built for the-boildown's "Your next
    steps", whose asks are often sub-bullets of one head line: each ask is
    read on its own bullet, never borrowing words from a sibling."""
    lines, units, cur, base, inside, found = text.splitlines(), [], None, None, False, False
    for line in lines:
        if re.match(r'^#{1,6}\s+', line):
            if inside:
                break
            inside = bool(re.search(heading, line.lstrip('#').strip(), re.I))
            found = found or inside
            continue
        if not inside or not line.strip():
            continue
        b = re.match(r'^(\s*)(?:[-*+]|\d+[.)])\s+(.*)', line)
        if b:
            indent = len(b.group(1).expandtabs())
            if base is not None and indent <= base:
                break
            if base is None:
                if re.search(item, _strip_markdown_emphasis(b.group(2)), re.I):
                    base, cur = indent, b.group(2)
                continue
            units.append(cur)
            cur = b.group(2)
        elif cur is not None:
            cur += ' ' + line.strip()
    if cur is not None:
        units.append(cur)
    return units if found else None


def section_bullets(text, pattern):
    """-> the bullets under the first markdown heading matching `pattern`,
    each as one string (a bullet's continuation lines joined to it), up to
    the next heading; None when no such heading exists. A non-bullet line
    before the first bullet counts as an item of its own."""
    lines, out, cur, inside = text.splitlines(), [], None, False
    for line in lines:
        m = re.match(r'^#{1,6}\s+(.*\S)', line)
        if m:
            if inside:
                break
            inside = bool(re.search(pattern, m.group(1), re.I))
            continue
        if not inside or not line.strip():
            continue
        if re.match(r'^\s*(?:[-*+]|\d+[.)])\s+', line):
            if cur is not None:
                out.append(cur)
            cur = line.strip()
        elif cur is not None:
            cur += ' ' + line.strip()
        else:
            out.append(line.strip())
    if cur is not None:
        out.append(cur)
    return out if inside or out else None


def _item_words(s):
    """The words of one item, with link targets and formatting dropped: what
    it SAYS, for comparing two items that may be worded differently."""
    s = re.sub(r'\]\([^)]*\)', ']', s)
    s = re.sub(r'[*_`>#\[\]]', '', s).lower()
    return set(re.findall(r"[a-z0-9][a-z0-9'./-]*", s))


def _item_anchors(s):
    """The things an item names: link targets and backticked names --
    branches, files, commands. Two items naming different ones never say
    the same thing, however alike their other words are."""
    return (set(re.findall(r'\]\(([^)]*)\)', s))
            | set(re.findall(r'`([^`]+)`', s)))


def item_repeats(item, earlier, same_when_both_say=()):
    """Does `item` say again what one of `earlier` already said?

    Calibrated 2026-10-05 on a real session's twelve consecutive Boildowns,
    where the person counted three that repeated: it flags exactly the one
    whose every line was already said, and none of the others. Three ways an
    item repeats one before it --
      * the two share at least half their words (a light rewording);
      * nearly all of the shorter one's words are in the other (a shorter
        rewording of the same point), counted only from five words up;
      * both carry the same fixed verdict sentence (`same_when_both_say`,
        e.g. the archive line, whose reason changes words, not meaning) --
    and never when the two name different things (`_item_anchors`): a
    branch or a link that changed is a change."""
    wi, ai, li = _item_words(item), _item_anchors(item), _norm(item)
    for prev in earlier:
        lp = _norm(prev)
        if any(_norm(s) in li and _norm(s) in lp for s in same_when_both_say):
            return True
        wp, ap = _item_words(prev), _item_anchors(prev)
        if (ai or ap) and ai != ap:
            continue
        if len(wi & wp) / max(1, len(wi | wp)) >= 0.5:
            return True
        small = min(len(wi), len(wp))
        if small >= 5 and len(wi & wp) / small >= 0.8:
            return True
    return False


def previous_section(timeline, text, pattern, turn=None):
    """-> the bullets of the most recent EARLIER reply carrying a section
    under `pattern`, or None. `timeline` is assistant_timeline()'s output;
    the entries of this turn are skipped: the last `turn` entries with prose
    when the caller counted them (turn_text_count()), else every trailing
    entry that is part of `text`.

    WHY (2026-10-28). Only the last entry was skipped, and only when it
    equalled `text`. A turn a background job woke is judged by every text
    block of the turn joined (turn_wake), so a turn with a few short notes
    before its final message matched no entry, kept its own final message,
    and was refused for repeating its own Boildown."""
    if not timeline:
        return None
    entries = [t for _ctx, t in timeline if t and t.strip()]
    if turn:
        entries = entries[:max(0, len(entries) - turn)]
    else:
        while entries and entries[-1].strip() in text.strip():
            entries = entries[:-1]
    for t in reversed(entries):
        items = section_bullets(t, pattern)
        if items:
            return items
    return None


def _fenced_blocks(text, with_lead=False):
    """-> the text inside each ``` or ~~~ fenced block of `text`, in order.
    An unclosed fence runs to the end, as Markdown renders it. With
    `with_lead`, each is a (block, lead) pair, `lead` being the last
    non-blank line of prose above the fence -- where a reply says what the
    block is for ("Paste into: ...")."""
    blocks, cur, fence, lead, leads = [], None, None, '', []
    for line in text.split('\n'):
        m = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if cur is None:
            if m:
                cur, fence = [], m.group(1)
                leads.append(lead)
            elif line.strip():
                lead = line.strip()
            continue
        if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                and not line.strip()[len(m.group(1)):].strip():
            blocks.append('\n'.join(cur))
            cur, lead = None, ''
            continue
        cur.append(line)
    if cur is not None:
        blocks.append('\n'.join(cur))
    return list(zip(blocks, leads)) if with_lead else blocks


def _without_fenced_blocks(text):
    """`text` with every line inside a fenced block blanked, by the same
    reading of fences as _fenced_blocks: prose only, line count kept."""
    out, fence = [], None
    for line in text.split('\n'):
        m = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if fence is None:
            if m:
                fence = m.group(1)
                out.append('')
            else:
                out.append(line)
            continue
        if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                and not line.strip()[len(m.group(1)):].strip():
            fence = None
        out.append('')
    return '\n'.join(out)


# A clause that narrates: it opens with a session, tool, check or the like
# as its subject and a past-tense verb ("a tool told it to open a pull
# request to main", "the last session merged its PR into main"). The
# subject list holds no person and no "they": "Morgan said to merge into
# main" is a claim of the person's word, and the rule that uses this exists
# to make that claim quote the word itself.
_NARRATION_CLAUSE_RE = re.compile(
    r"^\W*(?:(?:and|but|so|then|later|earlier|meanwhile|situation)\W+)*"
    r"(?:(?:a|an|the|that|this|its|their|one|another|other|earlier|previous|"
    r"last|first|same|sending|vendoring|consuming|update|engine|reply|landing|"
    r"precedent)\s+){0,3}"
    r"(?:it|session|tool|agent|script|check|command|hook|gate|job|workflow|"
    r"bot|run|repository|repo|update|change|changes|commit|commits|branch|"
    r"fix|fixes|work|merge|(?:PR|pull\s+request)(?:\s*#?\d+)?)\s+"
    r"(?:(?:had|has|have|was|were|then|also|already|just|been|once)\s+)*"
    r"(?:told|asked|instructed|directed|prompted|said|landed|merged|pushed|"
    r"promoted|opened|prepared|made|built|tried|wanted|suggested|"
    r"recommended|proposed|reported|printed)\b", re.I)
# A narrated clause whose verb is a DONE THING, not a told one: "the update
# merged into staging" reports an event, while "a tool told it to open a PR
# to main" reports an order, which a reader may take up. Only the first is
# forgiven in a block that does not end at Act (2026-10-10).
_NARRATED_EVENT_RE = re.compile(
    r"\b(?:had|has|have|was|were|been)?\s*(?:landed|merged|pushed|promoted|"
    r"opened|built|made)\b", re.I)
_NARRATED_ORDER_RE = re.compile(
    r"\b(?:told|asked|instructed|directed|prompted|said|wanted|suggested|"
    r"recommended|proposed|tried)\b", re.I)
_SECOND_PERSON_RE = re.compile(r"\byou(?:r|rs|rself|'\w+)?\b", re.I)
# Clause boundaries: sentence and list punctuation, a line break, and the
# conjunctions an instruction tacked onto narration would start with ("the
# tool opened a PR, so merge it into main" is two clauses, judged apart).
#
# A full stop, colon, question or exclamation mark ends a clause only when
# whitespace or the end follows it (2026-10-08): `precedent_branches.py
# --promote --to main` and `HEAD:main` are one clause each, not two, so a
# negator before the command still reaches the verb inside it.
_CLAUSE_BOUNDARY_RE = re.compile(
    r"[,;\n]|[.:!?](?=\s|$)|\s(?:and|but|so|then)\s", re.I)


def _as_patterns(*vals):
    """-> every regex in `vals`, each a string, a list of strings, or None."""
    out = []
    for v in vals:
        if isinstance(v, str) and v:
            out.append(v)
        elif isinstance(v, (list, tuple)):
            out.extend(x for x in v if isinstance(x, str) and x)
    return out


def _first_trigger(patterns, s):
    """-> the earliest match of any of `patterns` in `s`, or None."""
    best = None
    for pat in patterns:
        m = re.search(pat, s, re.I | re.M)
        if m and (best is None or m.start() < best.start()):
            best = m
    return best


def _narrated_clauses(block, trigger, events_only=False):
    """-> `block` with every narrating clause that matches `trigger` (one
    regex or a list) on its own blanked to spaces, so what is left is what the block TELLS the
    receiving session.

    WHY (2026-10-08): the reply gate refused a paste block whose situation
    paragraph said a tool had told an earlier session to open a pull
    request to main. The block ended at the feature branch ("build it on
    your feature branch, push it there, and stop"), so it granted nothing;
    the trigger read a report of the past as an order. Judging clause by
    clause, and forgiving only a clause that both narrates and holds the
    whole trigger, keeps every instruction in reach: "Then merge it into
    main" in the same block is its own clause, narrates nothing, and still
    fails. Strict where unsure -- an unrecognized narration is refused and
    rewritten, never an instruction let through.

    `events_only` (2026-10-10): forgive only a clause reporting a done thing
    ("the update merged into staging"), never one reporting what somebody
    was told -- the reading for a block that does not end at Act."""
    out, start = list(block), 0
    bounds = [(m.start(), m.end()) for m in _CLAUSE_BOUNDARY_RE.finditer(block)]
    bounds.append((len(block), len(block)))
    for b_start, b_end in bounds:
        clause = block[start:b_start]
        if (clause.strip() and _NARRATION_CLAUSE_RE.match(clause)
                and not _SECOND_PERSON_RE.search(clause)
                and not (events_only and (_NARRATED_ORDER_RE.search(clause)
                                          or not _NARRATED_EVENT_RE.search(clause)))
                and _first_trigger(_as_patterns(trigger), clause)):
            out[start:b_start] = ' ' * (b_start - start)
        start = b_end
    return ''.join(out)


# How far a negator may sit from the landing verb and still govern it:
# up to this many words before it ("do not open a PR to main" is two), or
# the one word straight after it, as its object ("merge nothing into main").
_NEGATOR_WORDS_BEFORE = 3
_NEGATOR_WORDS_AFTER = 1


def _negated_clauses(block, triggers, negator):
    """-> `block` with every clause blanked whose every trigger match is
    governed by a negator, so what is left is what the block tells the
    receiving session to do.

    WHY (2026-10-08): the ladder set's landing rule skipped any LINE holding
    "no", "not", "never" or "without", so "Merge it into main, no questions
    asked" granted landing with nobody's word in the block. A line is the
    wrong unit, and so is the mere presence of a negator: in that sentence
    "no" governs "questions", not "merge". Morgan, the same day: "shouldn't
    it understand the intent behind commands not just the literal words?"
    (practice: read-for-intent).

    So the negator has to govern the verb, in the verb's own clause: one of
    the few words just before it, or its object just after it. A negator
    after the destination, in another clause, or further away is about
    something else. Strict where unsure: a clause is blanked only when EVERY
    trigger match in it is negated, a trigger that runs across a clause
    boundary is never blanked, and a sentence this cannot parse is refused
    and rewritten, never let through. Idioms that invert a negator ("don't
    hesitate to merge into main") belong in the negator regex's own
    lookahead, as data.

    `negator` is a regex, used in both places, or {"before": regex,
    "object": regex} to tell them apart."""
    if isinstance(negator, dict):
        before_re, object_re = negator.get('before'), negator.get('object')
    else:
        before_re = object_re = negator
    out, start = list(block), 0
    bounds = [(m.start(), m.end()) for m in _CLAUSE_BOUNDARY_RE.finditer(block)]
    bounds.append((len(block), len(block)))
    for b_start, b_end in bounds:
        clause = block[start:b_start]
        if clause.strip() and _clause_is_negated(clause, triggers,
                                                 before_re, object_re):
            out[start:b_start] = ' ' * (b_start - start)
        start = b_end
    return ''.join(out)


def _quoted_output_blanked(block, before_re):
    """-> `block` with every quoted span that `before_re` introduces blanked
    to spaces: a message a tool printed, quoted as it printed it ("it still
    prints "Merge the pull request into main""), is a quotation of output,
    not an instruction to the receiving session.

    WHY (2026-10-10): a root-issues prompt reporting that a tool's wait
    ended by printing a merge instruction was refused as granting landing.
    `before_re` is the rule's own data and must END the text just before the
    opening quote -- printing words only. "Said" is deliberately not one: a
    person's words quoted are the very thing this rule exists to check."""
    out = list(block)
    for m in re.finditer(r'["\u201c]([^"\u201d\n]{1,300})["\u201d]', block):
        if re.search(f'(?:{before_re})\\s*$', block[:m.start()], re.I):
            out[m.start():m.end()] = ' ' * (m.end() - m.start())
    return ''.join(out)


def _described_clauses(block, triggers, before_re):
    """-> `block` with every clause blanked in which each trigger match is
    the object of a preposition -- "fires on a pull request into main",
    "runs after a push to main" -- so what is left is what the block tells
    the receiving session to do.

    WHY (2026-10-10): a paste block asking for a workflow fix said the step
    "should run only on main itself, after a push, never a pull request.
    Today it also fires on a pull request into main". That names an event
    a workflow reacts to; it orders nothing, and the landing rule refused
    it. Past tense was already forgiven (_narrated_clauses); a present-tense
    description of a condition is the same kind of thing.

    `before_re` is the rule's own data: what must END the clause's text just
    before each match ("on a ", "after every "). The verb is what makes an
    order, so "Open a pull request into main" stays one -- "Open a" is no
    preposition -- and "Merge it after a push to main" too, because its
    match starts at "Merge". Strict where unsure: EVERY match in the clause
    must be described, and a match running across a clause boundary is
    never blanked."""
    out, start = list(block), 0
    bounds = [(m.start(), m.end()) for m in _CLAUSE_BOUNDARY_RE.finditer(block)]
    bounds.append((len(block), len(block)))
    for b_start, b_end in bounds:
        clause = block[start:b_start]
        matches = [m for pat in triggers
                   for m in re.finditer(pat, clause, re.I | re.M)]
        if clause.strip() and matches and all(
                re.search(f'(?:{before_re})$', clause[:m.start()], re.I)
                for m in matches):
            out[start:b_start] = ' ' * (b_start - start)
        start = b_end
    return ''.join(out)


def _clause_is_negated(clause, triggers, before_re, object_re):
    """-> True when `clause` holds a trigger match and a negator governs
    every one of them (see _negated_clauses)."""
    words = [(w.start(), w.end()) for w in re.finditer(r"\S+", clause)]
    befores = [n.span() for n in re.finditer(before_re, clause, re.I)] \
        if before_re else []
    objects = [n.start() for n in re.finditer(object_re, clause, re.I)] \
        if object_re else []
    seen = False
    for pat in triggers:
        for m in re.finditer(pat, clause, re.I | re.M):
            seen = True
            # The word the match starts in is the verb; the window runs
            # from a few words before it to the one word after it.
            verb = next((i for i, (a, b) in enumerate(words)
                         if a <= m.start() < b), None)
            if verb is None:
                return False
            lo = words[max(0, verb - _NEGATOR_WORDS_BEFORE)][0]
            hi_word = min(len(words) - 1, verb + _NEGATOR_WORDS_AFTER)
            after = words[verb + 1:hi_word + 1]
            # Overlap, not containment: "Do not open a PR" puts "not" in
            # the window and "Do not" starts one word before it.
            if any(a < m.start() and b > lo for a, b in befores):
                continue
            if any(a <= n < b and n < m.end() for n in objects
                   for a, b in after):
                continue
            return False
    return seen


def is_trivial_checkin(text):
    """True when `text` opens with the fixed one-line check-in template
    practices/the-boildown.md names for a turn with nothing visible or
    non-trivial to report. Such a turn is exempt from every requirement
    below, the same way an empty reply already is -- it is not a shorter
    Boildown, it is the documented substitute for one."""
    return bool(_TRIVIAL_CHECKIN_RE.match(text.strip()))


# Every key a requirement entry may carry: the predicates this engine can
# evaluate, plus the metadata that describes one. Anything else is a
# requirement THIS engine does not understand -- see _unknown_predicates().
KNOWN_REQUIREMENT_KEYS = frozenset({
    # predicates
    'require_heading_matching',
    'require_first_item_under_heading',
    'require_one_of',
    'require_no_contradiction',
    'require_no_bare_pattern',
    'require_paired_with',
    'require_in_fence_paired_with',
    'require_container_safe_if_says',
    'require_landed_if_says',
    'require_plan_done_if_says',
    'require_first_item_leads_with_unlanded',
    'require_full_check_after_fast_main',
    'require_section_not_repeated',
    'require_quiet_while_background_runs',
    'require_prompt_block_header',
    'require_reason_on_gap_line',
    'require_ask_states_its_question',
    'require_references_shown',
    'require_finished_plan_asks_to_act',
    'require_hold_names_what_runs',
    'require_sections_in_order',
    'require_asks_in_section',
    'require_blocking_names_a_stop',
    # which sessions a requirement binds, by the role the opening prompt
    # declared (precedent_role.declared; 2026-12-09)
    'roles_exempt', 'roles_only',
    # printed by the reply gate before the reply, never evaluated here
    # (precedent_gate._note_from_tool, 2026-10-17)
    'note_from_tool',
    # conditions and metadata
    'id', 'requires',            # see _settle (2026-10-02)
    'inherits',                  # see _settle (2026-10-10); missing here
                                 # until 2026-10-11, so every turn was told
                                 # a rule this engine enforces was not
    'require_when_context_grew_tokens',
    'advisory',
    'practice',
    'why',
    'checks_practice_at',
    # one short sentence the reply gate prints first, at the start of a
    # turn, never evaluated here (precedent_gate._print_core, 2026-11-30)
    'core',
})


WAIT_LINE_MAX = 160


def _is_wait_line(text):
    """-> True for what a quiet wake may say: nothing, or one short line
    in parentheses naming the wait -- "(Waiting on the Debut.)"."""
    lines = [l.strip() for l in (text or '').strip().splitlines() if l.strip()]
    if not lines:
        return True
    # In parentheses, so a one-line REPORT ("Individual passed.") is still
    # a report and still refused: the wait line says what is awaited, never
    # what has happened.
    one = lines[0].rstrip('.')
    return (len(lines) == 1 and len(lines[0]) <= WAIT_LINE_MAX
            and one.startswith('(') and one.endswith(')'))


SHORT_NOTE_MAX_LINES = 3
SHORT_NOTE_MAX_CHARS = 400


def _has_heading(text):
    return any(re.match(r'^\s*#{1,6}\s+\S', l) for l in (text or '').splitlines())


def _is_short_note(text, limits=None):
    """-> True for the short answer a wake may get in place of a closing
    section: a few plain lines, no heading.

    Alex, 2026-11-24 (strength: decided, "yes to 1,2, and 4"): a turn that
    only answers a wake -- another session's message, a notification -- owes
    a line, not the full closing section. A project's coordinator had
    measured the section, and the refusals that demanded it, as the largest
    single piece of what its automatic checks printed.

    `limits` is the requirement's own `short_note` entry (max_lines,
    max_chars); the defaults above apply where it names none. A reply with
    a markdown heading is never a short note: it has started a section, and
    the section's own rules apply to it.
    """
    limits = limits if isinstance(limits, dict) else {}
    # AT ANY LENGTH (Alex, 2026-12-10, strength: decided: "Yes update
    # BestPractice"): a turn the person did not start owes no closing
    # section however long it runs. A thread woken by its own timer every
    # half hour wrote one piece of news per wake, and the full section on
    # each -- and the refusals demanding it -- were the noise he saw. The
    # full section is owed on the next turn the person starts, which
    # restates anything still waiting. A source that declares `any_length`
    # gets this; one that declares only line limits keeps them.
    if limits.get('any_length') is True:
        return bool((text or '').strip()) and not _has_heading(text)
    max_lines = limits.get('max_lines') or SHORT_NOTE_MAX_LINES
    max_chars = limits.get('max_chars') or SHORT_NOTE_MAX_CHARS
    body = (text or '').strip()
    lines = [l for l in body.splitlines() if l.strip()]
    if not lines or len(lines) > max_lines or len(body) > max_chars:
        return False
    return not any(re.match(r'^\s*#{1,6}\s+\S', l) for l in lines)


def _short_note_limits(reqs, wake):
    """-> the `short_note` limits in force for this turn, or None.

    In force only when something other than a person started the turn
    (`wake`), no quiet line is owed, and a source declares `short_note`
    under its require_quiet_while_background_runs entry. A turn a person
    started always owes the closing section, however short the reply.
    """
    if not wake or wake.get('quiet_owed'):
        return None
    for r in reqs:
        q = r.get('require_quiet_while_background_runs')
        if isinstance(q, dict) and isinstance(q.get('short_note'), dict):
            return q['short_note']
    return None


def _unknown_predicates(req):
    """-> sorted keys of `req` this engine has no branch for.

    WHY A REQUIREMENT NOBODY CAN EVALUATE MUST SAY SO. A practice source's
    reply_check.json is read LIVE from that source's own checkout, while the
    engine that evaluates it is VENDORED into the consuming repo -- two
    files that travel by completely different routes and go stale
    independently. So a source can declare a blocking requirement that the
    consumer's older engine has never heard of.

    Until 2026-09-21 that produced nothing at all: no violation, no warning,
    no trace. Measured against the requirement added that same day --
    current engine: 1 violation; an engine without the branch: 0 violations
    and silence. A set could sit for weeks believing a blocking rule was in
    force with nothing enforcing it, which is exactly the "reads as coverage
    and covers nothing" failure, in the one file whose whole job is refusing
    turns.

    Reported, never enforced. The reply is not what is wrong here -- the
    ENGINE is old -- and refusing somebody's turn over their vendored copy's
    age would punish the wrong thing at the wrong moment. The remedy is one
    command, and the message names it.

    Keys starting with `_` are skipped: declared_requirements() adds its own
    (`_source`), and a source is free to use the same convention for a
    comment, exactly as precedent.json does throughout.
    """
    return sorted(k for k in req
                  if not k.startswith('_') and k not in KNOWN_REQUIREMENT_KEYS)


def reqs_for_role(reqs, role):
    """-> the requirements that bind a session of `role` (None or '': no role
    declared). `roles_exempt` names roles a requirement does not bind;
    `roles_only` names the only roles it binds. Neither key: every role.

    A conversation thread that manages other threads replies in its own
    four-section pattern, so the closing section's requirements step aside
    for it and the pattern's own bind it alone (Alex, 2026-12-09, relayed by
    the two_am conversation thread: "Yes on your picks and the fixes to
    BestPractice"; practice: coordinator-setup). No role declared means the
    ordinary set, exactly as before."""
    role = (role or '').strip().lower()
    out = []
    for r in reqs:
        exempt = r.get('roles_exempt') or []
        only = r.get('roles_only') or []
        if role and role in exempt:
            continue
        if only and role not in only:
            continue
        out.append(r)
    return out


def violations(text, reqs, timeline=None, wake=None, prompt=None, turn=None,
               written=None, role=None):
    """-> list of records, one per unmet requirement:

        {'kind': 'heading' | 'first_item' | 'sentence' | 'contradiction'
                 | 'bare_pattern' | 'paired' | 'repeat' | 'quiet'
                 | 'unknown_predicate',
         'message': <human-readable>, 'advisory': bool}

    `advisory` mirrors the requirement's own `"advisory": true` declaration
    (default false). An unmet advisory requirement never refuses the turn;
    the session hears about it at the next turn's start instead
    (precedent_gate._print_advisories_missed, since 2026-10-19 -- before
    that, main() dropped it and nobody heard): `advisory` marks a recommendation the person can
    take or leave, not a shape the reply must have. (Morgan, 2026-09-17,
    on the-boildown's own compact/archive lines specifically: give the
    honest answer after actually reviewing which situation applies, "and
    note these aren't binding, it's just recommendations.")

    The KIND is the reason this returns records rather than the plain strings
    it used to. A reply that is missing the HEADING has to write the whole
    closing section; a reply that already carries the heading and is missing
    only a SENTENCE must add one line and nothing else. Told the same thing in
    both cases -- "output only the missing closing section(s)" -- sessions
    wrote the section again, and the person read two near-identical `## Next
    Steps` blocks. main() composes a different instruction per kind; nothing
    else reads this field. (practice: cite-the-incident -- the incident is in
    main().)

    `timeline` is assistant_timeline()'s output, needed only by a requirement
    that declares `require_when_context_grew_tokens`. Absent (the --text path,
    or an unreadable transcript), such a requirement is SKIPPED rather than
    enforced: a size condition nobody could evaluate must not block a reply
    (practice: fail-gracefully).
    """
    reqs = reqs_for_role(reqs, role)
    # require_quiet_while_background_runs: a turn a background job woke,
    # with the batch still running, owes NO reply at all -- and so none of
    # the requirements below, which all describe a reply that has something
    # to say (Morgan, 2026-10-05). turn_wake() decides; this only applies it.
    quiet_note = None
    if wake and wake.get('quiet_owed'):
        quiet = [r for r in reqs if r.get('require_quiet_while_background_runs')]
        if quiet:
            # ONE SHORT LINE IS QUIET ENOUGH (2026-10-06). An empty turn is
            # not something the harness accepts: it answers one with "Your
            # previous response had no visible output. Please continue", so
            # "say nothing" could not be obeyed as written and the session
            # had to break one instruction or the other (reported from a
            # consumer session the same day). A single line with no heading
            # -- "(Waiting on the Debut.)" -- is what a wake owes now.
            if _is_wait_line(text):
                return []
            r = quiet[0]
            q = r['require_quiet_while_background_runs']
            what = (f"background job(s) {', '.join(wake['running'])} are still "
                    f"running" if wake.get('running') else
                    "this wake is a progress event, not the end of a job")
            quiet_note = {'kind': 'quiet', 'advisory': bool(r.get('advisory')),
                          'message': (
                f"[{r.get('_source', '?')}] a background job woke this turn and "
                f"{what}, so this reply owed at most one short line, such as "
                f"\"(Waiting on <what>.)\": no status report, no Boildown. "
                f"Report once, when the last job ends or one fails."
                + (f" -- {q['why']}" if isinstance(q, dict) and q.get('why') else '')
                + (f" (practice: {r['practice']})" if r.get('practice') else ''))}
            # Refused, it is the only thing said. As a note it must not hide
            # a false archive line, so the rest is judged as a wake's note is.
            if not quiet_note['advisory']:
                return [quiet_note]
    # A SHORT NOTE ANSWERS A WAKE (2026-11-24). When something other than a
    # person started the turn and the reply is a few plain lines, the
    # closing HEADING is not owed -- and with no heading, nothing that
    # describes the section under it can fire. Everything else is still
    # judged: a short note that says "You can archive this session" over
    # unlanded work is refused exactly as a long one is.
    _short = _short_note_limits(reqs, wake)
    short_note = (_short is not None and _is_short_note(text, _short)) \
        or (quiet_note is not None and not _has_heading(text))
    out = [quiet_note] if quiet_note else []
    # A wake's note names unlanded work in one plain sentence (2026-12-10).
    # Advisory, never a refusal: the full section, with its unlanded count,
    # is owed on the next turn the person starts, and a refusal here would
    # put a second message on a screen the person did not ask to look at.
    # Only on a live turn (`turn` comes from the transcript), so a check
    # running examples asks git nothing.
    if short_note and turn is not None:
        _missing = [b for b in _unlanded_names()
                    if b not in text and b not in given_up_branches()]
        if _missing:
            out.append({'kind': 'wake_unlanded', 'advisory': True, 'message': (
                "this turn was not started by the person, so it owed no "
                "closing section, but it left work unlanded and did not "
                "name it: one plain sentence naming "
                + ', '.join(_missing[:6])
                + " was enough. The full section is owed on the next turn "
                  "the person starts (practice: the-boildown)")})
    headings = [re.sub(r'^#{1,6}\s+', '', l).strip()
                for l in text.splitlines() if re.match(r'^#{1,6}\s+\S', l)]
    for r in reqs:
        if short_note and r.get('require_heading_matching'):
            continue
        _unknown = _unknown_predicates(r)
        if _unknown:
            out.append({'kind': 'unknown_predicate', 'advisory': True,
                        'message': (
                            f"[{r.get('_source', '?')}] declares "
                            + ', '.join(sorted(_unknown))
                            + ", which THIS engine cannot evaluate -- so that "
                              "requirement is not being enforced here, and "
                              "until now said nothing. The source is read "
                              "live; the engine is vendored, so the two go "
                              "stale independently. Refresh the vendored "
                              "engine: python3 tools/precedent_vendor_engine.py "
                              "refresh <bestpractice-clone>"
                            + (f" (practice: {r['practice']})"
                               if r.get('practice') else ''))})
        every = r.get('require_when_context_grew_tokens')
        if every:
            phrases = r.get('require_one_of') or []
            if timeline is None or not phrases:
                continue
            due, ctx_now, since = offer_is_due(timeline, int(every), phrases)
            if not due:
                continue
            r = dict(r, _context_note=(
                f"this conversation is at ≈{ctx_now:,} tokens of context and "
                f"has grown ≈{since:,} since the last time this was said"))
        pat = r.get('require_heading_matching')
        # None when this requirement declares no heading at all, so the
        # sentence message below can tell "you already wrote the heading"
        # apart from "there is no heading in play here".
        heading_present = None
        if pat:
            heading_present = any(re.search(pat, h, re.I) for h in headings)
        advisory = bool(r.get('advisory'))
        if pat and not heading_present:
            out.append({'kind': 'heading', 'advisory': advisory, 'message': (
                f"[{r.get('_source', '?')}] this reply has no MARKDOWN HEADING "
                f"matching /{pat}/i. Bold text is not a heading -- the closing "
                f"list has to be a real `## ` heading, or it is exactly as "
                f"skimmable as the rest of the reply."
                + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
        # require_first_item_under_heading: the first bullet under a named
        # heading must match a pattern -- the-boildown's opening "The work of
        # this session is now on:" line (Morgan, 2026-09-29). A missing
        # heading is the heading check's to report, so this only looks when
        # the heading is there.
        first = r.get('require_first_item_under_heading')
        if first and first.get('heading') and first.get('matching'):
            item = first_item_under_heading(text, first['heading'])
            if item is not None and not re.search(
                    first['matching'], _strip_markdown_emphasis(item), re.I):
                out.append({'kind': 'first_item', 'advisory': advisory,
                            'message': (
                    f"[{r.get('_source', '?')}] the first bullet under the "
                    f"heading matching /{first['heading']}/i does not match "
                    f"/{first['matching']}/i"
                    + (f" -- {first['why']}" if first.get('why') else '')
                    + (f" (practice: {r['practice']})"
                       if r.get('practice') else ''))})
        # require_first_item_leads_with_unlanded (Morgan, 2026-10-19,
        # strength: decided: "Yes, make that change"). A first line that
        # opens on `staging` while some of the session's work is still on a
        # feature branch or in an open pull request reads as "it is all on
        # staging": a person had staging produced into main on exactly that
        # line, and four pull requests missed the move. The facts are
        # already here -- this session's own branches, and its current
        # branch's unlanded commits -- so the line is held to them: when
        # any work is not landed, a not-landed marker comes before the first
        # word naming a tier. A branch given up by name (**Branch
        # disposition:** BRANCH -- drop) is not counted.
        lead = r.get('require_first_item_leads_with_unlanded')
        if lead and lead.get('heading'):
            item = first_item_under_heading(text, lead['heading'])
            # NO SECTION AT ALL is a note since 2026-12-22, and the section
            # was where unlanded work got named: so a live reply without one
            # must still name it, anywhere, or work is lost in silence.
            unsaid = (item is None and turn is not None and not short_note
                      and any(q.get('require_heading_matching')
                              and q.get('advisory') for q in reqs))
            unlanded = _unlanded_names() if item is not None or unsaid else []
            unlanded = [b for b in unlanded
                        if not re.search(r'\*\*branch disposition:\*\*\s*`?'
                                         + re.escape(b) + r'`?\s*[—-]+\s*drop',
                                         text, re.I)]
            if unsaid:
                unlanded = [b for b in unlanded if b not in text]
                if unlanded:
                    out.append({'kind': 'unlanded_unnamed', 'advisory': advisory,
                                'repair': 'It left work off the landing branch '
                                'and did not say so. Output ONE plain line '
                                'naming the branch(es) below and that they are '
                                'not landed yet; nothing else.',
                                'message': (
                        f"[{r.get('_source', '?')}] this session's work on "
                        + ', '.join(unlanded[:6])
                        + ' is not landed, and the reply does not say so'
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
            elif unlanded:
                body = _strip_markdown_emphasis(item)
                body = body.split(':', 1)[1] if ':' in body else body
                marker = re.search(lead.get('not_landed_matching')
                                   or NOT_LANDED_MARKER, body, re.I)
                tier = re.search(lead.get('tier_matching') or TIER_WORD, body)
                if marker is None or (tier is not None and tier.start() < marker.start()):
                    out.append({'kind': 'first_item_unlanded', 'advisory': advisory,
                                'message': (
                        f"[{r.get('_source', '?')}] the first line of the "
                        f"Boildown "
                        + ("names a tier before saying what is not landed"
                           if marker is not None else
                           "does not say that some of this session's work "
                           "is not landed")
                        + f", and {len(unlanded)} branch(es) of it are not: "
                        + ', '.join(unlanded[:6])
                        + ('...' if len(unlanded) > 6 else '')
                        + ". Lead with what is not landed, with counts -- "
                        "\"4 of 5 changes NOT on the landing branch yet (open "
                        "pull requests); 1 is landed\" -- or give a branch "
                        "up by name: **Branch disposition:** BRANCH -- drop "
                        "(why)."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
        # require_section_not_repeated: a section whose every item says again
        # what the previous reply's same section said is noise the person
        # pays to read (Morgan, 2026-10-05: three Boildowns in a row, each
        # reworded, around one new fact). The short form the requirement
        # names -- one item -- is what such a section is instead. Needs the
        # timeline; skipped without one, like the size condition above.
        rep = r.get('require_section_not_repeated')
        if rep and rep.get('heading') and timeline is not None:
            cur = section_bullets(text, rep['heading'])
            prev = (previous_section(timeline, text, rep['heading'], turn)
                    if cur and len(cur) > 1 else None)
            rest = cur
            # Nor is a Your next steps bullet that asks for an answer: the
            # person may read only this reply, so a question their own work
            # still waits on is restated in every reply until it is answered
            # (Morgan, 2026-10-29: "I scrolled and scrolled and I can't find
            # it"). The session's own suggestion is not: it is asked once and
            # then left out, so this exemption never forces one to stay
            # (the-boildown, "A suggestion is asked once"; Morgan, 2026-11-12).
            # Without this the one-line form dropped the question, and the
            # sessions that obeyed it wrote "the voice pack question, as
            # before" -- a name for a question, not the question.
            if prev:
                asks = [a for q in reqs for a in [q.get('require_ask_states_its_question')]
                        if isinstance(a, dict) and a.get('item') and a.get('if_matches')]
                rest = [i for i in rest if not any(
                    re.search(a['item'], _strip_markdown_emphasis(i.lstrip('-*+ ')), re.I)
                    and re.search(a['if_matches'], i, re.I) for a in asks)]
            if prev and (len(rest) == len(cur) or len(rest) > 1) and all(
                    item_repeats(i, prev, rep.get('same_when_both_say') or ())
                    for i in rest):
                out.append({'kind': 'repeat', 'advisory': advisory, 'message': (
                    f"[{r.get('_source', '?')}] every line under the heading "
                    f"matching /{rep['heading']}/i says again what the previous "
                    f"reply's did. With nothing new in it, the whole section "
                    f"is one line"
                    + (f": {one_line_form(rep)}" if rep.get('one_line') else '')
                    + ("; while a question the person's own work waits on "
                       "is still open, add the Your next steps bullet "
                       "restating it in full (not a suggestion of yours "
                       "already asked once)"
                       if any(q.get('require_ask_states_its_question') for q in reqs)
                       else '')
                    + (f" -- {rep['why']}" if rep.get('why') else '')
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
        one_of = r.get('require_one_of') or []
        if one_of and not (short_note and advisory) and not any(_norm(o) in _norm(text) for o in one_of):
            out.append({'kind': 'sentence', 'advisory': advisory, 'message': (
                f"[{r.get('_source', '?')}] this reply says none of: "
                + '; '.join(f'"{o}"' for o in one_of)
                + ("." if advisory else
                   ". One of them has to be there, in those words -- an absent "
                   "line and a 'nothing is outstanding' line look identical on "
                   "the page and mean opposite things.")
                + (" Your reply ALREADY CARRIES the heading this belongs "
                   "under, so add the sentence as one more line there -- do "
                   "NOT write that section a second time."
                   if heading_present and not advisory else '')
                + (f" ({r['_context_note']})" if r.get('_context_note') else '')
                + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
        # require_no_contradiction does NOT try to judge whether a verdict
        # sentence is CORRECT -- the-boildown's own Install section already
        # tried that and gave up: "no regex distinguishes 'waiting on the
        # billing number you're pulling' from three bullets that happen to
        # precede the sentence." This is narrower and does not need to:
        # it only catches a reply asserting the fixed sentence AND, in the
        # same breath, a plain-language phrase that means the opposite --
        # "nothing blocking" beside "Don't archive this session", or a
        # still-open/waiting-on-you phrase beside "You can archive this
        # session". Both halves are never simultaneously true, whatever the
        # real state is, so this needs no judgment about which one is right
        # -- only that a reply is not allowed to assert both at once.
        # (2026-09-20: a reply said "no open work is blocking either way"
        # and closed with "Don't archive this session" -- exactly this
        # shape, caught by the person, not by any check. practice:
        # the-boildown, cite-the-incident.)
        #
        # Both patterns in reply_check.json's require_no_contradiction entry
        # exclude a trailing scope qualifier ("there", "on it/that/this",
        # "for it/that/this") via a negative lookahead -- same day, second
        # incident: "nothing left to do there", scoped to one closed PR
        # inside a Boildown bullet, is not asserting the opposite of a
        # correct "Don't archive this session" driven by a different, real
        # open item elsewhere in the same reply. Same family as the
        # double-quote citation exemption above: a phrase scoped away from
        # the whole session is not the assertion this check exists to catch.
        quoted_stripped = _strip_quoted_spans(text)
        for pair in (r.get('require_no_contradiction') or []):
            trigger, pat2 = pair.get('if_says'), pair.get('must_not_say_matching')
            if not trigger or not pat2:
                continue
            # `unless_sentence_matching`: a match whose own sentence is
            # about another session, window or repository is that one's
            # state, not this session's (2026-10-01: "your Planning
            # window says it's blocked on an upstream bug" refused a correct
            # "You can archive this session").
            elsewhere = pair.get('unless_sentence_matching')
            # `unless_line_matching`: the same, for the whole line a match
            # sits on (a due reminder's Boildown line, 2026-10-17).
            line_ok = pair.get('unless_line_matching')
            hit = None
            for m in re.finditer(pat2, quoted_stripped, re.I):
                if elsewhere and re.search(elsewhere,
                                           _sentence_at(quoted_stripped, m.start()),
                                           re.I):
                    continue
                if line_ok and re.search(line_ok, _line_at(quoted_stripped, m.start()),
                                         re.I):
                    continue
                hit = m
                break
            # `unless_reply_matching`: the whole reply carries the line
            # that settles the pair -- "Don't archive" beside "nothing for
            # you" is true when What's blocking names what is running, and
            # require_hold_names_what_runs judges that line (2026-10-30).
            settled = pair.get('unless_reply_matching')
            if settled and re.search(settled, quoted_stripped, re.I | re.M):
                hit = None
            if _norm(trigger) in _norm(quoted_stripped) and hit:
                out.append({'kind': 'contradiction', 'advisory': advisory, 'message': (
                    f"[{r.get('_source', '?')}] this reply says \"{trigger}\" and "
                    f"ALSO matches /{pat2}/i elsewhere in the same reply -- the two "
                    "cannot both be true. Re-check the actual state (a fresh "
                    "push/fetch or the real condition, not what an earlier line in "
                    "this same reply already claimed) and fix whichever one is wrong."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
        # require_no_bare_pattern closes the gap rule-links and branch-links
        # left mechanically unchecked: both say a mentioned destination gets
        # a link the first time it is named, and neither had any way to
        # catch a plain miss until this. (Named without the anchored
        # `practice:` form -- both live in a shared set this repo's own
        # catalogue does not carry; see the note beside _MD_LINK_RE above.)
        # Markdown links are stripped from the whole reply FIRST (a mention
        # already inside a link is not a bare one), then each declared
        # pattern is tested against what remains -- a match is a mention
        # that never appeared in a link anywhere in the reply.
        #
        # A mention linked once and named bare again later passes: the name
        # is looked for in every link's text and destination, and found
        # there it is covered (rule-links asks for the link on first use).
        # Until 2026-10-19 that second mention matched, which is why these
        # requirements were declared advisory -- and an advisory finding is
        # dropped unseen by main(), so a reply that linked nothing in the
        # Boildown passed with no one told (Morgan: "Don't we have practice
        # rules so when you mention files you always give links?").
        #
        # Fenced blocks are left out: a Markdown link does not render inside
        # one, so the check could only ever be met there by writing raw link
        # syntax into text meant for pasting. On 2026-10-20 a Root issues
        # prompt was refused for a PR number and session ids written plainly
        # for the session receiving it.
        link_stripped = _strip_markdown_links(_without_fenced_blocks(text))
        linked = _linked_spans(text)
        for entry in (r.get('require_no_bare_pattern') or []):
            pattern, pat_why = entry.get('pattern'), entry.get('why')
            if not pattern:
                continue
            names = []
            for m in re.finditer(pattern, link_stripped):
                name = m.group(0).strip('`')
                if name not in linked and name not in names \
                        and not _names_no_file_or_branch(name):
                    names.append(name)
            if names:
                shown = ', '.join(f'"{n}"' for n in names[:8]) \
                    + (f' and {len(names) - 8} more' if len(names) > 8 else '')
                # The repair rides on the pattern entry, not the requirement:
                # an engine older than this ignores a key inside an entry,
                # and refuses a requirement carrying a key it does not know.
                # So does `advisory` (2026-10-20): one pattern of a
                # requirement can be advice -- named at the next turn's
                # start, never refused -- while the rest still block (S.
                # Alexander Jacobson: a file name mentioned in passing is
                # not worth a refusal). An older engine blocks on it, the
                # stricter way.
                out.append({'kind': 'bare_pattern',
                            'advisory': advisory or entry.get('advisory') is True,
                            'repair': entry.get('repair'), 'message': (
                    f"[{r.get('_source', '?')}] this reply mentions "
                    f"{shown} without a markdown link"
                    + (f" -- {pat_why}" if pat_why else '') + "."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_reason_on_gap_line (2026-10-20, Morgan: "how do we prevent
        # this issue (you not fixing it it doing a todo) from happening
        # again?"). A session wrote "no harness case triggers it" and "Not
        # built." into a reply and an open item, with nothing blocking
        # either, and nothing read those lines. A line that admits work left
        # undone says on that line what stops it, or the work gets done.
        gaps = r.get('require_reason_on_gap_line')
        if isinstance(gaps, dict) and gaps.get('if_matches') and gaps.get('must_match_on_line'):
            lines = unexplained_gaps(text, gaps['if_matches'], gaps['must_match_on_line'])
            if lines:
                shown = '; '.join(f'"{l[:100]}"' for l in lines[:4])
                out.append({'kind': 'gap_without_reason', 'advisory': advisory,
                            'message': (
                    f"[{r.get('_source', '?')}] this reply says work is left "
                    f"undone with no reason on the same line: {shown}. Do it "
                    f"now, or say on that line what blocks it (blocked on, "
                    f"waiting for, needs someone's word, can't until)"
                    + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_ask_states_its_question (Morgan, 2026-10-29, strength:
        # decided: "you mentioned like 8 times I need to answer the
        # [voice repo] question but I scrolled and scrolled and I can't
        # find it ... how do we fix this?"). About eight replies running put
        # "yes or no on syncing the voice pack" and "the voice pack question"
        # under Your next steps, never saying what syncing would change. The
        # person may read only the latest reply, after hours away, so a bullet
        # that asks for an answer carries the question itself: what each
        # answer does and the session's pick, in that same bullet.
        ask = r.get('require_ask_states_its_question')
        if isinstance(ask, dict) and ask.get('heading') and (ask.get('item') or ask.get('every_bullet')) \
                and ask.get('if_matches'):
            # `every_bullet`: each bullet under the heading is an item of its
            # own -- a conversation thread's "## Waiting on you" (2026-12-09).
            units = ((section_bullets(text, ask['heading']) or []) if ask.get('every_bullet')
                     else item_units_under_heading(text, ask['heading'], ask['item']) or [])
            bare = []
            for u in units:
                plain = _strip_markdown_emphasis(
                    re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', u))
                if not re.search(ask['if_matches'], plain, re.I):
                    continue
                # `unless_matches`: a bullet that says there is nothing to
                # decide asks nothing, "decide" in it or not (2026-10-30:
                # "Nothing for you to decide right now" was refused).
                if ask.get('unless_matches') and re.search(
                        ask['unless_matches'], plain, re.I):
                    continue
                missing = [n for n, rx in (ask.get('must_also_match') or {}).items()
                           if not re.search(rx, plain, re.I)]
                if missing:
                    bare.append((plain, missing))
            if bare:
                shown = '; '.join(f'"{u[:120]}" (missing: {", ".join(m)})'
                                  for u, m in bare[:3])
                out.append({'kind': 'ask_without_question', 'advisory': advisory,
                            'message': (
                    f"[{r.get('_source', '?')}] a bullet under Waiting on you (or Your next steps) "
                    f"asks for an answer without stating the question: {shown}. "
                    f"Write it for someone who sees only this reply: what is "
                    f"being decided, what yes and no each do, and your pick, "
                    f"all in that bullet -- never \"the X question\" or "
                    f"\"yes or no on X\" alone"
                    + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_references_shown (Morgan, 2026-11-20, strength: decided):
        # a reply that points at a counted set, a numbered item, a named
        # question or something said earlier shows it or links it, on any
        # line of the reply, not only Your next steps. See
        # unshown_references(). practice: show-what-you-point-at
        refs = r.get('require_references_shown')
        if isinstance(refs, dict):
            hits = unshown_references(text, refs)
            if hits:
                shown = '; '.join(f'"{w}" in "{l[:110]}" ({why})'
                                  for l, w, why in hits[:3])
                out.append({'kind': 'reference_not_shown', 'advisory': advisory,
                            'message': (
                    f"[{r.get('_source', '?')}] this reply points at things it "
                    f"does not show: {shown}. Put each one in the reply, at "
                    f"least a line apiece, or link straight to it from that "
                    f"line -- never \"the five candidates\", \"question 2\", "
                    f"\"as above\" or \"the X question\" on their own"
                    + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_finished_plan_asks_to_act (Morgan, 2026-10-30, strength:
        # decided: "you made a plan ... nowhere did you suggest that we could
        # act on this plan ... if a session has just considered or made any
        # sort of plan, then upon the completion of the plan, it needs to ask
        # or tell me to see if I want to implement the plan"). A plan is
        # finished this turn when the turn wrote a plan file, when the
        # Boildown's first line says Consider and the reply speaks of a plan,
        # or when a **Plan:** line appears that the last reply's Boildown did
        # not carry. Then Your next steps asks "Do you want to act on this
        # plan?" -- whose stakes and pick require_ask_states_its_question
        # already demands -- or the Boildown tells him the session is acting
        # on it. practice: the-boildown
        fin = r.get('require_finished_plan_asks_to_act')
        if isinstance(fin, dict) and fin.get('heading') and fin.get('ask'):
            bullets = section_bullets(text, fin['heading']) or []
            why_fin = None
            if fin.get('plan_file_written'):
                hits = [w for w in (written or [])
                        if re.search(fin['plan_file_written'], w.replace('\\', '/'))]
                if hits:
                    why_fin = f"this turn wrote the plan file {hits[0]}"
            if not why_fin and fin.get('stage_line') and fin.get('plan_words') and bullets:
                if (re.search(fin['stage_line'], bullets[0], re.I)
                        and re.search(fin['plan_words'], _strip_quoted_spans(text), re.I)):
                    why_fin = "the Boildown says Consider and the reply makes a plan"
            if not why_fin and fin.get('plan_line'):
                plan_now = [b for b in bullets
                            if re.search(fin['plan_line'], _strip_markdown_emphasis(b), re.I)]
                if plan_now:
                    prev = previous_section(timeline, text, fin['heading'], turn) or []
                    if not any(re.search(fin['plan_line'], _strip_markdown_emphasis(b), re.I)
                               for b in prev):
                        why_fin = "a **Plan:** line appears that the last reply did not carry"
            if why_fin:
                units = (item_units_under_heading(text, fin['heading'], fin['item'])
                         or []) if fin.get('item') else bullets
                asked = any(re.search(fin['ask'], _strip_markdown_emphasis(u), re.I)
                            for u in units)
                told = bool(fin.get('tell')) and any(
                    re.search(fin['tell'], _strip_markdown_emphasis(b), re.I)
                    for b in bullets)
                if not (asked or told):
                    out.append({'kind': 'plan_without_ask', 'advisory': advisory,
                                'message': (
                        f"[{r.get('_source', '?')}] this reply finishes a plan "
                        f"({why_fin}) and never asks him to act on it. Under "
                        f"Your next steps, ask \"Do you want to act on this "
                        f"plan?\", with what acting does and your pick; or, "
                        f"when this session is already carrying it out, say "
                        f"\"I'm acting on this plan\" and what that is"
                        + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_hold_names_what_runs (Morgan, 2026-10-30, strength:
        # decided: "You tell me not to archive this session, but you also
        # tell me there's nothing for me to do. Are you doing anything? I
        # looked and there's no background task"). The session was waiting
        # on sessions it had spawned; the reason was only implied. When the
        # archive line holds the session and Your next steps gives him
        # nothing to do, the What's blocking line says what is running,
        # where (linked), and when this session acts next. practice:
        # the-boildown
        hold = r.get('require_hold_names_what_runs')
        if (isinstance(hold, dict) and hold.get('if_says') and hold.get('line')
                and _norm(hold['if_says']) in _norm(_strip_quoted_spans(text))):
            heading = hold.get('heading') or 'boildown'
            steps = item_units_under_heading(text, heading, hold.get('item')
                                             or r'^\W*(?:your next steps|waiting on you)\b') or []
            nothing = bool(steps) and re.search(
                hold.get('item_says_nothing') or r'\bnothing\b',
                _strip_markdown_emphasis(steps[0]), re.I) and len(steps) == 1
            if nothing:
                lines = [b for b in (section_bullets(text, heading) or [])
                         if re.search(hold['line'], _strip_markdown_emphasis(b), re.I)]
                plain = ' '.join(lines)
                missing = ([n for n, rx in (hold.get('must_also_match') or {}).items()
                            if not re.search(rx, plain, re.I)]
                           if lines else ['the line itself'])
                if missing:
                    out.append({'kind': 'hold_without_reason', 'advisory': advisory,
                                'message': (
                        f"[{r.get('_source', '?')}] this reply says "
                        f"\"{hold['if_says']}\" while Your next steps gives the "
                        f"person nothing to do, and its What's running (or What's blocking) line is "
                        f"missing: {', '.join(missing)}. Say, in plain words on "
                        f"that line, what is running, where (the session or job, "
                        f"linked), and when this session next acts (\"when X "
                        f"reports back, about HH:MM <city> time\") -- or, if "
                        f"nothing is, {_archive_or_unlanded_hint()}"
                        + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

            # ANY HOLD NAMES ITS BLOCKER (Morgan, 2026-10-31, strength:
            # decided: "you shouldn't tell me 'not to archive' if the only
            # that remains to do is to 'produce' something not urgent"). The
            # case above caught a hold with nothing for him to do; a hold
            # beside a go-ahead that could wait went through, because Your
            # next steps was not empty. So every "Don't archive" carries a
            # What's blocking line naming one of the closed list's
            # blockers (`blockers`, each a regex); a next step any session
            # can start later is not one. practice: the-boildown
            #
            # BLOCKER (6), AND NEVER STEER TO ARCHIVE WITH WORK UNLANDED
            # (Morgan, 2026-11-11, strength: decided: "*NO*. YOU KEEP MAKING
            # THIS MISTAKE. If you have done work on a branch and it is not
            # yet on staging, then I can *NOT* [archive] it because that
            # branch's work would be lost!!!!"). A session with two pushed
            # commits waiting on his Booked wrote "What's blocking: your
            # Booked"; the list had no entry for it, so this refused the hold
            # and its message offered "You can archive this session" as the
            # way out, and the one-line repair said exactly that. The list now
            # carries (6), this session's own work not yet on the landing
            # branch, and the message names the branches instead of offering
            # the archive line while any are unlanded
            # (_archive_or_unlanded_hint).
            blockers = hold.get('blockers') or {}
            if blockers and not nothing:
                lines = [b for b in (section_bullets(text, heading) or [])
                         if re.search(hold['line'], _strip_markdown_emphasis(b), re.I)]
                # The action the person owes (blocker 3) is said once, in
                # the Your next steps bullet that asks for it (item 2 never
                # repeats the person's items), so both are read.
                plain = ' '.join(_strip_markdown_emphasis(b) for b in lines + steps)
                if not any(re.search(rx, plain, re.I) for rx in blockers.values()):
                    out.append({'kind': 'hold_without_blocker', 'advisory': advisory,
                                'message': (
                        f"[{r.get('_source', '?')}] this reply says "
                        f"\"{hold['if_says']}\" and "
                        + ('has no line opening "What\'s blocking" naming a'
                           if not lines else 'its What\'s blocking line names no')
                        + f" blocker from the closed list: {'; '.join(blockers)}. "
                        f"A go-ahead for a next step any session can start later "
                        f"(a Produce, an Update Vendors, a rollout) is not one -- "
                        f"name the blocker on that line, or {_archive_or_unlanded_hint()}"
                        + (f" -- {r.get('why')}" if r.get('why') else '') + "."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_sections_in_order (Alex, 2026-12-09, relayed by the two_am
        # conversation thread; strength: assented). A conversation thread
        # that manages a coordinator, readers and renters printed 18 replies
        # between two of his messages about 70 minutes apart: commentary on
        # other threads' messages, asks buried in it, size lines reading
        # "unknown", running work labelled as blocking. Its reply is now a
        # fixed set of `## ` sections, in order; a required one is never
        # missing ("Nothing" when empty). practice: coordinator-setup
        sec = r.get('require_sections_in_order')
        if isinstance(sec, dict) and sec.get('sections') and not short_note:
            heads = [(i, re.sub(r'^#{1,6}\s+', '', l).strip())
                     for i, l in enumerate(text.splitlines())
                     if re.match(r'^#{1,6}\s+\S', l)]
            at, missing, order_bad, last = {}, [], [], -1
            for want in sec['sections']:
                hit = next((i for i, h in heads if re.search(want['matching'], h, re.I)), None)
                if hit is None:
                    if want.get('required'):
                        missing.append(want['name'])
                    continue
                if hit < last:
                    order_bad.append(want['name'])
                last = max(last, hit)
            if missing or order_bad:
                names = ', '.join(f'"## {w["name"]}"' for w in sec['sections'])
                what = (f"is missing {', '.join(missing)}" if missing else '') + (
                    ' and ' if missing and order_bad else '') + (
                    f"puts {', '.join(order_bad)} out of order" if order_bad else '')
                out.append({'kind': 'sections', 'advisory': advisory, 'message': (
                    f"[{r.get('_source', '?')}] this session declared role "
                    f"{sec.get('role', 'conversation')}, whose reply is {names}, in that "
                    f"order, and this one {what}. Write \"Nothing.\" under a required "
                    f"section that is empty"
                    + (f" -- {sec['why']}" if sec.get('why') else '')
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_asks_in_section (same request, every role). A question put
        # to the person ("Should I ...?", "Do you want ...?") outside the
        # closing section is refused: he read 18 replies and found no one
        # place that said what waited on him. Asking early in the WORK is
        # still the rule (answer-first-ask-before-long-work); the ask's place
        # in the REPLY is the section that collects them. Quoted lines,
        # quoted spans and fenced blocks are not asks; a short note to a wake
        # is short enough to find. practice: the-boildown
        asks = r.get('require_asks_in_section')
        if isinstance(asks, dict) and asks.get('ask') and asks.get('section') and not short_note:
            stray, fenced, inside = [], False, False
            for l in text.splitlines():
                if re.match(r'^\s*(```|~~~)', l):
                    fenced = not fenced
                    continue
                m = re.match(r'^#{1,6}\s+(.*\S)', l)
                if m and re.search(asks['section'], m.group(1), re.I):
                    inside = True
                if fenced or inside or re.match(r'^\s*>', l):
                    continue
                plain = _strip_quoted_spans(_strip_markdown_emphasis(l))
                if re.search(asks['ask'], plain, re.I):
                    stray.append(l.strip())
            if stray:
                out.append({'kind': 'ask_outside_section', 'advisory': advisory, 'message': (
                    f"[{r.get('_source', '?')}] this reply asks the person something "
                    f"outside the section that collects what waits on them: "
                    + '; '.join(f'"{x[:110]}"' for x in stray[:3])
                    + f". Move each ask under {asks.get('where', 'Your next steps')}, "
                      f"with what yes and no each do and your pick; the prose above "
                      f"says what happened and nothing it needs from them"
                    + (f" -- {asks['why']}" if asks.get('why') else '')
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_blocking_names_a_stop (same request, every role). "What's
        # blocking" means something is stopped. A line under it that only
        # names work running, with nothing stopped, refused or waiting on
        # the person, is a status line: it goes on "What's running".
        # practice: the-boildown
        stop = r.get('require_blocking_names_a_stop')
        if isinstance(stop, dict) and stop.get('line') and stop.get('running') and stop.get('stopped'):
            bad_lines = []
            for b in (section_bullets(text, stop.get('heading') or 'boildown') or []):
                plain = _strip_markdown_emphasis(b)
                if not re.search(stop['line'], plain, re.I):
                    continue
                if re.search(stop['running'], plain, re.I) and not re.search(
                        stop['stopped'], plain, re.I):
                    bad_lines.append(plain)
            if bad_lines:
                out.append({'kind': 'blocking_is_running', 'advisory': advisory, 'message': (
                    f"[{r.get('_source', '?')}] a \"What's blocking\" line names only "
                    f"work that is running, with nothing stopped: \"{bad_lines[0][:140]}\". "
                    f"Label it \"**What's running:**\" (what runs, where, linked, and "
                    f"when this session next acts); keep \"What's blocking\" for what "
                    f"is stopped: a refusal, an action the person owes, unlanded or "
                    f"unpushed work, a plan with steps left"
                    + (f" -- {stop['why']}" if stop.get('why') else '')
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_paired_with: when the reply contains X, it must also
        # contain Y. The mirror of require_no_contradiction -- that one
        # forbids a pairing, this one compels it.
        #
        # WHY IT EXISTS (Morgan, 2026-09-21, strength: decided, and the
        # capitals are his): "EVERY TIME YOU GIVE ME SOMETHING TO PASTE,
        # ALWAYS TELL ME IT GOES TO A SESSION ROOTED IN WHAT REPO AND WHAT
        # ATTACHED, OR WHAT EXISTING SESSION. YESTERDAY AND TODAY I ASKED
        # YOU 20 TIMES 'The text you gave me, what session is it for?'"
        #
        # fence-block-for-paste already made the FENCE mandatory, which is
        # why every one of those twenty blocks was correctly fenced and
        # none of them said where it went. A block of text with no
        # destination is not a handoff; it is homework, and the person has
        # to come back and ask before they can do anything with it.
        for pair in (r.get('require_paired_with') or []):
            trigger, needed = pair.get('if_matches'), pair.get('must_also_match')
            # `"refused": true` in place of must_also_match: the trigger alone
            # is refused -- a size line that says "unknown" (2026-12-09). An
            # older engine skips such a pair, the looser way, never blocks.
            if trigger and pair.get('refused') is True and not needed:
                if re.search(trigger, text, re.I | re.M):
                    out.append({'kind': 'paired', 'advisory': advisory,
                                'repair': pair.get('repair'), 'message': (
                        f"[{r.get('_source', '?')}] this reply matches /{trigger}/"
                        + (f" -- {pair.get('why')}" if pair.get('why') else '') + "."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
                continue
            if not (trigger and needed):
                continue
            if re.search(trigger, text, re.I | re.M) and not re.search(
                    needed, text, re.I | re.M):
                out.append({'kind': 'paired', 'advisory': advisory,
                            'repair': pair.get('repair'), 'message': (
                    f"[{r.get('_source', '?')}] this reply matches "
                    f"/{trigger}/ but nothing in it matches /{needed}/"
                    + (f" -- {pair.get('why')}" if pair.get('why') else '')
                    + "."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_in_fence_paired_with: require_paired_with, judged one
        # fenced block at a time. A rule about what a paste block may say to
        # another session must read the block, not the reply around it: the
        # reply's own prose says "lands on staging" all day, to the
        # person, and that is no instruction to anybody.
        #
        # WHY IT EXISTS (2026-10-01): two prompts a session wrote ended
        # "Land it on staging per this repo's conventions." The person had
        # not said Booked, so the block granted landing nobody gave, and
        # to the wrong branch. fence-block-for-paste passed both: it checks
        # that a block says where it goes, not what it authorizes.
        for pair in (r.get('require_in_fence_paired_with') or []):
            triggers = _as_patterns(pair.get('if_matches'),
                                    pair.get('also_if_matches'))
            needed = pair.get('must_also_match')
            if not (triggers and needed):
                continue
            stop = pair.get('narration_exempt_if_block_matches')
            negator = pair.get('negation_exempt_if_clause_negates')
            describer = pair.get('description_exempt_if_clause_preceded_by')
            quoter = pair.get('quoted_output_exempt_if_preceded_by')
            # NARRATION IS NEVER AN ORDER (2026-10-10, a consumer's root-
            # issues reply): "The update merged into staging as PR #47", in
            # a block's situation paragraph, was refused as granting landing
            # -- the narration exemption applied only to a block that also
            # said it stops at Act. A clause that narrates, in the past
            # tense, with a third-person subject and never "you", REPORTING A
            # DONE THING tells the receiving session nothing to do, whatever
            # else the block says, so a source may ask for that on every
            # block (`narration_exempt`: true). A report of what somebody was
            # TOLD ("a tool told it to open a PR to main") is still forgiven
            # only where the block ends at Act: a reader may take it up. An
            # instruction in the same block is its own clause, still judged.
            always = pair.get('narration_exempt') is True
            for block in _fenced_blocks(text):
                judged = _quoted_output_blanked(block, quoter) if quoter else block
                if stop and re.search(stop, judged, re.I | re.M):
                    judged = _narrated_clauses(judged, triggers)
                elif always:
                    judged = _narrated_clauses(judged, triggers, events_only=True)
                if negator:
                    judged = _negated_clauses(judged, triggers, negator)
                if describer:
                    judged = _described_clauses(judged, triggers, describer)
                m = _first_trigger(triggers, judged)
                # A tool's quoted output is no approval either (2026-10-20,
                # the ladder set's landing check): "push refused", quoted from
                # a refusal, granted landing to the order beside it. The
                # approval is searched for with that output blanked, as the
                # trigger is.
                granted = _quoted_output_blanked(block, quoter) if quoter else block
                if m and not re.search(needed, granted, re.I | re.M):
                    out.append({'kind': 'in_fence_paired', 'advisory': advisory,
                                'message': (
                        f"[{r.get('_source', '?')}] a fenced block says "
                        f"\"{m.group(0).strip()[:90]}\" but nothing in that "
                        f"block matches /{needed}/"
                        + (f" -- {pair.get('why')}" if pair.get('why') else '')
                        + "."
                        + (f" (practice: {r['practice']})" if r.get('practice') else ''))})
                    break

        # require_container_safe_if_says: the only predicate here that looks
        # at the DISK rather than at the reply. When the reply says one of
        # these phrases, tools/precedent_container_safe.py must agree that
        # nothing in this container would be lost if it went away.
        #
        # WHY A TEXT CHECKER GREW A STATE CHECK (Morgan, 2026-09-22,
        # strength: decided): "if changes are done locally but not pushed to
        # main or precedent-beta-v01 then never never recommend 'You can
        # archive this session' (unless the work is intended to be lost!)".
        # Every other archive-line mechanism here reads the reply against
        # itself -- require_no_contradiction catches a reply that says both
        # halves at once and, by its own docstring, deliberately does not
        # judge whether the verdict is CORRECT. That was the right line to
        # draw while the verdict needed a judgment no script could make.
        # This one does not: "would anything be lost" is a fact about a
        # filesystem, and a script reads it better than a session
        # remembering which of six checkouts it has pushed. On 2026-09-22 a
        # session said the archive line with six unpushed commits sitting in
        # a source clone it had never looked at, and nothing caught it.
        #
        # Blocking, not advisory, and that is the whole point: archiving
        # releases the container, so this is the one closing claim whose
        # cost cannot be undone by saying it again next turn.
        for phrase in (r.get('require_container_safe_if_says') or []):
            # Quoted spans stripped, same as require_no_contradiction above
            # and for the same reason: a reply QUOTING the sentence -- this
            # practice's own text, a message being discussed -- is not
            # asserting it.
            if _norm(phrase) not in _norm(quoted_stripped):
                continue
            verdict = _container_verdict()
            if verdict is None:
                continue
            ok, report = verdict
            # NO ESCAPE IN THE REPLY ANY MORE (2026-11-02). From 2026-09-23
            # a reply could give unsafe work up with a `**Checkout
            # disposition:** NAME -- discard (why)` line, read here. Morgan,
            # 2026-11-02 (strength: decided): "check that internally to make
            # sure the checkout disposition is great, but to NOT print it".
            # The verdict now lives in the scanner's own ledger
            # (precedent_container_safe.py --discard NAME --why ...), which
            # the scan reads before it answers; so `ok` is already true for
            # work given up there, and nothing in the reply can make it so.
            if not ok:
                out.append({'kind': 'container', 'advisory': False, 'message': (
                    f"[{r.get('_source', '?')}] this reply says "
                    f"\"{phrase}\" and this container is NOT safe to lose:"
                    f"\n{report}\n"
                    f"Push or merge what anyone would keep, delete your own "
                    f"throwaway files, and give up anything you have read "
                    f"and cannot push with `python3 tools/"
                    f"precedent_container_safe.py --discard NAME --why "
                    f"'...'` -- never a helper's output not yet filed -- "
                    f"before saying that sentence. None of it goes in the "
                    f"reply."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_landed_if_says: the archive guard of the five-stage ladder
        # (spec/FIVE_STAGES_AND_OUR_LANGUAGE_PLAN.md, step 7). Where
        # require_container_safe_if_says asks "would anything be LOST", this
        # asks "is anything still sitting on a feature branch" -- committed
        # and pushed, so safe, but not on the branch the repo lands work on,
        # which is where it gets forgotten. The reply gate has printed a NOT
        # YET LANDED line for that since 2026-09-21, and a finished branch
        # (claude/graduate-synonym, BestPractice) was stranded for days
        # anyway: a warning alone did not stop it. Declared per person --
        # only a source that names it enforces it (Morgan's individual set,
        # 2026-09-29: the ladder is optional for everyone, required for him).
        #
        # The escape is a named line per branch, same shape as the
        # checkout-disposition marker: `**Branch disposition:** BRANCH --
        # drop (reason)`. A session that never looked at the branch cannot
        # name it, so the escape is not a password.
        for phrase in (r.get('require_landed_if_says') or []):
            if _norm(phrase) not in _norm(quoted_stripped):
                continue
            # Every branch this session made that is on no base yet, not
            # only each repo's CURRENT branch (2026-11-11): a session that
            # pushed its branch and checked its base back out read as landed
            # here while the work sat on origin waiting for a Booked.
            stranded = _stranded_branches()
            seen = {b for _w, b in stranded}
            stranded += [(where, branch) for where, branch, _landing
                         in _own_unlanded_branches()
                         if branch not in seen]
            gone = given_up_branches()
            left = [(where, branch) for where, branch in stranded
                    if branch not in gone and not re.search(r'\*\*branch disposition:\*\*\s*`?'
                                     + re.escape(branch)
                                     + r'`?\s*[—-]+\s*drop', text, re.I)]
            if left:
                listing = '\n'.join(f'  {w}: {b}' for w, b in left)
                out.append({'kind': 'landed', 'advisory': False, 'message': (
                    f"[{r.get('_source', '?')}] this reply says "
                    f"\"{phrase}\" while work sits on a feature branch, not "
                    f"on the branch its repo lands work on:\n{listing}\n"
                    f"Being pushed is not being landed: archive the session "
                    f"and nobody lands it. Land it (Booked / Go update), or "
                    f"say \"Don't archive this session\" with a What's "
                    f"blocking line naming the branch and that it lands on "
                    f"Booked, or give each branch up by name: **Branch "
                    f"disposition:** BRANCH -- drop (why it is safe to drop)."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_plan_done_if_says (Morgan, 2026-10-19, strength: decided:
        # "if your session is following a multi-step plan. You cannot tell me
        # to archive it unless the plan is fully complete Or I explicitly
        # tell you that I am finishing the plan early"). A session following
        # a plan names it in its Boildown on a `**Plan:**` line with a link;
        # this reads that file's checklist and refuses the archive sentence
        # while a box in it is unticked. It sees only a plan the reply names
        # and that keeps its steps as `- [ ]` / `- [x]`: a plan named in
        # prose alone, or with no checklist, is the-boildown's prose rule
        # (blocker 5) and nothing here. The escape is the person's own word,
        # quoted on a `**Plan ended early:**` line.
        for phrase in (r.get('require_plan_done_if_says') or []):
            if _norm(phrase) not in _norm(quoted_stripped):
                continue
            if re.search(r'\*\*plan ended early:\*\*[^\S\n]*\S', text, re.I):
                continue
            # Handed on (Morgan, 2026-10-19, strength: decided): the plan
            # now lives in another session, confirmed running with it. The
            # line has to carry that session's link; whether it is running
            # is the session's to confirm with get_session before writing it.
            if re.search(r'\*\*plan handed to:\*\*[^\n]*claude\.ai/code/session_\w+',
                         text, re.I):
                continue
            for ref, left in _plans_with_steps_left(text):
                listing = '\n'.join(f'  - [ ] {step}' for step in left[:8])
                more = f'\n  ...and {len(left) - 8} more' if len(left) > 8 else ''
                out.append({'kind': 'plan', 'advisory': False, 'message': (
                    f"[{r.get('_source', '?')}] this reply says "
                    f"\"{phrase}\" while the plan it names ({ref}) still has "
                    f"{len(left)} step(s) not ticked:\n{listing}{more}\n"
                    f"Finish them, tick what is already done, or -- only if "
                    f"the person said they are finishing the plan early -- "
                    f"quote them on a **Plan ended early:** line, or -- once "
                    f"another session is confirmed running with it -- give its "
                    f"link on a **Plan handed to:** line."
                    + (f" (practice: {r['practice']})" if r.get('practice') else ''))})

        # require_prompt_block_header (Morgan, 2026-10-10, strength:
        # decided: "Every prompt you give me should have BOTH at the top: the
        # session sending it, and what session it is for ... and enforce
        # it"). A paste block that is a prompt for another session opens
        # with two lines: From (the session sending it, with its link) and
        # For (the session it goes to, with its link, or "a new session
        # rooted in" a repository). It replaced require_reply_block_names_
        # sender (2026-10-08), which asked for the destination only in a
        # reply to a relayed message, anywhere in the block, and recognized
        # the sender only as `From "..." (link)`, so a message opening
        # "Sent automatically by the session ..." passed it unread.
        rule = r.get('require_prompt_block_header')
        if rule:
            is_prompt = rule.get('prompt_block_if_matches') or '(?!)'
            # 2026-10-11: a block headed "From: <title> (<link>)" / "For: a
            # new BestPractice session" matched none of the shapes above, so
            # it was never judged at all. The reply's own "Paste into: <a
            # session>" above a block says it is a prompt whatever the block
            # opens with, so that counts too.
            led_by = rule.get('prompt_block_if_preceded_by') or '(?!)'
            from_re = rule.get('from_line') or '(?!)'
            for_re = rule.get('for_line') or '(?!)'
            outside = re.sub(r'(?ms)^\s{0,3}(`{3,}|~{3,}).*?^\s{0,3}\1\s*$',
                             '', text)
            sender = None
            if prompt:
                sm = re.search(rule.get('sender_in_prompt') or '(?!)', prompt,
                               re.I | re.M)
                sender = sm.group(1) if sm else None
            exempt = rule.get('exempt_if_reply_says')
            to_new = bool(exempt and re.search(exempt, outside, re.I))
            tail = (f" (practice: {r['practice']})" if r.get('practice') else '')

            def _refuse(why):
                out.append({'kind': 'prompt_header', 'advisory': advisory,
                            'message': f"[{r.get('_source', '?')}] {why}"
                            + (f" -- {rule.get('why')}" if rule.get('why') else '')
                            + '.' + tail})
            for block, lead in _fenced_blocks(text, with_lead=True):
                if not (re.search(is_prompt, block, re.I | re.M)
                        or re.search(led_by, lead, re.I)):
                    continue
                lines = [l.strip() for l in block.splitlines() if l.strip()]
                first = lines[0] if lines else ''
                second = lines[1] if len(lines) > 1 else ''
                if not re.search(from_re, first, re.I):
                    said = ("its first line names a sender but never says a "
                            "session wrote it rather than a person. "
                            if re.search(r'https://claude\.ai/code/session_\w+',
                                         first) else '')
                    _refuse("a paste block written for another session does "
                            "not open with the session sending it. "
                            + said[:1].upper() + said[1:] + "Make its "
                            "first line: \"Sent automatically by the session "
                            "<this session's title> (<id>) -- <link>. Nobody "
                            "typed this.\"")
                    continue
                if not re.search(for_re, second, re.I):
                    want = (f"\"For: the session <its name> -- {sender}.\""
                            if sender and not to_new else
                            "\"For: the session <its name> -- <its link>.\" or "
                            "\"For: a new session rooted in <owner/repo>.\"")
                    _refuse("a paste block written for another session does "
                            "not say, on its second line, which session it is "
                            f"for. Make its second line {want}")
                    continue
                if sender and not to_new and sender not in second:
                    _refuse("this turn's message came from another session "
                            f"({sender}), and the paste block answering it is "
                            "for some other destination. Its For line names "
                            "that session, with that link -- or the reply says "
                            "\"Open a new session\" and the For line says so")
                    continue
                named = re.search(r'https://claude\.ai/code/session_\w+', second)
                if named and named.group(0) not in outside:
                    _refuse("the paste block is for the session "
                            f"{named.group(0)}, and the reply does not say so "
                            "outside the block. Add one plain sentence: "
                            f"\"Paste this into <its name> -- {named.group(0)}.\"")

        # require_full_check_after_fast_main (Morgan, 2026-10-09: "I want to
        # make sure there's a full check *somewhere* on the push to main,
        # afterwards"). A fast move into main whose GitHub test does not run
        # owes the full local suite on main after its merge, unless one of
        # his exceptions applied (precedent_branches.full_check_after); the
        # turn does not end with it never started, or failed and unfixed.
        if r.get('require_full_check_after_fast_main'):
            for sha, state, detail in _full_check_owed():
                if state == 'failed':
                    msg = (f"main's full check after the fast move "
                           f"{sha[:12]} FAILED ({detail}). Fix main now, then "
                           f"run it again: python3 tools/precedent_branches.py "
                           f"--run-tests main")
                else:
                    msg = (f"the fast move {sha[:12]} is on main and its full "
                           f"check has not been started ({detail}). Start it "
                           f"before ending the turn, in the background: "
                           f"python3 tools/precedent_branches.py --run-tests main")
                out.append({'kind': 'full-check-after', 'advisory': False,
                            'message': f"[{r.get('_source', '?')}] {msg}"
                            + (f" (practice: {r['practice']})" if r.get('practice') else '')})

    return _one_line_wins(out, text, reqs)


# Findings that ask for one short line, and those that guard work.
ONE_LINE_KINDS = ('quiet', 'repeat')
GUARD_KINDS = ('container', 'landed', 'plan')


def _is_one_line_form(text, reqs):
    """-> True when the reply is a wait line, or its repeat-guarded section
    is the single unchanged line that requirement names."""
    if _is_wait_line(text):
        return True
    for r in reqs:
        rep = r.get('require_section_not_repeated') or {}
        if rep.get('heading'):
            items = section_bullets(text, rep['heading']) or []
            if len(items) == 1 and re.search(r'\bunchanged since the last update\b',
                                             items[0], re.I):
                return True
    return False


def _one_line_wins(out, text, reqs):
    """NO TWO REQUIREMENTS MAY CONTRADICT EACH OTHER IN ONE TURN (S. Alexander
    Jacobson, 2026-10-20). "Say only one line, nothing new" and "list every
    landed branch" cannot both be met: a repeated Boildown was refused, then
    its one-line form was refused for not listing branches. When the reply
    owes, or already is, the one-line form, only that and the findings that
    guard work stand; whatever else was owed is owed in the next full reply."""
    # A NOTE wins nothing: it asks for no second message, so it must not hide
    # a finding that refuses (2026-12-22).
    if not (any(b['kind'] in ONE_LINE_KINDS and not b.get('advisory') for b in out)
            or _is_one_line_form(text, reqs)):
        return out
    return [b for b in out if b['kind'] in ONE_LINE_KINDS + GUARD_KINDS]


def _full_check_owed(root=None):
    """precedent_branches.full_check_owed for this checkout, or [] when it
    cannot be imported: an engine too old to have it owes nothing."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_branches as pb
        top = root or (subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                                      capture_output=True, text=True).stdout.strip())
        return pb.full_check_owed(top) if top and hasattr(pb, 'full_check_owed') else []
    except Exception:                                       # noqa: BLE001
        return []


# A branch given up by name -- **Branch disposition:** BRANCH -- drop (why)
# -- is settled for the rest of the session, not just in the reply that says
# so. Kept per checkout in .git (S. Alexander
# Jacobson, 2026-10-20: a branch already given up kept being reported as
# unlanded, reply after reply).
BRANCHES_GIVEN_UP = 'precedent-branches-given-up.json'
_GIVEN_UP_RE = re.compile(r'\*\*branch disposition:\*\*\s*`?([^\s`*]+)`?\s*[—-]+\s*drop',
                          re.I)


def _given_up_file(root):
    """-> the per-checkout file in .git that keeps the branches given up by
    name, or None outside a git checkout."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_gate as _pg
        f = _pg._turn_start_file(root)
    except Exception:                                         # noqa: BLE001
        return None
    return f.with_name(BRANCHES_GIVEN_UP) if f else None


def given_up_branches(root=None):
    """-> the set of branch names this checkout's session has given up."""
    f = _given_up_file(root or os.environ.get('CLAUDE_PROJECT_DIR') or '.')
    try:
        return set(json.loads(f.read_text(encoding='utf-8'))) if f and f.is_file() else set()
    except Exception:                                         # noqa: BLE001
        return set()


def _record_given_up(text, root=None):
    """Keep every branch `text` gives up by name. Never raises."""
    try:
        root = root or os.environ.get('CLAUDE_PROJECT_DIR') or '.'
        new = set(_GIVEN_UP_RE.findall(text or ''))
        f = _given_up_file(root)
        if not new or not f:
            return
        f.write_text(
            json.dumps(sorted(given_up_branches(root) | new)), encoding='utf-8')
    except Exception:                                         # noqa: BLE001
        pass


def _is_landed(repo, ref, base):
    """True when every commit of `ref` is on origin/<base>, or, after a squash
    or rebase merge, every file it changed is identical there."""
    def git(*args):
        p = subprocess.run(['git', '-C', str(repo), *args],
                           capture_output=True, text=True, timeout=20)
        return p.stdout.strip() if p.returncode == 0 else None
    if git('rev-list', '--count', f'origin/{base}..{ref}') == '0':
        return True
    mb = git('merge-base', f'origin/{base}', ref)
    files = (git('diff', '--name-only', mb, ref) or '').split() if mb else []
    return bool(files) and subprocess.run(
        ['git', '-C', str(repo), 'diff', '--quiet', f'origin/{base}', ref, '--',
         *files], capture_output=True).returncode == 0


def _is_record_branch(name):
    """True for a branch that holds records and never lands -- an engine data
    branch, or one a shipped tool declares as its RECORD_BRANCH (the message
    board's coordination-messages among them). Never unlanded work: a
    conversation thread was refused wake after wake for the message board's
    branch (Alex, 2026-12-10). practice: the-boildown"""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_data_branches as _pdb
        return _pdb.is_record_branch(name)
    except Exception:                                         # noqa: BLE001
        return str(name or '').startswith('data-')


def _own_unlanded_branches(root=None, siblings=True):
    """-> [(repo, branch, landing)] for each branch on origin that this
    session made whose work is on none of its repository's bases yet -- an
    open pull request, a pushed feature branch -- with the branch it lands
    on. A Promote's copy into main is left out: it carries no work of its
    own, only staging's, which is already landed."""
    return [(repo, name, landing) for repo, name, base, landing
            in _own_branches(root, siblings)
            if not base and 'promote-to-main' not in name]


def _own_branches(root=None, siblings=True):
    """-> [(repo, branch, landed_base or None, landing_branch)] for each
    branch on origin that this session made: landed_base is the base its
    work is on -- the repository's landing branch, or main for a Promote's
    copy -- and None while it is on none of them.

    A branch is this session's when its name carries the session's tag (the
    last five characters of its ID, which precedent_branch_name.py puts in
    every name it builds, a Promote's copy included), or when one of the
    last few commits along its tip carries the session's trailer. Read from
    the clone's own refs, so it costs no network call; a branch it finds is
    confirmed on origin with one ls-remote per repository, and dropped when
    it is gone. [] with no session ID to look for.

    WHY. Written 2026-10-19 for the delete-link check (retired 2026-10-30);
    it stays because the first Boildown line names this session's branches
    not landed yet (_own_unlanded_branches)."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_gate as _pg
        import precedent_branch_name as _pbn
        import precedent_detect as _pd
        sid, tag = _pd.this_session_id(), _pbn.session_id_tail()
        root = root or os.environ.get('CLAUDE_PROJECT_DIR') or '.'
        repos = _pg._session_roots(root, siblings)
        pb = _pg._branches_module()
    except Exception:                                         # noqa: BLE001
        return []
    if not (sid or tag):
        return []

    def git(repo, *args, timeout=20):
        try:
            p = subprocess.run(['git', '-C', str(repo), *args],
                               capture_output=True, text=True, timeout=timeout)
        except Exception:                                     # noqa: BLE001
            return None
        return p.stdout.strip() if p.returncode == 0 else None

    found = []
    for repo in repos:
        try:
            # main first: a branch already there is named as merged into
            # main, a Promote's copy included, whose tip staging holds too.
            bases = ['main']
            if pb is not None:
                try:
                    bases.append(pb.landing_branch(repo)[0])
                except Exception:                             # noqa: BLE001
                    pass
            try:
                bases.append((json.loads((pathlib.Path(repo) / 'precedent.json')
                                         .read_text(encoding='utf-8'))
                              .get('base_branch') or '').strip())
            except Exception:                                 # noqa: BLE001
                pass
            bases = [b for i, b in enumerate(bases) if b and b not in bases[:i]]
            refs = (git(repo, 'for-each-ref', '--format=%(refname)',
                        'refs/remotes/origin') or '').split()
            cands = []
            for ref in refs:
                name = ref[len('refs/remotes/origin/'):]
                if (name in ('HEAD', 'main', 'staging', 'precedent-beta-v01')
                        or name in bases or name.startswith(('data-', 'precedent-'))
                        or _is_record_branch(name)):
                    continue
                mine = bool(tag) and tag in name.replace('/', '-').split('-')
                if not mine and sid:
                    mine = sid in (git(repo, 'log', '--format=%B', '--first-parent',
                                       '-n', '3', ref) or '')
                if mine:
                    cands.append((name, ref))
            if not cands:
                continue
            for b in bases:
                _pg._refresh_remote_branch(repo, b)
            live = git(repo, 'ls-remote', '--heads', 'origin', timeout=8)
            heads = ({l.split('refs/heads/', 1)[-1] for l in live.splitlines()}
                     if live is not None else None)
            landing = bases[1] if len(bases) > 1 else bases[0]
            for name, ref in cands:
                if heads is not None and name not in heads:
                    continue
                on = next((b for b in bases
                           if git(repo, 'rev-parse', '--verify', '-q',
                                  f'refs/remotes/origin/{b}')
                           and _is_landed(repo, ref, b)), None)
                found.append((str(pathlib.Path(repo).resolve()), name, on, landing))
        except Exception:                                     # noqa: BLE001
            continue
    return found



def _stranded_branches(root=None, siblings=True):
    """-> [(repo, branch)] for each repo in this session whose current
    branch carries committed work that is not on the branch it lands work
    on -- the NOT YET LANDED lines of precedent_gate._unlanded_work, parsed.

    [] when the gate cannot be imported or run: an engine too old to carry
    it blocks nothing, the same posture as _container_verdict. Only the
    not-landed lines count -- a staging batch waiting on a Promote has
    landed, and is never a reason to keep a session open."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_gate as _pg
        root = root or os.environ.get('CLAUDE_PROJECT_DIR') or '.'
        lines = _pg._unlanded_work(root, siblings=siblings)
    except Exception:                                         # noqa: BLE001
        return []
    found = []
    for line in lines:
        m = re.match(r"(?P<repo>.+?): \d+ commit\(s\) on '(?P<branch>[^']+)' "
                     r"that are NOT on", line)
        if m:
            found.append((m.group('repo'), m.group('branch')))
    return found


def _landing_word(root=None):
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_branches as _pb
        return _pb.landing_branch(root or os.environ.get('CLAUDE_PROJECT_DIR')
                                  or '.')[0]
    except Exception:                                         # noqa: BLE001
        return 'the landing branch'


TASKER_GO_AHEAD = 'once the session that tasked this one says to land it'


def _go_ahead_words(root=None, transcript=None):
    """The ladder's word for a person on it, plain words for everyone else
    (off the ladder, the engine says no ladder word).

    A SESSION NO PERSON HAS TYPED INTO WAITS ON ITS TASKER (2026-12-20,
    practice: report-up-the-chain). Workers ended "lands when you say
    Booked" because this line put those words in their mouths, and the app
    showed each one as waiting on the person, who asked three times in one
    day whether he had to answer. Until a person types into the session,
    the hold is named as its tasker's."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_role as _pr
        if _pr.typed_by_person(transcript or _pr.transcript_for()) is False:
            return TASKER_GO_AHEAD
    except Exception:                                         # noqa: BLE001
        pass
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_ladder as _pl
        return _pl.say('when you say Booked', 'once you give the go-ahead',
                       root or os.environ.get('CLAUDE_PROJECT_DIR') or '.')
    except Exception:                                         # noqa: BLE001
        return 'once you give the go-ahead'


def _archive_or_unlanded_hint(root=None):
    """-> the end of a refusal that would otherwise offer "You can archive
    this session" as the alternative: that offer, while nothing of this
    session's is off its landing branch; otherwise the branches, and the
    line that holds the session for them (blocker 6 of the-boildown).
    Never offers the archive line while work is unlanded (Morgan,
    2026-11-11, strength: decided -- see the blockers comment above)."""
    try:
        names = _unlanded_names(root)
    except Exception:                                         # noqa: BLE001
        names = []
    if not names:
        return 'say "You can archive this session"'
    shown = ', '.join(f"'{n}'" for n in names[:4]) + (
        ', ...' if len(names) > 4 else '')
    return (f"-- since this session's work on {shown} is NOT on its landing "
            f"branch yet, which IS a blocker, (6) -- keep \"Don't archive "
            f"this session\" and say so on the What's blocking line, e.g. "
            f"\"{names[0]} is not on {_landing_word(root)} yet; it lands "
            f"{_go_ahead_words(root)}\". Never \"You can archive this session\" while it is "
            f"unlanded: archiving leaves nobody to land it")


# What the first line must say first when work is not landed, and the word
# it must not say before that. A tier word is `staging` or `main` standing
# alone: inside a branch name (red-main-counts) it names no tier.
NOT_LANDED_MARKER = (r"\bnot\s+(?:yet\s+)?(?:landed|merged|pushed|on)\b|\bunlanded\b"
                     r"|\bunmerged\b|\bopen pull requests?\b|\bfeature branch(?:es)?\b"
                     r"|\bno branch yet\b")
TIER_WORD = r"(?<![\w/-])`?(?:staging|main)`?(?![\w/-])"


def one_line_form(rep, unlanded=None):
    """-> the one line a repeated section collapses to, or ''. While some of
    this session's work is not landed, the form that leads with it
    (`one_line_unlanded`, filled with the count and names): the plain form
    names no count, so require_first_item_leads_with_unlanded refused the
    very line the repeat refusal asked for (2026-10-20, both in one
    refusal)."""
    if unlanded is None:
        try:
            unlanded = _unlanded_names()
        except Exception:                                    # noqa: BLE001
            unlanded = []
    if unlanded and rep.get('one_line_unlanded'):
        return rep['one_line_unlanded'].format(
            n=len(unlanded), names=', '.join(unlanded[:6])
            + (', ...' if len(unlanded) > 6 else ''))
    return rep.get('one_line') or ''


def _unlanded_names(root=None, siblings=True):
    """-> the names of this session's branches whose work is not landed:
    its own branches on origin (_own_unlanded_branches) and each repo's
    current branch with commits not on its landing branch
    (_stranded_branches), once each."""
    names, gone = [], given_up_branches(root)
    for _repo, branch, *_rest in (_own_unlanded_branches(root, siblings)
                                  + _stranded_branches(root, siblings)):
        if branch not in names and branch not in gone:
            names.append(branch)
    return names


PLAN_LINE = re.compile(r'\*\*plan:\*\*(?P<rest>[^\n]*)', re.I)
UNTICKED = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+\[ \]\s*(?P<step>.*)$', re.M)
GITHUB_BLOB = re.compile(r'github\.com/[^/\s]+/(?P<repo>[^/\s]+)/(?:blob|tree)/'
                         r'[^/\s]+/(?P<path>[^)\s#>`]+)', re.I)


def _plan_file(ref, root=None):
    """-> the local file a `**Plan:**` line names, or None.

    A GitHub link is looked up in a clone of its repository on this disk:
    the project itself when the names match, else a sibling beside it or
    in the home directory, compared without regard to case (the attach
    tool clones `BestPractice` as `bestpractice`). A bare or backticked
    path is read relative to the project. Only what is on disk is read;
    the branch in the link is not fetched."""
    root = pathlib.Path(root or os.environ.get('CLAUDE_PROJECT_DIR') or '.').resolve()
    m = GITHUB_BLOB.search(ref)
    if m:
        repo, rel = m.group('repo').lower(), m.group('path')
        homes = [root, *(d for base in (root.parent, pathlib.Path.home())
                          if base.is_dir() for d in sorted(base.iterdir())
                          if d.is_dir())]
        for d in homes:
            if d.name.lower() == repo and (d / rel).is_file():
                return d / rel
        return None
    m = (re.search(r'\]\((?P<p>[^)\s]+)\)', ref) or re.search(r'`(?P<p>[^`]+)`', ref)
         or re.search(r'(?P<p>[\w./-]+\.md)\b', ref))
    if not m:
        return None
    path = pathlib.Path(m.group('p'))
    path = path if path.is_absolute() else root / path
    return path if path.is_file() else None


def _plans_with_steps_left(text, root=None):
    """-> [(the line's reference, [unticked step, ...])] for each plan a
    `**Plan:**` line in the reply names whose file is on disk and still
    holds an unticked `- [ ]` box. A plan that cannot be found, or keeps no
    checklist, yields nothing: this check only says what it can read."""
    found = []
    for m in PLAN_LINE.finditer(text):
        ref = m.group('rest').strip()
        f = _plan_file(ref, root)
        if f is None:
            continue
        try:
            body = f.read_text(encoding='utf-8')
        except OSError:
            continue
        left = [s.group('step').strip() for s in UNTICKED.finditer(body)]
        if left:
            found.append((f.name, left))
    return found


def _container_verdict():
    """-> (safe, report) from tools/precedent_container_safe.py, or None
    when this engine has no copy of it to run.

    None, rather than a violation, on a missing or unrunnable scanner. An
    engine vendored before the scanner existed is an OLD ENGINE, not a
    broken reply -- exactly the case _unknown_predicates() already reasons
    about above, and refusing somebody's turn over their vendored copy's age
    would punish the wrong thing at the wrong moment. `--brief` is not
    offered: the person needs to know WHICH checkout, or the refusal tells
    them nothing they can act on."""
    tool = pathlib.Path(__file__).resolve().parent / 'precedent_container_safe.py'
    if not tool.is_file():
        return None
    try:
        p = subprocess.run([sys.executable, str(tool)],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.returncode == 0, (p.stdout or p.stderr or '').strip()


# THE REFUSAL LEDGER. One JSON line per stop-hook verdict, pass or refusal,
# in .precedent/reply_refusals.jsonl under the repository the check ran for
# (practice: the-boildown; practice: session-load-budget). WHY (S. Alexander
# Jacobson, 2026-11-04, in a consumer's reduction pass): the gate refused
# replies for weeks and nothing counted them, so its cost was visible every
# turn and its benefit was a belief. tools/reply_refusals.py reads the file.
# Only the stop-hook path writes it: --text is the dry run a test or a
# person uses to ask "would this block?", and a question is not a verdict.
# Never raises: a ledger that could block a reply would be a second gate.
REFUSAL_LEDGER = 'reply_refusals.jsonl'


def record_outcome(repo, bad, turn=None, path=None, now=None):
    """Append this verdict to the ledger. `bad` is main()'s list of
    blocking violations (empty on a pass). -> the path written, or None."""
    import datetime
    try:
        import precedent_detect as _pd
        sid = _pd.this_session_id()
    except Exception:                                         # noqa: BLE001
        sid = ''
    entry = {
        'time': (now or datetime.datetime.now(datetime.timezone.utc)
                 ).isoformat(timespec='seconds'),
        'session': sid,
        'repo': str(pathlib.Path(repo).resolve()),
        'turn': turn,
        'outcome': 'refused' if bad else 'pass',
        'kinds': [b.get('kind', '') for b in bad],
        'messages': [str(b.get('message', ''))[:200] for b in bad],
    }
    path = pathlib.Path(path) if path else pathlib.Path(repo) / '.precedent' / REFUSAL_LEDGER
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + '\n')
    except OSError:
        return None
    return path


def main():
    argv = sys.argv[1:]
    repo = os.environ.get('CLAUDE_PROJECT_DIR') or '.'
    if '--repo' in argv:
        i = argv.index('--repo')
        repo = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]

    reqs, notes = declared_requirements(repo)
    if standing_session(repo):
        notes.append('this is a standing session the repository names, so only '
                     'the requirements that guard unsaved or unlanded work apply')
        reqs = for_this_session(reqs, repo)

    if '--explain' in argv:
        print(f"reply check, from {repo}:")
        for n in notes:
            print(f"  note: {n}")
        if not reqs:
            print("  no source declares a reply_check.json -- nothing is checked, "
                  "and no reply will ever be blocked by this file.")
        for r in reqs:
            bits = []
            if r.get('require_heading_matching'):
                bits.append(f"heading /{r['require_heading_matching']}/i")
            _first = r.get('require_first_item_under_heading') or {}
            if _first.get('heading') and _first.get('matching'):
                bits.append(f"first bullet under /{_first['heading']}/i "
                            f"matches /{_first['matching']}/i")
            if r.get('require_one_of'):
                bits.append(f"one of {r['require_one_of']}")
            if r.get('require_no_contradiction'):
                for pair in r['require_no_contradiction']:
                    bits.append(f"\"{pair.get('if_says')}\" must not also match "
                                f"/{pair.get('must_not_say_matching')}/i")
            if r.get('require_no_bare_pattern'):
                for entry in r['require_no_bare_pattern']:
                    bits.append(f"no bare (unlinked) match of /{entry.get('pattern')}/")
            if r.get('require_paired_with'):
                for pair in r['require_paired_with']:
                    bits.append(f"/{pair.get('if_matches')}/ requires "
                                f"/{pair.get('must_also_match')}/")
            if r.get('require_in_fence_paired_with'):
                for pair in r['require_in_fence_paired_with']:
                    trig = ' or '.join(f"/{t}/" for t in _as_patterns(
                        pair.get('if_matches'), pair.get('also_if_matches')))
                    bits.append(f"inside a fenced block, {trig} "
                                f"requires /{pair.get('must_also_match')}/ in "
                                f"the same block"
                                + (f" (past-tense narration exempt in a block "
                                   f"matching /{pair['narration_exempt_if_block_matches']}/)"
                                   if pair.get('narration_exempt_if_block_matches') else '')
                                + (" (a clause whose landing verb a negator "
                                   "governs is exempt)"
                                   if pair.get('negation_exempt_if_clause_negates') else ''))
            if r.get('require_container_safe_if_says'):
                for ph in r['require_container_safe_if_says']:
                    bits.append(f'"{ph}" requires a container with nothing '
                                f'uncommitted and nothing off a remote '
                                f'(tools/precedent_container_safe.py)')
            _fin = r.get('require_finished_plan_asks_to_act') or {}
            if _fin.get('ask'):
                bits.append('a reply that finishes a plan (a plan file written '
                            'this turn, '
                            + ('a first line matching '
                               f"/{_fin['stage_line']}/ with a plan, "
                               if _fin.get('stage_line') else '')
                            + 'or a new **Plan:** line) asks under Your next '
                            'steps: "Do you want to act on this plan?", or says '
                            '"I\'m acting on this plan"')
            _hold = r.get('require_hold_names_what_runs') or {}
            if _hold.get('if_says'):
                bits.append(f'"{_hold["if_says"]}" beside a Your next steps '
                            f'that says nothing for the person needs a '
                            f'What\'s blocking line with: '
                            + ', '.join(_hold.get('must_also_match') or {}))
            if _hold.get('if_says') and _hold.get('blockers'):
                bits.append(f'"{_hold["if_says"]}" in any reply needs a What\'s '
                            f'blocking line naming one of: '
                            + '; '.join(_hold['blockers']))
            _ask = r.get('require_ask_states_its_question') or {}
            if _ask.get('heading') and _ask.get('item'):
                bits.append(f"a bullet under /{_ask['heading']}/i's "
                            f"/{_ask['item']}/i item that asks for an answer "
                            f"also carries: "
                            + ', '.join(_ask.get('must_also_match') or {}))
            if isinstance(r.get('require_references_shown'), dict):
                bits.append('a counted set, a numbered item, a named question or '
                            'a pointer above or into the thread is shown in the '
                            'reply or linked from its line')
            _rep = r.get('require_section_not_repeated') or {}
            if _rep.get('heading'):
                bits.append(f"section /{_rep['heading']}/i not a repeat of the "
                            f"previous reply's; else one line"
                            + (f": {_rep['one_line']}" if _rep.get('one_line') else ''))
            if r.get('require_quiet_while_background_runs'):
                bits.append('no reply at all to a background job waking the '
                            'turn while its batch still runs (or to a progress '
                            'event), unless it reports a failure')
                _sn = r['require_quiet_while_background_runs']
                _sn = _sn.get('short_note') if isinstance(_sn, dict) else None
                if isinstance(_sn, dict):
                    bits.append(
                        "a turn a wake started (not a person) owes no closing "
                        "section at any length" if _sn.get('any_length') is True
                        else
                        f"a turn a wake started (not a person) may answer in "
                        f"up to {_sn.get('max_lines') or SHORT_NOTE_MAX_LINES} "
                        f"plain lines with no closing section")
            if r.get('require_full_check_after_fast_main'):
                bits.append('a fast move into main whose GitHub test does not '
                            'run has its full local suite on main started, '
                            'and fixed if it failed, before the turn ends')
            if r.get('require_landed_if_says'):
                for ph in r['require_landed_if_says']:
                    bits.append(f'"{ph}" requires no work left on a feature '
                                f'branch (or a **Branch disposition:** line '
                                f'per branch)')
            if r.get('require_plan_done_if_says'):
                for ph in r['require_plan_done_if_says']:
                    bits.append(f'"{ph}" requires every box ticked in a plan '
                                f'the reply names on a **Plan:** line (or the '
                                f'person quoted on a **Plan ended early:** '
                                f'line, or a **Plan handed to:** line with '
                                f'the receiving session\'s link); a session '
                                f'following a multi-step '
                                f'plan names it there')
            if r.get('require_when_context_grew_tokens'):
                bits.append("ONLY once the context has grown "
                            f"{int(r['require_when_context_grew_tokens']):,} "
                            "tokens since that was last said")
            _unk = _unknown_predicates(r)
            if _unk:
                bits.append('!! ' + ', '.join(_unk)
                            + ' -- NOT EVALUATED by this engine (too old); '
                              'refresh the vendored engine')
            if r.get('advisory'):
                bits.append("ADVISORY -- named when unmet, never blocks")
            print(f"  {r.get('_source')}: " + ', '.join(bits))
        return 0

    timeline = None
    turn = None
    wake = None
    prompt = None
    written = None
    ledger = False
    role = None
    if '--text' in argv:
        text = pathlib.Path(argv[argv.index('--text') + 1]).read_text(encoding='utf-8')
        if '--role' in argv:
            role = argv[argv.index('--role') + 1]
        if '--written' in argv:
            written = [w for w in argv[argv.index('--written') + 1].split(',') if w]
        if '--prompt' in argv:
            prompt = pathlib.Path(argv[argv.index('--prompt') + 1]).read_text(
                encoding='utf-8')
    else:
        try:
            payload = json.loads(sys.stdin.read() or '{}')
        except json.JSONDecodeError:
            payload = {}
        # Already blocked once this turn: Claude Code re-invokes the hook with
        # this set, and a gate that blocks the same reply twice is a loop, not
        # a gate.
        # Except for the archive line (2026-11-11): a repair that says "You
        # can archive this session" while work would be lost, a branch is
        # unlanded or a plan has steps left is judged on those alone. After
        # a hold was refused, the one-line repair "Correction: you can
        # archive this session" went through unread while two commits sat on
        # a pushed branch waiting for a Booked. Only that sentence can be
        # refused again, so the loop lasts only as long as the false line.
        repair = bool(payload.get('stop_hook_active'))
        transcript = payload.get('transcript_path')
        if repair:
            if not transcript:
                return 0
            return _judge_repair(repo, reqs, last_assistant_text(transcript))
        if not transcript:
            return 0
        ledger = True
        role = _declared_role(transcript)
        timeline = assistant_timeline(transcript)
        turn = turn_text_count(transcript)
        written = turn_written_paths(transcript)
        text = last_assistant_text(transcript)
        prompt = last_prompt_text(transcript)
        # A turn a background job woke is judged by its own words only --
        # never by the last reply's, which last_assistant_text() falls back
        # to when this turn said nothing (2026-10-05).
        # A repository that keeps the old refusals keeps this one whole too.
        wake = turn_wake(transcript, max_age_hours=(
            None if _form_refuses(repo) else BG_MAX_AGE_HOURS))
        if wake is not None:
            text = wake['text']
        if not text:
            # No transcript we could parse, or a turn with no prose in it.
            # Never block on the check's own blindness.
            return 0

    # A turn with no prose in it has no closing line to check -- in either
    # path. The transcript branch already returns early for it; --text needs
    # the same, and a blank file is the shape a caller uses to ask "would
    # this block?" about a tool-only turn.
    #
    # A turn that opens with the fixed trivial-check-in template is the
    # documented substitute for a Boildown, not a shorter one -- exempt the
    # same way (practice: the-boildown).
    if not reqs or not text.strip():
        return 0
    if is_trivial_checkin(text) and not (wake and wake.get('quiet_owed')):
        return 0
    # A branch the reply gave up by name is given up whether or not the
    # reply is refused below for something else (S. Alexander Jacobson,
    # 2026-10-20: a branch already given up kept being reported as unlanded).
    _record_given_up(text)
    bad = [b for b in violations(text, reqs, timeline, wake, prompt, turn, written,
                                 role=role) if not b.get('advisory')]
    if ledger:
        record_outcome(repo, bad, turn)
    if not bad:
        return 0
    # The reply that was just refused has ALREADY been shown to the person --
    # a Stop hook cannot un-show it. So the only correct repair is to emit the
    # missing closing on its own; re-sending the whole answer makes them read
    # it twice, which is what happened on 2026-09-13 when this message said
    # only "rewrite the closing" and the session rewrote everything.
    # practice: upstream-fix, label-describes-content.
    #
    # THE SECOND INCIDENT, 2026-09-14, is why there are two messages. The
    # individual set revised its required sentence that morning from "close
    # this session" to "archive this session". Every reply already carrying a
    # `## Next Steps` heading and the OLD sentence was refused for the
    # sentence alone -- and the message above, which says "the missing closing
    # SECTION(S)", got what it asked for: the session wrote a whole second
    # `## Next Steps` block. Morgan: *"In various recent sessions of the last
    # few minutes, you repeated the 'next steps' section two times."* A
    # sentence-only failure now says sentence-only, in the imperative, and
    # names the repeat as the thing not to do.
    # A pairing may name its own repair (2026-10-05). The default below says
    # "add the missing line", which is right when the line was forgotten and
    # wrong when the TRIGGER is what does not belong: practice ideas offered
    # mid-conversation are repaired by withdrawing them, never by adding an
    # archive line that is not true.
    _repairs = [b['repair'] for b in bad if b.get('repair')]
    # Whatever the correction is, it never explains this check to a person
    # who is not a code owner (Morgan, 2026-10-12, strength: decided).
    print('Whoever the person is: if they are not one of this repository\'s '
          'code owners, correct the reply without naming this check, a file, a '
          'branch, a clone or a folder to them (practice: inner-workings-for-code-owners).',
          file=sys.stderr)
    if any(b['kind'] == 'quiet' for b in bad):
        # The repair is one short line, never nothing: the reply is already
        # on screen, and an empty turn makes the harness ask for "visible
        # output" (2026-10-06), so "say nothing" left the session two
        # instructions to choose between.
        print('The reply gate blocked this turn: a background job woke it and '
              'its batch is still running, named below, so only one short line '
              'was owed. The person has ALREADY SEEN the reply above. Output '
              'ONE line naming the wait -- "(Waiting on <what>.)" -- and end '
              'the turn; an empty reply is not accepted by the harness. On the '
              'next wakes, the same one line, until the last job ends or one '
              'fails -- then one report, with its Boildown.', file=sys.stderr)
    elif _repairs:
        print('The reply gate blocked this turn. The person has ALREADY SEEN '
              'the reply above -- do NOT repeat it. ' + ' '.join(_repairs),
              file=sys.stderr)
    elif any(b['kind'] == 'heading' for b in bad):
        print('The reply gate blocked this turn. The person has ALREADY SEEN '
              'the reply above, so do NOT write it again: output ONLY the '
              'missing closing section(s) named below, as a short addition to '
              'what you already said. Nothing else -- no summary, no '
              'restatement, no apology.', file=sys.stderr)
    elif any(b['kind'] == 'first_item' for b in bad):
        print('The reply gate blocked this turn. The person has ALREADY SEEN '
              'the reply above, and it already carries the closing heading -- '
              'what is missing is its FIRST line, named below. Output that one '
              'bullet and nothing else: no new heading, no second copy of the '
              'section, no summary, no apology.', file=sys.stderr)
    elif any(b['kind'] == 'repeat' for b in bad):
        # The repair is the one-line form, never nothing (2026-10-06): an
        # empty turn makes the harness ask for visible output, and any longer
        # correction is more of what the person objected to.
        print('The reply gate blocked this turn: its closing section repeats '
              'the previous reply\'s, line for line, named below. The person '
              'has ALREADY SEEN it. Output ONLY the one-line form, under the '
              'same heading -- "- The work of this session is now on: <where '
              'it is>, unchanged since the last update." -- and end the turn: '
              'no correction, no shorter copy, no apology. An empty reply is '
              'not accepted by the harness, so this line is what is owed.',
              file=sys.stderr)
    elif any(b['kind'] == 'contradiction' for b in bad):
        print('The reply gate blocked this turn: it asserts two things named '
              'below that cannot both be true. The person has ALREADY SEEN '
              'the reply above -- do NOT repeat it. Re-check the actual state '
              '(fetch/push status, what is really outstanding) rather than '
              'trusting either half of the contradiction, then output ONLY a '
              'short correction of whichever line was wrong.', file=sys.stderr)
    elif any(b['kind'] == 'container' for b in bad):
        # NOT the sentence-only message below. This refusal is not "you left
        # a line out" -- it is "the line you wrote is false, and acting on it
        # destroys the work named below". The repair is a push or a merge
        # first, in the checkouts named, and only then a corrected line.
        print('The reply gate blocked this turn: it told the person they can '
              'archive, and this container holds work that exists nowhere '
              'else -- named below, with the checkout it is in. The person '
              'has ALREADY SEEN the reply above -- do NOT repeat it. PUSH OR '
              'MERGE that work first, in each checkout named; then output '
              'ONLY a short correction of the archive line. Your own throwaway '
              'files you delete; something you have read, cannot push and '
              'is meant to be lost you give up with precedent_container_'
              'safe.py --discard NAME --why "..." -- silently, never in the '
              'reply.', file=sys.stderr)
    elif any(b['kind'] in ('landed', 'plan') for b in bad):
        # Not the sentence-only message below: the archive line written is
        # FALSE, and "output that one line" got a repair that repeated it
        # (2026-11-11).
        print('The reply gate blocked this turn: it told the person they can '
              'archive while this session still holds work named below -- a '
              'branch not on its landing branch, or a plan with steps left. '
              'The person has ALREADY SEEN the reply above -- do NOT repeat '
              'it. Output ONLY a short correction: "Don\'t archive this '
              'session.", with one What\'s blocking line naming what holds it '
              '(for a branch: its name, and what its landing waits on). Never "You can archive this session" again until it '
              'is landed or given up by name.', file=sys.stderr)
    elif any(b['kind'] == 'bare_pattern' for b in bad):
        print('The reply gate blocked this turn: it names something with a '
              'destination -- a PR, a session, a branch, a rule -- without '
              'linking it, named below. The person has ALREADY SEEN the '
              'reply above -- do NOT repeat it. Output ONLY a short '
              'correction that adds the missing link(s) in place of the '
              'bare mention(s).', file=sys.stderr)
    else:
        print('The reply gate blocked this turn. The person has ALREADY SEEN '
              'the reply above, and '
              + ('it ALREADY CARRIES every closing heading it needs'
                 if _has_heading(text) else 'no heading is owed')
              + ' -- what is missing is a SENTENCE. Output that one line '
              'and nothing else. Do NOT repeat the closing section you just '
              'wrote: a second copy of it is the exact failure this message '
              'exists to prevent. No new heading, no summary, no restatement, '
              'no apology.', file=sys.stderr)
    for b in bad:
        print(f"  - {b['message']}", file=sys.stderr)
    print('  Full rules: `python3 tools/precedent_gate.py reply`.', file=sys.stderr)
    return 2


ARCHIVE_STATE_KINDS = ('container', 'landed', 'plan')


def _declared_role(transcript):
    """-> the role the session's opening prompt declared, or None. Any
    failure is no role: the ordinary reply rules (in doubt, the full set)."""
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import precedent_role
        return precedent_role.declared(transcript) or None
    except Exception:                                        # noqa: BLE001
        return None


def _judge_repair(repo, reqs, text):
    """The stop hook's second pass in one turn (stop_hook_active): only the
    checks that read the archive line against real state -- the container,
    unlanded branches, an unfinished plan. -> 0, or 2 with the refusal."""
    if not reqs or not (text or '').strip():
        return 0
    archive = [{k: v for k, v in r.items()
                if k in ('_source', 'practice', 'id', 'advisory',
                         'require_container_safe_if_says',
                         'require_landed_if_says', 'require_plan_done_if_says')}
               for r in reqs
               if any(r.get(k) for k in ('require_container_safe_if_says',
                                         'require_landed_if_says',
                                         'require_plan_done_if_says'))]
    bad = [b for b in violations(text, archive, None, None, None, None, None)
           if not b.get('advisory') and b.get('kind') in ARCHIVE_STATE_KINDS]
    if not bad:
        return 0
    print('The reply gate blocked this correction too: it says "You can '
          'archive this session", and that is false -- named below. Output '
          'ONLY: "Don\'t archive this session." with one What\'s blocking '
          'line naming what holds it (a branch: its name, and what its '
          'landing waits on). Nothing else.', file=sys.stderr)
    for b in bad:
        print(f"  - {b['message']}", file=sys.stderr)
    return 2


if __name__ == '__main__':
    if any(a in ('--help', '-h') for a in sys.argv[1:]):
        print((__doc__ or '').strip())
        sys.exit(0)
    sys.exit(main())
