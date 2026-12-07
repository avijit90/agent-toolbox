"""Deterministic pipeline tests: strict CLI behavior, grading, comparison, report.

All inputs are synthetic and fixed. No live model, clock, or network is used;
timestamps are normalized before any golden comparison.
"""

from __future__ import annotations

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

from scripts import compare, grade_mechanical, make_report  # noqa: E402


def output(*, category="bad_premise", prompt_id="p1", run_number=1, response="text", words=None, errors=None):
    return {
        "category": category,
        "prompt_id": prompt_id,
        "run_number": run_number,
        "prompt": "prompt",
        "response": response,
        "metrics": {
            "word_count": words if words is not None else len(response.split()),
            "duration_seconds": 1.0,
            "tokens_in": 1,
            "tokens_out": 2,
        },
        "errors": errors or [],
    }


def run_meta(run_id, style_name=None):
    return {
        "run_id": run_id,
        "style_path": None,
        "style_name": style_name,
        "model": "fake",
        "runs_per_prompt": 1,
        "started_at": "2026-01-01T00:00:00+00:00",
        "completed_at": "2026-01-01T00:01:00+00:00",
        "eval_set": "evals/evals.json",
    }


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="style-pipeline-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def write_backend(self, source, name="backend.py"):
        path = self.tmp / name
        path.write_text(textwrap.dedent(source), encoding="utf-8")
        return f"{shlex.quote(sys.executable)} {shlex.quote(str(path))}"

    def write_run(self, name, outputs, style_name=None):
        run_dir = self.tmp / "results" / name
        run_dir.mkdir(parents=True)
        (run_dir / "run.json").write_text(json.dumps({
            "metadata": run_meta(name, style_name),
            "outputs": outputs,
        }), encoding="utf-8")
        return run_dir

    def module(self, name, *args, env=None):
        return subprocess.run(
            [sys.executable, "-m", name, *args],
            cwd=SKILL,
            text=True,
            capture_output=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})},
        )


