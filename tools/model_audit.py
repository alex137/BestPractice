#!/usr/bin/env python3
"""Runs each computing script's own self-assertions and checks the figures it recites

model_audit -- run each computing script's self-assertions, and check the
figures its authoritative source documents recite (practice: scripts-assert-properties).

The failure mode this kills is NOT a stale copy, and that is the whole point.
In the incident that produced this tool, a script published results out by a
third at one input and by more than 3x at another. The constant it started from
was correct, correctly labelled, and identical in the two sibling scripts that
also used it -- one of which stated the governing property in its own docstring.
A shared constants module would have handed it the right number and the defect
would have survived, because the defect was in the TRANSFORMATION applied after
import: a scaling law applied to a quantity whose defining property is that it
does not scale.

So the check that matters is not "do the numbers match" but "does the output
satisfy the properties it must satisfy". And the edge that mattered was not
document-vs-script (computed-numbers-in-scripts' sync gate covers that, and it faithfully
published the wrong number) but SCRIPT-VS-SOURCE-DOCUMENT: the authoritative
document recited the correct figure for exactly the case the script got wrong,
and nothing compared them. The most carefully reasoned documents in a repo are
often checked by nothing.

A script may declare either or both of:

    def self_check() -> list[str]
        Property assertions on its own outputs. Returns failure descriptions;
        empty list means pass. Assert INVARIANTS, not values -- an invariance,
        a monotonicity, a conservation, a ratio held by construction. A value
        comparison cannot catch a correct input transformed by a wrong law.

    ANCHORS = [(label, recited_lo, recited_hi, callable -> (lo, hi)), ...]
    def check_anchors() -> (passes, failures)
        Figures RECITED IN AN AUTHORITATIVE SOURCE DOCUMENT that this script
        must reproduce. Label each with the document and section reciting it.
        Compare by band OVERLAP, not equality, when either side is an estimate.

An anchor failure means a script and a document of record disagree. That is
always worth a human's attention, and it resolves in both directions: the script
may be wrong (the origin incident), the document may need amending, or -- the
case that is pure profit -- the recited figure may carry an assumption the
document never stated, in which case the unconditional figure is the one
anything must actually be sized to. NEVER silently refit an anchor to make it
pass; record which way it resolved. An anchor quietly widened to pass is worse
than no anchor, because it now certifies the thing it stopped checking.

    python3 tools/model_audit.py            # gate: fail on any failure
    python3 tools/model_audit.py --list     # what is instrumented
    python3 tools/model_audit.py --verbose  # show passing anchors too

Run it with the repo's other pre-commit gates.

Scope note: instrumentation is deliberately not required of every script. It is
warranted where a script CONSUMES OR RE-DERIVES a quantity another script or an
authoritative document owns -- that is where this failure class lives. Scripts
that own their numbers end to end need nothing. INSTRUMENTED below is the
explicit list; the audit warns when a listed script carries no assertions, and
ignores everything else.
"""


import argparse
import io
import json
import os
import tempfile
import pathlib
import importlib.util
import sys
import traceback
from pathlib import Path

def find_root(start):
    """Repo root by .git discovery, so the tool works at any install depth."""
    p = Path(start).resolve()
    for parent in [p, *p.parents]:
        if (parent / ".git").exists():
            return parent
    return p.parents[1]


ROOT = find_root(__file__)
# Where this file physically sits -- <repo>/tools/ in a loader install,
# <repo>/process/upstream/tools/ in the classic vendoring one. See the
# INSTRUMENTED loop for why the difference matters.
HERE = Path(__file__).resolve()

# Scripts expected to carry self_check() and/or ANCHORS: those that consume or
# re-derive a quantity owned by another script or recited in an authoritative
# source document. Add a script here when it starts depending on a derived
# quantity it does not itself own.
INSTRUMENTED = [
    # Re-derives the catalogue figures that spec/ and the plan recite.
    "tools/catalogue_stats.py",
    # "scripts/some_model.py",
    # Add a script here when it starts consuming or re-deriving a quantity
    # another script or an authoritative document owns.
]

# A CONSUMER'S AUDIT IS ITS OWN FILE (2026-10-01). The list above is
# BestPractice's, and this file is vendored: a consumer that copied it into
# its tools/ had precedent_check.py's scripts-assert-properties audit
# BestPractice's list there ("tools/catalogue_stats.py ... absent"), and a
# hand edit of the list is refused by the engine refresh. So where this repo
# holds a vendored engine (tools/ENGINE_MANIFEST.json), its configuration is
# read from tools/model_audit_host.json, the same shape as doc_sync's
# tools/doc_sync_pairs.json:
#   {"scripts": [...]}  -- the repo's INSTRUMENTED list, or
#   {"shim": "path/to/shim.py"} -- a host shim that loads this engine and
#                          sets everything itself; running this file runs it.
# A repo with no such file has nothing instrumented. BestPractice, which
# vendors nothing into itself, keeps the list above.
HOST_FILE = "tools/model_audit_host.json"


