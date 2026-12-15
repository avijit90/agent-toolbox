"""Offline contract tests for create-repo-knowledge-base.

Reference outputs (reviewed results of real runs) must pass every scripted
eval assertion; raw fixtures must fail; a defect matrix proves
check_knowledge.py catches each structural fault. No live model is called.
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

import check_knowledge  # noqa: E402
import grade  # noqa: E402

SPEC = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
CASES = {case["name"]: Path(case["files"][0]).name for case in SPEC["evals"]}


class RepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="setup-knowledge-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def repo(self, name: str) -> Path:
        target = self.tmp / name
        shutil.copytree(EVALS / "fixtures" / CASES[name], target)
        expected = EVALS / "expected" / name
        shutil.copy(expected / "AGENTS.md", target / "AGENTS.md")
        shutil.copytree(expected / "docs", target / "docs", dirs_exist_ok=True)
        return target

    def ids(self, repo: Path, severity: str = "error") -> set[str]:
        return {f.id for f in check_knowledge.check(repo) if f.severity == severity}

    def edit(self, path: Path, find: str | None, replace: str) -> None:
        text = path.read_text(encoding="utf-8")
        if find is None:
            text += replace
        else:
            self.assertIn(find, text, "defect anchor missing")
            text = text.replace(find, replace, 1)
        path.write_text(text, encoding="utf-8")


class ReferenceOutputTests(RepoCase):
    def test_references_pass_every_scripted_assertion(self):
        for name in CASES:
            with self.subTest(eval=name):
                result = grade.grade(name, self.repo(name))
                failed = [e for e in result["expectations"] if e["passed"] is False]
                self.assertEqual(failed, [], json.dumps(failed, indent=2))

    def test_established_legacy_navigation_indexes_still_validate(self):
        repo = self.repo("shipments-full-knowledge-base")
        for directory in (repo / "docs/adr", repo / "docs/features"):
            (directory / "INDEX.md").rename(directory / "README.md")
        self.assertNotIn("adr-index-missing", self.ids(repo))
        self.assertNotIn("feature-index-missing", self.ids(repo))
        self.assertNotIn("feature-sections", self.ids(repo))

    def test_competing_navigation_indexes_are_reported(self):
        repo = self.repo("shipments-full-knowledge-base")
        index = repo / "docs/adr/INDEX.md"
        (index.parent / "README.md").write_bytes(index.read_bytes())
        self.assertIn("index-duplicate", self.ids(repo))

    def test_case_distinct_navigation_entries(self):
        repo = self.repo("shipments-full-knowledge-base")
        directory = repo / "docs/adr"
        upper = directory / "INDEX.md"
        lower = directory / "index.md"
        lower.write_bytes(upper.read_bytes())
        if len([p for p in directory.iterdir() if p.name in {"INDEX.md", "index.md"}]) == 1:
            self.assertNotIn("index-duplicate", self.ids(repo))
        else:
            self.assertIn("index-duplicate", self.ids(repo))

    def test_raw_fixtures_fail(self):
        for name, fixture in CASES.items():
            with self.subTest(eval=name):
                self.assertGreater(grade.grade(name, EVALS / "fixtures" / fixture)["summary"]["failed"], 0)

    def test_every_scripted_assertion_has_a_check(self):
        for case in SPEC["evals"]:
            for assertion in case["assertions"]:
                if assertion["kind"] == "script":
                    self.assertIn(assertion["id"], grade.SCRIPTED)

    def test_pre_template_adr_is_only_a_warning(self):
        repo = self.repo("shipments-full-knowledge-base")
        self.assertIn("adr-sections", self.ids(repo, "warn"))
        self.assertNotIn("adr-sections", self.ids(repo))


class GlossaryDefectTests(RepoCase):
    def glossary(self) -> tuple[Path, Path]:
        repo = self.repo("csvl-small-repo")
        return repo, repo / "docs" / "GLOSSARY.md"

    def test_unsorted(self):
        repo, path = self.glossary()
        self.edit(path, None, "\n- **Aardvark**: A term added out of order on purpose.\n")
        self.assertIn("glossary-unsorted", self.ids(repo))

    def test_duplicate(self):
        repo, path = self.glossary()
        first = next(ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith("- **"))
        self.edit(path, first, first + "\n" + first)
        self.assertIn("glossary-duplicate", self.ids(repo))

    def test_thin_definition(self):
        repo, path = self.glossary()
        self.edit(path, None, "\n- **Zebra**: Stripes.\n")
        self.assertIn("glossary-thin", self.ids(repo))

    def test_no_entries(self):
        repo, path = self.glossary()
        path.write_text("# Glossary\n\nNothing yet.\n", encoding="utf-8")
        self.assertIn("glossary-empty", self.ids(repo))

    def test_stale_code_reference(self):
        repo, path = self.glossary()
        self.edit(path, None, "\n- **Zipper**: Joins rows together before output (`src/csvl/zipper.py`).\n")
        self.assertIn("stale-path", self.ids(repo))


class GlossaryNavigationTests(RepoCase):
    def write(self, relative: str, text: str) -> Path:
        path = self.tmp / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_fresh_glossary_with_a_conditional_pointer(self):
        self.write("docs/GLOSSARY.md", """# Shipping

