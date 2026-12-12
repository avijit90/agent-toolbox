"""Package-level checks for update-workspace-repo: skill metadata, bundled
references and templates, and the standalone runtime of the bundled scripts."""

from __future__ import annotations

import ast
import re
import sys
import unittest

from workspace_fixtures import RESOLVER, SCAFFOLD, SKILL

STDLIB = set(getattr(sys, "stdlib_module_names", ())) or {
    "argparse", "shlex", "difflib", "hashlib", "json", "os", "re", "subprocess", "sys", "tempfile", "pathlib", "urllib", "__future__",
}


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and re.match(r"^[a-z][a-z0-9_-]*$", key):
            fields[key] = value.strip()
    return fields


class SkillMetadataTests(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.meta = frontmatter(self.text)

    def test_frontmatter_follows_the_agent_skills_shape(self):
        self.assertEqual(set(self.meta), {"name", "description"})
        self.assertEqual(self.meta["name"], SKILL.name)
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)
        self.assertTrue(0 < len(self.meta["description"]) <= 1024)
        self.assertNotIn(": ", self.meta["description"], "keep the description a plain YAML scalar")

    def test_description_triggers_on_update_and_routes_creation_away(self):
        description = self.meta["description"]
        self.assertTrue(description.startswith("Update an existing multi-repo workspace repo"))
        self.assertIn("not a package-manager workspace or monorepo", description)
        for branch in ("reconcile", "refresh", "hand-written"):
            self.assertIn(branch, description)
        self.assertIn("create-workspace-repo", description)

    def test_rules_live_in_the_contract_reference_and_are_linked(self):
        self.assertIn("](references/workspace-contract.md)", self.text)
        self.assertIn("](references/scaffold-facts.md)", self.text)
        self.assertIn("](references/standalone-prompt.md)", self.text)
        self.assertNotIn("| `stale-override` |", self.text, "the status table belongs in the contract, not SKILL.md")

    def test_the_maintenance_flow_covers_each_obligation(self):
        for needle in (
            'inventory --workspace "$WORKSPACE"', 'plan --workspace "$WORKSPACE" --facts FACTS.json --diff',
            "Wait for the user's approval", "--resolve PATH", "--overwrite PATH", "--adopt PATH",
            ".workspace/local.json", "scripts/setup-workspace.py", "stale-override", "own branch",
            "proposes no writes", "observed", "documentation tree", "legacy",
        ):
            self.assertIn(needle, self.text)

    def test_scaffold_behavior_the_plan_report_calls_out_lives_in_the_reference(self):
        facts = (SKILL / "references" / "scaffold-facts.md").read_text(encoding="utf-8")
        for needle in ("canonical two-space JSON", "index READMEs", "never generated in the workspace"):
            self.assertIn(needle, facts)
        self.assertNotIn("canonical two-space JSON", self.text, "SKILL.md points at the reference instead of restating it")

    def test_every_bundled_path_in_skill_md_exists(self):
        referenced = set(re.findall(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`", self.text))
        referenced |= set(re.findall(r"\]\(((?:references|scripts|assets)/[A-Za-z0-9_./-]+)\)", self.text))
        self.assertTrue(referenced)
        missing = sorted(ref for ref in referenced if not (SKILL / ref).exists())
        self.assertEqual(missing, [])


class BundleTests(unittest.TestCase):
    def test_every_template_the_scaffold_renders_is_bundled_here(self):
        source = SCAFFOLD.read_text(encoding="utf-8")
        named = set(re.findall(r'"([A-Za-z0-9_./-]+\.tmpl)"', source))
        self.assertTrue(named)
        templates = {p.relative_to(SKILL / "assets" / "templates").as_posix() for p in (SKILL / "assets" / "templates").rglob("*.tmpl")}
        self.assertEqual(sorted(named - templates), [], "the scaffold names a template this package lacks")
        self.assertEqual(sorted(templates - named), [], "a bundled template is never rendered")

    def test_bundled_scripts_use_only_the_standard_library_and_parse_as_python_38(self):
        for script in (RESOLVER, SCAFFOLD):
            tree = ast.parse(script.read_text(encoding="utf-8"), feature_version=(3, 8))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported |= {alias.name.split(".")[0] for alias in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertEqual(sorted(imported - STDLIB), [], f"{script.name} imports outside the standard library")


if __name__ == "__main__":
    unittest.main()
