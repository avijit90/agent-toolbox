"""Offline tests for drift mode: drift_scan.py on a rebuilt git history, and
the drift report contract. No live model is called."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
EVALS = SKILL / "evals"
FIXTURE = EVALS / "fixtures" / "drift-shipments"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(EVALS))

import drift_scan  # noqa: E402
import make_drift_repo  # noqa: E402
import report_contract  # noqa: E402

HAS_GIT = shutil.which("git") is not None


@unittest.skipUnless(HAS_GIT, "drift mode needs git")
class DriftScanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="drift-test-")
        self.addCleanup(self._tmp.cleanup)
        self.repo = make_drift_repo.build(FIXTURE, Path(self._tmp.name) / "repo")

    def findings(self, **kwargs):
        base, head = drift_scan.default_range(self.repo)
        return drift_scan.scan(self.repo, kwargs.get("base", base), kwargs.get("head", head))

    def kinds(self, result):
        return {f["kind"] for f in result["findings"]}

    def test_default_range_on_main_is_last_commit(self):
        self.assertEqual(drift_scan.default_range(self.repo), ("HEAD~1", "HEAD"))

    def test_default_range_on_branch_is_merge_base(self):
        subprocess.run(["git", "-C", str(self.repo), "checkout", "-q", "-b", "feature"], check=True, env=make_drift_repo.ENV)
        (self.repo / "NOTES.md").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True, env=make_drift_repo.ENV)
        subprocess.run(["git", "-C", str(self.repo), "commit", "-q", "-m", "n"], check=True, env=make_drift_repo.ENV)
        base, head = drift_scan.default_range(self.repo)
        main = drift_scan.git(self.repo, "rev-parse", "main").strip()
        self.assertEqual((base, head), (main, "HEAD"))

    def test_rename_is_reported_with_new_path(self):
        rows = [f for f in self.findings()["findings"] if f["kind"] == "stale-path"]
        self.assertTrue(rows)
        self.assertTrue(all("src/jobs/worker.ts" in f["detail"] and "label-worker.ts" in f["suggestion"] for f in rows))
        self.assertIn("docs/features/label-printing.md", {f["doc"] for f in rows})

    def test_removed_script_is_reported_with_replacement(self):
        rows = [f for f in self.findings()["findings"] if f["kind"] == "removed-command"]
        self.assertTrue(rows)
        self.assertTrue(all("worker:labels" in f["suggestion"] for f in rows))
        self.assertNotIn("worker:labels", {f["detail"].split("`")[1] for f in rows})

    def test_removed_command_in_code_block(self):
        # README's quick start lists `pnpm worker` as a bare line in a fenced block.
        rows = [f for f in self.findings()["findings"] if f["kind"] == "removed-command" and f["doc"] == "README.md"]
        self.assertTrue(rows)

    def test_modified_files_are_review_candidates(self):
        docs = {f["detail"].split("`")[1] for f in self.findings()["findings"] if f["kind"] == "changed-reference"}
        self.assertTrue({"src/jobs/queue.ts", "src/routes/shipments.ts"} <= docs)

    def test_additions_are_reported(self):
        details = " ".join(f["detail"] for f in self.findings()["findings"] if f["kind"].startswith("undocumented"))
        self.assertIn("worker:labels", details)
        self.assertIn("REDIS_URL", details)

    def test_severity_order(self):
        rank = {"critical": 0, "review": 1, "minor": 2}
        order = [rank[f["severity"]] for f in self.findings()["findings"]]
        self.assertEqual(order, sorted(order))

    def test_fixed_docs_drop_out(self):
        # Simulate the fix: rewrite every doc mention, as the skill would.
        for path in drift_scan.docs_in_scope(self.repo):
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"pnpm worker(?![:\w])", "pnpm worker:labels", text.replace("src/jobs/worker.ts", "src/jobs/label-worker.ts"))
            path.write_text(text + "\nUses `worker:labels` and REDIS_URL.\n", encoding="utf-8")
        kinds = self.kinds(self.findings())
        self.assertFalse(kinds & {"stale-path", "removed-command", "undocumented-command", "undocumented-env"}, kinds)

    def test_no_changes_no_findings(self):
        result = drift_scan.scan(self.repo, "HEAD", "HEAD")
        self.assertEqual((result["changed"], result["findings"]), ([], []))

    def test_cli(self):
        self.assertEqual(drift_scan.main([str(self.repo), "--json"]), 0)
        self.assertEqual(drift_scan.main([str(self.repo), "--base", "no-such-ref"]), 2)
        self.assertEqual(drift_scan.main([str(Path(self._tmp.name) / "nope")]), 2)


DRIFT_REPORT = """# Docs drift: 916a6c3..67eddc6

## Summary

- Range: 916a6c3..67eddc6 (merge on main)
- Changed files: 6
- Docs affected: 2
- Findings: 2

## Findings

### 1. Worker renamed

- **File:** `AGENTS.md:18`
- **Severity:** critical
- **Evidence:** drift scan `stale-path`: `src/jobs/worker.ts` renamed to `src/jobs/label-worker.ts`
- **Fix:** update the path

### 2. REDIS_URL undocumented

- **File:** `AGENTS.md`
- **Severity:** minor
- **Evidence:** drift scan `undocumented-env`
- **Fix:** add a Gotchas line

## Proposed changes

None.
"""


class DriftReportContractTests(unittest.TestCase):
    def errors(self, find, replace):
        self.assertIn(find, DRIFT_REPORT)
        return report_contract.validate(DRIFT_REPORT.replace(find, replace, 1))

    def test_valid(self):
        self.assertEqual(report_contract.validate(DRIFT_REPORT), [])

    def test_no_gates_required(self):
        self.assertNotIn("## Gates", DRIFT_REPORT)

    def test_findings_count_must_match(self):
        self.assertTrue(any("Findings" in e for e in self.errors("- Findings: 2", "- Findings: 5")))

    def test_range_required(self):
        self.assertTrue(any("Range" in e for e in self.errors("- Range:", "- Scope:")))

    def test_missing_section(self):
        self.assertTrue(self.errors("## Proposed changes", "## Changes"))

    def test_severity_order(self):
        # Swap the two severities so a minor finding precedes a critical one.
        swapped = DRIFT_REPORT.replace("- **Severity:** critical", "- **Severity:** TMP").replace(
            "- **Severity:** minor", "- **Severity:** critical").replace("- **Severity:** TMP", "- **Severity:** minor")
        self.assertTrue(any("ordered" in e for e in report_contract.validate(swapped)))

    def test_finding_without_fix(self):
        self.assertTrue(any("Fix" in e for e in self.errors("- **Fix:** update the path", "- **Note:** update the path")))


if __name__ == "__main__":
    unittest.main()
