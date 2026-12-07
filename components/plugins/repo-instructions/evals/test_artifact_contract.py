"""Contract tests for repo-instructions draft and audit artifacts.

Covers the reference assembler, both validators, and a defect matrix so the
assertions demonstrably reject wrong artifacts. These are deterministic
artifact checks; live agent behavior is explicitly out of scope.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import artifact_contract as ac  # noqa: E402

ROOT = ac.repo_root(HERE)
FIXTURES = HERE / "fixtures"
EXPECTED = FIXTURES / "expected"
SKILL = ROOT / "components" / "skills" / "draft-repo-instructions"
TEMPLATE = SKILL / "references" / "AGENTS.md.template"
RULES = SKILL / "references" / "conventions.md"
DRAFT_FIXTURE = FIXTURES / "draft-node-service"
AUDIT_FIXTURE = FIXTURES / "audit-stale-architecture"
REQUIRED_COMMANDS = ["npm install", "npm test", "npm run build", "npm start"]


class ArtifactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = ac.canonical_rules(RULES)
        cls.rule_numbers = set(cls.rules)
        cls.draft = (EXPECTED / "draft-node-service.AGENTS.md").read_text(encoding="utf-8")
        cls.report = (EXPECTED / "audit-stale-architecture.report.md").read_text(encoding="utf-8")

    def assertProblem(self, problems, needle):
        self.assertTrue(
            any(needle.lower() in problem.lower() for problem in problems),
            f"expected a problem containing {needle!r}; got {problems}",
        )


class ReferenceArtifactTests(ArtifactTest):
    def test_draft_assembler_matches_committed_reference(self):
        rendered = ac.render_draft(DRAFT_FIXTURE, template=TEMPLATE, rules_path=RULES)
        self.assertEqual(rendered, self.draft)

    def test_reference_draft_satisfies_its_contract(self):
        self.assertEqual(
            ac.validate_draft(
                self.draft,
                required_commands=REQUIRED_COMMANDS,
                canonical_rules=self.rules,
            ),
            [],
        )

    def test_reference_audit_report_satisfies_its_contract(self):
        self.assertEqual(ac.validate_audit_report(self.report), [])

    def test_reference_audit_addresses_the_planted_defect(self):
        self.assertIn("FastAPI", self.report)
        self.assertIn("Flask", self.report)
        self.assertIn("repo drift:", self.report)
        self.assertIn("src/main.py", self.report)
        self.assertIn("## Architecture", self.report)
        # The defect really is planted in the fixture, not invented by the report.
        doc = (AUDIT_FIXTURE / "AGENTS.md").read_text(encoding="utf-8")
        code = (AUDIT_FIXTURE / "src" / "main.py").read_text(encoding="utf-8")
        manifest = (AUDIT_FIXTURE / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("Flask", doc)
        self.assertIn("SQLite", doc)
        self.assertIn("FastAPI", code)
        self.assertIn("psycopg2", manifest)

    def test_canonical_rules_are_complete_and_numbered(self):
        self.assertGreaterEqual(len(self.rules), 27)
        self.assertEqual(sorted(self.rules), list(range(1, len(self.rules) + 1)))

    def test_node_commands_come_from_scripts(self):
        self.assertEqual(ac.node_commands(DRAFT_FIXTURE / "package.json"), REQUIRED_COMMANDS)

    def test_node_commands_only_include_defined_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "package.json"
            path.write_text(json.dumps({"scripts": {"test": "jest"}}), encoding="utf-8")
            self.assertEqual(ac.node_commands(path), ["npm install", "npm test"])


class AnswersTests(ArtifactTest):
    def test_parses_the_draft_fixture(self):
        answers = ac.parse_answers((DRAFT_FIXTURE / "answers.txt").read_text(encoding="utf-8"))
        self.assertTrue(answers["purpose"].startswith("Receives notification"))
        self.assertEqual(len(answers["features"]), 3)
        self.assertEqual(len(answers["gotchas"]), 2)
        self.assertEqual(answers["conventions"], [1, 2, 3, 4, 5, 6, 7, 9, 10, 13, 14, 15, 17, 18, 21, 22])

    def test_expands_ranges_and_deduplicates(self):
        answers = ac.parse_answers("Conventions: 1, 2, 5-8, 13, 5\n")
        self.assertEqual(answers["conventions"], [1, 2, 5, 6, 7, 8, 13])

    def test_rejects_descending_range(self):
        with self.assertRaises(ValueError):
            ac.parse_answers("Conventions: 8-5\n")

    def test_rejects_invalid_selection_token(self):
        with self.assertRaises(ValueError):
            ac.parse_answers("Conventions: 1, all\n")

    def test_rejects_bullet_outside_a_section(self):
        with self.assertRaises(ValueError):
            ac.parse_answers("- orphan\n")


class DraftDefectMatrixTests(ArtifactTest):
    def problems(self, text):
        return ac.validate_draft(
            text,
            required_commands=REQUIRED_COMMANDS,
            canonical_rules=self.rules,
        )

    def test_missing_section_is_rejected(self):
        mutated = re.sub(r"## Gotchas\n.*?(?=## Conventions)", "", self.draft, flags=re.S)
        self.assertProblem(self.problems(mutated), "missing exact section header '## Gotchas'")

    def test_oversized_draft_is_rejected(self):
        mutated = self.draft + "\n" + ("padding line\n" * 120)
        self.assertProblem(self.problems(mutated), "maximum is 150")

    def test_vague_feature_is_rejected(self):
        mutated = self.draft.replace(
            "- POST /notify — accept a notification payload and route to channel",
            "- Various utilities",
        )
        self.assertProblem(self.problems(mutated), "vague")

    def test_unresolved_template_token_is_rejected(self):
        self.assertProblem(self.problems(self.draft + "\n{{PURPOSE}}\n"), "unresolved template token")

    def test_missing_required_command_is_rejected(self):
        mutated = self.draft.replace("npm start", "")
        self.assertProblem(self.problems(mutated), "missing required command: npm start")

    def test_unknown_convention_number_is_rejected(self):
        mutated = self.draft.replace("- Rule 1:", "- Rule 99:")
        self.assertProblem(self.problems(mutated), "unknown rule numbers: [99]")

    def test_too_few_conventions_is_rejected(self):
        mutated = re.sub(
            r"## Conventions\n.*?(?=## Reference)",
            "## Conventions\n\n- Rule 1: Structured logs only (JSON).\n- Rule 2: Log levels.\n",
            self.draft,
            flags=re.S,
        )
        self.assertProblem(self.problems(mutated), "minimum is 5")

    def test_conventions_text_without_rule_labels_is_accepted(self):
        mutated = re.sub(r"^- Rule \d+: ", "- ", self.draft, flags=re.M)
        self.assertEqual(self.problems(mutated), [])

    def test_bare_rule_numbers_are_rejected(self):
        mutated = re.sub(
            r"## Conventions\n.*?(?=## Reference)",
            "## Conventions\n\n- Rule 1\n- Rule 2\n- Rule 3\n- Rule 5\n- Rule 9\n",
            self.draft,
            flags=re.S,
        )
        self.assertProblem(self.problems(mutated), "number without its inline text")

    def test_harness_specific_token_is_rejected(self):
        self.assertProblem(self.problems(self.draft + "\nSee CLAUDE.md.\n"), "harness-specific token")

    def test_architecture_without_entry_point_is_rejected(self):
        mutated = re.sub(r"## Architecture\n.*?(?=## Commands)", "## Architecture\n\nA service.\n", self.draft, flags=re.S)
        self.assertProblem(self.problems(mutated), "entry-point file")


class AuditDefectMatrixTests(ArtifactTest):
    def test_missing_evidence_is_rejected(self):
        mutated = self.report.replace(
            "   *Evidence:* `AGENTS.md` lines 13-15 list `pip install -r requirements.txt` and `python app.py`; neither `requirements.txt` nor `app.py` is present.\n",
            "",
            1,
        )
        self.assertProblem(ac.validate_audit_report(mutated), "lacks '*Evidence:*'")

    def test_missing_currency_subcause_is_rejected(self):
        mutated = self.report.replace("repo drift: Architecture stale", "Architecture is stale")
        self.assertProblem(ac.validate_audit_report(mutated), "sub-cause")

    def test_missing_criterion_is_rejected(self):
        mutated = self.report.replace("| Actionability | C |\n", "")
        self.assertProblem(ac.validate_audit_report(mutated), "missing criterion: Actionability")

    def test_wrong_summary_count_is_rejected(self):
        mutated = self.report.replace("**Summary:** 5 of 7", "**Summary:** 2 of 7")
        self.assertProblem(ac.validate_audit_report(mutated), "actual below-B count 5")

    def test_wrong_denominator_is_rejected(self):
        mutated = self.report.replace("**Summary:** 5 of 7", "**Summary:** 5 of 6")
        self.assertProblem(ac.validate_audit_report(mutated), "denominator")

    def test_na_without_reason_is_rejected(self):
        mutated = self.report.replace("| Conciseness | B |", "| Conciseness | N/A |")
        self.assertProblem(ac.validate_audit_report(mutated), "lacks a reason")

    def test_too_many_findings_is_rejected(self):
        extra = "".join(
            f"{n}. **Architecture**: duplicated finding.\n   *Reason:* duplicate.\n   *Evidence:* duplicate.\n"
            for n in range(6, 12)
        )
        mutated = self.report.replace("## Suggested replacements", extra + "\n## Suggested replacements")
        self.assertProblem(ac.validate_audit_report(mutated), "maximum is 10")

    def test_replacement_must_be_a_full_section(self):
        mutated = self.report.replace(
            "## Architecture\n\nFastAPI application",
            "Architecture\n\nFastAPI application",
        )
        self.assertProblem(ac.validate_audit_report(mutated), "does not start with '## Architecture'")

    def test_invented_criterion_is_rejected(self):
        mutated = self.report.replace(
            "| Actionability | C |\n",
            "| Actionability | C |\n| Vibes | A |\n",
        )
        self.assertProblem(ac.validate_audit_report(mutated), "invented criteria")


if __name__ == "__main__":
    unittest.main()
