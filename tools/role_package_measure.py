#!/usr/bin/env python3
"""Contract: reads AGENTS.md, .precedent/SESSION_PRACTICES.md and what `precedent_gate.py reply` prints in
this checkout, and prints, for each kind of session, what the proposal's grouping would load, then what the
gate actually prints for each role now (`--role R`), from spec/ROLE_PACKAGES_PROPOSAL.md; writes nothing; exits 0, or 1 when a practice the
gate prints is in none of the groups below (an unclassified rule is never silently counted as dropped).

    python3 tools/role_package_measure.py            # the table
    python3 tools/role_package_measure.py --self-test

Tokens are rough: words x 1.3, the repository's own convention (tools/build_views.py:_approx_tokens). The
groups are the proposal's first cut, a choice for review, not a finding: GROUPS says which reply-gate rule
falls where, and PACKAGES which groups each role keeps.
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

GROUPS = {
    # Spoken commands whose answer is a reply shaped for the person.
    "spoken-to-person": {"administrator-requests", "prompt-please", "my-options", "three-things", "plain-words",
                         "vocabulary", "archive-status-check", "root-issues"},
    # Spoken commands that change the record; the coordinator acts on them when the thread relays the words.
    "spoken-record": {"park-it", "weak-yes", "todo-reminder", "decision-strength"},
    # How a reply to the person is laid out, and the closing section's hard requirements.
    "reply-to-person": {"show-what-you-point-at", "branch-delete-links", "fence-block-for-paste",
                        "disclose-landing", "inner-workings-for-code-owners",
                        "declared-default-is-applied", "reply-links-files", "declared-pronouns",
                        "undeclared-reader-is-not-technical", "the-boildown", "#The", "#Every", "#A", "#Moments"},
    # Creating sessions.
    "creates-sessions": {"session-tags"},
    # Every session that writes anything.
    "all": {"write-like-a-human", "upstream-fix", "rule-scope-ask", "mistakes-become-rules",
            "diagnosis-is-measured", "verdict-not-mechanism", "todo-is-a-handoff", "repo-is-memory",
            "findings-return-through-repo", "no-invented-specifics", "verify-postcondition",
            "open-item-disposition"},
}

# Occasion-index entries a conversation thread under the thread card never meets: it builds, merges and
# runs nothing (the card), so a rule about building a table, a cache or a gate cannot bind it.
BUILDING = {"permutation-frontier-column", "variant-re-derives", "check-source-architecture",
            "one-formatter-per-quantity", "scripts-assert-properties", "tabular-shared-renderer",
            "verify-decomposition", "entry-store-ships-with-the-engine", "shared-index-is-a-directory",
            "build-buy-decompose", "decommission-deletes-files", "engine-plus-host-shims", "no-version-suffix",
            "rename-updates-links", "push-source-never-empty", "repair-cannot-discard-work", "pin-fixed-targets",
            "check-says-what-it-could-not-read", "checks-read-only-the-work", "gates-fail-fast",
            "review-against-a-contract", "shared-result-cache", "slow-steps-report-and-cache",
            "organize-scattered-content", "sandbox-less-trusted-code", "prediction-before-the-run",
            "registry-source-of-truth", "constants-are-risk-inputs", "environment-gotchas", "master-maintainer",
            "lease-in-flight-work", "automation-issues", "affordance-is-shared", "name-both-sides-of-ledger"}

ROLES = ("full (no role declared)", "conversation", "coordinator", "worker", "reader", "lander", "helper")
PACKAGES = {
    "full (no role declared)": {"reply": set(GROUPS), "spoken_index": True, "building_index": True},
    "conversation": {"reply": set(GROUPS), "spoken_index": True, "building_index": False},
    "coordinator": {"reply": {"spoken-record", "creates-sessions", "all"}, "spoken_index": False,
                    "building_index": True},
    "worker": {"reply": {"all"}, "spoken_index": False, "building_index": True},
    "reader": {"reply": {"all"}, "spoken_index": False, "building_index": True},
    "lander": {"reply": {"all"}, "spoken_index": False, "building_index": True},
    "helper": {"reply": {"all"}, "spoken_index": False, "building_index": False},
}


def tokens(text):
    return round(len(text.split()) * 1.3)


def gate_parts(text):
    """{slug or '#Heading-word': tokens} for each '### ' block the reply gate prints."""
    out = {}
    for block in re.split(r"\n(?=### )", text)[1:]:
        found = re.match(r"### (\S+)(?: \((\S+)\))?", block)
        head, source = found.group(1), found.group(2)
        key = head if re.fullmatch(r"[a-z0-9-]+", head) else "#" + head
        if source and source != "universal":
            key = "set:" + key                             # a set's rule is grouped by the set, never here
        out[key] = out.get(key, 0) + tokens(block)
    return out


def index_parts(agents):
    """(tokens outside the index, {slug: tokens} for the index's entries, tokens of the spoken block)."""
    start, end = agents.index("## Occasion index"), agents.index("## Standing instruction")
    index = agents[start:end]
    spoken = index.split("When a branch has done its job")[0]
    entries = {m.group(1): tokens(m.group(0)) for m in re.finditer(r"^  ([a-z0-9-]+) —.*$", index, re.M)}
    return tokens(agents[:start] + agents[end:]), entries, tokens(spoken)


def measure(agents, practices, gate):
    parts = gate_parts(gate)
    unclassified = sorted(k for k in parts if not k.startswith("set:")
                          and not any(k in g for g in GROUPS.values()))
    from_sets = sum(v for k, v in parts.items() if k.startswith("set:"))
    outside, entries, spoken = index_parts(agents)
    building = sum(v for k, v in entries.items() if k in BUILDING)
    whole = tokens(agents)                                 # the "When ...:" lines stay in every package
    rows = []
    for role in ROLES:
        pack = PACKAGES[role]
        reply = sum(v for k, v in parts.items() if any(k in GROUPS[g] for g in pack["reply"]))
        reply += from_sets if pack["reply"] == set(GROUPS) else 0   # a set's rules: full set until it groups them
        block = whole - (0 if pack["spoken_index"] else spoken) - (0 if pack["building_index"] else building)
        rows.append((role, block, tokens(practices), reply, block + tokens(practices) + reply))
    return rows, unclassified


def loaded(role, brief=False):
    """(what the reply gate prints for `role`, how many rules it held back)."""
    env = {k: v for k, v in os.environ.items() if k not in ("PRECEDENT_ROLE", "PRECEDENT_TRANSCRIPT_PATH")}
    cmd = [sys.executable, str(ROOT / "tools" / "precedent_gate.py"), "reply", "--role", role]
    out = subprocess.run(cmd + (["--brief"] if brief else []), cwd=ROOT, capture_output=True, text=True,
                         env=env).stdout
    found = re.search(r"^(\d+) rule\(s\) not loaded for role", out, re.M)
    return out, int(found.group(1)) if found else 0


def self_test():
    gate = "pre\n### one-rule (universal)\nsome words here\n### The first line\nfive more words in it\n"
    found = gate_parts(gate)
    assert set(found) == {"one-rule", "#The"} and found["#The"] > found["one-rule"] > 0
    agents = ("top words\n## Occasion index\n\"Drop it\": park-it — x\nWhen a branch has done its job\n"
              "  gates-fail-fast — cheap first\n  small-calls — make them\n## Standing instruction\nend")
    outside, entries, spoken = index_parts(agents)
    assert set(entries) == {"gates-fail-fast", "small-calls"} and spoken > 0
    rows, missing = measure(agents, "p", gate.replace("one-rule", "write-like-a-human"))
    assert not missing and rows[0][4] >= rows[3][4]       # the full set never loads less than a package
    assert measure(agents, "p", gate)[1] == ["one-rule"]   # an unclassified rule is named, never dropped
    print("role_package_measure self-test: gate blocks and index entries counted, the full set is the "
          "ceiling, an unclassified rule is named")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    practices_file = ROOT / ".precedent" / "SESSION_PRACTICES.md"
    practices = practices_file.read_text(encoding="utf-8") if practices_file.exists() else ""
    gate = subprocess.run([sys.executable, str(ROOT / "tools" / "precedent_gate.py"), "reply"], cwd=ROOT,
                          capture_output=True, text=True).stdout
    rows, unclassified = measure(agents, practices, gate)
    parts = gate_parts(gate)
    print("| Group | Rules | Tokens |\n|---|---|---|")
    for name, members in GROUPS.items():
        found = [k for k in parts if k in members]
        print(f"| {name} | {len(found)} | {sum(parts[k] for k in found):,} |")
    _, entries, spoken = index_parts(agents)
    print(f"Occasion index: spoken block {spoken:,} tokens; building entries "
          f"{sum(1 for k in entries if k in BUILDING)}, {sum(v for k, v in entries.items() if k in BUILDING):,} tokens\n")
    print("| Role | AGENTS.md block | Session practices | Reply gate | Total at start |")
    print("|---|---|---|---|---|")
    for role, block, prac, reply, total in rows:
        print(f"| {role} | {block:,} | {prac:,} | {reply:,} | {total:,} |")
    print("\nWhat each role loads now, measured from the gate itself (`precedent_gate.py reply --role R`, "
          "and `--brief` for the per-prompt summary; AGENTS.md is not filtered):\n")
    print("| Role | AGENTS.md | Session practices | Reply gate | Total at start | Per-prompt summary | Held back |")
    print("|---|---|---|---|---|---|---|")
    for role, label in (("full", "full (no role declared)"), ("conversation", "conversation"),
                        ("coordinator", "coordinator"), ("worker", "worker"), ("reader", "reader"),
                        ("lander", "lander"), ("helper", "helper")):
        full_text, held = loaded(role)
        brief, _ = loaded(role, brief=True)
        a, pr = tokens(agents), tokens(practices)
        print(f"| {label} | {a:,} | {pr:,} | {tokens(full_text):,} | {a + pr + tokens(full_text):,} | "
              f"{tokens(brief):,} | {held} |")
    if not practices:
        print("Session practices: the file was not there to read, so its column is 0.")
    if unclassified:
        print("Not in any group, so not counted for any package: " + ", ".join(unclassified))
        return 1
    return 0


if __name__ == "__main__":
    if any(a in ("--help", "-h") for a in sys.argv[1:]):
        print((__doc__ or "").strip())
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
