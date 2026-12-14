"""Offline contract tests for create-repo-docs.

The reference outputs under evals/expected/ (reviewed outputs of real skill
runs) must pass every script-checkable eval assertion. A defect matrix then
plants one known flaw at a time and requires check_docs.py or grade.py to catch
it, so the checks are proven to have teeth. No live model is called.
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

import check_docs  # noqa: E402
import grade  # noqa: E402

SPEC = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
CASES = {case["name"]: Path(case["files"][0]).name for case in SPEC["evals"]}


class RepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="create-repo-docs-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def repo(self, eval_name: str) -> Path:
        """A fixture copy with the reference outputs written over it."""
        target = self.tmp / eval_name
        shutil.copytree(EVALS / "fixtures" / CASES[eval_name], target)
        for doc in (EVALS / "expected" / eval_name).iterdir():
            shutil.copy(doc, target / doc.name)
        return target

    def ids(self, repo: Path) -> set[str]:
        return {f.id for f in check_docs.check(repo)}


class ReferenceOutputTests(RepoCase):
    def test_every_eval_has_reference_outputs(self):
        for name in CASES:
            for doc in ("AGENTS.md", "README.md", "CLAUDE.md"):
                self.assertTrue((EVALS / "expected" / name / doc).is_file(), f"{name}/{doc}")

    def test_references_pass_every_scripted_assertion(self):
        for name in CASES:
            with self.subTest(eval=name):
                result = grade.grade(name, self.repo(name))
                failed = [e for e in result["expectations"] if e["passed"] is False]
                self.assertEqual(failed, [], json.dumps(failed, indent=2))

    def test_references_have_no_findings(self):
        for name in CASES:
            with self.subTest(eval=name):
                self.assertEqual(check_docs.check(self.repo(name)), [])

    def test_raw_fixtures_fail(self):
        # The fixtures are the "before" state; the checks must not pass them.
        for name, fixture in CASES.items():
            with self.subTest(eval=name):
                result = grade.grade(name, EVALS / "fixtures" / fixture)
                self.assertGreater(result["summary"]["failed"], 0)

    def test_every_scripted_assertion_has_a_check(self):
        for case in SPEC["evals"]:
            for assertion in case["assertions"]:
                if assertion["kind"] == "script":
                    self.assertIn(assertion["id"], grade.SCRIPTED, assertion["id"])


class DefectMatrixTests(RepoCase):
    def mutate(self, name: str, doc: str, find: str | None, replace: str) -> Path:
        repo = self.repo(name)
        path = repo / doc
        text = path.read_text(encoding="utf-8")
        if find is None:
            text += replace
        else:
            self.assertIn(find, text, "defect anchor missing from reference output")
            text = text.replace(find, replace, 1)
        path.write_text(text, encoding="utf-8")
        return repo

    def test_claude_md_with_content(self):
        repo = self.mutate("fresh-node-service", "CLAUDE.md", None, "\nAlways run the tests.\n")
        self.assertIn("claude-not-pointer", self.ids(repo))

    def test_claude_md_missing(self):
        repo = self.repo("fresh-node-service")
        (repo / "CLAUDE.md").unlink()
        self.assertIn("claude-missing", self.ids(repo))

    def test_comment_in_pointer_is_allowed(self):
        repo = self.repo("fresh-node-service")
        (repo / "CLAUDE.md").write_text("<!-- Agent instructions live in AGENTS.md -->\n@AGENTS.md\n", encoding="utf-8")
        self.assertNotIn("claude-not-pointer", self.ids(repo))

    def test_unknown_package_script(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", "- Lint: `pnpm lint`", "- Lint: `pnpm run typecheck`")
        self.assertIn("unknown-command", self.ids(repo))

    def test_unknown_make_target(self):
        repo = self.mutate("trim-bloated-agents-md", "AGENTS.md", "`make lint`", "`make vet`")
        self.assertIn("unknown-command", self.ids(repo))

    def test_broken_link(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n- Domain terms: [glossary](docs/GLOSSARY.md)\n")
        self.assertIn("broken-link", self.ids(repo))

    def test_link_inside_code_block_is_ignored(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n```markdown\n[example](docs/nope.md)\n```\n")
        self.assertNotIn("broken-link", self.ids(repo))

    def test_placeholder(self):
        repo = self.mutate("migrate-legacy-claude-md", "AGENTS.md", None, "\n- Deploy: TODO\n")
        self.assertIn("placeholder", self.ids(repo))

    def test_template_token(self):
        repo = self.mutate("migrate-legacy-claude-md", "AGENTS.md", None, "\n{{PURPOSE}}\n")
        self.assertIn("placeholder", self.ids(repo))

    def test_too_long(self):
        repo = self.mutate("trim-bloated-agents-md", "AGENTS.md", None, "\n" + "\n".join(f"- note {i}" for i in range(200)))
        self.assertIn("agents-too-long", self.ids(repo))

    def test_soft_length_is_a_warning(self):
        repo = self.mutate("trim-bloated-agents-md", "AGENTS.md", None, "\n" + "\n".join(f"- note {i}" for i in range(130)))
        findings = {f.id: f.severity for f in check_docs.check(repo)}
        self.assertEqual(findings.get("agents-long"), "warn")

    def test_tree_dump(self):
        tree = "\n".join(["```", "repo/"] + [f"├── dir{i}/" for i in range(20)] + ["```"])
        repo = self.mutate("trim-bloated-agents-md", "AGENTS.md", None, "\n" + tree + "\n")
        self.assertIn("tree-dump", self.ids(repo))

    def test_filler(self):
        repo = self.mutate("trim-bloated-agents-md", "AGENTS.md", None, "\n## Tips for Development\n\n- Write clean code.\n")
        self.assertIn("filler", self.ids(repo))

    def test_duplicated_prose(self):
        repo = self.repo("migrate-legacy-claude-md")
        agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
        gotchas = agents.split("## Gotchas", 1)[1]
        with (repo / "README.md").open("a", encoding="utf-8") as f:
            f.write("\n## Notes\n" + gotchas + "\n- A fourth sentence long enough to count as substantive prose for the check.\n")
        with (repo / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("\n- A fourth sentence long enough to count as substantive prose for the check.\n")
        self.assertIn("duplicated-prose", self.ids(repo))

    def test_readme_without_title(self):
        repo = self.repo("migrate-legacy-claude-md")
        readme = repo / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").split("\n", 1)[1], encoding="utf-8")
        self.assertIn("readme-title", self.ids(repo))

    def test_npm_in_pnpm_repo(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n- Install: `npm install`\n")
        self.assertIn("wrong-runner", self.ids(repo))

    def test_stale_path(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n- Handlers live in `src/api/`.\n")
        self.assertIn("stale-path", self.ids(repo))

    def test_path_outside_repo_dirs_is_ignored(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n- Build output goes to `dist/server.js`.\n")
        self.assertNotIn("stale-path", self.ids(repo))

    def test_optional_local_paths_are_exact_exclusions_not_unused_files(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", None, "\n- Optional machine state: `.workspace/local.json`.\n")
        (repo / '.workspace').mkdir()
        self.assertIn('stale-path', self.ids(repo))
        optional = ('.workspace/local.json', '.workspace/runs/')
        self.assertNotIn('stale-path', {f.id for f in check_docs.check(repo, optional_paths=optional)})
        self.assertFalse((repo / '.workspace/local.json').exists())
        self.assertEqual(check_docs.main([str(repo), '--optional-path', '.workspace/local.json', '--json']), 0)
        with (repo / 'AGENTS.md').open('a') as stream:
            stream.write('\n- Required source path: `src/missing.py`.\n- [Optional local state](.workspace/local.json)\n')
        self.assertIn('stale-path', {f.id for f in check_docs.check(repo, optional_paths=optional)})
        self.assertIn('broken-link', {f.id for f in check_docs.check(repo, optional_paths=optional)})
        self.assertEqual(check_docs.main([str(repo), '--optional-path', '.workspace/local.json', '--json']), 1)
        with self.assertRaises(SystemExit) as result:
            check_docs.main([str(repo), '--optional-path', '../outside'])
        self.assertEqual(result.exception.code, 2)

    def test_cli_exit_codes(self):
        good = self.repo("fresh-node-service")
        self.assertEqual(check_docs.main([str(good), "--json"]), 0)
        (good / "CLAUDE.md").write_text("# notes\n", encoding="utf-8")
        self.assertEqual(check_docs.main([str(good)]), 1)
        self.assertEqual(check_docs.main([str(self.tmp / "nope")]), 2)

    # Eval-assertion teeth: stale facts and dropped gotchas.

    def assert_assertion_fails(self, name: str, repo: Path, assertion_id: str):
        result = grade.grade(name, repo)
        row = next(e for e in result["expectations"] if e["id"] == assertion_id)
        self.assertIs(row["passed"], False, row)

    def test_stale_module_carried_forward(self):
        repo = self.mutate("migrate-legacy-claude-md", "AGENTS.md", "`src/csvl/transform.py` holds", "`core.py` holds")
        self.assert_assertion_fails("migrate-legacy-claude-md", repo, "stale-module-fixed")

    def test_stale_command_carried_forward(self):
        repo = self.mutate("migrate-legacy-claude-md", "AGENTS.md", "`make test`", "`python -m pytest`")
        self.assert_assertion_fails("migrate-legacy-claude-md", repo, "stale-command-fixed")

    def test_gotcha_dropped(self):
        repo = self.repo("migrate-legacy-claude-md")
        path = repo / "AGENTS.md"
        path.write_text("\n".join(ln for ln in path.read_text(encoding="utf-8").splitlines() if "utf-8-sig" not in ln) + "\n", encoding="utf-8")
        self.assert_assertion_fails("migrate-legacy-claude-md", repo, "gotchas-migrated")

    def test_npm_used_in_pnpm_repo(self):
        repo = self.mutate("fresh-node-service", "AGENTS.md", "- Lint: `pnpm lint`", "- Lint: `npm run lint`")
        self.assert_assertion_fails("fresh-node-service", repo, "pnpm-only")

    def test_single_test_missing(self):
        repo = self.repo("trim-bloated-agents-md")
        path = repo / "AGENTS.md"
        path.write_text("\n".join(ln for ln in path.read_text(encoding="utf-8").splitlines() if "-run" not in ln) + "\n", encoding="utf-8")
        self.assert_assertion_fails("trim-bloated-agents-md", repo, "single-test")

    def test_readme_touched_when_told_not_to(self):
        repo = self.mutate("trim-bloated-agents-md", "README.md", None, "\n## Roadmap\n\nMore endpoints.\n")
        self.assert_assertion_fails("trim-bloated-agents-md", repo, "readme-untouched")


if __name__ == "__main__":
    unittest.main()
