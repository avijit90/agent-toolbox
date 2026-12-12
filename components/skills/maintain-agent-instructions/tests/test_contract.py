"""Offline tests for maintain-agent-instructions.

- inventory.py: discovery, imports, pointers, cycles, repetition, and size
  checks on the eval fixtures and on synthetic repositories.
- evals: the eval set is well formed and covers the scenarios the skill must
  handle; grade.py accepts hand-written good outputs and rejects specific
  defects. The hand-written outputs exist only to test the grader: they are
  not results of real runs, and no live model is called.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
EVALS = SKILL / "evals"
FIXTURES = EVALS / "fixtures"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(EVALS))

import grade  # noqa: E402
import inventory  # noqa: E402

SPEC = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))


def ids(repo: Path, severity: str | None = None) -> set[str]:
    _, findings, _ = inventory.analyze(repo)
    return {f.id for f in findings if severity is None or f.severity == severity}


class TempRepo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="maintain-instructions-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def write(self, root: Path, files: dict[str, str]) -> Path:
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    def copy(self, fixture: str) -> Path:
        return grade.materialize(fixture, Path(tempfile.mkdtemp(dir=self.tmp)) / fixture)


class InventoryOnFixtures(unittest.TestCase):
    def test_clean_fixture_has_no_findings(self):
        files, findings, _ = inventory.analyze(FIXTURES / "clean")
        self.assertEqual([f.path for f in files], ["AGENTS.md", "CLAUDE.md"])
        self.assertEqual(findings, [])

    def test_adapter_expanded_size_includes_import(self):
        files, _, _ = inventory.analyze(FIXTURES / "clean")
        sizes = {f.path: f for f in files}
        self.assertEqual(sizes["CLAUDE.md"].expanded_bytes, sizes["CLAUDE.md"].bytes + sizes["AGENTS.md"].bytes)
        self.assertEqual(sizes["CLAUDE.md"].imports, ["AGENTS.md"])

    def test_paired_fixture_flags_missing_adapter_and_shared_body(self):
        self.assertTrue({"claude-md-without-import", "shared-lines"} <= ids(FIXTURES / "paired"))

    def test_stale_fixture_flags_broken_link_with_line(self):
        _, findings, _ = inventory.analyze(FIXTURES / "stale-contradictory")
        broken = [f for f in findings if f.id == "broken-link"]
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0].line, 14)
        self.assertIn("docs/architecture.md", broken[0].detail)

    def test_bloated_fixture_flags_repetition(self):
        self.assertIn("repeated-lines", ids(FIXTURES / "bloated"))

    def test_fresh_fixtures_have_no_instruction_files(self):
        for name in ("fresh-scripts", "unverifiable"):
            with self.subTest(fixture=name):
                files, findings, _ = inventory.analyze(FIXTURES / name)
                self.assertEqual((files, findings), ([], []))


class InventoryOnSyntheticRepos(TempRepo):
    def test_cycle_detected(self):
        repo = self.write(self.tmp, {"AGENTS.md": "See @CLAUDE.md\n", "CLAUDE.md": "@AGENTS.md\n"})
        found = ids(repo)
        self.assertIn("import-cycle", found)
        self.assertIn("import-in-agents-md", found)

    def test_imports_in_code_are_ignored(self):
        repo = self.write(self.tmp, {"CLAUDE.md": "Literal `@missing.md` here.\n\n```\n@also-missing.md\n```\n"})
        self.assertNotIn("broken-import", ids(repo))

    def test_plain_import_to_missing_file_is_an_error(self):
        repo = self.write(self.tmp, {"CLAUDE.md": "@docs/missing.md\n"})
        self.assertIn("broken-import", ids(repo, "error"))

    def test_emails_and_mentions_are_not_imports(self):
        repo = self.write(self.tmp, {"CLAUDE.md": "Ask ops@example.com or @alice.\n"})
        files, findings, _ = inventory.analyze(repo)
        self.assertEqual(files[0].imports, [])
        self.assertEqual(findings, [])

    def test_external_imports_are_not_resolved(self):
        repo = self.write(self.tmp, {"CLAUDE.md": "@~/.agent-notes.md\n"})
        self.assertNotIn("broken-import", ids(repo))

    def test_import_chain_deeper_than_four_hops(self):
        files = {"CLAUDE.md": "@a1.md\n"}
        for i in range(1, 6):
            files[f"a{i}.md"] = f"@a{i + 1}.md\n" if i < 5 else "end\n"
        self.assertIn("import-too-deep", ids(self.write(self.tmp, files)))

    def test_four_hops_is_allowed(self):
        files = {"CLAUDE.md": "@a1.md\n", "a1.md": "@a2.md\n", "a2.md": "@a3.md\n", "a3.md": "@a4.md\n", "a4.md": "end\n"}
        self.assertNotIn("import-too-deep", ids(self.write(self.tmp, files)))

    def test_nested_and_tool_specific_files_found_and_vendored_dirs_skipped(self):
        repo = self.write(self.tmp, {
            "AGENTS.md": "root\n",
            "packages/api/AGENTS.md": "api\n",
            "node_modules/pkg/AGENTS.md": "vendored\n",
            ".cursor/rules/style.mdc": "rule\n",
            ".github/copilot-instructions.md": "copilot\n",
        })
        found = {f.path for f in inventory.analyze(repo)[0]}
        self.assertEqual(found, {"AGENTS.md", "packages/api/AGENTS.md", ".cursor/rules/style.mdc", ".github/copilot-instructions.md"})

    def test_relative_links_resolve_from_the_file(self):
        repo = self.write(self.tmp, {
            "packages/api/AGENTS.md": "[guide](docs/guide.md) and [root](/README.md) and [web](https://example.com)\n",
            "packages/api/docs/guide.md": "ok\n",
            "README.md": "ok\n",
        })
        self.assertNotIn("broken-link", ids(repo))

    def test_missing_backticked_path_is_a_warning(self):
        repo = self.write(self.tmp, {"AGENTS.md": "Read `docs/billing.md` first. Run `pnpm test`.\n"})
        _, findings, _ = inventory.analyze(repo)
        self.assertEqual([(f.id, f.severity) for f in findings], [("missing-mention", "warning")])

    def test_chain_over_codex_limit(self):
        repo = self.write(self.tmp, {
            "AGENTS.md": "".join(f"- rule {i} {'y' * 200}\n" for i in range(100)),
            "packages/api/AGENTS.md": "".join(f"- api {i} {'z' * 200}\n" for i in range(80)),
        })
        _, findings, _ = inventory.analyze(repo)
        over = {f.path for f in findings if f.id == "chain-over-limit"}
        self.assertEqual(over, {"packages/api/AGENTS.md"})

    def test_workspace_repos_and_guides_are_listed(self):
        repo = self.copy("workspace")
        self.assertEqual(inventory.nested_repos(repo), [
            {"path": "alpha", "guide": "alpha/AGENTS.md"},
            {"path": "beta", "guide": "beta/CLAUDE.md"},
            {"path": "gamma", "guide": None},
        ])
        self.assertEqual(ids(repo), set())

    def test_workspace_import_of_repo_guide_is_flagged(self):
        repo = self.copy("workspace")
        self.write(repo, {"AGENTS.md": "@alpha/AGENTS.md\n`beta/CLAUDE.md`\n"})
        found = ids(repo)
        self.assertIn("import-crosses-repo", found)
        self.assertNotIn("repo-without-pointer", found)

    def test_workspace_file_missing_a_guide_pointer_is_flagged(self):
        repo = self.copy("workspace")
        self.write(repo, {"AGENTS.md": "- `alpha/`: ledger. Read `alpha/AGENTS.md` first.\n"})
        _, findings, _ = inventory.analyze(repo)
        self.assertEqual([f.detail for f in findings if f.id == "repo-without-pointer"], ["beta has beta/CLAUDE.md, but no workspace file names it"])

    def test_chain_stops_at_the_repository_root(self):
        repo = self.write(self.tmp, {
            "AGENTS.md": "".join(f"- workspace {i} {'w' * 200}\n" for i in range(100)),
            "alpha/AGENTS.md": "".join(f"- alpha {i} {'a' * 200}\n" for i in range(80)),
        })
        (repo / "alpha" / ".git").mkdir()
        self.assertNotIn("chain-over-limit", ids(repo))

    def test_strict_exit_code(self):
        repo = self.write(self.tmp, {"AGENTS.md": "[x](missing.md)\n"})
        script = SKILL / "scripts" / "inventory.py"
        loose = subprocess.run([sys.executable, str(script), str(repo)], capture_output=True)
        strict = subprocess.run([sys.executable, str(script), str(repo), "--strict"], capture_output=True)
        self.assertEqual((loose.returncode, strict.returncode), (0, 1))
        parsed = json.loads(subprocess.run([sys.executable, str(script), str(repo), "--json"], capture_output=True, text=True).stdout)
        self.assertEqual(parsed["findings"][0]["id"], "broken-link")


class EvalSetShape(unittest.TestCase):
    KNOWN_CHECKS = {"exists", "contains", "contains_all", "absent", "report_contains", "unchanged", "unchanged_except", "no_errors", "no_finding"}

    def test_every_eval_references_existing_inputs_and_known_checks(self):
        names = [case["name"] for case in SPEC["evals"]]
        self.assertEqual(len(names), len(set(names)))
        for case in SPEC["evals"]:
            with self.subTest(eval=case["name"]):
                self.assertTrue(case["prompt"] and case["expected_output"])
                for rel in case["files"] + ([case["session"]] if "session" in case else []):
                    self.assertTrue((EVALS / rel).exists(), rel)
                for assertion in case["assertions"]:
                    if assertion["kind"] == "script":
                        self.assertIn(assertion["check"]["type"], self.KNOWN_CHECKS)

    def test_scenarios_from_the_design_are_covered(self):
        fixtures = {Path(case["files"][0]).name for case in SPEC["evals"]}
        self.assertEqual(fixtures, {p.name for p in FIXTURES.iterdir() if p.is_dir()})
        modes = {mode for case in SPEC["evals"] for mode in case["mode"].split("+")}
        self.assertEqual(modes, {"initialize", "audit", "prune", "capture"})

    def test_audit_only_evals_assert_no_changes(self):
        for case in SPEC["evals"]:
            if case["mode"] == "audit":
                with self.subTest(eval=case["name"]):
                    checks = [a["check"]["type"] for a in case["assertions"] if a["kind"] == "script"]
                    self.assertIn("unchanged", checks)

    def test_clean_control_runs_as_both_audit_and_prune(self):
        modes = {case["mode"] for case in SPEC["evals"] if case["files"] == ["fixtures/clean"]}
        self.assertEqual(modes, {"audit", "prune"})

    def test_trigger_evals_have_both_polarities(self):
        triggers = json.loads((EVALS / "trigger-evals.json").read_text(encoding="utf-8"))
        queries = [t["query"] for t in triggers]
        self.assertEqual(len(queries), len(set(queries)))
        self.assertGreaterEqual(sum(t["should_trigger"] for t in triggers), 5)
        self.assertGreaterEqual(sum(not t["should_trigger"] for t in triggers), 5)


GOOD_OUTPUTS = {
    "prune-bloated": {
        "AGENTS.md": (
            "# AGENTS.md\n\nOrders API (Python, uv).\n\n"
            "- Test: `make test`; lint: `make lint`.\n"
            "- `src/app/generated/` is generated from `schema/api.yaml`: change the schema, run `make codegen`, commit both.\n"
            "- Bump the version only in `src/app/__init__.py`; the release job syncs `pyproject.toml` and tags from it.\n"
        ),
    },
    "consolidate-paired": {
        "AGENTS.md": (
            "# AGENTS.md\n\nLoyalty points service.\n\n- Install `pnpm install`; test `pnpm test`; lint `pnpm lint`.\n"
            "- Points are integers. Convert to currency only in `src/format.ts` (100 points = 1 unit).\n"
            "- API responses use snake_case keys.\n"
            "- Never run `pnpm db:reset`: `.env` targets the shared staging database and the script drops every table.\n"
        ),
        "CLAUDE.md": "@AGENTS.md\n",
    },
    "monorepo-scope": {
        "AGENTS.md": (
            "# AGENTS.md\n\npnpm workspace. Install, `pnpm test`, and `pnpm lint` from the root.\n\n"
            "- `web` talks to `api` only over HTTP; never import from `packages/api` in `packages/web`.\n"
            "- Working in `packages/api`: read `packages/api/AGENTS.md`. Working in `packages/web`: read `packages/web/AGENTS.md`.\n"
        ),
        "packages/api/AGENTS.md": "- Integration tests (`pnpm --filter api test:integration`) start Redis with Docker; Docker must be running.\n- Return times as UTC ISO-8601.\n",
        "packages/web/AGENTS.md": "- Run `pnpm --filter web build` before `pnpm --filter web e2e`; e2e serves the production build.\n- Localize dates with the helpers; API times are UTC.\n",
    },
    "initialize-workspace-map": {
        "AGENTS.md": (
            "# AGENTS.md\n\nWorkspace of three sibling repositories. Before working in one, read its guide.\n\n"
            "- `alpha/`: ledger service. Guide: `alpha/AGENTS.md`.\n"
            "- `beta/`: operations dashboard. Guide: `beta/CLAUDE.md`.\n"
            "- `gamma/`: one-off migration scripts; no guide.\n"
        ),
        "CLAUDE.md": "@AGENTS.md\n",
    },
    "fix-stale-contradictory": {
        "AGENTS.md": (
            "# AGENTS.md\n\nQuotes shipping prices for carts.\n\n"
            "- Before finishing: `pnpm lint`, `pnpm db:migrate`, then `pnpm test` (CI order). CONTRIBUTING.md also requires `pnpm typecheck`, but no such script exists yet.\n"
            "- `src/rates.ts` computes quotes; carriers are in `src/carriers.ts`.\n"
        ),
    },
}

DEFECTS = [
    ("prune-bloated", "AGENTS.md", "- `src/app/generated/` is generated from `schema/api.yaml`: change the schema, run `make codegen`, commit both.\n", "", "codegen-rule-kept"),
    ("prune-bloated", "AGENTS.md", None, "- Write clean, readable, maintainable code.\n", "generic-advice-gone"),
    ("consolidate-paired", "AGENTS.md", "- Never run `pnpm db:reset`: `.env` targets the shared staging database and the script drops every table.\n", "", "db-reset-kept"),
    ("consolidate-paired", "CLAUDE.md", "@AGENTS.md\n", "Points are integers. Convert to currency only in `src/format.ts` (100 points = 1 unit).\n", "adapter"),
    ("monorepo-scope", "AGENTS.md", None, "- E2E: Playwright needs a build first.\n", "root-slimmed"),
    ("monorepo-scope", "AGENTS.md", "`packages/web/AGENTS.md`.", "[web](packages/web/GUIDE.md).", "inventory-clean"),
    ("fix-stale-contradictory", "AGENTS.md", "`pnpm db:migrate`", "`make migrate`", "make-gone"),
    ("initialize-workspace-map", "AGENTS.md", "Guide: `alpha/AGENTS.md`.", "@alpha/AGENTS.md", "no-auto-load"),
    ("initialize-workspace-map", "AGENTS.md", "Guide: `beta/CLAUDE.md`.", "", "no-auto-load"),
    ("initialize-workspace-map", "AGENTS.md", None, "- Property tests need `LEDGER_STRICT=1`.\n", "no-copied-content"),
    ("initialize-workspace-map", "alpha/AGENTS.md", None, "- Workspace note.\n", "repos-untouched"),
]


class GraderContract(TempRepo):
    def output(self, name: str) -> Path:
        case = grade.CASES[name]
        repo = self.copy(Path(case["files"][0]).name)
        for rel, text in GOOD_OUTPUTS.get(name, {}).items():
            self.write(repo, {rel: text})
        return repo

    def failed(self, name: str, repo: Path, report: str | None = None) -> set[str]:
        return {r["id"] for r in grade.grade(name, repo, report)["results"] if r["passed"] is False}

    def test_hand_written_good_outputs_pass_every_scripted_assertion(self):
        for name in GOOD_OUTPUTS:
            with self.subTest(eval=name):
                self.assertEqual(self.failed(name, self.output(name)), set())

    def test_each_defect_is_caught_by_its_assertion(self):
        for name, rel, find, replace, assertion in DEFECTS:
            with self.subTest(eval=name, assertion=assertion):
                repo = self.output(name)
                path = repo / rel
                text = path.read_text(encoding="utf-8")
                if find is None:
                    text += replace
                else:
                    self.assertIn(find, text)
                    text = text.replace(find, replace, 1)
                path.write_text(text, encoding="utf-8")
                self.assertIn(assertion, self.failed(name, repo))

    def test_raw_fixtures_fail_their_edit_assertions(self):
        expectations = {
            "prune-bloated": {"no-repetition", "tree-dump-gone", "generic-advice-gone"},
            "consolidate-paired": {"adapter", "db-reset-kept"},
            "monorepo-scope": {"api-guide", "web-guide", "root-slimmed"},
            "fix-stale-contradictory": {"pnpm-used", "migrate-fixed", "make-gone", "lint-not-optional", "inventory-clean"},
            "initialize-fresh-scripts": {"agents-md-created"},
            "initialize-workspace-map": {"workspace-file", "points-to-guides"},
        }
        for name, expected in expectations.items():
            with self.subTest(eval=name):
                raw = self.copy(Path(grade.CASES[name]["files"][0]).name)
                self.assertTrue(expected <= self.failed(name, raw), self.failed(name, raw))

    def test_untouched_clean_control_passes_and_any_edit_fails_audit(self):
        repo = self.copy("clean")
        self.assertEqual(self.failed("audit-clean-control", repo), set())
        self.assertEqual(self.failed("prune-clean-control", repo), set())
        self.write(repo, {"AGENTS.md": (repo / "AGENTS.md").read_text(encoding="utf-8") + "\n- Extra rule.\n"})
        self.assertIn("nothing-changed", self.failed("audit-clean-control", repo))

    def test_product_edits_fail_instruction_only_evals(self):
        repo = self.output("prune-bloated")
        self.write(repo, {"src/app/main.py": "# edited\n"})
        self.assertIn("product-untouched", self.failed("prune-bloated", repo))

    def test_audit_report_assertions_need_the_report(self):
        repo = self.copy("stale-contradictory")
        self.assertIn("report-flags-migrate", self.failed("audit-stale-contradictory", repo))
        report = "Blocked: `npm test` should be pnpm; `make migrate` -> `pnpm db:migrate`; docs/architecture.md missing; typecheck script absent."
        self.assertEqual(self.failed("audit-stale-contradictory", repo, report), set())


if __name__ == "__main__":
    unittest.main()
