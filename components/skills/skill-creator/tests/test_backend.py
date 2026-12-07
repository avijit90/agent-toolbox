"""Offline tests for skill-creator's harness-neutral backend contract.

They cover the request shapes, every adapter failure mode, the rule that a
backend failure is never counted as a trigger miss, and one full optimization
loop against the deterministic fake adapter. No live model is called.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL))

from scripts.agent_backend import (  # noqa: E402
    ENV_VAR,
    SkillBackendError,
    complete,
    probe_trigger,
    resolve_command,
)
from scripts.run_eval import run_eval  # noqa: E402
from scripts.run_loop import run_loop  # noqa: E402

FAKE = f"{shlex.quote(sys.executable)} {shlex.quote(str(SKILL / 'tests' / 'fake_backend.py'))}"


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="skill-creator-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def backend(self, source: str) -> str:
        path = self.tmp / "backend.py"
        path.write_text(textwrap.dedent(source), encoding="utf-8")
        return f"{shlex.quote(sys.executable)} {shlex.quote(str(path))}"

    def skill(self, description: str = "Draft quarterly invoices") -> Path:
        path = self.tmp / "demo-skill"
        path.mkdir(exist_ok=True)
        (path / "SKILL.md").write_text(
            f"---\nname: demo-skill\ndescription: {description}\n---\n\n# Demo\n\nBody.\n",
            encoding="utf-8",
        )
        return path


class ContractShapeTests(TempCase):
    def test_trigger_request_shape(self):
        log = self.tmp / "log.jsonl"
        os.environ["FAKE_BACKEND_LOG"] = str(log)
        self.addCleanup(os.environ.pop, "FAKE_BACKEND_LOG", None)
        self.assertTrue(probe_trigger(FAKE, "please draft invoices", "demo", "Draft invoices", model="m1"))
        request = json.loads(log.read_text().splitlines()[0])
        self.assertEqual(request, {
            "kind": "trigger",
            "query": "please draft invoices",
            "skill": {"name": "demo", "description": "Draft invoices"},
            "model": "m1",
        })

    def test_non_matching_query_does_not_trigger(self):
        self.assertFalse(probe_trigger(FAKE, "write a poem", "demo", "Draft invoices"))

    def test_complete_returns_text(self):
        self.assertIn("<new_description>", complete(FAKE, "anything"))

    def test_missing_command_is_a_clear_error(self):
        saved = os.environ.pop(ENV_VAR, None)
        self.addCleanup(lambda: saved is not None and os.environ.__setitem__(ENV_VAR, saved))
        with self.assertRaisesRegex(SkillBackendError, "no agent backend configured"):
            resolve_command(None)

    def test_env_var_supplies_command(self):
        os.environ[ENV_VAR] = FAKE
        self.addCleanup(os.environ.pop, ENV_VAR, None)
        self.assertEqual(resolve_command(None), FAKE)


class FailureModeTests(TempCase):
    def test_non_zero_exit(self):
        command = self.backend("import sys; sys.exit(4)")
        with self.assertRaisesRegex(SkillBackendError, "exited 4"):
            complete(command, "x")

    def test_timeout(self):
        command = self.backend("import time; time.sleep(5)")
        with self.assertRaisesRegex(SkillBackendError, "timeout"):
            probe_trigger(command, "q", "s", "d", timeout=1)

    def test_non_json(self):
        command = self.backend("print('hello')")
        with self.assertRaisesRegex(SkillBackendError, "non-JSON"):
            complete(command, "x")

    def test_non_object(self):
        command = self.backend("print('[1, 2]')")
        with self.assertRaisesRegex(SkillBackendError, "JSON object"):
            complete(command, "x")

    def test_trigger_requires_boolean(self):
        command = self.backend("import json; print(json.dumps({'triggered': 'yes'}))")
        with self.assertRaisesRegex(SkillBackendError, "boolean field 'triggered'"):
            probe_trigger(command, "q", "s", "d")

    def test_complete_requires_string(self):
        command = self.backend("import json; print(json.dumps({'response': 3}))")
        with self.assertRaisesRegex(SkillBackendError, "string field 'response'"):
            complete(command, "x")

    def test_missing_executable(self):
        with self.assertRaisesRegex(SkillBackendError, "could not execute"):
            complete(str(self.tmp / "does-not-exist"), "x")


class RunEvalTests(TempCase):
    def test_pass_and_fail_are_scored(self):
        result = run_eval(
            [
                {"query": "draft the invoices for march", "should_trigger": True},
                {"query": "write a haiku about cats", "should_trigger": False},
                {"query": "bill my customers for march", "should_trigger": True},
            ],
            "demo", "Draft quarterly invoices", num_workers=3, timeout=10,
            backend_command=FAKE, runs_per_query=2,
        )
        by_query = {r["query"]: r for r in result["results"]}
        self.assertTrue(by_query["draft the invoices for march"]["pass"])
        self.assertTrue(by_query["write a haiku about cats"]["pass"])
        self.assertFalse(by_query["bill my customers for march"]["pass"])
        self.assertEqual(result["summary"], {"total": 3, "passed": 2, "failed": 1, "errored": 0})

    def test_backend_failure_is_not_a_trigger_miss(self):
        # A should-not-trigger query whose probes all crash must not "pass" by default.
        result = run_eval(
            [{"query": "FAIL_EXIT unrelated", "should_trigger": False}],
            "demo", "Draft invoices", num_workers=2, timeout=10,
            backend_command=FAKE, runs_per_query=2,
        )
        row = result["results"][0]
        self.assertFalse(row["pass"])
        self.assertEqual(row["runs"], 0)
        self.assertEqual(row["errors"], 2)
        self.assertIsNone(row["trigger_rate"])
        self.assertIn("exited 7", row["error"])
        self.assertEqual(result["summary"]["errored"], 1)

    def test_cli_exits_non_zero_when_queries_error(self):
        skill = self.skill()
        eval_set = self.tmp / "evals.json"
        eval_set.write_text(json.dumps([{"query": "FAIL_JSON x", "should_trigger": True}]))
        proc = subprocess.run(
            [sys.executable, "-m", "scripts.run_eval", "--eval-set", str(eval_set),
             "--skill-path", str(skill), "--backend-command", FAKE, "--runs-per-query", "1"],
            cwd=SKILL, capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["summary"]["errored"], 1)

    def test_cli_without_backend_fails_fast(self):
        skill = self.skill()
        eval_set = self.tmp / "evals.json"
        eval_set.write_text("[]")
        env = {k: v for k, v in os.environ.items() if k != ENV_VAR}
        proc = subprocess.run(
            [sys.executable, "-m", "scripts.run_eval", "--eval-set", str(eval_set), "--skill-path", str(skill)],
            cwd=SKILL, capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no agent backend configured", proc.stderr)


class RunLoopTests(TempCase):
    def test_loop_improves_description_against_fake_backend(self):
        skill = self.skill("Draft quarterly invoices")
        eval_set = [
            {"query": "draft invoices for the quarter", "should_trigger": True},
            {"query": "bill customers monthly", "should_trigger": True},
            {"query": "write a haiku", "should_trigger": False},
        ]
        output = run_loop(
            eval_set=eval_set, skill_path=skill, description_override=None,
            num_workers=3, timeout=10, max_iterations=3, runs_per_query=1,
            trigger_threshold=0.5, holdout=0, model="fake-model", verbose=False,
            backend_command=FAKE,
        )
        self.assertEqual(output["history"][0]["train_passed"], 2)
        self.assertEqual(output["best_score"], "3/3")
        self.assertIn("bill", output["best_description"])
        self.assertTrue(output["exit_reason"].startswith("all_passed"))

    def test_loop_stops_on_backend_errors(self):
        skill = self.skill()
        with self.assertRaisesRegex(SkillBackendError, "no successful backend probe"):
            run_loop(
                eval_set=[{"query": "FAIL_EXIT now", "should_trigger": True}],
                skill_path=skill, description_override=None, num_workers=1, timeout=10,
                max_iterations=2, runs_per_query=1, trigger_threshold=0.5, holdout=0,
                model="fake-model", verbose=False, backend_command=FAKE,
            )


class AdaptationInvariantTests(unittest.TestCase):
    # The catalog-static suite's native-token scan covers harness-specific
    # calls in scripts/; this class covers what that scan cannot.

    @unittest.skipUnless(
        importlib.util.find_spec("yaml"),
        "scripts/quick_validate.py is unchanged upstream code that requires PyYAML",
    )
    def test_quick_validate_accepts_this_skill(self):
        from scripts.quick_validate import validate_skill
        ok, message = validate_skill(SKILL)
        self.assertTrue(ok, message)


if __name__ == "__main__":
    unittest.main()