def _host_config():
    """-> the consumer's configuration dict, or None where the list above is
    this repo's own (BestPractice itself)."""
    if not (ROOT / "tools" / "ENGINE_MANIFEST.json").is_file():
        return None
    f = ROOT / HOST_FILE
    if not f.is_file():
        return {}
    try:
        cfg = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"model_audit FAIL: {HOST_FILE} is not valid JSON ({e})")
    if not isinstance(cfg, dict) or not (
            isinstance(cfg.get("scripts", []), list)
            and all(isinstance(x, str) and x for x in cfg.get("scripts", []))
            and isinstance(cfg.get("shim", ""), str)):
        sys.exit(f"model_audit FAIL: {HOST_FILE} must be an object with a "
                 f"\"scripts\" list of paths or a \"shim\" path")
    return cfg


_HOST = _host_config()
if _HOST is not None:
    INSTRUMENTED = list(_HOST.get("scripts") or [])


def load(path: Path):
    """Import a model. Some print at module level; swallow that so the audit's
    own output stays readable."""
    # One copy of a model per process: when another audited model has
    # already imported this file under its own name, audit that module;
    # otherwise load it under its own name, so a model imported later by
    # name gets this copy. Two copies of one model share every module they
    # both import, and a cache in a shared module then carries state from
    # one copy's rows into the other's (found when a model began importing
    # a second model that imports the first: its self-check passed alone
    # and failed under the audit).
    prior = sys.modules.get(path.stem)
    if prior is not None and pathlib.Path(getattr(prior, "__file__", "") or "").resolve() == path.resolve():
        return prior, None
    name = path.stem if prior is None else f"_ma_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    # Register before executing (the importlib recipe): a model that
    # fans its solve out over a multiprocessing pool pickles its worker
    # by module name, and an unregistered module cannot be resolved in
    # the workers.
    sys.modules[spec.name] = mod
    sys.path.insert(0, str(path.parent))
    real_stdout, sys.stdout = sys.stdout, io.StringIO()
    try:
        spec.loader.exec_module(mod)
        return mod, None
    except Exception:
        sys.modules.pop(spec.name, None)
        return None, traceback.format_exc(limit=3)
    finally:
        sys.stdout = real_stdout
        sys.path.pop(0)


# ---------------------------------------------------------------------------
# Undecided-constants guard (practice: constants-are-risk-inputs). A
# module-level constant in an instrumented script whose attached comments
# claim a settled status must be named in the host's constants register (as
# a risk input, a banded setting, or an explicit exclusion) or carry
# '# doctrine-ok: <reason>'.
# Hosts set CONSTANTS_REGISTER to the register's repo-relative path; left
# None, the check is skipped.
CONSTANTS_REGISTER = None
SETTLED_WORDS = ("doctrine", "as built", "settled")


# ---------------------------------------------------------------------------
# The changed-only gate (--changed). A model's self-check and anchors can only
# move when its own code or code it loads moves, so a turn that touched a
# few models audits those, and the full run stays the pre-merge gate. The
# closure is static: import statements resolved to files in the repo, the
# model's own directory first, then SEARCH_DIRS -- and, for the engines
# under ALWAYS_FULL_PREFIXES, which a shim loads by path and no import
# statement names, any engine whose file name (`table_fmt.py`) a string in
# the closure spells -- the path a loader is handed. A comment or docstring
# that mentions one does not count: followed that loosely, every engine's
# prose names another and the closure is the whole of tools/.
# Hosts set BASE_REF (the ref the branch is compared with) and SEARCH_DIRS.
#
# Until 2026-10-02 any changed .py under those prefixes audited every model.
# A consumer's Update Vendors rewrites a dozen engine files under tools/ that
# no model loads (the lint, the view builder, checkin.py), and so every merge
# carrying one re-audited all 59 of its models. Now an engine change selects
# only the models whose closure names it; a change to a file no model loads
# -- a manifest, a blocklist, an engine nothing names -- selects none.
BASE_REF = "origin/HEAD"
SEARCH_DIRS = []
ALWAYS_FULL_PREFIXES = ("process/", "tools/")


def _git(*args):
    import subprocess
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def changed_files(base=None):
    """Repo-relative paths changed on this branch against the merge base with
    `base`, plus uncommitted and untracked changes. None when git cannot say
    (no such ref): the caller then audits everything."""
    base = base or BASE_REF
    mb = _git("merge-base", "HEAD", base)
    if not mb:
        return None
    out = set()
    for args in (("diff", "--name-only", mb), ("diff", "--name-only"),
                 ("ls-files", "--others", "--exclude-standard")):
        txt = _git(*args)
        if txt is None:
            return None
        out.update(x for x in txt.splitlines() if x)
    return out


def engine_index():
    """{name: [paths]} of the .py files under ALWAYS_FULL_PREFIXES -- the
    engines a shim may load by path, keyed by the name a loader would
    spell. A name starting with `_` (`__init__`) is left out: every file
    says it."""
    out = {}
    for args in (("ls-files", "--", *ALWAYS_FULL_PREFIXES),
                 ("ls-files", "--others", "--exclude-standard", "--", *ALWAYS_FULL_PREFIXES)):
        for rel in (_git(*args) or "").splitlines():
            stem = Path(rel).stem
            if rel.endswith(".py") and not stem.startswith("_"):
                out.setdefault(stem, []).append((ROOT / rel).resolve())
    return out


_PY_NAME = r"([A-Za-z0-9_]+)\.py\b"


