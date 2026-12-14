#!/usr/bin/env python3
"""Offline end-to-end smoke test for the portable output-style evaluator.

Uses tests/fake_agent.py for both agent and judge. This validates the backend
contract, style delivery, multi-turn continuation, grading, comparison, and
HTML reporting without invoking a live model or a specific coding CLI.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def find_root() -> Path:
    cur = Path(__file__).resolve().parent
    for _ in range(8):
        if (cur / ".claude-plugin" / "marketplace.json").is_file() and (cur / "README.md").is_file():
            return cur
        cur = cur.parent
    raise SystemExit("could not locate repository root")


def run(command: list[str], cwd: Path, env: dict) -> None:
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise SystemExit(f"command failed ({result.returncode}): {' '.join(command)}")
    if result.stdout:
        print(result.stdout, end="")


def main() -> None:
    root = find_root()
    skill = root / "skills" / "style-evaluator"
    style = root / "plugins" / "principal-engineer-eval" / "output-styles" / "radical-candor-v2.md"
    fake = skill / "tests" / "fake_agent.py"
    adapter = f"{sys.executable} {fake}"
    eval_set = skill / "evals" / "evals.json"

    with tempfile.TemporaryDirectory(prefix="style-eval-smoke-") as tmp_name:
        tmp = Path(tmp_name)
        results = tmp / "results"
        log = tmp / "backend-requests.jsonl"
        env = {**os.environ, "FAKE_AGENT_LOG": str(log)}

        common = ["--eval-set", str(eval_set), "--runs", "1", "--parallel", "4", "--output-dir", str(results)]
        run([sys.executable, "-m", "scripts.run_eval", "--style", "none", "--agent-command", adapter, *common], skill, env)
        run([sys.executable, "-m", "scripts.run_eval", "--style", str(style), "--agent-command", adapter, *common], skill, env)

        runs = list(results.glob("*/run.json"))
        baseline_path = next(p for p in runs if json.loads(p.read_text())["metadata"]["style_name"] is None)
        treatment_path = next(p for p in runs if json.loads(p.read_text())["metadata"]["style_name"] == "Radical Candor v2")
        baseline = baseline_path.parent
        treatment = treatment_path.parent

        expected = sum(
            len(category["prompts"])
            for category in json.loads(eval_set.read_text())["categories"].values()
        )
        for path in (baseline_path, treatment_path):
            data = json.loads(path.read_text())
            assert len(data["outputs"]) == expected, (path, len(data["outputs"]), expected)
            assert all(not output["errors"] for output in data["outputs"]), path
            assert data["metadata"]["completed_at"] is not None

        requests = [json.loads(line) for line in log.read_text().splitlines()]
        baseline_requests = [r for r in requests if r["style"] is None]
        treatment_requests = [r for r in requests if r["style"] is not None]
        assert baseline_requests and treatment_requests
        assert all(r["style"]["name"] == "Radical Candor v2" for r in treatment_requests)
        assert all(r["style"]["content"] == style.read_text() for r in treatment_requests)
        continued = [r for r in requests if r["session_id"] is not None]
        assert continued, "multi-turn prompts never continued a session"

        run([sys.executable, "-m", "scripts.grade_mechanical", "--baseline-run", str(baseline), "--treatment-run", str(treatment)], skill, env)
        for target in (baseline, treatment):
            run([sys.executable, "-m", "scripts.grade", "--run-dir", str(target), "--eval-set", str(eval_set), "--judge-command", adapter, "--parallel", "4"], skill, env)
            grades = json.loads((target / "llm_grades.json").read_text())
            assert grades["judgments"] and all("_error" not in j for j in grades["judgments"]), target

        run([sys.executable, "-m", "scripts.compare", "--baseline", str(baseline), "--treatment", str(treatment)], skill, env)
        comparison = treatment / f"compare-against-{baseline.name}.json"
        assert comparison.is_file()
        assert json.loads(comparison.read_text())["recommendation"]

        report = tmp / "report.html"
        run([sys.executable, "-m", "scripts.make_report", "--runs", str(baseline), str(treatment), "--out", str(report)], skill, env)
        assert report.is_file() and report.stat().st_size > 1000

        print("PASS: baseline and treatment delivered the correct style payloads")
        print(f"PASS: {expected} prompts completed per configuration with no backend errors")
        print("PASS: multi-turn calls reused a backend session ID")
        print("PASS: mechanical and judge grading produced no errors")
        print("PASS: comparison JSON and offline HTML report were generated")
        print("Offline smoke test passed; no live agent or harness was invoked.")


if __name__ == "__main__":
    main()
