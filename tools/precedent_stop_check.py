#!/usr/bin/env python3
"""Measure Stop checks without skipping one: baseline and shadow only.

Called after the authoritative shell hook; no reply-check side effects are
replayed. No transcript contents, paths, identifiers or refusal prose are
written to the timing log. The log belongs in Git's untracked metadata.
"""
import argparse
import json
import os
import pathlib
import stat
import subprocess
import sys
import time

STEPS = ("reply", "close", "advisory")


def fingerprint(path):
    s = pathlib.Path(path).stat()
    if not stat.S_ISREG(s.st_mode):
        raise ValueError("not a regular file")
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def snapshot(path):
    before = fingerprint(path)
    rows = [json.loads(line) for line in pathlib.Path(path).read_text(
        encoding="utf-8").splitlines() if line.strip()]
    if not rows or any(not isinstance(row, dict) for row in rows):
        raise ValueError("incomplete transcript")
    if fingerprint(path) != before:
        raise ValueError("transcript changed")
    return rows, before


def reply_facts(path, records=None):
    """The six views derived in reply-check main; role and live predicates
    still run normally. No requirements, disk writes or verdicts are replayed."""
    import precedent_reply_check as reply
    return tuple(fn(path, records=records) for fn in (
        reply.assistant_timeline, reply.turn_text_count,
        reply.turn_written_paths, reply.last_assistant_text,
        reply.last_prompt_text, reply.turn_wake))


def close_plan(rows, requirements, notes):
    """Select only a provably inapplicable close detector. Unknown inputs
    never allow an omission. Use the detector's precise text and phrase
    semantics, including the previous prose on a tool-only turn."""
    import precedent_close_detect as close
    if notes or not requirements:
        return "full", "unresolved-or-empty-requirements"
    texts = close.assistant_texts(rows)
    if not texts:
        return "full", "no-prose"
    for req in requirements:
        phrases = req.get("archive_ready_one_of")
        if not isinstance(phrases, list) or not phrases or any(
                not isinstance(p, str) or not p.strip() for p in phrases):
            return "full", "unknown-predicate"
        if close.archive_reply_matches(texts[-1], phrases):
            return "run", "archive-intent"
    return "omit", "no-archive-intent"


def shadow(payload, repo, close_rc, transcript_stable):
    result = {"plan": "full", "reason": "unknown-input", "comparison": "unknown"}
    if not transcript_stable or not isinstance(payload, dict):
        return result
    path = payload.get("transcript_path")
    if not isinstance(path, str) or not path or payload.get("stop_hook_active"):
        return result
    try:
        # Time the existing independent reads on the same saved transcript.
        orig = fingerprint(path)
        started = time.perf_counter()
        legacy = reply_facts(path)
        result["legacy_fact_s"] = time.perf_counter() - started
        started = time.perf_counter()
        rows, stamp = snapshot(path)
        candidate = reply_facts(path, rows)
        result["snapshot_fact_s"] = time.perf_counter() - started
        if stamp != orig or fingerprint(path) != orig:
            raise ValueError("transcript changed")
        if legacy[0] is None or legacy[3] is None:
            raise ValueError("incomplete facts")
        result["facts_equal"] = legacy == candidate
        if not result["facts_equal"]:
            result.update(reason="reply-facts-mismatch", comparison="mismatch")
            return result
        started = time.perf_counter()
        import precedent_close_detect as close
        requirements, notes = close.declared(repo)
        plan, reason = close_plan(rows, requirements, notes)
        result["selection_s"] = time.perf_counter() - started
        if fingerprint(path) != orig:
            raise ValueError("transcript changed")
        if close_rc not in (0, 2):
            result.update(reason="close-not-run-or-error")
            return result
        result.update(plan=plan, reason=reason)
        if plan == "omit":
            result["comparison"] = "match" if close_rc == 0 else "mismatch"
        elif plan == "run":
            # This arm retains the actual detector, rather than claiming an
            # independent replay of its signal scan.
            result["comparison"] = "retained"
    except Exception:
        # Never expose transcript content or private paths through a log.
        result.update(plan="full", reason="unavailable-or-changing-input",
                      comparison="unknown")
    return result


def elapsed(start, end):
    try:
        delta = float(end) - float(start)
        return round(delta, 6) if 0 <= delta < 86400 else None
    except (TypeError, ValueError):
        return None


def append_record(repo, record):
    # Resolve through Git, including worktrees. No tracked file or receipt.
    gitdir = subprocess.check_output(
        ["git", "-C", repo, "rev-parse", "--absolute-git-dir"], text=True).strip()
    path = pathlib.Path(gitdir) / "precedent-stop-pilot.jsonl"
    data = (json.dumps(record, sort_keys=True, allow_nan=False) + "\n").encode()
    # A single append write; refuse symlinks and nonregular files.
    flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError("not a regular log")
        if os.write(fd, data) != len(data):
            raise OSError("short append")
    finally:
        os.close(fd)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--mode", choices=("baseline", "shadow"), required=True)
    p.add_argument("--start", default="")
    p.add_argument("--end", default="")
    p.add_argument("--stable", choices=("yes", "no"), default="no")
    for step in STEPS:
        p.add_argument("--" + step, nargs=3, metavar=("START", "END", "RC"),
                       default=("", "", "-1"))
    args = p.parse_args()
    observation_started = time.perf_counter()
    counters = {}
    for step in STEPS:
        start, end, rc = getattr(args, step)
        counters[step] = {"seconds": elapsed(start, end), "rc": int(rc)}
    record = {"schema": 1, "mode": args.mode, "at_unix": int(time.time()),
              "stop_s": elapsed(args.start, args.end), "steps": counters}
    if args.mode == "shadow":
        try:
            payload = json.load(sys.stdin)
        except (ValueError, UnicodeError):
            payload = None
        record["shadow"] = shadow(payload, args.repo, counters["close"]["rc"],
                                  args.stable == "yes")
    # Excludes subprocess startup and the append itself; report as partial.
    record["observation_s"] = time.perf_counter() - observation_started
    append_record(args.repo, record)


if __name__ == "__main__":
    sys.exit(main())
