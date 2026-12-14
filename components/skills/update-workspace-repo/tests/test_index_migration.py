"""New INDEX navigation and explicit ownership-safe legacy index migration."""
import hashlib
import json
import subprocess

from workspace_fixtures import ORCHARD_REPOS, TempCase, build_project, env, git, orchard_facts, tree_bytes


class IndexMigrationTests(TempCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "project"
        build_project(self.root, ORCHARD_REPOS)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        git(self.workspace, "init", "-q", "-b", "main")
        code, report = self.scaffold("create", self.workspace, facts=orchard_facts())
        self.assertEqual(code, 0, report)
        self.directories = ("docs/adr", "docs/conventions", "docs/architecture", "docs/journeys")

    def legacy_indexes(self):
        record_path = self.workspace / ".workspace/scaffold.json"
        record = json.loads(record_path.read_text())
        record["template_version"] = "3"
        for directory in self.directories:
            old, modern = f"{directory}/README.md", f"{directory}/INDEX.md"
            (self.workspace / modern).rename(self.workspace / old)
            entry = record["files"].pop(modern)
            entry["template"] = entry["template"].replace("/INDEX.md.tmpl", "/README.md.tmpl")
            record["files"][old] = entry
        agents = self.workspace / "AGENTS.md"
        agents.write_text(agents.read_text().replace("/INDEX.md", "/README.md"))
        record["files"]["AGENTS.md"]["sha256"] = hashlib.sha256(agents.read_bytes()).hexdigest()
        record_path.write_text(json.dumps(record) + "\n")

    def test_new_layout_uses_indexes_and_ignores_only_local_evidence(self):
        self.assertTrue((self.workspace / "README.md").is_file())
        for directory in self.directories:
            self.assertTrue((self.workspace / directory / "INDEX.md").is_file())
            self.assertFalse((self.workspace / directory / "README.md").exists())
        evidence = self.workspace / ".workspace/runs/run-1/check.json"
        evidence.parent.mkdir(parents=True)
        evidence.write_text('{"check":"local"}\n')
        self.assertEqual(git(self.workspace, "check-ignore", ".workspace/runs/run-1/check.json"), ".workspace/runs/run-1/check.json")
        result = subprocess.run(["git", "check-ignore", ".workspace/repos.json", ".workspace/scaffold.json"], cwd=self.workspace, env=env(), capture_output=True)
        self.assertEqual(result.returncode, 1, "shared metadata must remain trackable")
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertTrue(report["gitignore_ignores_runs"])

    def test_legacy_refresh_keeps_one_canonical_index_until_explicit_migration(self):
        self.legacy_indexes()
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        for directory in self.directories:
            self.assertIn(f"{directory}/README.md", self.actions(report))
            self.assertFalse((self.workspace / directory / "INDEX.md").exists())
        self.assertIn("migrate-indexes", "\n".join(report["advisories"]))

    def test_migration_is_a_dry_run_then_moves_and_refreshes_links(self):
        self.legacy_indexes()
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate-indexes", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(len(report["actions"]), 4)
        self.assertEqual(tree_bytes(self.workspace), before)
        code, report = self.scaffold("migrate-indexes", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        for directory in self.directories:
            self.assertTrue((self.workspace / directory / "INDEX.md").is_file())
            self.assertFalse((self.workspace / directory / "README.md").exists())
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        agents = (self.workspace / "AGENTS.md").read_text()
        self.assertIn("docs/adr/INDEX.md", agents)
        self.assertNotIn("docs/adr/README.md", agents)
        record = json.loads((self.workspace / ".workspace/scaffold.json").read_text())
        self.assertIn("docs/adr/INDEX.md", record["files"])
        self.assertNotIn("docs/adr/README.md", record["files"])
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate-indexes", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["actions"], [])
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_customized_index_blocks_moves_and_is_preserved_without_a_duplicate(self):
        self.legacy_indexes()
        index = self.workspace / "docs/adr/README.md"
        index.write_text(index.read_text() + "\nTeam-specific notes.\n")
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate-indexes", self.workspace, "--apply")
        self.assertEqual(code, 1, report)
        self.assertEqual(tree_bytes(self.workspace), before)
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertIn("Team-specific notes", index.read_text())
        self.assertFalse((self.workspace / "docs/adr/INDEX.md").exists())

    def test_established_lowercase_custom_index_stays_canonical(self):
        modern = self.workspace / "docs/adr/INDEX.md"
        custom = modern.with_name("index.md")
        modern.rename(custom)
        record_path = self.workspace / ".workspace/scaffold.json"
        record = json.loads(record_path.read_text())
        record["files"].pop("docs/adr/INDEX.md")
        record_path.write_text(json.dumps(record) + "\n")
        custom.write_text("# Team decisions\n\nKeep the existing navigation.\n")
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["docs/adr/index.md"], "preserve")
        self.assertNotIn("INDEX.md", {p.name for p in modern.parent.iterdir()})
        self.assertIn("index.md", {p.name for p in modern.parent.iterdir()})
        self.assertIn("Keep the existing navigation", custom.read_text())
        self.assertIn("docs/adr/index.md", (self.workspace / "AGENTS.md").read_text())

    def test_competing_destination_blocks_all_moves(self):
        self.legacy_indexes()
        (self.workspace / "docs/adr/INDEX.md").write_text("# Another index\n")
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate-indexes", self.workspace, "--apply")
        self.assertEqual(code, 1, report)
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_update_merges_local_evidence_ignore_rule(self):
        path = self.workspace / ".gitignore"
        path.write_text(path.read_text().replace(".workspace/runs/\n", ""))
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)[".gitignore"], "merge")
        self.assertIn(".workspace/runs/", path.read_text().splitlines())