def _named_py_files(text):
    """The `X` of every `X.py` a string literal in `text` spells, docstrings
    left out -- the files a loader may be handed by path."""
    import ast, re
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set(re.findall(_PY_NAME, text))
    docs = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(getattr(body[0], "value", None), ast.Constant):
            docs.add(id(body[0].value))
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in docs and ".py" in node.value:
            out.update(re.findall(_PY_NAME, node.value))
    return out


def import_closure(path, engines=None, _cache=None):
    """The repo files a script loads, transitively: import statements
    resolved against its own directory, then SEARCH_DIRS; and, with
    `engines` (engine_index()), every engine whose file name a string in
    the closure spells."""
    import re
    imp = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)", re.M)
    dirs = [ROOT / d for d in SEARCH_DIRS]
    cache = {} if _cache is None else _cache
    seen, todo = set(), [Path(path).resolve()]
    while todo:
        q = todo.pop()
        if q in seen or not q.exists():
            continue
        seen.add(q)
        if q not in cache:
            text = q.read_text(errors="replace")
            cache[q] = (imp.findall(text), _named_py_files(text) if engines else None)
        imports, named = cache[q]
        for name in imports:
            for d in [q.parent, *dirs]:
                c = d / f"{name}.py"
                if c.exists():
                    if c.resolve() not in seen:
                        todo.append(c.resolve())
                    break
        if engines:
            if named is None:
                named = _named_py_files(q.read_text(errors="replace"))
                cache[q] = (imports, named)
            for name in named & engines.keys():
                todo += [e for e in engines[name] if e not in seen]
    return seen


def select_changed(scripts, base=None):
    """(the scripts whose closure holds a changed file, a note). Every
    script when git cannot say."""
    ch = changed_files(base)
    if ch is None:
        return list(scripts), f"--changed: no merge base with {base or BASE_REF}; auditing all"
    # The memo plumbing a host lists for the ledger (LEDGER_IGNORE, below)
    # reaches every model and decides none of their answers, so a change to
    # it selects none of them either.
    ch = {c for c in ch if c not in LEDGER_IGNORE}
    chp = {(ROOT / c).resolve() for c in ch if c.endswith(".py")}
    engines = engine_index() if any(c.startswith(ALWAYS_FULL_PREFIXES) for c in ch
                                    if c.endswith(".py")) else None
    cache, keep = {}, []
    for rel in scripts:
        p = ROOT / rel
        if p.exists() and import_closure(p, engines, cache) & chp:
            keep.append(rel)
    return keep, (f"--changed: {len(keep)} of {len(scripts)} instrumented script(s) load "
                  f"code changed against {base or BASE_REF}; the full run is the merge gate")


def self_check_changed():
    """-> [failure]: --changed against a scratch repository. A model, a
    shim it imports, and the engine the shim loads by path; then one change
    at a time, each asserting which models it selects."""
    import subprocess, tempfile
    global ROOT, SEARCH_DIRS, LEDGER_IGNORE
    saved = ROOT, SEARCH_DIRS, LEDGER_IGNORE
    fails = []
    with tempfile.TemporaryDirectory(prefix="model-audit-changed-") as tmp:
        root = Path(tmp)
        files = {
            "models/a_model.py": "import fmt_shim\nX = 1\n",
            "models/b_model.py": "_m = 'tools/memo_store.py'\nY = 2\n",
            "models/fmt_shim.py": '"""Formats as tools/doc_lint.py would."""\n'
                                  "import importlib.util\n"
                                  "_p = 'tools/table_fmt.py'  # loaded by path\n",
            "tools/table_fmt.py": "# doc_lint.py has the same rule\nZ = 3\n",
            "tools/doc_lint.py": "W = 4\n",
            "tools/memo_store.py": "V = 5\n",
            "process/manifest.json": "{}\n",
            "process/scrub_blocklist.txt": "word\n",
        }
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        env = {**__import__("os").environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
               "PRECEDENT_ALLOW_ANY_AUTHOR": "1"}
        g = lambda *a: subprocess.run(["git", "-C", tmp, "-c", "core.hooksPath=/dev/null", *a],
                                      capture_output=True, text=True, env=env)
        g("init", "-q", "-b", "main")
        g("add", "-A")
        g("commit", "-qm", "base")
        base = g("rev-parse", "HEAD").stdout.strip()
        scripts = ["models/a_model.py", "models/b_model.py"]
        cases = [
            ("a manifest and a blocklist only", ["process/manifest.json",
                                                 "process/scrub_blocklist.txt"], []),
            ("an engine no model loads", ["tools/doc_lint.py"], []),
            ("the engine a shim loads by path", ["tools/table_fmt.py"], ["models/a_model.py"]),
            ("memo plumbing the host lists", ["tools/memo_store.py"], []),
            ("a model itself", ["models/b_model.py"], ["models/b_model.py"]),
        ]
        try:
            ROOT, SEARCH_DIRS, LEDGER_IGNORE = root, [], ("tools/memo_store.py",)
            for what, touched, want in cases:
                g("checkout", "-q", base, "--", ".")
                for rel in touched:
                    with open(root / rel, "a") as fh:
                        fh.write("# changed\n")
                got, _note = select_changed(scripts, base)
                if sorted(got) != sorted(want):
                    fails.append(f"--changed, {what}: selected {got}, want {want}")
        finally:
            ROOT, SEARCH_DIRS, LEDGER_IGNORE = saved
    return fails


