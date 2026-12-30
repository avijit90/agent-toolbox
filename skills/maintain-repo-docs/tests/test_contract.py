"""Offline contract tests for maintain-repo-docs.

Reference outputs (reviewed results of real runs) must pass every scripted
eval assertion. Defect matrices then prove the report contract and the slop
scanner catch what they claim to. No live model is called.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
EVALS = SKILL / "evals"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(EVALS))

import grade  # noqa: E402
import make_drift_repo  # noqa: E402
import report_contract  # noqa: E402
import slop_scan  # noqa: E402

SPEC = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
CASES = {case["name"]: Path(case["files"][0]).name for case in SPEC["evals"]}
GOOD_REPORT = (EVALS / "expected" / "audit-and-fix-stale-sloppy" / "report.md").read_text(encoding="utf-8")


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="maintain-repo-docs-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def outputs(self, name: str) -> Path:
        """A run-outputs dir: fixture repo + reference docs over it + report."""
        out = self.tmp / name
        fixture = EVALS / "fixtures" / CASES[name]
        if (fixture / "before").is_dir():
            if shutil.which("git") is None:
                self.skipTest("drift fixtures need git")
            make_drift_repo.build(fixture, out / "repo")
        else:
            shutil.copytree(fixture, out / "repo")
        expected = EVALS / "expected" / name
        if (expected / "repo").is_dir():
            shutil.copytree(expected / "repo", out / "repo", dirs_exist_ok=True)
        if (expected / "report.md").is_file():  # pressure evals have no report
            shutil.copy(expected / "report.md", out / "report.md")
        return out


class ReferenceOutputTests(TempCase):
    def test_references_pass_every_scripted_assertion(self):
        for name in CASES:
            with self.subTest(eval=name):
                result = grade.grade(name, self.outputs(name))
                failed = [e for e in result["expectations"] if e["passed"] is False]
                self.assertEqual(failed, [], json.dumps(failed, indent=2))

    def test_unfixed_fixture_fails(self):
        out = self.tmp / "unfixed"
        shutil.copytree(EVALS / "fixtures" / "stale-sloppy-node", out / "repo")
        shutil.copy(EVALS / "expected" / "audit-and-fix-stale-sloppy" / "report.md", out / "report.md")
        result = grade.grade("audit-and-fix-stale-sloppy", out)
        failed = {e["id"] for e in result["expectations"] if e["passed"] is False}
        self.assertTrue({"check-docs-clean-after", "slop-gone", "gotchas-preserved", "single-test-added"} <= failed, failed)

    def test_review_only_run_that_edits_fails(self):
        out = self.outputs("review-only-clean-control")
        with (out / "repo" / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("\n- extra\n")
        result = grade.grade("review-only-clean-control", out)
        row = next(e for e in result["expectations"] if e["id"] == "nothing-changed")
        self.assertIs(row["passed"], False)

    def test_every_scripted_assertion_has_a_check(self):
        for case in SPEC["evals"]:
            for assertion in case["assertions"]:
                if assertion["kind"] == "script":
                    self.assertIn(assertion["id"], grade.SCRIPTED)


class ReportContractDefectTests(unittest.TestCase):
    def errors(self, find: str, replace: str, count: int = 1) -> list[str]:
        self.assertIn(find, GOOD_REPORT, "defect anchor missing")
        return report_contract.validate(GOOD_REPORT.replace(find, replace, count))

    def test_reference_report_is_valid(self):
        self.assertEqual(report_contract.validate(GOOD_REPORT), [])

    def test_missing_title(self):
        self.assertTrue(self.errors("# Docs re-evaluation: shipments", "# Audit"))

    def test_missing_section(self):
        self.assertTrue(any("Proposed changes" in e for e in self.errors("## Proposed changes", "## Changes")))

    def test_summary_gate_count_wrong(self):
        self.assertTrue(any("Gates holding" in e for e in self.errors("- Gates holding: 1 of 4", "- Gates holding: 3 of 4")))

    def test_summary_findings_count_wrong(self):
        self.assertTrue(any("Findings" in e for e in self.errors("- Findings: 11", "- Findings: 9")))

    def test_summary_criteria_count_wrong(self):
        self.assertTrue(any("Criteria" in e for e in self.errors("- Criteria at B or above: 1 of 8", "- Criteria at B or above: 4 of 8")))

    def test_gate_without_yes_no(self):
        self.assertTrue(self.errors("| G2 Files exist | yes |", "| G2 Files exist | mostly |"))

    def test_gate_renamed(self):
        self.assertTrue(self.errors("| G3 Nothing lost |", "| G3 Nothing dropped |"))

    def test_invalid_grade(self):
        self.assertTrue(self.errors("| 1 | Commands | F |", "| 1 | Commands | E |"))

    def test_missing_criterion(self):
        lines = [ln for ln in GOOD_REPORT.splitlines() if not ln.startswith("| 6 | Economy")]
        self.assertTrue(report_contract.validate("\n".join(lines) + "\n"))

    def test_finding_without_evidence(self):
        self.assertTrue(any("Evidence" in e for e in self.errors("- **Evidence:**", "- **Proof:**")))

    def test_bad_severity(self):
        self.assertTrue(any("severity" in e for e in self.errors("- **Severity:** critical", "- **Severity:** urgent")))

    def test_findings_out_of_severity_order(self):
        text = GOOD_REPORT.replace("- **Severity:** critical", "- **Severity:** minor", 1)
        self.assertTrue(any("ordered" in e for e in report_contract.validate(text)))

    def test_findings_misnumbered(self):
        self.assertTrue(any("numbered" in e for e in self.errors("### 2. ", "### 7. ")))

    def test_empty_proposed_changes(self):
        cut = GOOD_REPORT[: GOOD_REPORT.index("## Proposed changes")] + "## Proposed changes\n"
        self.assertTrue(any("empty" in e for e in report_contract.validate(cut)))


class SlopScanTests(TempCase):
    def repo(self, files: dict[str, str]) -> Path:
        root = self.tmp / "repo"
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    def categories(self, root: Path) -> set[str]:
        return {c.category for c in slop_scan.scan(root)}

    def test_each_category_is_detected(self):
        root = self.repo({"AGENTS.md": "\n".join([
            "# AGENTS.md", "## Common Development Tasks", "- Write clean code.",
            "This section describes the API.", "A robust service.", "We leverage queues.",
            "Run it in order to test.",
        ])})
        self.assertEqual(self.categories(root), set(slop_scan.CATEGORIES))

    def test_code_is_ignored(self):
        root = self.repo({"AGENTS.md": "# A\n\n```\nrobust leverage\n```\n\nUse `--robust` flag.\n"})
        self.assertEqual(slop_scan.scan(root), [])

    def test_scope_includes_docs_nested_and_rule_files(self):
        root = self.repo({
            "docs/adr/0001.md": "A seamless choice.\n",
            "packages/api/AGENTS.md": "Powerful.\n",
            ".cursor/rules/style.mdc": "Utilize hooks.\n",
            ".github/copilot-instructions.md": "Basically fine.\n",
            "node_modules/pkg/AGENTS.md": "robust\n",
            "src/notes.md": "robust\n",
        })
        files = {c.file for c in slop_scan.scan(root)}
        self.assertEqual(files, {"docs/adr/0001.md", "packages/api/AGENTS.md", ".cursor/rules/style.mdc", ".github/copilot-instructions.md"})

    def test_line_numbers(self):
        root = self.repo({"README.md": "# x\n\nfine\nA robust tool.\n"})
        self.assertEqual([c.line for c in slop_scan.scan(root)], [4])


if __name__ == "__main__":
    unittest.main()
