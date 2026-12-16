#!/usr/bin/env python3
"""Contract: reads the environment, .precedent/ROLE and this session's transcript in one checkout; prints
the role this session declared, or "full" when it declared none or a person has typed into it; with --hook,
writes .precedent/ROLE from an opening prompt's "Role:" line and nothing else; exits 0. The library half says
whether a practice applies to a role from its `roles:` field; tools/precedent_gate.py reads both and prints
a session only its role's practices, naming the rest (spec/ROLE_PACKAGES_PROPOSAL.md, practice:
session-load-budget).

    python3 tools/precedent_role.py              # the role, and where it came from
    python3 tools/precedent_role.py --hook [--repo DIR]   # the prompt hook: its JSON payload on stdin
    python3 tools/precedent_role.py --self-test

WHERE THE ROLE COMES FROM, in order:
  1. A person typed into this session: the full set, for the rest of it. A prompt row in the transcript
     counts as sent by another session only when the harness marks it so (textNotTyped, promptSource
     "system", a task notification); every other prompt row is a person's.
  2. PRECEDENT_ROLE in the environment.
  3. .precedent/ROLE (untracked): the role on its first line, the session that wrote it on its second. The
     prompt hook writes it once a session, from an opening prompt whose first line is "Role: <role>". A
     file another session wrote is stale and read as no role.
  4. None: the full set.

A conversation thread is person-facing, so it is never narrowed: `applies` gives it every practice.

ONE TURN OF LAG, and only in the per-prompt summary: the prompt hook runs before the harness writes the
prompt it is answering into the transcript, so the first prompt a person types into a declared worker is
seen from the next print on. The gate run by hand during the turn, and every later prompt, see it.

IN DOUBT, EVERYTHING. No role, a role this tool does not know, a file it cannot read or one from another
session all mean the full set: every practice applies. This is the reverse of `visible_to: code-owners`,
which hides when in doubt, because a rule silently not loaded costs more than tokens.

A PRACTICE'S ROLES: `roles: [conversation, coordinator]` in its frontmatter. Absent, empty or null means
every role, so a practice that forgets the field is shown to everyone, never dropped.
"""
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROLES = ("conversation", "coordinator", "worker", "reader", "lander", "helper")
FULL = "full"
FILE = pathlib.Path(".precedent") / "ROLE"


PERSON_FACING = ("conversation",)
ROLE_LINE = re.compile(r"^\s*role:\s*([a-z]+)\s*$", re.I)
TYPED = "full"          # what the file says once a person has typed into the session


def session_id(environ=None):
    environ = os.environ if environ is None else environ
    return (environ.get("CLAUDE_CODE_SESSION_ID") or "").strip()