def self_check_jobs():
    """-> [failure]: the ledger run on a scratch repository. The verdict and
    the facts are the same one script at a time and several at once; an
    audit that finishes is on disk while a slower one listed BEFORE it is
    still running; and the time-left figure is never under the slowest
    script left."""
    import contextlib, io, json, tempfile
    global ROOT, LEDGER, REACH_DIRS, LEDGER_IGNORE
    saved = ROOT, LEDGER, REACH_DIRS, LEDGER_IGNORE
    fails = []
    quick = "def self_check():\n    return []\n\n\ndef check_anchors():\n    return ['fig'], []\n"
    files = {
        "models/quick_a.py": quick,
        "models/quick_b.py": quick.replace("'fig'", "'fig', 'fig2'"),
        "models/bare.py": "X = 1\n",
        "models/fails.py": "def self_check():\n    return ['planted']\n",
    }
    # listed first and slower: it looks for the quick script's fact on disk
    slow = ("import pathlib, time\n\n\ndef self_check():\n"
            "    led = pathlib.Path(__file__).resolve().parents[1] / 'facts.jsonl'\n"
            "    for _ in range(100):\n"
            "        if led.is_file() and 'models/quick_a.py' in led.read_text():\n"
            "            return []\n"
            "        time.sleep(0.1)\n"
            "    return ['the quick audit was not saved while this one ran']\n")

    def run(root, scripts, jobs):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            got = audit_with_ledger(scripts, full=True, jobs=jobs)
        facts = []
        for ln in (root / "facts.jsonl").read_text().splitlines():
            f = json.loads(ln)
            f.pop("secs", None)                   # a time, not a finding
            facts.append(f)
        return got, facts, buf.getvalue()

    try:
        with tempfile.TemporaryDirectory(prefix="model-audit-jobs-") as tmp:
            root = Path(tmp).resolve()
            for rel, text in files.items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text)
            ROOT, LEDGER, REACH_DIRS, LEDGER_IGNORE = root, "facts.jsonl", ("models",), ()
            scripts = sorted(files) + ["models/absent.py"]
            one, facts1, _ = run(root, scripts, 1)
            (root / "facts.jsonl").unlink()
            many, facts4, out = run(root, scripts, 4)
            if one != many:
                fails.append(f"--jobs: the verdict differs, 1 at once {one}, 4 at once {many}")
            if facts1 != facts4:
                fails.append("--jobs: the facts recorded differ between 1 at once and 4 at once")
            if len(facts1) != 3:
                fails.append(f"--jobs: {len(facts1)} fact(s) recorded, want the 3 clean audits "
                             f"(a failing and an absent script get none)")
            if len(one[0]) != 2 or one[2:] != (3, 3):
                fails.append(f"--jobs: verdict {one}, want 2 failures, 3 checked, 3 anchors")
            if "plan: 4 script(s) to audit, 4 at once" not in out:
                fails.append(f"--jobs: no plan line before the run: {out.splitlines()[:2]}")
            (root / "models/slow.py").write_text(slow)
            (root / "facts.jsonl").unlink()
            got, _, _ = run(root, ["models/slow.py", "models/quick_a.py"], 2)
            if got[0]:
                fails.append(f"settle as finished: {got[0]}")
            # second run: every clean fact holds, nothing is audited
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                audit_with_ledger(["models/quick_a.py", "models/quick_b.py"], jobs=2)
            if "auditing 1" not in buf.getvalue():      # quick_b's fact went with the unlink above
                fails.append(f"a held fact was audited again: {buf.getvalue()!r}")
    finally:
        ROOT, LEDGER, REACH_DIRS, LEDGER_IGNORE = saved
    # 100 s of compute left over 4 workers is 25 s, but one script has 90 s to go
    if time_left([(100.0, 0.0)], [5.0, 5.0], 4, 10.0) != 90.0:
        fails.append("time_left: under the slowest script left")
    if time_left([(10.0, 0.0), (10.0, 0.0)], [40.0] * 8, 2, 0.0) != 170.0:
        fails.append("time_left: not the compute left shared over the workers")
    if time_left([(None, 0.0)], [None], 2, 5.0) is not None:
        fails.append("time_left: a figure from no recorded time")
    return fails


def check_constants_register():
    import re
    if not CONSTANTS_REGISTER:
        return []
    reg_path = ROOT / CONSTANTS_REGISTER
    if not reg_path.exists():
        return [f"constants register missing: {CONSTANTS_REGISTER}"]
    register = reg_path.read_text()
    cdef = re.compile(r"^([A-Z][A-Z0-9_]{2,}) = ")
    fails = []
    for rel in INSTRUMENTED:
        path = ROOT / rel
        if not path.exists() or not rel.endswith(".py"):
            continue
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            m = cdef.match(line)
            if not m:
                continue
            name = m.group(1)
            texts = []
            # Preceding block: column-0 comments only -- an indented comment
            # above a def is the previous constant's trailing continuation.
            j = i - 1
            while j >= 0 and lines[j].startswith("#"):
                texts.append(lines[j]); j -= 1
            texts.append(line)
            j = i + 1
            while j < len(lines) and lines[j].lstrip().startswith("#"):
                texts.append(lines[j]); j += 1
            blob = "\n".join(texts).lower()
            if not any(w in blob for w in SETTLED_WORDS):
                continue
            if "doctrine-ok" in blob or name in register:
                continue
            fails.append(
                f"[constants] {rel}: {name} wears a settled label but is not "
                f"named in {CONSTANTS_REGISTER} -- register it as a risk "
                "input (or an exclusion with its reason), or mark the line "
                "'# doctrine-ok: <reason>'")
    return fails