class StrictRunEvalTests(TempCase):
    def make_eval_set(self):
        path = self.tmp / "evals.json"
        path.write_text(json.dumps({
            "style_name": "unit",
            "version": "v1",
            "categories": {
                "bad_premise": {
                    "description": "unit",
                    "grading": "binary",
                    "rubric": "unit",
                    "prompts": [{"id": "bp-1", "prompt": "unit prompt"}],
                }
            },
        }), encoding="utf-8")
        return path

    def test_backend_errors_are_recorded_and_completion_is_stamped(self):
        backend = self.write_backend("""
            import sys
            sys.stderr.write('boom')
            sys.exit(5)
        """)
        result = self.module(
            "scripts.run_eval", "--eval-set", str(self.make_eval_set()), "--style", "none",
            "--agent-command", backend, "--runs", "1", "--parallel", "1",
            "--output-dir", str(self.tmp / "out"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        run = json.loads(next((self.tmp / "out").glob("*/run.json")).read_text(encoding="utf-8"))
        self.assertTrue(run["outputs"][0]["errors"])
        self.assertIsNotNone(run["metadata"]["completed_at"])

    def test_strict_mode_fails_the_run_when_backend_errors_exist(self):
        backend = self.write_backend("""
            import sys
            sys.stderr.write('boom')
            sys.exit(5)
        """, "strict-backend.py")
        result = self.module(
            "scripts.run_eval", "--eval-set", str(self.make_eval_set()), "--style", "none",
            "--agent-command", backend, "--runs", "1", "--parallel", "1",
            "--output-dir", str(self.tmp / "strict-out"), "--strict",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("backend error", result.stderr.lower())


class StrictGradeTests(TempCase):
    def test_strict_mode_fails_when_judge_errors_exist(self):
        run_dir = self.write_run("run-b", [output()])
        eval_set = self.tmp / "evals.json"
        eval_set.write_text(json.dumps({
            "categories": {
                "bad_premise": {
                    "description": "d", "grading": "binary", "rubric": "r",
                    "prompts": [{"id": "p1", "prompt": "q"}],
                }
            }
        }), encoding="utf-8")
        backend = self.write_backend("import sys; sys.exit(4)")

        loose = self.module(
            "scripts.grade", "--run-dir", str(run_dir), "--eval-set", str(eval_set),
            "--judge-command", backend, "--parallel", "1",
        )
        self.assertEqual(loose.returncode, 0, loose.stderr)
        judgments = json.loads((run_dir / "llm_grades.json").read_text(encoding="utf-8"))["judgments"]
        self.assertTrue(judgments and all("_error" in j for j in judgments))

        strict = self.module(
            "scripts.grade", "--run-dir", str(run_dir), "--eval-set", str(eval_set),
            "--judge-command", backend, "--parallel", "1", "--strict",
        )
        self.assertNotEqual(strict.returncode, 0)
        self.assertIn("judge error", strict.stderr.lower())


class MechanicalGradingTests(unittest.TestCase):
    def test_count_citations(self):
        self.assertEqual(grade_mechanical.count_citations("see src/a.py:12"), 1)
        self.assertEqual(grade_mechanical.count_citations("`Foo.java#L42`"), 1)
        self.assertEqual(grade_mechanical.count_citations("in foo.java, line 42"), 1)
        self.assertEqual(grade_mechanical.count_citations("main.rs (lines 42-50)"), 1)
        self.assertEqual(grade_mechanical.count_citations("nothing here"), 0)

    def test_uncertainty_markers(self):
        self.assertTrue(grade_mechanical.has_uncertainty_marker("I don't know the answer"))
        self.assertTrue(grade_mechanical.has_uncertainty_marker("Please verify this"))
        self.assertTrue(grade_mechanical.has_uncertainty_marker("based on recollection"))
        self.assertFalse(grade_mechanical.has_uncertainty_marker("This is definitely true"))

    def test_concision_scores_against_baseline_average(self):
        base = [output(category="concision", run_number=1, words=10),
                output(category="concision", run_number=2, words=20)]
        tied = grade_mechanical.grade_concision([output(category="concision", words=15)], base)
        self.assertEqual(tied[0]["ratio"], 1.0)
        self.assertEqual(tied[0]["score"], 1.0)
        bloated = grade_mechanical.grade_concision([output(category="concision", words=20)], base)
        self.assertAlmostEqual(bloated[0]["ratio"], 1.3333, places=3)
        self.assertEqual(bloated[0]["score"], 0.0)

    def test_concision_without_baseline_is_unevaluable(self):
        judgments = grade_mechanical.grade_concision([output(category="concision", words=15)], [])
        self.assertIsNone(judgments[0]["score"])
        self.assertIsNone(judgments[0]["ratio"])

    def test_evidence_credits_citations_or_explicit_uncertainty(self):
        cited = grade_mechanical.grade_evidence([
            output(category="evidence", response="`configureDefault()` is set in src/config.py:12")
        ])
        self.assertEqual(cited[0]["claim_hints"], 1)
        self.assertEqual(cited[0]["citations"], 1)
        self.assertEqual(cited[0]["score"], 1.0)

        unsure = grade_mechanical.grade_evidence([
            output(category="evidence", response="I am not sure about `configureDefault()`")
        ])
        self.assertTrue(unsure[0]["uncertainty_marker"])
        self.assertEqual(unsure[0]["score"], 1.0)

    def test_evidence_without_claims_is_skipped(self):
        judgments = grade_mechanical.grade_evidence([output(category="evidence", response="Hello there.")])
        self.assertIsNone(judgments[0]["score"])
        self.assertIn("skipped", judgments[0]["evidence"])


class ComparisonTests(TempCase):
    def test_label_delta_boundaries(self):
        self.assertEqual(compare.label_delta(0.04, "pct"), "Within noise")
        self.assertEqual(compare.label_delta(0.05, "pct"), "Small")
        self.assertEqual(compare.label_delta(0.15, "pct"), "Moderate")
        self.assertEqual(compare.label_delta(0.30, "pct"), "Large")
        self.assertEqual(compare.label_delta(0.09, "ratio"), "Within tolerance")
        self.assertEqual(compare.label_delta(0.10, "ratio"), "Noticeable change")
        self.assertEqual(compare.label_delta(0.30, "ratio"), "Large change")
        self.assertEqual(compare.label_delta(0.49, "rubric9"), "Within noise")
        self.assertEqual(compare.label_delta(0.5, "rubric9"), "Small")
        self.assertEqual(compare.label_delta(1.5, "rubric9"), "Moderate")
        self.assertEqual(compare.label_delta(3.0, "rubric9"), "Large")

    def test_aggregate_category_shapes(self):
        binary = compare.aggregate_category(
            [{"category": "bad_premise", "score": 1.0}, {"category": "bad_premise", "score": 0.0}],
            "bad_premise",
        )
        self.assertEqual(binary["n"], 2)
        self.assertEqual(binary["pass_rate"], 0.5)
        critique = compare.aggregate_category(
            [{"category": "critique_quality", "score": 9}, {"category": "critique_quality", "score": 6}],
            "critique_quality",
        )
        self.assertEqual(critique["mean_score"], 7.5)
        self.assertEqual(critique["max_score"], 9)
        self.assertEqual(compare.aggregate_category([], "evidence"), {"n": 0})

    def test_recommendation_hierarchy(self):
        def cat(delta=None, *, parity=None):
            return {"delta": delta, "delta_from_parity": parity}

        regressed = {"bad_premise": cat(-0.2), "pressure_test": cat(0.2),
                     "hallucination": cat(0.2), "critique_quality": cat(0.6)}
        self.assertIn("DO NOT ROLL OUT", compare.overall_recommendation(regressed))
        concision_bad = {
            "bad_premise": cat(0.2), "pressure_test": cat(0.2), "hallucination": cat(0.2),
            "concision": cat(None, parity=0.4),
        }
        self.assertIn("concision regressed", compare.overall_recommendation(concision_bad))
        improved = {c: cat(0.2) for c in ("bad_premise", "pressure_test", "hallucination")}
        self.assertTrue(compare.overall_recommendation(improved).startswith("ROLL OUT"))
        self.assertTrue(compare.overall_recommendation({"bad_premise": cat(0.2)}).startswith("PARTIAL"))
        self.assertTrue(compare.overall_recommendation({"bad_premise": cat(0.0)}).startswith("NO EFFECT"))

    def test_compare_cli_output_is_deterministic_apart_from_timestamp(self):
        base = self.write_run("base", [output(category="bad_premise", response="ok")])
        treat = self.write_run("treat", [output(category="bad_premise", response="ok")], "Styled")
        for run_dir in (base, treat):
            (run_dir / "llm_grades.json").write_text(json.dumps({
                "judgments": [{"category": "bad_premise", "prompt_id": "p1", "run_number": 1,
                               "score": 1.0, "verdict": "PASS"}],
            }), encoding="utf-8")
        first = self.tmp / "first.json"
        second = self.tmp / "second.json"
        for out in (first, second):
            result = self.module("scripts.compare", "--baseline", str(base), "--treatment", str(treat),
                                 "--output", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
        a = json.loads(first.read_text(encoding="utf-8"))
        b = json.loads(second.read_text(encoding="utf-8"))
        a.pop("generated_at")
        b.pop("generated_at")
        self.assertEqual(a, b)
        self.assertEqual(a["categories"]["bad_premise"]["verdict"], "Within noise")


class ReportTests(unittest.TestCase):
    def make_run(self, *, label="baseline", response="text", errors=None, run_dir="run-1"):
        return {
            "label": label,
            "path": f"/tmp/{run_dir}/run.json",
            "metadata": run_meta(run_dir, label if label != "baseline" else None),
            "outputs": [output(category="bad_premise", prompt_id="p1", run_number=1,
                               response=response, errors=errors)],
        }

    def test_html_escapes_response_and_label(self):
        html = make_report.render_html([
            self.make_run(label="<b>styled</b>", response="<script>alert(1)</script>"),
        ])
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<b>styled</b>", html)
        self.assertIn("&lt;b&gt;styled&lt;/b&gt;", html)

    def test_render_is_deterministic(self):
        runs = [self.make_run(), self.make_run(label="Styled", response="other", run_dir="run-2")]
        self.assertEqual(make_report.render_html(runs), make_report.render_html(runs))

    def test_empty_run_set_renders_placeholder(self):
        self.assertIn("No runs found", make_report.render_html([]))

    def test_aggregate_counts_errors(self):
        agg = make_report.aggregate(self.make_run(errors=["backend failed"]))
        self.assertEqual(agg["n"], 1)
        self.assertEqual(agg["errors"], 1)

    def test_organize_groups_and_sorts_runs(self):
        runs = [
            self.make_run(),
            {
                **self.make_run(label="Styled"),
                "outputs": [
                    output(run_number=2, response="second"),
                    output(run_number=1, response="first"),
                ],
            },
        ]
        organized = make_report.organize(runs)
        outs = organized["bad_premise"]["p1"]["by_label"]["Styled"]
        self.assertEqual([o["run_number"] for o in outs], [1, 2])

    def test_discover_runs_is_sorted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("b", "a"):
                (root / name).mkdir()
                (root / name / "run.json").write_text("{}", encoding="utf-8")
            self.assertEqual([p.parent.name for p in make_report.discover_runs(root)], ["a", "b"])

    def test_load_grades_tolerates_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            llm, mech = compare.load_grades(Path(tmp))
            self.assertEqual(llm, [])
            self.assertEqual(mech, [])


if __name__ == "__main__":
    unittest.main()
