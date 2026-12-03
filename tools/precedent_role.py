#!/usr/bin/env python3
"""Contract: reads the environment and .precedent/ROLE in one checkout; prints the role this session declared,
or "full" when it declared none; writes nothing; exits 0. The library half says whether a practice applies
to a role from its `roles:` field. Nothing reads either yet: the gates select by role in a later step
(spec/ROLE_PACKAGES_PROPOSAL.md, practice: session-load-budget).

    python3 tools/precedent_role.py              # the role, and where it came from
    python3 tools/precedent_role.py --self-test

WHERE THE ROLE COMES FROM, in order: PRECEDENT_ROLE in the environment; the first line of
.precedent/ROLE (untracked, written once a session from its opening prompt's "Role:" line); else none.

IN DOUBT, EVERYTHING. No role, a role this tool does not know, or a file it cannot read all mean the full
set: every practice applies. This is the reverse of `visible_to: code-owners`, which hides when in doubt,
because a rule silently not loaded costs more than tokens.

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


def resolve(root=ROOT, environ=None):
    """(the role, or FULL; where it came from)."""
    environ = os.environ if environ is None else environ
    given = (environ.get("PRECEDENT_ROLE") or "").strip().lower()
    if given:
        return (given, "PRECEDENT_ROLE") if given in ROLES else (FULL, f"PRECEDENT_ROLE={given!r} is no known role")
    try:
        line = (pathlib.Path(root) / FILE).read_text(encoding="utf-8").splitlines()[0].strip().lower()
    except (OSError, IndexError, UnicodeDecodeError):
        return FULL, "no role declared"
    return (line, str(FILE)) if line in ROLES else (FULL, f"{FILE} names no known role")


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
    return role == FULL or role not in ROLES or named is None or role in named


def self_test():
    assert resolve("/nonexistent", {}) == (FULL, "no role declared")
    assert resolve("/nonexistent", {"PRECEDENT_ROLE": "Worker"}) == ("worker", "PRECEDENT_ROLE")
    assert resolve("/nonexistent", {"PRECEDENT_ROLE": "boss"})[0] == FULL       # unknown: the full set
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        (pathlib.Path(tmp) / ".precedent").mkdir()
        (pathlib.Path(tmp) / FILE).write_text("reader\n", encoding="utf-8")
        assert resolve(tmp, {}) == ("reader", str(FILE))
        (pathlib.Path(tmp) / FILE).write_text("", encoding="utf-8")
        assert resolve(tmp, {})[0] == FULL                                       # empty: the full set
    assert applies(None, "worker") and applies([], "worker") and applies("null", "reader")
    assert applies(["conversation"], FULL) and applies(["conversation"], "boss")
    assert applies("[conversation, coordinator]", "coordinator")
    assert not applies(["conversation", "coordinator"], "worker")
    assert unknown("[conversation, boss]") == ["boss"] and unknown(None) == []
    print("precedent_role self-test: no role, an unknown role and an empty file each give the full set; a "
          "practice with no roles applies to every role; a named role is honored; unknown names are listed")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    role, why = resolve()
    print(f"{role} ({why})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
