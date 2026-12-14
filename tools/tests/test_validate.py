"""Tests for the single offline validation runner.

These tests exercise the runner's public behavior: suite discovery, pass/fail/
skip classification, artifact emission, and exit semantics. They do not run the
real catalog suites (that is validate.py's own job).
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TOOLS_DIR.parent


def load_validate_module():
    spec = importlib.util.spec_from_file_location("validate_runner", TOOLS_DIR / "validate.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validate = load_validate_module()


def suite(suite_id="demo", *, command=None, cwd=None, category="unit", requires=()):
    return validate.Suite(
        id=suite_id,
        category=category,
        description=f"{suite_id} suite",
        command=command or [sys.executable, "-c", "print('ok')"],
        cwd=cwd or REPO_ROOT,
        requires=tuple(requires),
    )


class RunnerSemanticsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="validate-runner-test-")
        self.addCleanup(self._tmp.cleanup)
        self.artifacts = Path(self._tmp.name) / "artifacts"
        self.artifacts.mkdir()

    def run_suites(self, suites, *, require_all=False, timeout=30, resolver=None):
        return validate.run_suites(
            suites,
            artifacts_dir=self.artifacts,
            timeout=timeout,
            require_all=require_all,
            resolver=resolver or (lambda name: sys.executable if name == "python" else name),
            run_id="test-run",
        )

    def test_passing_suite_is_counted_as_pass(self):
        run = self.run_suites([suite()])
        self.assertEqual([r.status for r in run.results], ["PASS"])
        self.assertEqual(run.exit_code, 0)

    def test_failing_suite_fails_the_run_and_keeps_its_output(self):
        failing = suite(
            "failing",
            command=[sys.executable, "-c", "import sys; print('boom'); print('bad', file=sys.stderr); sys.exit(3)"],
        )
        run = self.run_suites([failing])
        self.assertEqual(run.results[0].status, "FAIL")
        self.assertEqual(run.results[0].exit_code, 3)
        self.assertEqual(run.exit_code, 1)
        log = Path(run.results[0].log_path).read_text(encoding="utf-8")
        self.assertIn("boom", log)
        self.assertIn("bad", log)

    def test_missing_runtime_skips_instead_of_passing(self):
        skipped = suite("needs-missing", requires=("definitely-not-installed-bin",))
        run = self.run_suites([skipped], resolver=lambda name: None)
        self.assertEqual(run.results[0].status, "SKIP")
        self.assertIn("definitely-not-installed-bin", run.results[0].detail)
        self.assertEqual(run.counts()["pass"], 0)
        self.assertEqual(run.exit_code, 0)

    def test_require_all_turns_skips_into_failure(self):
        skipped = suite("needs-missing", requires=("definitely-not-installed-bin",))
        run = self.run_suites([skipped], resolver=lambda name: None, require_all=True)
        self.assertEqual(run.exit_code, 1)
        self.assertIn("unsupported", run.reason.lower())

    def test_timeout_is_a_failure_not_a_skip(self):
        slow = suite("slow", command=[sys.executable, "-c", "import time; time.sleep(5)"])
        run = self.run_suites([slow], timeout=0.2)
        self.assertEqual(run.results[0].status, "FAIL")
        self.assertIn("timeout", run.results[0].detail.lower())
        self.assertEqual(run.exit_code, 1)

    def test_summary_artifacts_are_written(self):
        run = self.run_suites([suite("one"), suite("two")])
        run_dir = self.artifacts / "test-run"
        payload = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["run_id"], "test-run")
        self.assertEqual(len(payload["suites"]), 2)
        self.assertEqual(payload["counts"], {"pass": 2, "fail": 0, "skip": 0, "total": 2})
        self.assertIn("setup", payload)
        self.assertIn("python", payload["setup"])
        markdown = (run_dir / "summary.md").read_text(encoding="utf-8")
        self.assertIn("| one | PASS |", markdown)
        self.assertIn("| two | PASS |", markdown)

    def test_only_suite_ids_filter_the_selection(self):
        suites = [suite("alpha"), suite("beta")]
        selected = validate.select_suites(suites, only=["beta"], skip=[])
        self.assertEqual([s.id for s in selected], ["beta"])

    def test_unknown_suite_id_is_an_error(self):
        with self.assertRaises(validate.SuiteSelectionError):
            validate.select_suites([suite("alpha")], only=["nope"], skip=[])

    def test_isolated_environment_does_not_inherit_caller_home(self):
        env = validate.isolated_env(Path(self._tmp.name) / "home", Path(self._tmp.name) / "tmp")
        self.assertEqual(env["HOME"], str((Path(self._tmp.name) / "home").resolve()))
        self.assertEqual(env["TMPDIR"], str((Path(self._tmp.name) / "tmp").resolve()))
        self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")

    def test_relative_artifact_dir_yields_an_absolute_temp_dir(self):
        previous = os.getcwd()
        os.chdir(self._tmp.name)
        self.addCleanup(os.chdir, previous)
        probe = suite(
            "temp-probe",
            command=[
                sys.executable,
                "-c",
                "import os, pathlib; p = pathlib.Path(os.environ['TMPDIR']); "
                "print(p); assert p.is_absolute() and p.is_dir()",
            ],
            cwd=Path.cwd(),
        )
        run = validate.run_suites(
            [probe], artifacts_dir=Path("relative-artifacts"), timeout=30,
            require_all=True, resolver=lambda name: name, run_id="relative-run",
        )
        self.assertEqual(run.results[0].status, "PASS", run.results[0].detail)
        self.assertTrue((Path(self._tmp.name) / "relative-artifacts" / "relative-run").is_dir())


class RegistryIntegrityTests(unittest.TestCase):
    def test_registry_ids_and_paths_are_valid(self):
        suites = validate.load_suites()
        ids = [s.id for s in suites]
        self.assertEqual(len(ids), len(set(ids)), "suite ids must be unique")
        allowed_categories = {"static", "unit", "contract", "integration", "mutation"}
        for s in suites:
            self.assertIn(s.category, allowed_categories, s.id)
            self.assertTrue(s.description, s.id)
            self.assertTrue(s.command, s.id)
            self.assertTrue(Path(s.cwd).is_dir(), f"{s.id} cwd {s.cwd}")
            for tool in s.requires:
                self.assertIn(tool, {"python", "node"}, s.id)

    def test_registry_covers_every_required_category(self):
        categories = {s.category for s in validate.load_suites()}
        self.assertTrue({"static", "unit", "contract", "integration", "mutation"} <= categories)
        self.assertTrue(any(s.id == "mutation" for s in validate.load_suites()))

    def test_registry_script_paths_resolve(self):
        for suite in validate.load_suites():
            for token in suite.command[1:]:
                if token.startswith("-") or "*" in token or not token.endswith((".py", ".js")):
                    continue
                self.assertTrue(
                    (Path(suite.cwd) / token).is_file(),
                    f"{suite.id}: {token} missing under {suite.cwd}",
                )


if __name__ == "__main__":
    unittest.main()