def transcript_for(environ=None):
    """This session's transcript path, or '' when it cannot be found."""
    environ = os.environ if environ is None else environ
    given = (environ.get("PRECEDENT_TRANSCRIPT_PATH") or "").strip()
    if given:
        return given
    sid = session_id(environ)
    if not sid:
        return ""
    found = sorted((pathlib.Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"))
    return str(found[0]) if found else ""


def _sent_by_a_session(row):
    origin = row.get("origin") if isinstance(row.get("origin"), dict) else {}
    return bool(row.get("textNotTyped") or row.get("promptSource") == "system"
                or origin.get("kind") == "task-notification" or row.get("isCompactSummary"))


def typed_by_person(transcript):
    """True when a person typed a prompt into this session, False when every prompt was sent, None when
    the transcript cannot be read."""
    import json
    try:
        lines = pathlib.Path(transcript).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError, TypeError):
        return None
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("type") != "user" or row.get("isMeta"):
            continue
        content = (row.get("message") or {}).get("content") if isinstance(row.get("message"), dict) else None
        if isinstance(content, list) and content and all(
                isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            continue
        if not _sent_by_a_session(row):
            return True
    return False


def _read_file(root, sid):
    """(role on the file's first line, or '') for this session; a file another session wrote reads as ''."""
    try:
        lines = (pathlib.Path(root) / FILE).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return ""
    if not lines:
        return ""
    written_by = lines[1].strip() if len(lines) > 1 else ""
    if written_by and sid and written_by != sid:
        return ""
    return lines[0].strip().lower()


def resolve(root=ROOT, environ=None, transcript=None):
    """(the role, or FULL; where it came from)."""
    environ = os.environ if environ is None else environ
    sid = session_id(environ)
    transcript = transcript_for(environ) if transcript is None else transcript
    if transcript and typed_by_person(transcript):
        return FULL, "a person typed into this session"
    line = _read_file(root, sid)
    if line == TYPED:
        return FULL, "a person typed into this session"
    given = (environ.get("PRECEDENT_ROLE") or "").strip().lower()
    if given:
        return (given, "PRECEDENT_ROLE") if given in ROLES else (FULL, f"PRECEDENT_ROLE={given!r} is no known role")
    if not line:
        return FULL, "no role declared"
    return (line, str(FILE)) if line in ROLES else (FULL, f"{FILE} names no known role")


def declared(transcript=None, environ=None):
    """The role this session's OPENING PROMPT declared ("Role: <role>" on its first non-empty line), or
    PRECEDENT_ROLE; '' when neither names a known role or the transcript cannot be read.

    Unlike resolve(), a person typing into the session does not undo it. resolve() decides which practices
    are LOADED, and a person-facing session gets all of them; this decides which reply SHAPE the reply check
    holds a session to, and a conversation thread is the session a person types into by design
    (practice: coordinator-setup, "A conversation thread's reply"; 2026-12-09)."""
    import json
    environ = os.environ if environ is None else environ
    given = (environ.get("PRECEDENT_ROLE") or "").strip().lower()
    if given in ROLES:
        return given
    transcript = transcript_for(environ) if transcript is None else transcript
    try:
        lines = pathlib.Path(transcript).read_text(encoding="utf-8").splitlines() if transcript else []
    except (OSError, UnicodeDecodeError, TypeError):
        return ""
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("type") != "user" or row.get("isMeta"):
            continue
        content = (row.get("message") or {}).get("content") if isinstance(row.get("message"), dict) else None
        if isinstance(content, list):
            if content and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                continue
            content = "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
        first = next((l for l in str(content or "").splitlines() if l.strip()), "")
        m = ROLE_LINE.match(first)
        return m.group(1).lower() if m and m.group(1).lower() in ROLES else ""
    return ""


def record_from_prompt(root, payload):
    """The prompt hook. Writes .precedent/ROLE when this session has none yet and the prompt's first
    non-empty line is "Role: <known role>"; writes "full" once the transcript shows a person typed into
    the session. -> what it did, for the self-test; never raises."""
    if not isinstance(payload, dict):
        return "nothing"
    sid = str(payload.get("session_id") or "").strip()
    path = pathlib.Path(root) / FILE
    current = _read_file(root, sid)
    transcript = str(payload.get("transcript_path") or "")
    try:
        if transcript and typed_by_person(transcript) and current != TYPED:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"{TYPED}\n{sid}\n", encoding="utf-8")
            return "full"
        if current:
            return "nothing"
        first = next((l for l in str(payload.get("prompt") or "").splitlines() if l.strip()), "")
        m = ROLE_LINE.match(first)
        if not m or m.group(1).lower() not in ROLES:
            return "nothing"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{m.group(1).lower()}\n{sid}\n", encoding="utf-8")
        return m.group(1).lower()
    except OSError:
        return "nothing"


def roles_of(value):
    """The roles a practice's `roles:` field names, as a set; None for every role. Takes the parsed value
    (a list or None) or its raw text ("[a, b]")."""
    if value in (None, "", [], "null"):
        return None
    items = value if isinstance(value, (list, tuple)) else re.findall(r"[a-z]+", str(value).lower())
    found = {str(i).strip().strip("'\"").lower() for i in items if str(i).strip()}
    return found or None


def unknown(value):
    """Names in a `roles:` field that are no known role, for a check to refuse."""
    return sorted((roles_of(value) or set()) - set(ROLES))


def applies(value, role):
    """Whether a practice whose `roles:` field is `value` is shown to a session of `role`."""
    named = roles_of(value)
    return (role == FULL or role not in ROLES or role in PERSON_FACING
            or named is None or role in named)


def self_test():
    import json
    import tempfile
    assert resolve("/nonexistent", {}) == (FULL, "no role declared")
    assert resolve("/nonexistent", {"PRECEDENT_ROLE": "Worker"}) == ("worker", "PRECEDENT_ROLE")
    assert resolve("/nonexistent", {"PRECEDENT_ROLE": "boss"})[0] == FULL       # unknown: the full set
    sent = {"type": "user", "promptSource": "system", "textNotTyped": True,
            "origin": {"kind": "task-notification"}, "message": {"content": "Role: worker"}}
    typed = {"type": "user", "message": {"content": "what is this?"}}
    tool = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "x"}]}}
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / ".precedent").mkdir()
        (root / FILE).write_text("reader\n", encoding="utf-8")
        assert resolve(tmp, {}) == ("reader", str(FILE))
        (root / FILE).write_text("", encoding="utf-8")
        assert resolve(tmp, {})[0] == FULL                                       # empty: the full set
        (root / FILE).unlink()
        tr = root / "t.jsonl"
        tr.write_text("\n".join(json.dumps(r) for r in (sent, tool)), encoding="utf-8")
        env = {"CLAUDE_CODE_SESSION_ID": "s1", "PRECEDENT_TRANSCRIPT_PATH": str(tr)}
        hook = {"session_id": "s1", "transcript_path": str(tr), "prompt": "\nRole: Worker\nYou are a worker."}
        assert record_from_prompt(tmp, hook) == "worker"
        assert resolve(tmp, env) == ("worker", str(FILE))
        assert record_from_prompt(tmp, dict(hook, prompt="Role: reader")) == "nothing"   # set once
        assert resolve(tmp, {"CLAUDE_CODE_SESSION_ID": "s2"})[0] == FULL       # another session's file
        assert record_from_prompt(tmp, dict(hook, session_id="s2", prompt="hello")) == "nothing"
        assert record_from_prompt(tmp, dict(hook, session_id="s3", prompt="Role: boss")) == "nothing"
        tr.write_text("\n".join(json.dumps(r) for r in (sent, tool, typed)), encoding="utf-8")
        assert resolve(tmp, dict(env, PRECEDENT_ROLE="worker")) == (FULL, "a person typed into this session")
        assert record_from_prompt(tmp, hook) == "full"
        assert resolve(tmp, {"CLAUDE_CODE_SESSION_ID": "s1", "PRECEDENT_ROLE": "worker"})[0] == FULL
        assert typed_by_person(str(root / "missing.jsonl")) is None
        conv = dict(sent, message={"content": "Role: conversation\nYou talk with the person."})
        tr.write_text("\n".join(json.dumps(r) for r in (conv, tool, typed)), encoding="utf-8")
        assert declared(str(tr), {}) == "conversation"                          # typing does not undo it
        assert declared(str(tr), {"PRECEDENT_ROLE": "worker"}) == "worker"
        tr.write_text("\n".join(json.dumps(r) for r in (typed, conv)), encoding="utf-8")
        assert declared(str(tr), {}) == ""                                      # only the opening prompt
        assert declared(str(root / "missing.jsonl"), {}) == ""
    assert applies(None, "worker") and applies([], "worker") and applies("null", "reader")
    assert applies(["conversation"], FULL) and applies(["conversation"], "boss")
    assert applies("[conversation, coordinator]", "coordinator")
    assert applies(["coordinator"], "conversation")                              # person-facing: everything
    assert not applies(["conversation", "coordinator"], "worker")
    assert unknown("[conversation, boss]") == ["boss"] and unknown(None) == []
    print("precedent_role self-test: no role, an unknown role, an empty file and another session's file each "
          "give the full set; the hook writes a first-line Role: once a session; a person's typed prompt "
          "restores the full set over PRECEDENT_ROLE and the file; a conversation thread gets every practice; "
          "a practice with no roles applies to every role; unknown names are listed; the opening prompt's "
          "Role: line is still declared after a person types")
    return 0


def main(argv):
    root = ROOT
    if "--repo" in argv and argv.index("--repo") + 1 < len(argv):
        root = pathlib.Path(argv[argv.index("--repo") + 1]).resolve()
    if "--self-test" in argv:
        return self_test()
    if "--hook" in argv:
        import json
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
        record_from_prompt(root, payload)
        return 0
    role, why = resolve(root)
    print(f"{role} ({why})")
    return 0


if __name__ == "__main__":
    if any(a in ("--help", "-h") for a in sys.argv[1:]):
        print((__doc__ or "").strip())
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
