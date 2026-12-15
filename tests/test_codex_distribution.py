"""Deterministic checks for the native Codex plugin distribution.

The Codex plugin is one umbrella plugin (``agent-toolbox``). Codex scans the
manifest's skills path recursively, so pointing it at ``skills/`` would also
expose the SKILL.md files vendored under ``skills/standard-docs/upstream/``.
The manifest therefore points at ``.codex-plugin/skills/``, which holds one thin
wrapper per canonical skill that tells the agent to read ``skills/<name>/SKILL.md``.
These tests cover the manifest, the wrappers' synchronisation with the canonical
skills, the marketplace entry and path safety. When a ``codex`` CLI is on PATH,
one extra test installs the plugin into an isolated CODEX_HOME and asserts that
the discovered skills are EXACTLY the intended set, without any model call.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / ".codex-plugin" / "plugin.json"
WRAPPERS = REPO_ROOT / ".codex-plugin" / "skills"
MARKETPLACE = REPO_ROOT / ".agents" / "plugins" / "marketplace.json"
CLAUDE_MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"
APM = REPO_ROOT / "apm.yml"

# Claude Code component kinds that Codex plugins do not carry.
CLAUDE_ONLY_FIELDS = {"agents", "commands", "outputStyles", "strict"}
INSTALL_POLICIES = {"AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"}
AUTH_POLICIES = {"ON_INSTALL", "ON_USE"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def frontmatter_name(skill_md: Path) -> str | None:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    if not match:
        return None
    name = re.search(r"^name:\s*(\S+)\s*$", match.group(1), re.M)
    return name.group(1) if name else None


def frontmatter_description(skill_md: Path) -> str | None:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    if not match:
        return None
    desc = re.search(r"^description:[ \t]*(.+)$", match.group(1), re.M)
    return desc.group(1).strip() if desc else None


def top_level_skills() -> list[Path]:
    return sorted(p for p in (REPO_ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load(MANIFEST)

    def test_manifest_identity(self):
        m = self.manifest
        self.assertEqual(m["name"], "agent-toolbox")
        self.assertRegex(m["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(m["description"].strip())
        self.assertEqual(m["license"], "MIT")

    def test_version_matches_other_distributions(self):
        apm_version = re.search(r"^version:\s*['\"]?([\d.]+)", APM.read_text(), re.M).group(1)
        self.assertEqual(self.manifest["version"], apm_version)
        for plugin in load(CLAUDE_MARKETPLACE)["plugins"]:
            self.assertEqual(self.manifest["version"], plugin["version"], plugin["name"])

    def test_skills_path_is_the_wrapper_tree_not_the_canonical_tree(self):
        # "./skills/" would be scanned recursively and leak the vendored upstream skills.
        skills = self.manifest["skills"]
        self.assertEqual(skills, "./.codex-plugin/skills/")
        self.assertTrue((REPO_ROOT / skills).is_dir())

    def test_all_manifest_paths_are_relative_and_inside_the_plugin(self):
        def walk(value):
            if isinstance(value, dict):
                for v in value.values():
                    yield from walk(v)
            elif isinstance(value, list):
                for v in value:
                    yield from walk(v)
            elif isinstance(value, str) and value.startswith(("./", "../", "/")):
                yield value

        for ref in walk(self.manifest):
            self.assertTrue(ref.startswith("./"), ref)
            resolved = (REPO_ROOT / ref).resolve()
            self.assertTrue(resolved.is_relative_to(REPO_ROOT), ref)
            self.assertTrue(resolved.exists(), f"{ref} does not exist")

    def test_no_claude_only_components_are_claimed(self):
        self.assertFalse(CLAUDE_ONLY_FIELDS & set(self.manifest))
        for field in ("hooks", "mcpServers", "apps"):
            self.assertNotIn(field, self.manifest, "add only components that exist and are tested")

    def test_interface_metadata(self):
        ui = self.manifest["interface"]
        self.assertEqual(ui["displayName"], "Agent Toolbox")
        self.assertLessEqual(len(ui["defaultPrompt"]), 3)
        for prompt in ui["defaultPrompt"]:
            self.assertLessEqual(len(prompt), 128)
        self.assertIn("not part of the Codex plugin", ui["longDescription"])

    def test_manifest_dir_holds_only_the_manifest_and_wrappers(self):
        self.assertEqual(sorted(p.name for p in MANIFEST.parent.iterdir()), ["plugin.json", "skills"])

    def test_metadata_does_not_advertise_remote_sessions(self):
        text = json.dumps(self.manifest).lower()
        self.assertNotIn("orchestrating remote", text)
        self.assertNotIn("remote session dispatch", text)


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.marketplace = load(MARKETPLACE)

    def test_marketplace_shape(self):
        self.assertEqual(self.marketplace["name"], "agent-toolbox")
        self.assertTrue(self.marketplace["interface"]["displayName"])
        self.assertEqual(len(self.marketplace["plugins"]), 1)

    def test_entry_points_at_the_repo_root_plugin(self):
        entry = self.marketplace["plugins"][0]
        self.assertEqual(entry["name"], load(MANIFEST)["name"])
        self.assertEqual(entry["source"], {"source": "local", "path": "./"})
        root = (REPO_ROOT / entry["source"]["path"]).resolve()
        self.assertEqual(root, REPO_ROOT)
        self.assertTrue((root / ".codex-plugin" / "plugin.json").is_file())

    def test_entry_policy_and_category(self):
        entry = self.marketplace["plugins"][0]
        self.assertIn(entry["policy"]["installation"], INSTALL_POLICIES)
        self.assertIn(entry["policy"]["authentication"], AUTH_POLICIES)
        self.assertTrue(entry["category"])

    def test_plugin_name_does_not_collide_with_claude_plugins(self):
        claude_names = {p["name"] for p in load(CLAUDE_MARKETPLACE)["plugins"]}
        self.assertEqual(len(claude_names), 5)
        self.assertNotIn(self.marketplace["plugins"][0]["name"], claude_names)


class CanonicalTreeTests(unittest.TestCase):
    def test_no_symlinks_in_distribution_paths(self):
        for base in ("skills", ".codex-plugin", ".agents"):
            for path in (REPO_ROOT / base).rglob("*"):
                self.assertFalse(path.is_symlink(), f"symlink: {path.relative_to(REPO_ROOT)}")

    def test_every_top_level_skill_is_discoverable(self):
        skills = top_level_skills()
        self.assertGreaterEqual(len(skills), 19)
        for skill in skills:
            self.assertEqual(frontmatter_name(skill / "SKILL.md"), skill.name)

    def test_no_skill_trees_outside_skills_and_the_wrappers(self):
        self.assertFalse((REPO_ROOT / ".agents" / "skills").exists())
        found = {p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / ".codex-plugin").rglob("SKILL.md")}
        self.assertEqual(found, {f".codex-plugin/skills/{s.name}/SKILL.md" for s in top_level_skills()})

    def test_vendored_upstream_skills_exist_and_are_not_wrapped(self):
        # They are why the manifest cannot point at skills/. Nothing may wrap or advertise them.
        nested = [p for p in (REPO_ROOT / "skills").rglob("SKILL.md") if p.parent.parent != REPO_ROOT / "skills"]
        self.assertTrue(nested, "vendored upstream skills moved; revisit docs/codex.md")
        wrapped = {p.name for p in WRAPPERS.iterdir()}
        for path in nested:
            self.assertNotIn(path.parent.name, wrapped)

    def test_claude_component_folders_stay_out_of_the_root(self):
        for name in ("agents", "commands", "output-styles", "hooks"):
            self.assertFalse((REPO_ROOT / name).exists(), name)


class WrapperTests(unittest.TestCase):
    """The wrappers must stay thin, canonical-pointing and in sync with skills/."""

    def test_wrappers_cover_exactly_the_top_level_skills(self):
        wrappers = sorted(p.name for p in WRAPPERS.iterdir())
        self.assertEqual(wrappers, [p.name for p in top_level_skills()])

    def test_each_wrapper_folder_holds_only_its_skill_file(self):
        for folder in WRAPPERS.iterdir():
            self.assertEqual([p.name for p in folder.iterdir()], ["SKILL.md"], folder.name)

    def test_name_and_description_match_the_canonical_skill(self):
        for skill in top_level_skills():
            wrapper = WRAPPERS / skill.name / "SKILL.md"
            self.assertEqual(frontmatter_name(wrapper), skill.name)
            canonical_desc = frontmatter_description(skill / "SKILL.md")
            self.assertTrue(canonical_desc, skill.name)
            self.assertEqual(frontmatter_description(wrapper), canonical_desc, skill.name)

    def test_wrapper_points_at_the_canonical_file_and_stays_thin(self):
        for skill in top_level_skills():
            wrapper = WRAPPERS / skill.name / "SKILL.md"
            body = wrapper.read_text(encoding="utf-8")
            self.assertIn(f"`skills/{skill.name}/SKILL.md`", body)
            self.assertIn(f"../../../skills/{skill.name}/SKILL.md", body)
            # the relative path really resolves from the wrapper folder
            self.assertTrue((wrapper.parent / "../../.." / "skills" / skill.name / "SKILL.md").resolve().is_file())
            self.assertLessEqual(len(body.splitlines()), 16, f"{skill.name} wrapper is no longer thin")
            canonical_body = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[-1]
            canonical_lines = {l for l in canonical_body.splitlines() if len(l.strip()) > 60}
            copied = canonical_lines & set(body.splitlines())
            self.assertFalse(copied, f"{skill.name} wrapper copies canonical body text")


class DocsTests(unittest.TestCase):
    def test_codex_doc_records_install_commands_and_limits(self):
        doc = (REPO_ROOT / "docs" / "codex.md").read_text(encoding="utf-8")
        self.assertIn("codex plugin marketplace add avijit90/agent-toolbox", doc)
        self.assertIn("codex plugin add agent-toolbox@agent-toolbox", doc)
        self.assertIn("developers.openai.com/codex/plugins/build", doc)
        self.assertIn("## Limitations", doc)

    def test_codex_doc_is_accurate_about_refs_and_fallbacks(self):
        doc = (REPO_ROOT / "docs" / "codex.md").read_text(encoding="utf-8")
        self.assertIn("tracks a branch", doc)
        self.assertIn("full commit SHA", doc)
        self.assertNotIn("# pin a ref", doc)
        self.assertIn("partial", doc.lower())
        self.assertNotIn("Codex cannot select a subset", doc)
        self.assertIn("exactly 19", doc)


@unittest.skipUnless(shutil.which("codex"), "codex CLI not installed")
class InstalledCodexTests(unittest.TestCase):
    """Install into an isolated CODEX_HOME. No model call, no real credentials."""

    def run_codex(self, env, *args):
        return subprocess.run(
            ["codex", *args], env=env, cwd=env["HOME"], capture_output=True, text=True, timeout=180
        )

    def test_install_and_skill_discovery(self):
        # The validation runner puts TMPDIR under artifacts/ in this repository.
        # Keep the install cache outside its source to avoid recursive copying.
        temp_parent = Path(tempfile.gettempdir()).resolve()
        if temp_parent.is_relative_to(REPO_ROOT):
            temp_parent = REPO_ROOT.parent
        with tempfile.TemporaryDirectory(prefix="codex-native-", dir=temp_parent) as tmp:
            home = Path(tmp) / "home"
            codex_home = Path(tmp) / "codex"
            home.mkdir()
            codex_home.mkdir()
            env = {
                "PATH": os.environ["PATH"],
                "HOME": str(home),
                "CODEX_HOME": str(codex_home),
            }
            probe = self.run_codex(env, "plugin", "--help")
            if probe.returncode != 0:
                self.skipTest("this codex build has no plugin command")

            added = self.run_codex(env, "plugin", "marketplace", "add", str(REPO_ROOT))
            self.assertEqual(added.returncode, 0, added.stderr)
            listed = self.run_codex(env, "plugin", "list")
            self.assertIn("agent-toolbox@agent-toolbox", listed.stdout)

            installed = self.run_codex(env, "plugin", "add", "agent-toolbox@agent-toolbox")
            self.assertEqual(installed.returncode, 0, installed.stderr)
            self.assertIn("installed, enabled", self.run_codex(env, "plugin", "list").stdout)

            prompt = self.run_codex(env, "debug", "prompt-input", "hi")
            self.assertEqual(prompt.returncode, 0, prompt.stderr)
            discovered = set(re.findall(r"agent-toolbox:([a-z0-9-]+)", prompt.stdout))
            expected = {p.name for p in top_level_skills()}
            self.assertEqual(len(expected), 19)
            # Equality, not subset: vendored upstream skills (agents-md, documentation-and-adrs, ...) must not leak.
            self.assertEqual(discovered, expected, f"missing {sorted(expected - discovered)}, extra {sorted(discovered - expected)}")
            for leaked in ("agents-md", "documentation-and-adrs", "domain-modeling", "c4-architecture", "document-release"):
                self.assertNotIn(f"agent-toolbox:{leaked}", prompt.stdout)


if __name__ == "__main__":
    unittest.main()