Vocabulary for physical packages.

## Language

**Shipment**:
A physical package sent to a customer.

**Label**:
A printed identifier
for a **Shipment**.
_Avoid_: UI label
""")
        self.write("AGENTS.md", "# Instructions\n\n## Where to look\n\n"
                   "- [Domain terms](docs/GLOSSARY.md). Read before naming domain types.\n")
        self.assertEqual(self.ids(self.tmp), set())

    def test_default_destinations_preserve_the_location(self):
        for destination in ("GLOSSARY.md", "docs/glossary.md"):
            with self.subTest(destination=destination):
                path = self.write(destination, "# Shipping\n\n- **Label**: A printed identifier for one shipment.\n")
                self.write("AGENTS.md", f"# Instructions\n\n- Domain terms in {destination}. Read when naming types.\n")
                self.assertEqual(self.ids(self.tmp), set())
                path.unlink()

    def test_custom_location_with_existing_claude_guidance(self):
        destination = "packages/shipping/Domain terms.md"
        self.write(destination, "# Shipping\n\n- **Label**: A printed identifier for one shipment.\n")
        self.write("CLAUDE.md", f"# Instructions\n\n- [Glossary](<{destination}>). Read when naming types.\n")
        self.assertEqual(check_knowledge.main([str(self.tmp), "--glossary", destination]), 0)

    def test_glossary_link_label_cannot_stand_in_for_the_correct_destination(self):
        self.write("GLOSSARY.md", "# Shipping\n\n**Label**:\nA printed identifier for one shipment.\n")
        self.write("AGENTS.md", "# Instructions\n\n- [GLOSSARY.md](docs/GLOSSARY.md.bak). Read when naming types.\n")
        self.assertEqual(self.ids(self.tmp), {"pointer-missing"})

    def test_avoid_line_cannot_stand_in_for_the_definition(self):
        self.write("GLOSSARY.md", "# Shipping\n\n**Label**:\n_Avoid_: Any word from the UI\n")
        self.write("AGENTS.md", "# Instructions\n\n- [Glossary](GLOSSARY.md).\n")
        self.assertEqual(self.ids(self.tmp), {"glossary-thin"})

    def mapped_repo(self) -> Path:
        self.write("packages/billing/GLOSSARY.md", "# Billing\n\n**Account**:\nThe party responsible for paying invoices.\n")
        self.write("packages/identity/TERMS.md", "# Identity\n\n**Account**:\nThe identity a person uses to sign in.\n")
        self.write("AGENTS.md", "# Instructions\n\n## Where to look\n\n"
                   "- [Domain terms](docs/GLOSSARY-MAP.md). Read before changing domain types.\n")
        return self.write("docs/GLOSSARY-MAP.md", """# Glossary Map

## Contexts

- [Billing](../packages/billing/GLOSSARY.md) covers invoice responsibilities.
- [Identity](../packages/identity/TERMS.md) covers sign-in.

## Relationships