# ---------------------------------------------------------------------------
# The ledger (fact_ledger.py, beside this file). With LEDGER set, each model
# is audited in a process of its own under the reads hook, and a clean
# audit records a fact: the fingerprint of the code its self_check() and
# check_anchors() reach, the files they read, and the result. A model whose
# fact holds is not run again -- the audit of an unchanged tree takes the
# time to fingerprint it, not the time to re-solve every model. Models run
# side by side (--jobs N, else MODEL_AUDIT_JOBS, else the CPU count); a
# failing audit is never recorded, so it runs every time until it passes.
# Hosts set LEDGER (repo-relative, `merge=union`), REACH_DIRS and
# LEDGER_IGNORE as for doc_sync.
#
# EACH AUDIT IS SETTLED AS IT FINISHES (2026-11-29). The pool's results were
# read in list order and the ledger saved once, after the last one: a script
# that took ninety minutes held back the line of every quicker script listed
# after it, so the log of a run on four processors read as one script at a
# time, and a run stopped at a time limit recorded none of the audits it had
# finished and repeated them all. Now a result is reported and its fact
# saved the moment its process exits, whatever the list order; the verdict
# is still assembled in list order, so the report reads the same at any
# --jobs. Each fact carries the seconds its audit took, which is what the
# plan line before the run and the time-left figure during it are made of
# (practice: slow-steps-report-and-cache).
LEDGER = None
REACH_DIRS = ()
LEDGER_IGNORE = ()


def _run_one(path, out):
    """The child of a ledger run: one model's self-check and anchors."""
    import json
    res = {"failures": [], "passes": [], "has_sc": False, "has_an": False, "error": None}
    mod, err = load(path)
    if err:
        res["error"] = err
    else:
        res["has_sc"] = callable(getattr(mod, "self_check", None))
        res["has_an"] = callable(getattr(mod, "check_anchors", None))
        if res["has_sc"]:
            try:
                res["failures"] += [f"[self_check] {{rel}}: {f}" for f in (mod.self_check() or [])]
            except Exception:
                res["failures"].append(f"[self_check] {{rel}} raised:\n{traceback.format_exc(limit=2)}")
        if res["has_an"]:
            try:
                passes, fails = mod.check_anchors()
                res["passes"] = [str(p) for p in passes]
                res["failures"] += [f"[anchor] {{rel}}: {f}" for f in fails]
            except Exception:
                res["failures"].append(f"[anchors] {{rel}} raised:\n{traceback.format_exc(limit=2)}")
    json.dump(res, open(out, "w"))


def _ledger():
    spec = importlib.util.spec_from_file_location("_model_audit_fact_ledger", Path(__file__).resolve().parent / "fact_ledger.py")
    fl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fl)
    return fl.Ledger(ROOT, LEDGER, REACH_DIRS, LEDGER_IGNORE)


def _audit_entries(path):
    import ast
    top = ast.parse(path.read_text()).body
    names = set()
    for st in top:
        # defined here, assigned, or imported from another module: the key
        # follows the name wherever it is bound
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(st.name)
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            names.update(a.asname or a.name for a in st.names)
        elif isinstance(st, ast.Assign):
            names.update(t.id for t in st.targets if isinstance(t, ast.Name))
    ents = [n for n in ("self_check", "check_anchors") if n in names]
    # no self-check the key can name: every name the script binds stands
    # in, so the key is never empty
    return ents or sorted(names)


def _mins(secs):
    return f"{secs / 60:.1f} min"


def plan_line(todo_secs, jobs):
    """What a run is about to audit and, from the times earlier audits
    recorded, roughly what it costs -- printed before the first one starts.
    `todo_secs`: [(script, seconds its last audit took, or None)]."""
    known = [(t, rel) for rel, t in todo_secs if t is not None]
    unknown = len(todo_secs) - len(known)
    line = f"model_audit: plan: {len(todo_secs)} script(s) to audit, {max(1, jobs)} at once"
    if known:
        total = sum(t for t, _ in known)
        slow = sorted(known, reverse=True)[:3]
        est = max(total / max(jobs, 1), slow[0][0])
        line += (f"; the {len(known)} with a recorded time took {_mins(total)} of compute, "
                 f"about {_mins(est)} here; slowest: "
                 + ", ".join(f"{pathlib.PurePath(rel).name} {_mins(t)}" for t, rel in slow))
    if unknown:
        line += f"; {unknown} with no recorded time"
    return line


def time_left(running, waiting, jobs, now):
    """Seconds until the run should finish, or None when no script still to
    finish has a recorded time. `running`: [(seconds its last audit took or
    None, when it started)]; `waiting`: [seconds or None] for the scripts
    not started. The estimate is the larger of the compute left shared over
    the workers and the longest single script left: no number of workers
    finishes sooner than the slowest script."""
    left = [max(0.0, t - (now - began)) for t, began in running if t is not None]
    left += [t for t in waiting if t is not None]
    if not left:
        return None
    return max(sum(left) / max(jobs, 1), max(left))


