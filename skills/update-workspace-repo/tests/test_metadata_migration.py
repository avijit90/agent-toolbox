"""Metadata moves preserve checkout semantics, local content, and file ownership."""
import json
import stat

from workspace_fixtures import ORCHARD_REPOS, TempCase, build_project, git, orchard_facts, tree_bytes


class MetadataMigrationTests(TempCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "project"
        build_project(self.root, ORCHARD_REPOS)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        git(self.workspace, "init", "-q", "-b", "main")
        code, report = self.scaffold("create", self.workspace, facts=orchard_facts())
        self.assertEqual(code, 0, report)
        self.manifest = (self.workspace / ".workspace/repos.json").read_bytes()
        self.legacy = {"workspace.repos.json": ".workspace/repos.json",
                       "workspace.local.json": ".workspace/local.json",
                       ".workspace-scaffold.json": ".workspace/scaffold.json"}
        (self.workspace / ".workspace/repos.json").rename(self.workspace / "workspace.repos.json")
        record_path = self.workspace / ".workspace/scaffold.json"
        record = json.loads(record_path.read_text())
        record["files"]["workspace.repos.json"] = record["files"].pop(".workspace/repos.json")
        (self.workspace / ".workspace-scaffold.json").write_text(json.dumps(record) + "\n")
        record_path.unlink()
        (self.workspace / ".workspace").rmdir()
        (self.workspace / ".gitignore").write_text("workspace.local.json\n")
        self.worktree = self.root / "checkouts" / "web"
        git(self.root / "orchard-web", "worktree", "add", "-q", "-b", "personal", str(self.worktree))
        self.local = b'{"schema":1,"repos":{"orchard-web":{"path":"../checkouts/web"}},"personal":"keep"}\n'
        local = self.workspace / "workspace.local.json"
        local.write_bytes(self.local)
        local.chmod(0o600)

    def test_dry_run_writes_nothing_and_resolution_never_ignores_legacy_local_data(self):
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertFalse(report["applied"])
        self.assertEqual({a["source"]: a["path"] for a in report["actions"]}, self.legacy)
        self.assertEqual(tree_bytes(self.workspace), before)
        code, result = self.resolve(self.workspace)
        self.assertEqual(code, 2, result)
        self.assertIn("legacy workspace metadata", result["error"])
        code, result = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 2, result)
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_apply_preserves_local_bytes_mode_and_root_relative_worktree_paths(self):
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        self.assertTrue(report["applied"])
        self.assertEqual((self.workspace / ".workspace/repos.json").read_bytes(), self.manifest)
        local = self.workspace / ".workspace/local.json"
        self.assertEqual(local.read_bytes(), self.local)
        self.assertEqual(stat.S_IMODE(local.stat().st_mode), 0o600)
        for name in self.legacy:
            self.assertFalse((self.workspace / name).exists())
        self.assertEqual(git(self.workspace, "check-ignore", ".workspace/local.json"), ".workspace/local.json")
        record = json.loads((self.workspace / ".workspace/scaffold.json").read_text())
        self.assertIn(".workspace/repos.json", record["files"])
        self.assertNotIn("workspace.repos.json", record["files"])
        code, result = self.resolve(self.workspace)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.by_id(result)["orchard-web"]["path"], str(self.worktree))
        code, result = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, result)
        self.assertEqual(local.read_bytes(), self.local)
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["actions"], [])
        self.assertEqual(tree_bytes(self.workspace), before)
        git(self.workspace, "add", "-A")
        self.assertNotIn(".workspace/local.json", git(self.workspace, "ls-files"))
        self.assertIn(".workspace/repos.json", git(self.workspace, "ls-files"))

    def test_duplicate_target_blocks_all_moves(self):
        directory = self.workspace / ".workspace"
        directory.mkdir()
        (directory / "repos.json").write_text('{"personal":"different map"}\n')
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 1, report)
        self.assertTrue(report["conflicts"])
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_malformed_local_data_blocks_all_moves(self):
        (self.workspace / "workspace.local.json").write_text("{broken")
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 1, report)
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_other_machine_can_move_only_its_ignored_local_file(self):
        old_local = self.workspace / "workspace.local.json"
        old_local.unlink()
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        shared_before = (self.workspace / ".workspace/repos.json").read_bytes()
        old_local.write_bytes(self.local)
        code, result = self.resolve(self.workspace)
        self.assertEqual(code, 2, result)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 0, report)
        self.assertEqual(len(report["actions"]), 1)
        self.assertEqual((self.workspace / ".workspace/local.json").read_bytes(), self.local)
        self.assertEqual((self.workspace / ".workspace/repos.json").read_bytes(), shared_before)
        code, result = self.resolve(self.workspace)
        self.assertEqual(code, 0, result)

    def test_symlinked_storage_or_ignore_file_never_writes_outside(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        (self.workspace / ".workspace").symlink_to(outside, target_is_directory=True)
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 2, report)
        self.assertEqual(tree_bytes(self.workspace), before)
        self.assertEqual(list(outside.iterdir()), [])
        (self.workspace / ".workspace").unlink()
        external_ignore = outside / "ignore"
        external_ignore.write_text("keep\n")
        (self.workspace / ".gitignore").unlink()
        (self.workspace / ".gitignore").symlink_to(external_ignore)
        code, report = self.scaffold("migrate", self.workspace, "--apply")
        self.assertEqual(code, 1, report)
        self.assertEqual(external_ignore.read_text(), "keep\n")
        self.assertTrue((self.workspace / "workspace.local.json").exists())
