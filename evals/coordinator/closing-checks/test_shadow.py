"""Focused synthetic cases; no real coordinator sessions, writes or network."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import precedent_stop_check as pilot
import precedent_close_detect as close


def person(text, **extra):
    return dict(type="user", message={"content": text}, **extra)


def assistant(text):
    return dict(type="assistant", message={"content": [{"type": "text", "text": text}],
                                           "usage": {"input_tokens": 12,
                                                     "cache_read_input_tokens": 31}})


REQS = [{"archive_ready_one_of": ["you can archive", "you're done"]}]


class ShadowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = pathlib.Path(self.tmp.name) / "transcript.jsonl"

    def write(self, *rows):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in rows))

    def observe(self, rc=0, stable=True, reqs=REQS, notes=()):
        with patch.object(close, "declared", return_value=(reqs, notes)):
            return pilot.shadow({"transcript_path": str(self.path)}, self.tmp.name,
                                rc, stable)

    def test_replay_ordinary_wake(self):
        self.write(person("Scheduled wake", textNotTyped=True), assistant("No work."))
        r = self.observe()
        self.assertEqual((r["plan"], r["comparison"], r["facts_equal"]),
                         ("omit", "match", True))

    def test_earlier_archive_prose_on_tool_only_turn(self):
        self.write(person("hi"), assistant("You can archive"),
                   person("wake", textNotTyped=True),
                   {"type": "assistant", "message": {"content": [
                       {"type": "tool_use", "name": "Write",
                        "input": {"file_path": "spec/plan.md"}}]}})
        self.assertEqual(self.observe()["plan"], "run")

    def test_custom_phrase_and_curly_apostrophe(self):
        self.write(person("hi"), assistant("You’re done."))
        self.assertEqual(self.observe()["plan"], "run")
        self.assertEqual(self.observe(reqs=[{"archive_ready_one_of": [
            "done"]}])["plan"], "run")

    def test_actual_close_detector_archive_and_nonarchive(self):
        merge = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "git merge topic"}}]}}
        for reply, should_block, plan in [("You can archive", True, "run"),
                                         ("Idle", False, "omit")]:
            self.write(person("please"), merge, assistant(reply))
            rows, _ = pilot.snapshot(self.path)
            with patch.object(close, "signals", return_value=[("example", "detail")]):
                block, _ = close.evaluate(rows, REQS, self.tmp.name)
            self.assertEqual(block, should_block)
            self.assertEqual(self.observe(rc=2 if block else 0)["plan"], plan)

    def test_actual_facts_background_and_write(self):
        self.write(person("first"), assistant("previous"),
                   person("timer", promptSource="system"),
                   {"type": "assistant", "message": {"content": [
                       {"type": "tool_use", "name": "Write",
                        "input": {"file_path": "spec/example.md"}}]}},
                   assistant("new reply"))
        rows, _ = pilot.snapshot(self.path)
        original = pilot.reply_facts(self.path)
        self.assertEqual(original, pilot.reply_facts(self.path, rows))
        self.assertEqual(original[2], ["spec/example.md"])
        self.assertEqual(original[5]["text"], "new reply")

    def test_unknown_requirements(self):
        self.write(person("wake"), assistant("Idle"))
        for reqs, notes in [(REQS, ["missing source"]), ([], []),
                            ([{"archive_ready_one_of": "archive"}], []),
                            ([{"archive_ready_one_of": [""]}], [])]:
            with self.subTest(reqs=reqs, notes=notes):
                self.assertEqual(self.observe(reqs=reqs, notes=notes)["plan"], "full")

    def test_new_config_is_recomputed(self):
        self.write(person("wake"), assistant("Finished"))
        self.assertEqual(self.observe()["plan"], "omit")
        self.assertEqual(self.observe(reqs=[{"archive_ready_one_of": [
            "finished"]}])["plan"], "run")

    def test_omission_against_full_refusal_is_mismatch(self):
        self.write(person("wake"), assistant("Idle"))
        self.assertEqual(self.observe(rc=2)["comparison"], "mismatch")
        for rc in (-1, 1, 124, 137):
            self.assertEqual(self.observe(rc=rc)["plan"], "full")

    def test_missing_truncated_or_changed_transcript(self):
        self.assertEqual(self.observe()["plan"], "full")
        self.path.write_text('{"type":')
        self.assertEqual(self.observe()["plan"], "full")
        self.write(person("wake"), assistant("Idle"))
        self.assertEqual(self.observe(stable=False)["plan"], "full")

    def test_changed_between_fact_reads(self):
        self.write(person("wake"), assistant("Idle"))
        original = pilot.reply_facts

        def mutate(path, records=None):
            facts = original(path, records)
            if records is not None:
                with self.path.open("a") as f:
                    f.write(json.dumps(assistant("new")) + "\n")
            return facts

        with patch.object(pilot, "reply_facts", side_effect=mutate):
            self.assertEqual(self.observe()["plan"], "full")

    def test_fact_mismatch(self):
        self.write(person("wake"), assistant("Idle"))
        with patch.object(pilot, "reply_facts", side_effect=[("x",) * 6, ("y",) * 6]):
            self.assertEqual(self.observe()["comparison"], "mismatch")

    def test_shell_full_verdict_authoritative(self):
        repo = pathlib.Path(self.tmp.name) / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        tools = repo / "tools"
        tools.mkdir()
        hook = ROOT / "tools" / "stop-reply-check.sh"
        # Each stub leaves a call count; the real pilot sidecar must never
        # run it again. For shadow, imports of these stubs are intentionally
        # insufficient, so the selector falls back.
        for name, env in (("precedent_reply_check", "REPLY_RC"),
                          ("precedent_close_detect", "CLOSE_RC"),
                          ("precedent_gate", "ADVISORY_RC")):
            (tools / (name + ".py")).write_text(
                'import os, sys\nif __name__ == "__main__":\n'
                f'    with open("{name}.calls", "a") as f: f.write("1\\n")\n'
                f'    print("{name} output", file=sys.stderr)\n'
                f'    sys.exit(int(os.environ.get("{env}", "0")))\n')
        (tools / "precedent_stop_check.py").write_bytes(
            (ROOT / "tools" / "precedent_stop_check.py").read_bytes())
        self.write(person("wake"), assistant("idle"))
        payload = json.dumps({"transcript_path": str(self.path)})
        log = repo / ".git" / "precedent-stop-pilot.jsonl"
        for reply, detector, advisory in [(0, 0, 0), (2, 0, 0),
                                          (0, 2, 0), (2, 2, 0),
                                          (0, 0, 1)]:
            baseline = None
            for mode in ("", "baseline", "shadow", "selective"):
                with self.subTest(mode=mode, reply=reply, close=detector):
                    for f in repo.glob("*.calls"):
                        f.unlink()
                    if log.exists():
                        log.unlink()
                    env = dict(os.environ, PRECEDENT_STOP_PILOT=mode,
                               REPLY_RC=str(reply), CLOSE_RC=str(detector),
                               ADVISORY_RC=str(advisory))
                    env.pop("PRECEDENT_STOP_NO_ADVISORY", None)
                    r = subprocess.run(["bash", str(hook)], cwd=repo, env=env,
                                       input=payload, text=True, capture_output=True)
                    verdict = (r.returncode, r.stdout, r.stderr)
                    if baseline is None:
                        baseline = verdict
                    self.assertEqual(verdict, baseline)
                    self.assertEqual((repo / "precedent_reply_check.calls").read_text(), "1\n")
                    self.assertEqual((repo / "precedent_close_detect.calls").read_text(), "1\n")
                    self.assertEqual((repo / "precedent_gate.calls").exists(),
                                     not bool(reply or detector))
                    self.assertEqual(log.exists(), mode in ("baseline", "shadow"))
                    if log.exists():
                        record = json.loads(log.read_text())
                        self.assertEqual(record["steps"]["reply"]["rc"], reply)
                        self.assertEqual(record["steps"]["close"]["rc"], detector)
                        self.assertEqual(record["steps"]["advisory"]["rc"],
                                         -1 if reply or detector else advisory)
                        self.assertNotIn(str(self.path), log.read_text())
        # Instrumentation failure cannot replace a genuine refusal.
        (tools / "precedent_stop_check.py").write_text("raise RuntimeError('pilot broke')\n")
        r = subprocess.run(["bash", str(hook)], cwd=repo,
                           env=dict(os.environ, PRECEDENT_STOP_PILOT="shadow", REPLY_RC="2"),
                           input=payload, text=True, capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("precedent_reply_check output", r.stderr)
        self.assertNotIn("pilot broke", r.stderr)


if __name__ == "__main__":
    unittest.main()