HEARTBEAT_S = 60.0


def audit_with_ledger(scripts, full=False, verbose=False, jobs=None):
    """(failures, warnings, checked, anchors_ok) for `scripts`, each audited
    in its own process unless its fact holds, `jobs` at a time."""
    import concurrent.futures
    import json
    import subprocess
    import time
    led = _ledger()
    todo, held = [], {}
    missing = {}
    t0 = time.time()
    led.begin()
    try:
        for rel in scripts:
            path = ROOT / rel
            if not path.exists():
                path = HERE.parent / pathlib.PurePath(rel).name
            if not path.exists():
                missing[rel] = f"MISSING: {rel} listed in INSTRUMENTED but absent from both {ROOT} and {HERE.parent}"
                continue
            prel = str(path.resolve().relative_to(ROOT.resolve())) if ROOT.resolve() in path.resolve().parents else rel
            code = led.code_key(prel, _audit_entries(path), b"model-audit")
            f = None if full else led.find("#audit", prel, code)
            if f is not None:
                held[rel] = f["result"]
                continue
            last = [x.get("secs") for x in led.facts.get(("#audit", prel), []) if x.get("secs") is not None]
            todo.append((rel, prel, path, code, last[-1] if last else None))
    finally:
        led.end()
    jobs = max(1, min(jobs or int(os.environ.get("MODEL_AUDIT_JOBS", "0") or 0) or os.cpu_count() or 1,
                      max(len(todo), 1)))
    print(f"model_audit: ledger: {len(held)} of {len(held) + len(todo)} script(s) unchanged since their last clean "
          f"audit ({time.time() - t0:.1f} s); auditing {len(todo)}", flush=True)
    if todo:
        print(plan_line([(rel, secs) for rel, _, _, _, secs in todo], jobs), flush=True)

    began = {}

    def one(item):
        rel, prel, path, code, _ = item
        fd, out = tempfile.mkstemp(suffix=".json"); os.close(fd)
        fd, reads = tempfile.mkstemp(suffix=".reads"); os.close(fd)
        try:
            t = began[rel] = time.time()
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--_one", str(path), out],
                               capture_output=True, text=True, env=led.hook_env(reads), cwd=str(ROOT))
            try:
                res = json.load(open(out))
            except (OSError, ValueError):
                res = {"failures": [], "passes": [], "has_sc": False, "has_an": False,
                       "error": f"the audit process exited {r.returncode}:\n{r.stderr[-2000:]}"}
            return res, led.parse_reads(reads), time.time() - t
        finally:
            os.unlink(out)
            os.unlink(reads)

    results = dict(held)
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(one, item): item for item in todo}
        pending = set(futs)
        done = 0
        while pending:
            finished, pending = concurrent.futures.wait(
                pending, timeout=HEARTBEAT_S, return_when=concurrent.futures.FIRST_COMPLETED)
            now = time.time()
            running = [futs[f] for f in pending if futs[f][0] in began]
            waiting = [futs[f][4] for f in pending if futs[f][0] not in began]
            left = time_left([(it[4], began[it[0]]) for it in running], waiting, jobs, now)
            clock = ""
            if now - start >= 60:                 # a run over a minute says where it is
                clock = (f" · {_mins(now - start)} elapsed"
                         + (f" · ≈{_mins(left)} left" if left is not None else
                            (" · time left unknown: no recorded time" if pending else "")))
            for f in finished:
                rel, prel, path, code, _ = futs[f]
                res, reads, took = f.result()
                done += 1
                print(f"model_audit: [{done}/{len(todo)}] {rel} ({took:.0f} s){clock}", flush=True)
                res["failures"] = [x.replace("{rel}", rel) for x in res["failures"]]
                results[rel] = res
                if not res["error"] and not res["failures"] and reads is not None:
                    # settled now: a run stopped after this line keeps this audit
                    led.put(led.make("#audit", prel, prel, code, json.dumps(res, sort_keys=True), reads,
                                     result=res, secs=round(took, 1)))
                    led.save()
            if not finished and running:
                print(f"model_audit: [{done}/{len(todo)}] still running: "
                      + ", ".join(f"{pathlib.PurePath(it[0]).name} ({_mins(now - began[it[0]])})"
                                  for it in sorted(running, key=lambda it: began[it[0]]))
                      + (f"; {len(waiting)} waiting" if waiting else "") + clock, flush=True)

    # the verdict, in list order whatever order the audits finished in
    failures, warnings, checked, anchors_ok = [], [], 0, 0
    for rel in scripts:
        if rel in missing:
            failures.append(missing[rel])
            continue
        res = results[rel]
        if res.get("error"):
            failures.append(f"IMPORT FAILED: {rel}\n{res['error']}")
            continue
        if not (res["has_sc"] or res["has_an"]):
            warnings.append(f"{rel}: no self_check() or ANCHORS — it consumes a quantity it "
                            "does not own; assert the property or the recited figure")
        else:
            checked += 1
            anchors_ok += len(res["passes"])
        if verbose and rel not in held:
            for p in res["passes"]:
                print(f"  ok  {rel}: {p}")
        failures.extend(res["failures"])
    return failures, warnings, checked, anchors_ok



