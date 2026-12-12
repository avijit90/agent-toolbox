"""Package-level checks: skill metadata, bundled references, templates, and
the resolver's fresh-clone runtime promise (Python 3 standard library only)."""

from __future__ import annotations

import ast
import re
import sys
import unittest

from workspace_fixtures import PLACEHOLDER_RE, RESOLVER, SCAFFOLD, SKILL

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

    def test_description_separates_create_from_update(self):
        description = self.meta["description"]
        self.assertTrue(description.startswith("Create a new multi-repo workspace repo"))
        self.assertIn("not a package-manager workspace or monorepo", description)
        self.assertIn("update-workspace-repo", description)

    def test_every_bundled_path_in_skill_md_exists(self):
        referenced = set(re.findall(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`", self.text))
        referenced |= set(re.findall(r"\]\(((?:references|scripts|assets)/[A-Za-z0-9_./-]+)\)", self.text))
        self.assertTrue(referenced)
        missing = sorted(ref for ref in referenced if not (SKILL / ref).exists())
        self.assertEqual(missing, [])


class TemplateTests(unittest.TestCase):
    def test_templates_carry_only_slots_no_literal_placeholders(self):
        templates = sorted((SKILL / "assets" / "templates").rglob("*.tmpl"))
        self.assertTrue(templates)
        for path in templates:
            text = path.read_text(encoding="utf-8")
            stripped = re.sub(r"\{\{[a-z][a-z0-9_]*\}\}", "", text)
            self.assertIsNone(PLACEHOLDER_RE.search(stripped), f"{path.name} has a literal placeholder")

    def test_every_template_is_rendered_by_the_scaffold(self):
        source = SCAFFOLD.read_text(encoding="utf-8")
        for path in sorted((SKILL / "assets" / "templates").rglob("*.tmpl")):
            rel = path.relative_to(SKILL / "assets" / "templates").as_posix()
            self.assertIn(f'"{rel}"', source, f"{rel} is never rendered")


class RuntimeTests(unittest.TestCase):
    def test_resolver_and_scaffold_use_only_the_standard_library_and_parse_as_python_38(self):
        for script in (RESOLVER, SCAFFOLD):
            tree = ast.parse(script.read_text(encoding="utf-8"), feature_version=(3, 8))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported |= {alias.name.split(".")[0] for alias in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertEqual(sorted(imported - STDLIB), [], f"{script.name} imports outside the standard library")

    def test_resolver_documents_its_exit_codes(self):
        text = RESOLVER.read_text(encoding="utf-8")
        for code in ("0  every selected repo resolved", "1  a repo is missing", "2  usage error", "3  a checkout needs correction"):
            self.assertIn(code, text)


if __name__ == "__main__":
    unittest.main()
