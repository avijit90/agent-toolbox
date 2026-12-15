"""Distribution contract tests: npx skills discovery, symlink scan and native packaging checks.

`scripts/check_repo.py` is run against throwaway copies of the repository with one defect injected at a
time. A defect is caught when it adds a FAIL line that the unmodified copy does not have, so these tests
do not depend on whether every host adapter file has landed yet. No network, no `npx`, no host CLI.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IGNORED = shutil.ignore_patterns(".git", ".worktree", "node_modules", "artifacts", "__pycache__", "apm_modules")


def discover_like_npx_skills(root: Path) -> set[str]:
    """The documented `npx skills` rules for this layout: walk `skills/` up to three levels, and a
    SKILL.md at a shallower level shadows everything below it."""
    found: set[str] = set()

    def walk(folder: Path, depth: int) -> None:
        if (folder / "SKILL.md").is_file():
            found.add(folder.name)
            return
        if depth == 3:
            return
        for child in sorted(p for p in folder.iterdir() if p.is_dir()):
            walk(child, depth + 1)

    for child in sorted(p for p in (root / "skills").iterdir() if p.is_dir()):
        walk(child, 1)
    return found


class DiscoveryTests(unittest.TestCase):
    def test_npx_skills_offers_exactly_the_top_level_skills(self):
        top = {p.name for p in (REPO_ROOT / "skills").iterdir() if p.is_dir()}
        self.assertEqual(discover_like_npx_skills(REPO_ROOT), top)
        self.assertEqual(len(top), 20)
        self.assertIn("cleanup-merged-worktree", top)

    def test_cleanup_merged_worktree_ships_once_as_standalone_workspace_kit_skill(self):
        entries = json.loads((REPO_ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        owners = [e["name"] for e in entries if "./skills/cleanup-merged-worktree" in e.get("skills", [])]
        self.assertEqual(owners, ["workspace-kit"])
        kit = next(e for e in entries if e["name"] == "workspace-kit")
        self.assertEqual(kit["skills"].count("./skills/cleanup-merged-worktree"), 1)
        lifecycle = (REPO_ROOT / "skills/workspace-lifecycle/SKILL.md").read_text(encoding="utf-8").split("\n---", 1)[0]
        self.assertNotIn("skills/cleanup-merged-worktree", lifecycle)

    def test_bundled_upstream_skills_are_hidden_by_standard_docs(self):
        upstream = list((REPO_ROOT / "skills/standard-docs/upstream").rglob("SKILL.md"))
        self.assertTrue(upstream, "the bundled upstream skills should exist")
        self.assertNotIn("agents-md", discover_like_npx_skills(REPO_ROOT))
        self.assertTrue((REPO_ROOT / "skills/standard-docs/SKILL.md").is_file())

    def test_documented_skill_list_matches_the_folders(self):
        text = (REPO_ROOT / "docs/installation.md").read_text(encoding="utf-8")
        section = text.split("### What it discovers", 1)[1].split("###", 1)[0]
        documented = set(re.findall(r"`([a-z0-9-]+)`", section.split("`standard-docs` bundles", 1)[0]))
        self.assertEqual(documented, {p.name for p in (REPO_ROOT / "skills").iterdir() if p.is_dir()})

    def test_every_documented_npx_command_is_version_pinned(self):
        for rel in ("README.md", "docs/installation.md", "docs/codex.md", "docs/opencode.md", "docs/pi.md"):
            path = REPO_ROOT / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\bnpx\s+(?:-y\s+|--yes\s+)?skills(?!@\d+\.\d+\.\d+)(?=\s+[a-z])", text), rel)
            self.assertIsNone(re.search(r"skills@(?:latest|next)", text), rel)

    def test_release_version_is_the_same_everywhere_it_is_written(self):
        version = re.search(r'^version:\s*"([^"]+)"', (REPO_ROOT / "apm.yml").read_text(encoding="utf-8"), re.M).group(1)
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        for rel in (".codex-plugin/plugin.json", "package.json"):
            path = REPO_ROOT / rel
            if path.is_file():
                self.assertEqual(json.loads(path.read_text(encoding="utf-8")).get("version"), version, rel)
        self.assertIn(f"@v{version}", (REPO_ROOT / "docs/installation.md").read_text(encoding="utf-8"))


class MutatedCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="distribution-test-")
        cls.base = Path(cls._tmp.name) / "base"
        shutil.copytree(REPO_ROOT, cls.base, ignore=IGNORED, symlinks=True)
        cls.baseline = cls.fails(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @staticmethod
    def fails(root: Path) -> set[str]:
        run = subprocess.run([sys.executable, "-B", str(root / "scripts/check_repo.py")], cwd=root, capture_output=True, text=True, timeout=300)
        return {line for line in run.stdout.splitlines() if line.startswith("FAIL")}

    def mutated(self, name: str) -> Path:
        copy = Path(self._tmp.name) / name
        shutil.copytree(self.base, copy, symlinks=True)
        self.addCleanup(shutil.rmtree, copy, ignore_errors=True)
        return copy

    def assertCaught(self, copy: Path, label: str):
        new = [line for line in self.fails(copy) - self.baseline if label in line]
        self.assertTrue(new, f"{label!r} not reported; new failures: {sorted(self.fails(copy) - self.baseline)}")

    def test_unmodified_copy_adds_no_failures(self):
        self.assertEqual(self.fails(self.mutated("same")) - self.baseline, set())

    def test_symlink_in_distributable_content_fails(self):
        copy = self.mutated("symlink")
        os.symlink("SKILL.md", copy / "skills/create-skill/alias.md")
        self.assertCaught(copy, "no symlinks")

    def test_nested_git_checkout_symlink_is_ignored(self):
        copy = self.mutated("nested")
        clone = copy / "scratch-clone"
        (clone / ".git").mkdir(parents=True)
        os.symlink("README.md", clone / "link.md")
        ignored = copy / ".worktree/topic/name"
        ignored.mkdir(parents=True)
        os.symlink("x", ignored / "link")
        self.assertEqual(self.fails(copy) - self.baseline, set())

    @unittest.skipUnless(shutil.which("git"), "git is required")
    def test_tracked_symlink_fails_even_in_an_ignored_folder(self):
        copy = self.mutated("tracked")
        (copy / "node_modules/pkg").mkdir(parents=True)
        os.symlink("x", copy / "node_modules/pkg/link")
        subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
        subprocess.run(["git", "add", "-f", "node_modules/pkg/link"], cwd=copy, check=True)
        self.assertCaught(copy, "no symlinks")

    def test_extra_top_level_skill_fails(self):
        copy = self.mutated("extra")
        shutil.copytree(copy / "skills/create-skill", copy / "skills/create-skill-copy")
        self.assertCaught(copy, "exactly the intended top-level skills")

    def test_skill_copy_outside_skills_fails(self):
        copy = self.mutated("copy")
        (copy / ".opencode").mkdir(exist_ok=True)
        shutil.copy(copy / "skills/create-skill/SKILL.md", copy / ".opencode/SKILL.md")
        self.assertCaught(copy, "no SKILL.md outside skills/")

    def test_second_discovery_folder_fails(self):
        copy = self.mutated("second")
        (copy / ".agents/skills/create-skill").mkdir(parents=True)
        self.assertCaught(copy, "no second skill discovery folder")

    def test_root_skill_md_fails(self):
        copy = self.mutated("root")
        (copy / "SKILL.md").write_text("---\nname: root\ndescription: x\n---\n", encoding="utf-8")
        self.assertCaught(copy, "no SKILL.md at the repository root")

    def test_upstream_skill_outside_standard_docs_fails(self):
        copy = self.mutated("upstream")
        stray = copy / "skills/create-skill/stray/SKILL.md"
        stray.parent.mkdir()
        stray.write_text("---\nname: stray\ndescription: x\n---\n", encoding="utf-8")
        self.assertCaught(copy, "bundled upstream source of standard-docs")

    def test_extra_discovery_path_in_skills_sh_json_fails(self):
        copy = self.mutated("skillsjson")
        (copy / "skills.sh.json").write_text('{"paths": ["./plugins"]}', encoding="utf-8")
        self.assertCaught(copy, "skills.sh.json adds no discovery path")

    def test_unpinned_npx_in_docs_fails(self):
        copy = self.mutated("unpinned")
        with (copy / "README.md").open("a", encoding="utf-8") as handle:
            handle.write("\n```bash\nnpx skills add avijit90/agent-toolbox\n```\n")
        self.assertCaught(copy, "only at an exact version")

    def test_other_cli_version_in_docs_fails(self):
        copy = self.mutated("version")
        with (copy / "docs/installation.md").open("a", encoding="utf-8") as handle:
            handle.write("\nnpx skills@9.9.9 add x\n")
        self.assertCaught(copy, "exercised skills CLI version")

    def test_installation_contract_phrase_removed_fails(self):
        copy = self.mutated("contract")
        path = copy / "docs/installation.md"
        path.write_text(path.read_text(encoding="utf-8").replace("DISABLE_TELEMETRY", "X"), encoding="utf-8")
        self.assertCaught(copy, "telemetry opt-out")

    def test_manifest_version_drift_fails(self):
        copy = self.mutated("drift")
        path = copy / ".codex-plugin/plugin.json"
        if not path.is_file():
            self.skipTest("Codex manifest has not landed")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = "9.9.9"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertCaught(copy, ".codex-plugin/plugin.json carries the release version")

    def test_manifest_with_missing_skills_path_fails(self):
        copy = self.mutated("missingpath")
        path = copy / ".codex-plugin/plugin.json"
        if not path.is_file():
            self.skipTest("Codex manifest has not landed")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["skills"] = "./nope/"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertCaught(copy, ".codex-plugin/plugin.json references only existing")

    def test_wrapper_that_copies_the_body_or_drifts_fails(self):
        copy = self.mutated("wrapper")
        wrapper = copy / ".codex-plugin/skills/create-skill/SKILL.md"
        wrapper.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(copy / "skills/create-skill/SKILL.md", wrapper)
        self.assertCaught(copy, "is thin and points at skills/create-skill/SKILL.md")
        other = copy / ".codex-plugin/skills/create-plugin"
        if other.is_dir():
            shutil.rmtree(other)
            self.assertCaught(copy, "native wrappers cover exactly the intended skills")
        extra = copy / ".codex-plugin/skills/not-a-skill"
        extra.mkdir()
        (extra / "SKILL.md").write_text("---\nname: not-a-skill\ndescription: x\n---\n", encoding="utf-8")
        self.assertCaught(copy, "native wrappers cover exactly the intended skills")

    def test_thin_wrapper_is_accepted(self):
        copy = self.mutated("thin")
        for skill in (copy / "skills").iterdir():
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            head = text.split("\n---", 1)[0] + "\n---\n"
            wrapper = copy / ".codex-plugin/skills" / skill.name / "SKILL.md"
            wrapper.parent.mkdir(parents=True, exist_ok=True)
            wrapper.write_text(head + f"\nFollow `skills/{skill.name}/SKILL.md`.\n", encoding="utf-8")
        self.assertEqual(self.fails(copy) - self.baseline, set())

    def test_runtime_download_in_packaging_fails(self):
        copy = self.mutated("download")
        path = copy / ".codex-plugin/plugin.json"
        if not path.is_file():
            self.skipTest("Codex manifest has not landed")
        path.write_text(path.read_text(encoding="utf-8").rstrip()[:-1] + ', "setup": "npx -y skills@latest add x"}', encoding="utf-8")
        self.assertCaught(copy, "downloads nothing")

    def test_package_json_install_script_and_dependency_fail(self):
        copy = self.mutated("package")
        path = copy / "package.json"
        if not path.is_file():
            self.skipTest("package.json has not landed")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["scripts"] = {**data.get("scripts", {}), "postinstall": "node setup.js"}
        data["dependencies"] = {"left-pad": "1.3.0"}
        path.write_text(json.dumps(data), encoding="utf-8")
        failures = self.fails(copy) - self.baseline
        self.assertTrue(any("install-time lifecycle scripts" in f for f in failures), failures)
        self.assertTrue(any("no dependencies to download" in f for f in failures), failures)


if __name__ == "__main__":
    unittest.main()