# ---------------------------------------------------------------------------
# An anchor moves only on the person's word (2026-12-02). An anchor failure
# is a human's decision; a session that edits the recited figure to make the
# audit pass has made it for them, and the audit then certifies the thing it
# stopped checking. So a change to an instrumented script's ANCHORS -- a
# recited band moved, or an anchor removed -- since this branch left
# BASE_REF must be carried by a commit whose message has a line
#   Anchor-moved-by: <Name>, <YYYY-MM-DD>: "<their own words>"
# Only what is committed is judged: a pre-commit run cannot see the message
# the commit will carry. Where the base cannot be read, it says so; it never
# reports a pass over what it did not read.
ANCHOR_TRAILER = "Anchor-moved-by:"


def _anchors_in(text):
    """{label: (lo, hi)} of the ANCHORS list in a script's source; None where
    the source has no ANCHORS list or does not parse."""
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "ANCHORS"
                and isinstance(node.value, (ast.List, ast.Tuple))):
            out = {}
            for el in node.value.elts:
                if not isinstance(el, ast.Tuple) or len(el.elts) < 3:
                    continue
                try:
                    label = ast.literal_eval(el.elts[0])
                    lo = ast.literal_eval(el.elts[1])
                    hi = ast.literal_eval(el.elts[2])
                except ValueError:
                    continue
                out[str(label)] = (lo, hi)
            return out
    return None


def anchor_moves(base=None):
    """-> (moves, unread, merge_base). moves: one line per anchor whose recited band
    changed or that was removed since the merge base with `base`; unread: why
    the comparison could not be made, or None."""
    mb = None
    for ref in ([base] if base else [BASE_REF, "origin/main", "origin/staging",
                                     "origin/master"]):
        mb = _git("merge-base", "HEAD", ref)
        if mb:
            break
    if not mb:
        return [], f"no merge base with {base or BASE_REF} or a landing branch on origin", None
    moves = []
    for rel in INSTRUMENTED:
        old_src = _git("show", f"{mb}:{rel}")
        new_src = _git("show", f"HEAD:{rel}")
        if old_src is None or new_src is None:
            continue
        old, new = _anchors_in(old_src), _anchors_in(new_src)
        if not old:
            continue
        new = new or {}
        for label, band in old.items():
            if label not in new:
                moves.append(f"{rel}: anchor removed -- {label}")
            elif new[label] != band:
                moves.append(f"{rel}: {label} -- {band[0]}..{band[1]} -> "
                             f"{new[label][0]}..{new[label][1]}")
    return moves, None, mb


def check_anchor_moves(base=None):
    """-> failure lines: anchor moves with no commit since the merge base
    carrying the person's quoted word."""
    import re
    moves, unread, mb = anchor_moves(base)
    if unread:
        print(f"model_audit: anchor moves not checked -- {unread}")
        return []
    if not moves:
        return []
    log = _git("log", "--format=%B", f"{mb}..HEAD") or ""
    said = re.compile(r'^' + re.escape(ANCHOR_TRAILER) + r'\s*\S.*?"[^"]+"', re.M)
    if said.search(log):
        return []
    return [f"[anchor moved] {m}\n  An anchor moves only on the person's word: "
            f"a commit on this branch carries `{ANCHOR_TRAILER} <Name>, "
            f"<date>: \"<their words>\"`, or the move is undone and the "
            f"disagreement goes to them." for m in moves]


