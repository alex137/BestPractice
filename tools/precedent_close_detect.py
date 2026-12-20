#!/usr/bin/env python3
"""Stage 1's trigger — at the close of a session that merged and is ready to archive, offers at most one practice candidate found in that session's own material

precedent_close_detect.py — the one moment a session offers a practice.

WHAT THIS IS FOR. PRACTICE_ENGINE_PLAN.md puts the automation "at the two
ends: the system notices, and the system enforces." Enforcement got built
out heavily. Noticing got tools/precedent_detect.py and no trigger — nothing
in this codebase called it, so every practice that landed arrived because
Morgan said something (spec/PRACTICE_DETECTION.md has the evidence: two
candidate files ever, both dated to the day the pipeline was built). This is
the trigger.

WHERE IT FIRES, AND WHY NOWHERE ELSE. Morgan, 2026-09-14, set the shape:
*"only when there was a merge (if there wasn't, we were just talking!)"*,
*"only explicitly when we also say 'You can archive this session'"*, one per
session, *"I don't want to DISTRACT people working on something to propose
practices."* So all of these must hold, and each is measured rather than
assumed:

  1. this session MERGED something (the transcript's own tool calls say so);
  2. the reply being written says the session is ready to archive;
  3. this session has not already been asked — the cap. A reply that
     carried a candidate spends it, and so does the hook's own earlier
     block: the block tells the session to answer a non-rule in one line,
     and that line carries no candidate marker, so counting only the
     marker asked the same question at every later close (Morgan,
     2026-11-04: four times in one session, about one sentence);
  4. a Stage-1 detector found something in THIS session's own material.

Condition 4 is what keeps it from becoming noise, and it is the reason this
blocks rather than prints: a Stop hook's stdout does not reach the model, so
an advisory print at this moment reaches nobody (the same finding that put
the reply gate's brief in a UserPromptSubmit hook). Blocking on positive
evidence only means a session with nothing to offer is never interrupted,
and never asked to say so either.

WHAT IT NEVER DOES. It does not decide that something IS a practice — it
names what it found and the session judges, which is Stage 1 handing Stage 2
a candidate and nothing more. A session that reads the signal and concludes
it was a one-off says that in one line; inventing a rule to satisfy a hook
is the failure mode this is written to avoid, and the message says so.

WHAT IS DECLARED RATHER THAN COMPILED IN. "You can archive this session" is
ONE PERSON'S closing convention, from his individual set — compiling it into
the universal engine would bind every adopter of Precedent to it, which is
the reach mistake practices/rule-level-by-reach exists to stop, and exactly
the split tools/precedent_reply_check.py already makes. So the engine ships
the mechanism and each source declares its own phrases in a
`close_detect.json` at the source root:

    {
      "practice": "merged-session-offers-a-practice",
      "archive_ready_one_of": ["You can archive this session"],
      "closing_heading_matching": "next step",
      "candidate_marker": "Practice candidate",
      "why": "so a finished session offers what it learned, once"
    }

A repo where no source declares one detects nothing and blocks nothing.

Run:
  <stop hook> | python3 tools/precedent_close_detect.py   # the real path
  python3 tools/precedent_close_detect.py --explain       # what is declared
  python3 tools/precedent_close_detect.py --transcript F  # check one file
"""
import json
import os
import pathlib
import re
import sys

_ENGINE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_ENGINE_DIR))

# From the registry of per-set files a copy of a set is built from
# (spec/SET_COPY_CARRIES_WHAT_THE_ENGINE_READS_PLAN.md).
from precedent_set_files import set_file as _set_file  # noqa: E402
CONFIG_NAME = _set_file('close_detect')
DEFAULT_MARKER = 'Practice candidate'
DEFAULT_HEADING = 'next step'
# Words this detector's own block always carries, so a later close can tell
# it has already asked (condition 3).
ASKED_SIGNATURE = 'a Stage-1 detector found'

