#!/usr/bin/env python3
"""Contract: reads the registry files named on the command line and writes nothing; exits 1 naming each
entry that lacks a required section or field, 2 when given nothing to read, 0 only when every file read
is whole.

The shape is spec/REGISTRY_SHAPE.md. One JSON file with five sections:

    choices      name -> value, says, fallback, decided_by, date
    inputs       name -> is, says, standing, decided_by, date, values_from, read_by
    assumptions  statuses, and a list of id, says, under, status, evidence
    statements   a list of id, says, figure, evidence
    figures      name -> says, owner            (and never a value)

    python3 tools/registry_shape.py path/to/registry.json [more.json ...]
    python3 tools/registry_shape.py --self-test

What it checks beyond presence: a name is not written twice in one section; a date is a real calendar date
written YYYY-MM-DD; an assumption's `under` names choices in this file and its `status` is one the file
declares; a statement's `figure` and nothing else names a figure in this file; a figure carries no value
of its own and names exactly one owner; and, when --root is given or the file sits in a git checkout, an
owner, `values_from` or `read_by` path exists. It does not judge whether a choice is a good one.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

SECTIONS = ("choices", "inputs", "assumptions", "statements", "figures")
CHOICE = ("value", "says", "fallback", "decided_by", "date")
INPUT = ("is", "says", "standing", "decided_by", "date", "values_from", "read_by")
ASSUMPTION = ("id", "says", "under", "status", "evidence")
STATEMENT = ("id", "says", "figure", "evidence")
FIGURE = ("says", "owner")
STANDINGS = ("swept", "held")
# A figure's number lives in its owning model's results; any of these on a figure is a second copy.
FIGURE_VALUE_KEYS = ("value", "values", "number", "amount")
# `fallback` may be null: a choice with nothing to fall back to says so by writing null.
MAY_BE_NULL = {"fallback"}


class Duplicate(Exception):
    pass


def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise Duplicate(key)
        seen[key] = value
    return seen


def _missing(entry, fields):
    out = []
    for field in fields:
        if field not in entry:
            out.append(field)
        elif entry[field] is None and field not in MAY_BE_NULL:
            out.append(field)
        elif isinstance(entry[field], (str, list)) and not entry[field]:
            out.append(field)
    return out


def _bad_date(text):
    if not isinstance(text, str):
        return True
    try:
        return datetime.date.fromisoformat(text).isoformat() != text
    except ValueError:
        return True


def _root_of(path):
    try:
        out = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=False)
    except OSError:
        return None
    return pathlib.Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def findings(reg, root=None):
    """Every way `reg` falls short of the shape, as plain sentences. `root` turns on the path checks."""
    found = []
    if not isinstance(reg, dict):
        return ["the file is not one JSON object"]
    for section in SECTIONS:
        if section not in reg:
            found.append(f"section '{section}' is missing")
    if not isinstance(reg.get("about"), str) or not reg.get("about"):
        found.append("'about' is missing: one sentence saying what this registry is the one place for")

    def paths(where, value):
        if root is None:
            return
        for p in ([value] if isinstance(value, str) else value or []):
            if isinstance(p, str) and not (root / p).exists():
                found.append(f"{where} names '{p}', which is not in the repository")

    choices = reg.get("choices")
    choices = choices if isinstance(choices, dict) else {}
    for name, entry in choices.items():
        if not isinstance(entry, dict):
            found.append(f"choices.{name} is not an object")
            continue
        for field in _missing(entry, CHOICE):
            found.append(f"choices.{name} lacks '{field}'")
        if "date" in entry and entry["date"] and _bad_date(entry["date"]):
            found.append(f"choices.{name}: date '{entry['date']}' is not a calendar date written YYYY-MM-DD")

    inputs = reg.get("inputs")
    inputs = inputs if isinstance(inputs, dict) else {}
    for name, entry in inputs.items():
        if not isinstance(entry, dict):
            found.append(f"inputs.{name} is not an object")
            continue
        for field in _missing(entry, INPUT):
            found.append(f"inputs.{name} lacks '{field}'")
        if entry.get("standing") and entry["standing"] not in STANDINGS:
            found.append(f"inputs.{name}: standing '{entry['standing']}' is not one of {', '.join(STANDINGS)}; "
                         "a decided input is a choice and moves to 'choices'")
        if "value" in entry:
            found.append(f"inputs.{name} types a value; an undecided input's values are read from the "
                         "results of the script named in 'values_from'")
        if entry.get("date") and _bad_date(entry["date"]):
            found.append(f"inputs.{name}: date '{entry['date']}' is not a calendar date written YYYY-MM-DD")
        if name in choices:
            found.append(f"'{name}' is both a choice and an undecided input; it is one or the other")
        paths(f"inputs.{name}.values_from", entry.get("values_from"))
        paths(f"inputs.{name}.read_by", entry.get("read_by"))

    figures = reg.get("figures")
    figures = figures if isinstance(figures, dict) else {}
    for name, entry in figures.items():
        if not isinstance(entry, dict):
            found.append(f"figures.{name} is not an object")
            continue
        for field in _missing(entry, FIGURE):
            found.append(f"figures.{name} lacks '{field}'")
        if "owner" in entry and entry["owner"] and not isinstance(entry["owner"], str):
            found.append(f"figures.{name}: 'owner' names more than one thing; a figure has exactly one owning model")
        for key in FIGURE_VALUE_KEYS:
            if key in entry:
                found.append(f"figures.{name} carries '{key}'; the registry holds no figure of its own, "
                             "the owning model's results do")
        if isinstance(entry.get("owner"), str):
            paths(f"figures.{name}.owner", entry["owner"])

    assumptions = reg.get("assumptions")
    if "assumptions" in reg and not isinstance(assumptions, dict):
        found.append("'assumptions' is not an object with 'statuses' and 'list'")
    assumptions = assumptions if isinstance(assumptions, dict) else {}
    statuses = assumptions.get("statuses")
    if "assumptions" in reg and (not isinstance(statuses, list) or not statuses):
        found.append("assumptions.statuses is missing: the words an assumption's status may take")
    if "assumptions" in reg and not isinstance(assumptions.get("list"), list):
        found.append("assumptions.list is missing")
    seen = set()
    for i, entry in enumerate(assumptions.get("list") or []):
        label = f"assumptions.list[{i}]"
        if not isinstance(entry, dict):
            found.append(f"{label} is not an object")
            continue
        label = f"assumption '{entry.get('id', i)}'"
        for field in _missing(entry, ASSUMPTION):
            found.append(f"{label} lacks '{field}'")
        if entry.get("id") is not None and entry["id"] in seen:
            found.append(f"{label} is listed twice")
        seen.add(entry.get("id"))
        if isinstance(statuses, list) and entry.get("status") and entry["status"] not in statuses:
            found.append(f"{label}: status '{entry['status']}' is not one this file declares")
        under = entry.get("under")
        if under and not isinstance(under, list):
            found.append(f"{label}: 'under' is a list of choice names")
        for choice in under if isinstance(under, list) else []:
            if choice not in choices:
                found.append(f"{label} is listed under '{choice}', which is not a choice in this file")

    statements = reg.get("statements")
    if "statements" in reg and not isinstance(statements, list):
        found.append("'statements' is not a list")
    seen = set()
    for i, entry in enumerate(statements if isinstance(statements, list) else []):
        if not isinstance(entry, dict):
            found.append(f"statements[{i}] is not an object")
            continue
        label = f"statement '{entry.get('id', i)}'"
        for field in _missing(entry, STATEMENT):
            found.append(f"{label} lacks '{field}'")
        if entry.get("id") is not None and entry["id"] in seen:
            found.append(f"{label} is listed twice")
        seen.add(entry.get("id"))
        if isinstance(entry.get("figure"), str) and entry["figure"] not in figures:
            found.append(f"{label} is measured by '{entry['figure']}', which no model owns under 'figures'")
        for key in FIGURE_VALUE_KEYS:
            if key in entry:
                found.append(f"{label} carries '{key}'; a statement points at a figure and holds none")
    return found


def check_file(path, root=None):
    path = pathlib.Path(path)
    try:
        reg = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)
    except Duplicate as dup:
        return [f"'{dup}' is written twice in one section; an entry has one place"]
    except (OSError, ValueError) as err:
        return [f"cannot be read as JSON: {err}"]
    return findings(reg, root if root is not None else _root_of(path.resolve()))


def self_test():
    """Both directions: the whole registry passes, and each planted fault is named."""
    good = {
        "about": "x",
        "choices": {"c": {"value": "a", "says": "s", "fallback": None, "decided_by": "p", "date": "2026-01-02"}},
        "inputs": {"i": {"is": "q", "says": "s", "standing": "swept", "decided_by": "nobody",
                         "date": "2026-01-02", "values_from": "m.py", "read_by": ["m.py"]}},
        "assumptions": {"statuses": ["run", "none"],
                        "list": [{"id": "a", "says": "s", "under": ["c"], "status": "none", "evidence": "e"}]},
        "statements": [{"id": "s", "says": "s", "figure": "f", "evidence": "e"}],
        "figures": {"f": {"says": "s", "owner": "m.py"}},
    }
    assert findings(good) == [], findings(good)

    def planted(change, expect):
        reg = json.loads(json.dumps(good))
        change(reg)
        got = findings(reg)
        assert any(expect in line for line in got), (expect, got)

    planted(lambda r: r.pop("figures"), "section 'figures' is missing")
    planted(lambda r: r["choices"]["c"].pop("decided_by"), "choices.c lacks 'decided_by'")
    planted(lambda r: r["choices"]["c"].pop("fallback"), "choices.c lacks 'fallback'")
    planted(lambda r: r["choices"]["c"].update(date="2026-02-30"), "not a calendar date")
    planted(lambda r: r["inputs"]["i"].update(value=3), "types a value")
    planted(lambda r: r["inputs"]["i"].update(standing="decided"), "moves to 'choices'")
    planted(lambda r: r["assumptions"]["list"][0].update(under=["gone"]), "not a choice in this file")
    planted(lambda r: r["assumptions"]["list"][0].update(status="maybe"), "not one this file declares")
    planted(lambda r: r["statements"][0].update(figure="gone"), "which no model owns")
    planted(lambda r: r["figures"]["f"].update(value=7), "holds no figure of its own")
    planted(lambda r: r["figures"]["f"].update(owner=["m.py", "n.py"]), "exactly one owning model")
    try:
        json.loads('{"figures": {"f": 1, "f": 2}}', object_pairs_hook=_no_duplicates)
    except Duplicate:
        pass
    else:
        raise AssertionError("a name written twice was read without complaint")
    print("registry_shape self-test: the whole registry passes and 12 planted faults are each named")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="*", help="registry files to check")
    parser.add_argument("--root", help="check that owner and reader paths exist under this directory")
    parser.add_argument("--no-paths", action="store_true", help="skip the path checks (a starter file's owners do not exist)")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.files:
        print("registry_shape: no registry file named, so nothing was checked", file=sys.stderr)
        return 2
    failed = False
    for name in args.files:
        if args.no_paths:
            path = pathlib.Path(name)
            try:
                reg = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)
                found = findings(reg)
            except Duplicate as dup:
                found = [f"'{dup}' is written twice in one section; an entry has one place"]
            except (OSError, ValueError) as err:
                found = [f"cannot be read as JSON: {err}"]
        else:
            found = check_file(name, pathlib.Path(args.root) if args.root else None)
        for line in found:
            print(f"{name}: {line}")
        failed = failed or bool(found)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