def self_check_anchor_moves():
    """The anchor-move guard on a scratch repo: a moved band with no word
    fails, the same move with the trailer passes, an untouched one passes."""
    import subprocess, tempfile
    global ROOT, INSTRUMENTED
    fails = []
    saved = (ROOT, INSTRUMENTED)
    with tempfile.TemporaryDirectory() as d:
        def g(*a, msg=None):
            subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
        try:
            ROOT, INSTRUMENTED = Path(d), ["m.py"]
            g("init", "-q", "-b", "main")
            g("config", "user.email", "t@example.invalid")
            g("config", "user.name", "T")
            f = Path(d) / "m.py"
            f.write_text('ANCHORS = [("doc, figure", 8, 8, lambda: (8, 8))]\n')
            g("add", "m.py"); g("commit", "-q", "-m", "base")
            g("branch", "base")
            if check_anchor_moves("base"):
                fails.append("an untouched anchor was reported as moved")
            f.write_text('ANCHORS = [("doc, figure", 9, 9, lambda: (9, 9))]\n')
            g("commit", "-qam", "refit")
            if not check_anchor_moves("base"):
                fails.append("a refit with no Anchor-moved-by line passed")
            f.write_text('ANCHORS = []\n')
            g("commit", "-qam", "drop")
            if not any("removed" in x for x in check_anchor_moves("base")):
                fails.append("a removed anchor was not reported")
            g("commit", "-q", "--allow-empty", "-m",
              "word\n\n" + ANCHOR_TRAILER + " A Person, " + "-".join(["2000", "01", "01"])
              + ': "move it"')
            if check_anchor_moves("base"):
                fails.append("the move failed although a commit carries the person's word")
            g("commit", "-q", "--allow-empty", "-m", "x")
            if check_anchor_moves("no-such-ref"):
                fails.append("an unreadable base was reported as a failure, not as unread")
        finally:
            ROOT, INSTRUMENTED = saved
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--verbose", "-v", action="store_true")
    ap.add_argument("--changed", nargs="?", const="", default=None, metavar="BASE",
                    help="audit only the scripts whose import closure changed against "
                         "BASE (default BASE_REF); the full run stays the merge gate")
    ap.add_argument("--full", action="store_true", help="ignore the ledger and audit every script")
    ap.add_argument("--jobs", type=int, default=0, metavar="N",
                    help="audit N scripts at once (default MODEL_AUDIT_JOBS, else the CPU count); "
                         "the verdict and the facts recorded are the same at any N")
    ap.add_argument("--self-check", action="store_true",
                    help="check this engine's own --changed selection and its --jobs run on a scratch repo")
    args = ap.parse_args()
    if args.self_check:
        fails = self_check_changed() + self_check_jobs() + self_check_anchor_moves()
        for f in fails:
            print(f"model_audit SELF-CHECK FAIL: {f}")
        if not fails:
            print("model_audit self-check OK: --changed selects only the models a change reaches; "
                  "--jobs changes neither the verdict nor the facts, and each audit is saved as it finishes")
        return 1 if fails else 0

    failures, warnings, checked, anchors_ok = [], [], 0, 0
    failures.extend(check_constants_register())
    failures.extend(check_anchor_moves())

    scripts = list(INSTRUMENTED)
    if args.changed is not None:
        scripts, note = select_changed(scripts, args.changed or None)
        print(f"model_audit {note}")
        if not scripts:
            print("model_audit OK: no instrumented script imports changed code.")
            return 0

    if LEDGER and not args.list:
        f2, w2, checked, anchors_ok = audit_with_ledger(scripts, full=args.full, verbose=args.verbose,
                                                        jobs=args.jobs)
        failures.extend(f2)
        warnings.extend(w2)
        scripts = []

    for rel in scripts:
        # Two layouts. In the classic vendoring install this file sits at
        # <repo>/process/upstream/tools/, ROOT is the CONSUMING repo's
        # root, and the upstream scripts this list names live beside this
        # file rather than at <repo>/tools/ -- so a vendored copy reported
        # every entry of its own inherited list as MISSING, in every
        # dependent repo, forever. Fall back to the tree this file was
        # vendored with before calling an entry absent.
        path = ROOT / rel
        if not path.exists():
            path = HERE.parent / pathlib.PurePath(rel).name
        if not path.exists():
            failures.append(f"MISSING: {rel} listed in INSTRUMENTED but absent "
                            f"from both {ROOT} and {HERE.parent}")
            continue
        mod, err = load(path)
        if err:
            failures.append(f"IMPORT FAILED: {rel}\n{err}")
            continue

        has_sc = callable(getattr(mod, "self_check", None))
        has_an = callable(getattr(mod, "check_anchors", None))
        if args.list:
            marks = ("self_check " if has_sc else "") + ("anchors" if has_an else "")
            print(f"  {rel:<58} {marks or '(none)'}")
            continue
        if not (has_sc or has_an):
            warnings.append(
                f"{rel}: no self_check() or ANCHORS — it consumes a quantity it "
                "does not own; assert the property or the recited figure")
            continue

        checked += 1
        if has_sc:
            try:
                for f in mod.self_check() or []:
                    failures.append(f"[self_check] {rel}: {f}")
            except Exception:
                failures.append(f"[self_check] {rel} raised:\n"
                                f"{traceback.format_exc(limit=2)}")
        if has_an:
            try:
                passes, fails = mod.check_anchors()
                anchors_ok += len(passes)
                for f in fails:
                    failures.append(f"[anchor] {rel}: {f}")
                if args.verbose:
                    for p in passes:
                        print(f"  ok  {rel}: {p}")
            except Exception:
                failures.append(f"[anchors] {rel} raised:\n"
                                f"{traceback.format_exc(limit=2)}")

    if args.list:
        return 0

    for w in warnings:
        print(f"WARN: {w}")
    for f in failures:
        print(f"FAIL: {f}")

    if failures:
        print(f"\nmodel_audit FAIL — {len(failures)} failure(s), "
              f"{len(warnings)} warning(s).")
        print("An anchor failure means a script and a source document disagree. "
              "Resolve it — do not refit the anchor to silence it.")
        return 1
    if not INSTRUMENTED:
        # "OK: 0 instrumented script(s)" is the confident all-clear from a
        # check that never ran -- the failure mode this repo has now been
        # bitten by four times. Nothing was inspected, so nothing passed.
        print("model_audit NOT APPLICABLE: INSTRUMENTED is empty, so no script "
              "was inspected. This is not a pass — instrument the scripts that "
              "re-derive a quantity another script or document owns.")
        return 0
    print(f"model_audit OK: {checked} instrumented script(s), "
          f"{anchors_ok} figure(s) recited in source documents verified, "
          f"{len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--_one":
        _run_one(Path(sys.argv[2]), sys.argv[3])
        sys.exit(0)
    if _HOST and _HOST.get("shim"):
        # The shim loads this file under its own module name, so this branch
        # never runs twice.
        import runpy
        _shim = ROOT / _HOST["shim"]
        if not _shim.is_file():
            sys.exit(f"model_audit FAIL: {HOST_FILE} names shim {_HOST['shim']}, "
                     f"which does not exist")
        sys.argv[0] = str(_shim)
        runpy.run_path(str(_shim), run_name="__main__")
        sys.exit(0)
    sys.exit(main())