# A merge this session actually performed. `git merge-base` is not a merge
# and is run constantly by the freshness guard, so the pattern has to refuse
# the hyphen: `\bmerge\b` matches inside "merge-base" because `-` is a word
# boundary, which is how the first draft of this reported a merge on every
# session that started up cleanly.
_MERGE_PATTERNS = [
    re.compile(r'\bgit\s+(?:-C\s+\S+\s+)?merge(?![-\w])', re.I),
    re.compile(r'\bgh\s+pr\s+merge\b', re.I),
]
_MERGE_TOOLS = ('merge_pull_request',)


def declared(repo):
    """-> (requirements, notes). Every source's close_detect.json, in the
    resolver's precedence order. Same shape and same honest default as
    precedent_reply_check.declared_requirements: a source that declares
    nothing contributes nothing, and an unresolvable source is a note rather
    than a failure (practice: fail-gracefully)."""
    notes, reqs = [], []
    try:
        import precedent_resolve as pr
    except ImportError:
        return reqs, ['precedent_resolve.py is not beside this script']
    try:
        sources = pr.load_config(repo)
    except Exception as e:                                   # noqa: BLE001
        return reqs, [f'no source set could be read ({e})']
    for s in sources:
        cfg = pathlib.Path(s['path']) / CONFIG_NAME
        if not cfg.is_file():
            continue
        try:
            d = json.loads(cfg.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as e:
            notes.append(f"{s['level']}/{s['name']}'s {CONFIG_NAME} is unreadable ({e})")
            continue
        for item in (d if isinstance(d, list) else [d]):
            if not isinstance(item, dict):
                notes.append(f"{s['level']}/{s['name']}'s {CONFIG_NAME} has an "
                             f"entry that is not an object; it is skipped")
                continue
            item['_source'] = f"{s['level']}/{s['name']}"
            reqs.append(item)
    return reqs, notes


def _norm(s):
    # Same fold as the reply check: a typed apostrophe and a rendered one are
    # the same sentence to the reader.
    return (s or '').replace('’', "'").replace('‘', "'").lower()


def read_transcript(path):
    """-> list of parsed JSONL records, or None if it could not be read."""
    try:
        return [json.loads(l) for l in
                pathlib.Path(path).read_text(encoding='utf-8').splitlines()
                if l.strip()]
    except (OSError, json.JSONDecodeError):
        return None


def _blocks(rec, role):
    msg = rec.get('message')
    if rec.get('type') != role or not isinstance(msg, dict):
        return []
    content = msg.get('content')
    if isinstance(content, str):
        return [{'type': 'text', 'text': content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def assistant_texts(records):
    out = []
    for rec in records:
        text = '\n'.join(b.get('text', '') for b in _blocks(rec, 'assistant')
                         if b.get('type') == 'text')
        if text.strip():
            out.append(text)
    return out


def person_messages(records, repo=None):
    """The text the PERSON actually typed, and nothing else.

    A `type: user` record is also how tool results and every hook's injected
    output come back, so a naive read of them hands the instruction detector
    this engine's own rule text -- which is written in exactly the standing-
    rule phrasing it looks for, and would fire on every session forever. Tool
    results are dropped by block type; hook and harness injections are
    dropped by their envelopes.

    The assistant's own sentences, quoted back, are dropped too
    (_without_quoted_assistant): a quoted span or `>` blockquote that
    appears word for word in an EARLIER assistant message of this
    transcript is what the session said, not the person.

    The summary a compaction writes is dropped by its record flag. Claude
    Code stores it as a `type: user` record carrying `"isCompactSummary":
    true`, and `"isMeta": true` marks the other records the harness writes
    under the person's role. The summary is the model's own restatement of
    the session, standing rules included, so read as the person's words it
    raised five explicit-instruction signals in one real session after a
    /compact (2026-09-30), one of them "Pick up the last task as if the
    break never happened". Other harnesses mark neither, and are read as
    before.

    A background job's or a helper's report is dropped too: it arrives as a
    `type: user` record whose `origin.kind` is "task-notification", its text
    a <task-notification> block. Read as the person's words, it raised about
    twenty "the person said" signals across three turns of the 2026-10-30
    very deep check's session (2026-10-31), every one a helper's report
    sentence such as "Each one still fails when its check is broken so it
    never fires."
    """
    skip = ('<system-reminder>', '<command-name>', '<local-command',
            'UserPromptSubmit hook', 'SessionStart', 'Caveat: The messages below',
            '<wake ', '<event ', '<webhook-payload>', '<task-notification>')
    out = []
    said = ''                     # every assistant text so far, folded
    seeded = _seeded_header(repo)
    for rec in records:
        said += ' ' + _fold(' '.join(b.get('text', '') for b in _blocks(rec, 'assistant')
                                     if b.get('type') == 'text'))
        if rec.get('isCompactSummary') or rec.get('isMeta'):
            continue              # the harness's words, not the person's
        origin = rec.get('origin') if isinstance(rec.get('origin'), dict) else {}
        if origin.get('kind') == 'task-notification':
            continue              # a helper's or a job's report, not the person
        for b in _blocks(rec, 'user'):
            if b.get('type') != 'text':
                continue          # tool_result and friends are not the person
            text = b.get('text') or ''
            if not text.strip() or any(m in text for m in skip):
                continue
            text = _without_quoted_assistant(_without_other_sessions_words(text, seeded), said)
            if text.strip():
                out.append(text)
    return out


# A quoted span: straight or curly double quotes, across lines if need be.
_QUOTED = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d')


def _fold(s):
    """Text folded for "did the assistant already say this": _norm's case
    and apostrophe fold, Markdown emphasis and code marks and curly double
    quotes dropped (a paste of a rendered reply loses them), whitespace run
    together."""
    s = re.sub(r'[*`\u201c\u201d"]', '', _norm(s))
    return re.sub(r'\s+', ' ', s).strip()


def _without_quoted_assistant(text, said):
    """`text` without the spans the person quoted from what the assistant
    already said (`said`, folded by _fold): a double-quoted span, straight
    or curly, or a run of `>` blockquote lines, removed only when it appears
    word for word in that earlier text. What the person typed around it
    stays, and so does a quote of anything else -- someone else's words, or
    the person's own rule written down.

    2026-10-04, a consumer: the person pasted a quoted paragraph of the
    assistant's and added "review those"; at close, the paragraph was read
    as two explicit instructions the person gave."""
    if not said.strip():
        return text

    def known(span):
        f = _fold(span)
        return bool(f) and f in said

    text = _QUOTED.sub(lambda m: ' ' if known(m.group(1) or m.group(2)) else m.group(0),
                       text)
    lines, out, block = text.splitlines(), [], []

    def flush():
        if block and not known(' '.join(l.lstrip()[1:] for l in block)):
            out.extend(l for l in block if not known(l.lstrip()[1:]))
        block.clear()
    for line in lines:
        if line.lstrip().startswith('>'):
            block.append(line)
            continue
        flush()
        out.append(line)
    flush()
    return '\n'.join(out)


# The first line every prompt one session puts into another carries
# (practice: prompt-please). Three shapes: the practice's
# own "Sent automatically by ... Nobody typed this."; the From line, as the
# reply check's prompt-block-names-both-ends entry defines it (read from
# reply_check.json, so the two never drift apart); and "Origin:" naming a
# session, which seeded-prompt-gate.sh lets through because it names one.
_SEEDED_LEGACY = r'Sent automatically by\b[^\n]*?Nobody typed this\.'
_SEEDED_ORIGIN = r'\bOrigin:[^\n]*\bsession_[A-Za-z0-9]{6,}'


def _seeded_header(repo=None):
    """-> one pattern for every seeded-prompt header shape. The From line
    comes from whichever source's reply_check.json declares
    require_prompt_block_header; with none readable, the other two shapes
    still hold."""
    shapes = [_SEEDED_LEGACY, _SEEDED_ORIGIN]
    try:
        import precedent_reply_check as prc
        reqs, _ = prc.declared_requirements(repo or os.getcwd())
    except Exception:                                        # noqa: BLE001
        reqs = []
    for e in reqs:
        rule = e.get('require_prompt_block_header') if isinstance(e, dict) else None
        if isinstance(rule, dict) and rule.get('from_line'):
            # anchored at line start there; here a person's own words may
            # come first on the line, so the anchor is dropped
            shapes.append(r'\b' + rule['from_line'].lstrip('^'))
    return re.compile('|'.join(f'(?:{x})' for x in shapes))


_PASTED = re.compile(r'<pasted_content\b[^>]*>.*?</pasted_content\b[^>]*>', re.S)


def _without_other_sessions_words(text, seeded=None):
    """`text` without the words another session wrote: a prompt it seeded,
    and anything pasted in a <pasted_content> block. What the person typed
    around them stays, and is read as before.

    A seeded prompt opens with the header seeded-prompt-names-its-origin
    requires, on its first non-empty line: that line's text before the
    header (a person's own "review this" in front of a relay) is kept, and
    everything from the header on is the other session's. On 2026-09-29
    three explicit-instruction signals ("Never open a pull request, never
    merge.", and two more) came from a pasted handoff and were reported
    as "the person said". On 2026-10-20 it happened again from a seed
    headed "From: session <id> ... A session wrote this, not a person",
    which only the "Sent automatically" shape was then recognized by."""
    text = _PASTED.sub(' ', text)
    first = next((l for l in text.splitlines() if l.strip()), '')
    m = (seeded or _seeded_header()).search(first)
    if m:
        text = first[:m.start()]
    return text


def already_asked(records):
    """True when this detector already blocked a close in this session.

    Its block comes back as a `type: user` text record opening "Stop hook
    feedback", carrying ASKED_SIGNATURE. Tool results are not text blocks,
    so a session that reads this file's source never trips it."""
    for rec in records:
        for b in _blocks(rec, 'user'):
            text = (b.get('text') or '') if b.get('type') == 'text' else ''
            if text.lstrip().startswith('Stop hook feedback') and ASKED_SIGNATURE in text:
                return True
    return False


def merged_this_session(records):
    """-> the command or tool that merged, or None.

    The transcript is the only record of what a session DID that is available
    at the moment the session ends; a git-log scan would report merges made
    by anyone, at any time, in any session (practice: verify-postcondition --
    the postcondition here is "this session merged", not "a merge exists").
    """
    for rec in records:
        for b in _blocks(rec, 'assistant'):
            if b.get('type') != 'tool_use':
                continue
            name = b.get('name') or ''
            if any(t in name for t in _MERGE_TOOLS):
                return name
            inp = b.get('input')
            cmd = inp.get('command') if isinstance(inp, dict) else None
            if isinstance(cmd, str) and any(p.search(cmd) for p in _MERGE_PATTERNS):
                return cmd.strip().splitlines()[0][:120]
    return None


def session_started(records):
    """The transcript's first timestamp, for a session-scoped git scan. None
    when the harness wrote none -- in which case the git-backed signals are
    skipped rather than widened to all of history."""
    for rec in records:
        ts = rec.get('timestamp')
        if isinstance(ts, str) and ts.strip():
            return ts
    return None


def signals(records, repo):
    """-> [(signal_name, detail), ...] found in THIS session's own material.

    Deliberately narrow. Morgan, 2026-09-14: *"only when it can really find a
    practice that might be helpful based on just that conversation (shouldn't
    be random stuff from other conversations)"* -- so every input here is
    scoped to this session: the person's own messages, and commits made since
    it started.
    """
    try:
        import precedent_detect as pd
    except ImportError:
        return []
    found = []
    for text in person_messages(records, repo):
        for pattern, sent in pd.instruction_hits(text):
            # "the person", never a pronoun: this is universal engine code
            # and the person on the other end of any given session is
            # whoever it is (practice: declared-pronouns).
            found.append(('explicit-instruction',
                          f'the person said: "{sent[:200]}" [{pattern}]'))
    since = session_started(records)
    if since:
        # Only this session's own commits: its trailer, on its own line of
        # history. A revert merged in from the landing branch is another
        # session's.
        for sha, subject in pd.revert_hits(repo, since_date=since,
                                           session_id=pd.this_session_id() or None,
                                           first_parent=True):
            found.append(('reverted-or-corrected',
                          f'{sha} {subject} -- work this session undid'))
    # One line per distinct signal sentence; the same phrase said twice is one
    # thing to think about, not two.
    seen, out = set(), []
    for name, detail in found:
        if detail not in seen:
            seen.add(detail)
            out.append((name, detail))
    return out


def archive_reply_matches(reply, phrases):
    """The existing archive predicate, shared with the shadow selector."""
    return any(_norm(p) in _norm(reply) for p in phrases)


def evaluate(records, reqs, repo):
    """-> (should_block, message_lines). Every condition measured, in the
    order that makes the cheap ones fail first."""
    for r in reqs:
        phrases = r.get('archive_ready_one_of') or []
        if not phrases:
            continue
        texts = assistant_texts(records)
        if not texts:
            return False, []
        reply = texts[-1]
        if not archive_reply_matches(reply, phrases):
            continue                      # not the closing reply
        marker = r.get('candidate_marker') or DEFAULT_MARKER
        if any(_norm(marker) in _norm(t) for t in texts):
            continue                      # the one-per-session cap, already spent
        if already_asked(records):
            continue                      # asked once; a one-line "not a rule" spent it too
        merge = merged_this_session(records)
        if not merge:
            continue                      # "if there wasn't, we were just talking"
        found = signals(records, repo)
        if not found:
            continue                      # nothing real to offer; say nothing
        heading = r.get('closing_heading_matching') or DEFAULT_HEADING
        lines = [
            f"[{r.get('_source', '?')}] This session merged something and is "
            f"closing as ready to archive, and {ASKED_SIGNATURE} "
            f"{len(found)} signal(s) in this session's own material. Add ONE "
            f"more bullet to the closing /{heading}/i section -- nothing else, "
            f"and do NOT rewrite the reply the person has already seen.",
            f"  The bullet starts with \"{marker}:\", names the rule in one "
            f"sentence, and says which level it would belong at. Raise it "
            f"properly with `precedent_candidate.py create` in the same turn.",
            "  What was found:",
        ]
        for name, detail in found:
            lines.append(f"    - [{name}] {detail}")
        lines += [
            "  IF THIS IS NOT A RULE, SAY SO IN ONE LINE AND STOP. A signal is "
            "evidence, not a verdict, and most of these are one-offs. Inventing "
            "a practice to satisfy this hook is worse than the hook never "
            "firing (practice: mistakes-become-rules' proportionality guard).",
            "  Already landed it this session? Then it is already disclosed "
            "(practice: disclose-landing) -- say that in one line instead.",
        ]
        if r.get('practice'):
            lines.append(f"  (practice: {r['practice']})")
        return True, lines
    return False, []


def main():
    argv = sys.argv[1:]
    repo = os.environ.get('CLAUDE_PROJECT_DIR') or '.'
    if '--repo' in argv:
        i = argv.index('--repo')
        repo = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]

    reqs, notes = declared(repo)

    if '--explain' in argv:
        print(f"close detection, from {repo}:")
        for n in notes:
            print(f"  note: {n}")
        if not reqs:
            print("  no source declares a close_detect.json -- nothing is "
                  "detected, and no reply will ever be blocked by this file.")
        for r in reqs:
            print(f"  {r.get('_source')}: ready-to-archive "
                  f"{r.get('archive_ready_one_of')}, one candidate per session "
                  f"marked {r.get('candidate_marker') or DEFAULT_MARKER!r}, in "
                  f"the /{r.get('closing_heading_matching') or DEFAULT_HEADING}/i "
                  f"section")
        return 0

    if '--transcript' in argv:
        transcript = argv[argv.index('--transcript') + 1]
    else:
        try:
            payload = json.loads(sys.stdin.read() or '{}')
        except json.JSONDecodeError:
            payload = {}
        # Already blocked once this turn -- a gate that blocks the same reply
        # twice is a loop, not a gate.
        if payload.get('stop_hook_active'):
            return 0
        transcript = payload.get('transcript_path')
    if not reqs or not transcript:
        return 0
    records = read_transcript(transcript)
    if records is None:
        return 0                       # never block on this check's blindness
    block, lines = evaluate(records, reqs, repo)
    if not block:
        return 0
    for line in lines:
        print(line, file=sys.stderr)
    return 2


if __name__ == '__main__':
    if any(a in ('--help', '-h') for a in sys.argv[1:]):
        print((__doc__ or '').strip())
        sys.exit(0)
    sys.exit(main())