- See the [project instructions](../AGENTS.md) for navigation.
""")

    def test_same_term_has_distinct_meanings_in_two_contexts(self):
        self.mapped_repo()
        self.assertEqual(self.ids(self.tmp), set())

    def test_broken_context_link(self):
        path = self.mapped_repo()
        self.edit(path, "../packages/identity/TERMS.md", "../packages/identity/missing.md")
        self.assertEqual(self.ids(self.tmp), {"broken-link"})

    def test_context_links_must_lead_to_distinct_glossaries(self):
        path = self.mapped_repo()
        self.edit(path, "../packages/identity/TERMS.md", "../packages/billing/GLOSSARY.md")
        self.assertEqual(self.ids(self.tmp), {"glossary-map-contexts"})

    def test_context_glossary_defects_are_reported(self):
        self.mapped_repo()
        self.edit(self.tmp / "packages/identity/TERMS.md", "The identity a person uses to sign in.", "Identity.")
        findings = check_knowledge.check(self.tmp)
        self.assertEqual([(f.id, f.file) for f in findings], [("glossary-thin", "packages/identity/TERMS.md")])


class AdrDefectTests(RepoCase):
    def adr_dir(self) -> tuple[Path, Path]:
        repo = self.repo("shipments-full-knowledge-base")
        return repo, repo / "docs" / "adr"

    def test_numbering_gap(self):
        repo, adr = self.adr_dir()
        (adr / "0003-print-labels-in-a-background-worker.md").rename(adr / "0005-print-labels-in-a-background-worker.md")
        self.assertIn("adr-numbering-gap", self.ids(repo, "warn"))
        self.assertNotIn("adr-numbering", self.ids(repo))

    def test_historical_zero_number_is_preserved_but_duplicate_identities_fail(self):
        repo, adr = self.adr_dir()
        (adr / "0000-historical-choice.md").write_text("# 0. Historical choice\n\nStatus: superseded by 0001\n")
        self.assertNotIn("adr-numbering", self.ids(repo))
        shutil.copy(adr / "0001-use-fastify.md", adr / "0001-duplicate-choice.md")
        self.assertIn("adr-numbering", self.ids(repo))

    def test_bad_filename(self):
        repo, adr = self.adr_dir()
        (adr / "Use_Redis.md").write_text("# 4. Use Redis\n\nStatus: accepted\n", encoding="utf-8")
        self.assertIn("adr-filename", self.ids(repo))

    def test_title_number_mismatch(self):
        repo, adr = self.adr_dir()
        self.edit(adr / "0002-use-bullmq-for-background-jobs.md", "# 2.", "# 7.")
        self.assertIn("adr-title", self.ids(repo))

    def test_missing_status(self):
        repo, adr = self.adr_dir()
        path = adr / "0002-use-bullmq-for-background-jobs.md"
        path.write_text("\n".join(ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("Status:")) + "\n", encoding="utf-8")
        self.assertIn("adr-status", self.ids(repo))

    def test_not_indexed(self):
        repo, adr = self.adr_dir()
        shutil.copy(adr / "0003-print-labels-in-a-background-worker.md", adr / "0004-copy-for-test.md")
        self.edit(adr / "0004-copy-for-test.md", "# 3.", "# 4.")
        self.assertIn("adr-not-indexed", self.ids(repo))

    def test_index_missing(self):
        repo, adr = self.adr_dir()
        (adr / "INDEX.md").unlink()
        self.assertIn("adr-index-missing", self.ids(repo))

    def test_broken_link_in_index(self):
        repo, adr = self.adr_dir()
        self.edit(adr / "INDEX.md", None, "\n- See [ADR 9](0009-missing.md).\n")
        self.assertIn("broken-link", self.ids(repo))


class FeatureMapDefectTests(RepoCase):
    def feature(self) -> tuple[Path, Path]:
        repo = self.repo("shipments-full-knowledge-base")
        return repo, repo / "docs" / "features" / "label-printing.md"

    def test_checks_implementation_maps_without_grading_functional_maps(self):
        repo, path = self.feature()
        implementation_dir = path.parent.with_name("implementation-maps")
        path.parent.rename(implementation_dir)
        path.parent.mkdir()
        functional_map = "# Print a label\n\n## Behavior\nA clerk can print a shipping label.\n"
        path.write_text(functional_map, encoding="utf-8")

        relative_dir = implementation_dir.relative_to(repo).as_posix()
        args = [str(repo), "--implementation-dir", relative_dir, "--json"]
        self.assertEqual(check_knowledge.main(args), 1)
        self.edit(repo / "AGENTS.md", "docs/features/", relative_dir + "/")
        self.assertEqual(check_knowledge.main(args), 0)
        self.assertEqual(path.read_text(encoding="utf-8"), functional_map)

    def test_missing_section(self):
        repo, path = self.feature()
        self.edit(path, "## Tests", "## Testing notes")
        self.assertIn("feature-sections", self.ids(repo))

    def test_stale_path(self):
        repo, path = self.feature()
        self.edit(path, None, "\n- `src/jobs/retry.ts`: retry policy\n")
        self.assertIn("stale-path", self.ids(repo))

    def test_not_indexed(self):
        repo, path = self.feature()
        shutil.copy(path, path.parent / "label-reprinting.md")
        self.assertIn("feature-not-indexed", self.ids(repo))


class PointerDefectTests(RepoCase):
    def test_agents_md_missing_pointer(self):
        repo = self.repo("csvl-small-repo")
        path = repo / "AGENTS.md"
        path.write_text("\n".join(ln for ln in path.read_text(encoding="utf-8").splitlines() if "docs/features" not in ln) + "\n", encoding="utf-8")
        self.assertIn("pointer-missing", self.ids(repo))

    def test_empty_docs_is_an_error(self):
        self.assertIn("nothing-to-check", self.ids(EVALS / "fixtures" / "csvl"))

    def test_cli_exit_codes(self):
        good = self.repo("csvl-small-repo")
        self.assertEqual(check_knowledge.main([str(good), "--json"]), 0)
        self.assertEqual(check_knowledge.main([str(EVALS / "fixtures" / "csvl")]), 1)
        self.assertEqual(check_knowledge.main([str(self.tmp / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
