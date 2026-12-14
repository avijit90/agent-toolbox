"""Claude Code adapter builder against throwaway catalogs."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build.py"
ROOT = "${CLAUDE_PLUGIN_ROOT}"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def entry(name: str, description: str, body: str, depends: list[str] | None = None) -> str:
    deps = ""
    if depends:
        deps = "depends_on:\n" + "".join(f"  - {d}\n" for d in depends)
    return f"---\nname: {name}\ndescription: {description}\n{deps}---\n\n{body}\n"


class Catalog:
    """A small catalog: a skill, a coordination skill that needs it, an agent that runs the
    coordination skill, and a command that invokes the agent."""

    def __init__(self, root: Path):
        self.root = root
        c = root / "components"
        write(c / "skills/tidy-notes/SKILL.md", entry("tidy-notes", "Tidy meeting notes: headings, owners, dates.", "# Tidy notes\n\nRead [the style](references/style.md)."))
        write(c / "skills/tidy-notes/references/style.md", "# Style\n")
        write(c / "skills/notes-cycle/SKILL.md", entry("notes-cycle", "Collect, tidy, and file notes.", "# Notes cycle\n\nSee [roles](roles/clerk.md).", ["components/skills/tidy-notes"]))
        write(c / "skills/notes-cycle/roles/clerk.md", "# Clerk\n")
        write(c / "agents/notes-clerk/agent.md", entry(
            "notes-clerk", "Files tidy notes: use when notes need collecting and filing.",
            "# notes-clerk\n\nRead and execute [notes-cycle](../../skills/notes-cycle/SKILL.md), "
            "using [the clerk role](../../skills/notes-cycle/roles/clerk.md) and the "
            "[tidy skill](../../skills/tidy-notes/SKILL.md#rules). See [docs](https://example.com/notes).",
            ["components/skills/notes-cycle"]))
        write(c / "commands/file-notes/command.md", entry("file-notes", "Run the notes clerk.", "Invoke `components/agents/notes-clerk` with the request.", ["components/agents/notes-clerk"]))
        self.plugin_yaml("notes-kit", "Tidy and file notes with a clerk agent.", [
            "components/agents/notes-clerk", "components/commands/file-notes",
            "components/skills/notes-cycle", "components/skills/tidy-notes"])
        write(root / "LICENSE", "MIT License\n\nCopyright\n")
        write(root / ".claude-plugin/marketplace.json", json.dumps({"name": "notes", "owner": {"name": "notes-team"}, "plugins": []}, indent=2) + "\n")

    def plugin_yaml(self, name: str, description: str, refs: list[str]) -> None:
        write(self.root / f"components/plugins/{name}/plugin.yaml",
              f"name: {name}\ndescription: {description}\ncomponents:\n" + "".join(f"  - {r}\n" for r in refs))

    @property
    def adapter(self) -> Path:
        return self.root / "adapters/claude/plugins/notes-kit"


class BuildTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="claude-adapter-")
        self.addCleanup(self._tmp.cleanup)
        self.catalog = Catalog(Path(self._tmp.name) / "catalog")

    def run_build(self, *args: str) -> tuple[int, dict]:
        done = subprocess.run([sys.executable, str(BUILD), "--repo", str(self.catalog.root), "--json", *args],
                              capture_output=True, text=True, check=False)
        return done.returncode, json.loads(done.stdout)

    def tree(self) -> dict[str, str]:
        result = {}
        for path in sorted(self.catalog.adapter.rglob("*")):
            rel = path.relative_to(self.catalog.adapter).as_posix()
            result[rel] = f"-> {os.readlink(path)}" if path.is_symlink() else (path.read_text() if path.is_file() else "<dir>")
        return result

    def test_builds_every_component_type_and_lists_the_plugin(self):
        code, report = self.run_build("--plugin", "notes-kit")
        self.assertEqual(code, 0, report)
        adapter = self.catalog.adapter
        self.assertTrue((adapter / "skills/tidy-notes").is_symlink())
        self.assertEqual((adapter / "skills/tidy-notes").resolve(), (self.catalog.root / "components/skills/tidy-notes").resolve())
        self.assertFalse(os.path.isabs(os.readlink(adapter / "skills/tidy-notes")), "links stay relative so a clone keeps them")
        self.assertTrue((adapter / "skills/notes-cycle/SKILL.md").is_file())
        self.assertFalse((adapter / "workflows").exists(), "workflow is not a component type")
        manifest = json.loads((adapter / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest, {"name": "notes-kit", "description": "Tidy and file notes with a clerk agent.",
                                    "author": {"name": "notes-team"}, "license": "MIT"})
        market = json.loads((self.catalog.root / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(market["plugins"], [{"name": "notes-kit", "source": "./adapters/claude/plugins/notes-kit",
                                              "description": "Tidy and file notes with a clerk agent."}])

    def test_agent_links_resolve_inside_the_plugin(self):
        self.run_build("--plugin", "notes-kit")
        agent = (self.catalog.adapter / "agents/notes-clerk.md").read_text()
        self.assertTrue(agent.startswith('---\nname: notes-clerk\ndescription: "Files tidy notes: use when notes need collecting and filing."\n---\n'))
        self.assertIn(f"[notes-cycle]({ROOT}/skills/notes-cycle/SKILL.md)", agent)
        self.assertIn(f"[the clerk role]({ROOT}/skills/notes-cycle/roles/clerk.md)", agent)
        self.assertIn(f"[tidy skill]({ROOT}/skills/tidy-notes/SKILL.md#rules)", agent, "anchors survive")
        self.assertIn("[docs](https://example.com/notes)", agent, "external links are untouched")
        self.assertIn("| `components/skills/notes-cycle` | the `notes-kit:notes-cycle` skill", agent)
        self.assertIn("| `components/skills/tidy-notes` | the `notes-kit:tidy-notes` skill", agent, "the closure is transitive")
        self.assertIn("Generated by create-plugin's Claude adapter builder from components/agents/notes-clerk/agent.md", agent)
        self.assertNotIn("depends_on", agent)

    def test_command_maps_its_agent_and_takes_arguments(self):
        self.run_build("--plugin", "notes-kit")
        command = (self.catalog.adapter / "commands/file-notes.md").read_text()
        self.assertTrue(command.startswith('---\ndescription: "Run the notes clerk."\nargument-hint: "[request]"\n---\n'))
        self.assertIn("| `components/agents/notes-clerk` | the `notes-kit:notes-clerk` subagent (Agent tool, `subagent_type: notes-kit:notes-clerk`) |", command)
        self.assertTrue(command.rstrip().endswith("## Request\n\n$ARGUMENTS"))

    def test_rebuild_is_stable_and_check_detects_drift(self):
        self.run_build("--plugin", "notes-kit")
        before = self.tree()
        code, report = self.run_build("--check")
        self.assertEqual(code, 0, report)
        code, _ = self.run_build()
        self.assertEqual(code, 0)
        self.assertEqual(self.tree(), before, "a rebuild changes nothing")
        agent = self.catalog.adapter / "agents/notes-clerk.md"
        agent.write_text(agent.read_text() + "\nHand edit.\n")
        code, report = self.run_build("--check")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["plugins"]["notes-kit"], [{"path": "agents/notes-clerk.md", "action": "update"}])
        self.assertIn("Hand edit.", agent.read_text(), "--check writes nothing")
        code, _ = self.run_build()
        self.assertNotIn("Hand edit.", agent.read_text(), "a rebuild restores the generated file")

    def test_source_changes_flow_through_and_stale_output_is_removed(self):
        self.run_build("--plugin", "notes-kit")
        self.catalog.plugin_yaml("notes-kit", "Tidy notes only.", ["components/skills/tidy-notes"])
        code, report = self.run_build("--check")
        self.assertEqual(code, 1)
        actions = {c["path"]: c["action"] for c in report["plugins"]["notes-kit"]}
        self.assertEqual(actions["agents/notes-clerk.md"], "remove")
        self.assertEqual(actions["skills/notes-cycle"], "remove")
        self.assertEqual(actions[".claude-plugin/plugin.json"], "update")
        self.run_build()
        self.assertFalse((self.catalog.adapter / "agents").exists(), "an emptied generated folder is removed")
        self.assertTrue((self.catalog.root / "components/skills/notes-cycle/SKILL.md").is_file(), "source is never touched")
        market = json.loads((self.catalog.root / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(market["plugins"][0]["description"], "Tidy notes only.")

    def test_existing_manifest_fields_are_kept(self):
        self.run_build("--plugin", "notes-kit")
        manifest = self.catalog.adapter / ".claude-plugin/plugin.json"
        data = json.loads(manifest.read_text())
        data["homepage"] = "https://example.com"
        data["author"] = {"name": "Someone Else"}
        manifest.write_text(json.dumps(data, indent=2) + "\n")
        self.run_build()
        data = json.loads(manifest.read_text())
        self.assertEqual(data["homepage"], "https://example.com")
        self.assertEqual(data["author"], {"name": "Someone Else"})

    def assert_refused(self, *args: str, contains: str) -> dict:
        code, report = self.run_build(*args)
        self.assertEqual(code, 2, report)
        self.assertIn(contains, report["error"])
        return report

    def test_missing_dependency_is_refused(self):
        self.catalog.plugin_yaml("notes-kit", "Tidy and file notes.", ["components/agents/notes-clerk", "components/skills/notes-cycle"])
        self.assert_refused("--plugin", "notes-kit", contains="depends on components/skills/tidy-notes, which the plugin does not list")
        self.assertFalse(self.catalog.adapter.exists(), "nothing is written when the source is invalid")

    def test_duplicate_component_reference_is_refused(self):
        self.catalog.plugin_yaml("notes-kit", "Tidy notes.", ["components/skills/tidy-notes", "components/skills/tidy-notes"])
        self.assert_refused("--plugin", "notes-kit", contains="lists components/skills/tidy-notes more than once")
        self.assertFalse(self.catalog.adapter.exists())

    def test_workflow_component_type_is_refused_with_guidance(self):
        write(self.catalog.root / "components/workflows/legacy/workflow.md", entry("legacy", "Old orchestration.", "# Legacy\n"))
        self.catalog.plugin_yaml("notes-kit", "Tidy notes.", ["components/skills/tidy-notes", "components/workflows/legacy"])
        self.assert_refused("--plugin", "notes-kit", contains="workflows is not a component type; author multi-step coordination as a skill")

    def test_stale_generated_workflow_link_from_an_older_build_is_removed(self):
        self.run_build("--plugin", "notes-kit")
        legacy = self.catalog.adapter / "workflows/notes-cycle"
        legacy.parent.mkdir()
        os.symlink(os.path.relpath(self.catalog.root / "components/skills/notes-cycle", legacy.parent), legacy, target_is_directory=True)
        code, report = self.run_build("--check")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["plugins"]["notes-kit"], [{"path": "workflows/notes-cycle", "action": "remove"}])
        self.run_build()
        self.assertFalse((self.catalog.adapter / "workflows").exists())

    def test_unsupported_component_type_is_refused_not_dropped(self):
        write(self.catalog.root / "components/hooks/guard/hook.yaml", "name: guard\n")
        self.catalog.plugin_yaml("notes-kit", "Tidy notes.", ["components/skills/tidy-notes", "components/hooks/guard"])
        self.assert_refused("--plugin", "notes-kit", contains="no Claude Code mapping for components/hooks/guard")

    def test_link_outside_the_plugin_is_refused(self):
        agent = self.catalog.root / "components/agents/notes-clerk/agent.md"
        agent.write_text(agent.read_text().replace("https://example.com/notes", "../../../docs/notes.md"))
        self.assert_refused("--plugin", "notes-kit", contains="points outside the plugin's components")

    def test_agent_with_bundled_files_is_refused(self):
        write(self.catalog.root / "components/agents/notes-clerk/extra.md", "# Extra\n")
        self.assert_refused("--plugin", "notes-kit", contains="have no place in a Claude agent")

    def test_name_mismatch_is_refused(self):
        skill = self.catalog.root / "components/skills/tidy-notes/SKILL.md"
        skill.write_text(skill.read_text().replace("name: tidy-notes", "name: tidy"))
        self.assert_refused("--plugin", "notes-kit", contains="does not match the directory name")

    def test_hand_written_file_in_the_adapter_is_never_deleted(self):
        self.run_build("--plugin", "notes-kit")
        mine = self.catalog.adapter / "agents/my-own.md"
        mine.write_text("---\nname: my-own\ndescription: Mine.\n---\n\nHand written.\n")
        self.assert_refused(contains="agents/my-own.md is not generated by this builder")
        self.assertTrue(mine.is_file())

    def test_hand_written_folder_where_a_link_belongs_is_never_replaced(self):
        self.run_build("--plugin", "notes-kit")
        link = self.catalog.adapter / "skills/tidy-notes"
        link.unlink()
        write(link / "SKILL.md", "hand made\n")
        self.assert_refused(contains="skills/tidy-notes is not generated by this builder")
        self.assertEqual((link / "SKILL.md").read_text(), "hand made\n")

    @unittest.skipUnless(shutil.which("claude"), "claude CLI not installed")
    def test_claude_validator_accepts_the_package(self):
        self.run_build("--plugin", "notes-kit")
        done = subprocess.run(["claude", "plugin", "validate", "--json", str(self.catalog.adapter)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
