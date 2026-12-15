#!/usr/bin/env python3
"""Tests for scripts/host_packaging.py, which ships one skills/ tree to four hosts.

Three layers, all model-free and credential-free:

1. Offline: fixture repositories in temp directories, driving `sync` and `check`
   as subprocesses and asserting on exit codes, output and the files written.
2. Node contract (needs `node`): import the generated OpenCode plugin with a fake
   host context and assert exactly what it registers.
3. Native (each needs its CLI): Claude Code validates the manifests, Codex installs
   the plugin into a throwaway CODEX_HOME, OpenCode serves its skill/agent/command
   lists over HTTP, Pi answers `get_commands` over RPC. Child environments are built
   from scratch; native fixtures live outside the repository tree.

A layer whose runtime is missing is skipped, never passed.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "host_packaging.py"
NODE = shutil.which("node")
CLAUDE = shutil.which("claude")
CODEX = shutil.which("codex")
OPENCODE = shutil.which("opencode")
PI = shutil.which("pi")

NAME = "demo-kit"
DESCRIPTION = "Demo kit that exercises every host."
SKILLS = {"alpha": "Use when the user asks for alpha things.", "beta": "Use when the user asks for beta things."}
README = " ".join(["Demo kit readme text that explains what this fixture package is for."] * 6) + "\n"

MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    "package.json",
)
GENERATED = MANIFESTS + (
    ".agents/plugins/marketplace.json",
    "index.js",
    f".opencode/plugins/{NAME}.js",
    ".opencode/lib/components.js",
)


# --- fixtures ------------------------------------------------------------------------------


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_skill(root: Path, name: str, description: str | None = None, folder: str | None = None) -> None:
    description = description or SKILLS.get(name, f"Use when the user asks for {name}.")
    write(
        root / "skills" / (folder or name) / "SKILL.md",
        f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n\nCANONICAL BODY OF {name.upper()}.\n",
    )


def write_entry_points(root: Path) -> None:
    """One Claude command and two Claude agents, with their OpenCode and Pi counterparts."""
    write(root / "commands/hello.md", "---\ndescription: Say hello\n---\n\nSay hello to $ARGUMENTS.\n")
    write(root / "agents/helper.md", "---\nname: helper\ndescription: Helps with things\n---\n\nYou help.\n")
    write(root / "agents/lead.md", "---\nname: lead\ndescription: Leads things\n---\n\nYou lead.\n")
    write_host_entry_points(root)


def write_host_entry_points(root: Path) -> None:
    write(root / ".opencode/commands/hello.md", "---\ndescription: Say hello\n---\n\nSay hello to $ARGUMENTS.\n")
    write(root / ".opencode/agents/helper.md", "---\ndescription: Helps with things\n---\n\nYou help.\n")
    write(root / ".opencode/agents/lead.md", "---\ndescription: Leads things\nmode: primary\n---\n\nYou lead.\n")
    write(root / ".pi/prompts/hello.md", "---\ndescription: Say hello\n---\n\nSay hello to $ARGUMENTS.\n")


def make_repo(base: Path, *, nested: bool = False, entry_points: bool = True, skills: dict[str, str] | None = None) -> Path:
    root = base / NAME
    root.mkdir(parents=True)
    for name, description in (skills or SKILLS).items():
        write_skill(root, name, description)
    if nested:
        write(root / "skills/alpha/vendor/inner/SKILL.md", "---\nname: inner\ndescription: Vendored inner skill.\n---\n\nINNER\n")
    write(root / "README.md", README)
    if entry_points:
        write_entry_points(root)
    return root


def run_script(root: Path, command: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), command, "--root", str(root), *extra],
        capture_output=True, text=True, timeout=60, env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
    )


def sync(root: Path, *extra: str, identity: bool = True) -> subprocess.CompletedProcess[str]:
    args = ["--name", NAME, "--description", DESCRIPTION, "--author", "Demo Author", "--license", "MIT"] if identity else []
    return run_script(root, "sync", *args, *extra)


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def load(root: Path, rel: str) -> dict:
    return json.loads((root / rel).read_text(encoding="utf-8"))


def combined(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="host-packaging-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def synced(self, **kwargs) -> Path:
        root = make_repo(self.tmp, **kwargs)
        result = sync(root)
        self.assertEqual(result.returncode, 0, combined(result))
        return root


# --- offline -------------------------------------------------------------------------------


class SyncTests(TempCase):
    def test_fresh_scaffold_writes_every_expected_file(self) -> None:
        root = self.synced()
        for rel in GENERATED:
            self.assertTrue((root / rel).is_file(), rel)
        self.assertFalse((root / ".codex-plugin/skills").exists(), "flat skills/ needs no Codex wrappers")
        claude = load(root, ".claude-plugin/plugin.json")
        self.assertEqual((claude["name"], claude["description"]), (NAME, DESCRIPTION))
        self.assertEqual(claude["author"], {"name": "Demo Author"})
        codex = load(root, ".codex-plugin/plugin.json")
        self.assertEqual(codex["skills"], "./skills/")
        market = load(root, ".agents/plugins/marketplace.json")
        self.assertEqual(market["plugins"][0]["name"], NAME)
        self.assertEqual(market["plugins"][0]["source"], {"source": "local", "path": "./"})
        self.assertEqual(load(root, ".claude-plugin/marketplace.json")["plugins"][0]["source"], "./")
        pkg = load(root, "package.json")
        self.assertEqual(pkg["main"], f"./.opencode/plugins/{NAME}.js")
        self.assertEqual(pkg["type"], "module")
        self.assertEqual(pkg["pi"]["skills"], ["./skills/alpha", "./skills/beta"])
        self.assertEqual(pkg["pi"]["prompts"], ["./.pi/prompts"])
        self.assertIn('"demo-kit"', (root / f".opencode/plugins/{NAME}.js").read_text(encoding="utf-8"))
        self.assertNotIn("__PLUGIN_ID__", (root / f".opencode/plugins/{NAME}.js").read_text(encoding="utf-8"))

    def test_pi_prompts_are_listed_only_when_the_folder_exists(self) -> None:
        root = self.synced(entry_points=False)
        self.assertNotIn("prompts", load(root, "package.json")["pi"])

    def test_second_sync_writes_nothing(self) -> None:
        root = self.synced()
        before = snapshot(root)
        again = sync(root, identity=False)
        self.assertEqual(again.returncode, 0, combined(again))
        self.assertIn("already up to date", again.stdout)
        self.assertNotIn("wrote:", again.stdout)
        self.assertEqual(snapshot(root), before)

    def test_check_passes_when_in_sync_and_writes_nothing(self) -> None:
        root = self.synced()
        before = snapshot(root)
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 0, combined(result))
        self.assertEqual(snapshot(root), before)

    def test_check_on_an_unsynced_repo_reports_out_of_date_files_and_writes_nothing(self) -> None:
        root = make_repo(self.tmp)
        before = snapshot(root)
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 2, "no identity yet: usage error, not a pass")
        self.assertEqual(snapshot(root), before)

    def test_check_names_each_missing_entry_point(self) -> None:
        root = make_repo(self.tmp, entry_points=False)
        write(root / "commands/hello.md", "---\ndescription: Say hello\n---\n\nHi\n")
        write(root / "agents/helper.md", "---\nname: helper\ndescription: Helps\n---\n\nHelp\n")
        self.assertEqual(sync(root).returncode, 0)
        sync_again = sync(root, identity=False)
        for item in (".opencode/commands/hello.md", ".pi/prompts/hello.md", ".opencode/agents/helper.md"):
            self.assertIn(f"todo: {item}", sync_again.stdout)
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1, combined(result))
        for item in (".opencode/commands/hello.md", ".pi/prompts/hello.md", ".opencode/agents/helper.md"):
            self.assertIn(f"missing: {item}", result.stdout)
        write_host_entry_points(root)
        (root / ".opencode/agents/lead.md").unlink()
        (root / ".pi").mkdir(exist_ok=True)
        self.assertEqual(sync(root, identity=False).returncode, 0)
        self.assertEqual(run_script(root, "check").returncode, 0, run_script(root, "check").stdout)

    def test_check_flags_each_missing_entry_point_independently(self) -> None:
        for victim in (".opencode/commands/hello.md", ".opencode/agents/lead.md", ".pi/prompts/hello.md"):
            with self.subTest(victim=victim):
                root = self.synced()
                (root / victim).unlink()
                if victim == ".pi/prompts/hello.md":
                    write(root / ".pi/prompts/other.md", "---\ndescription: keeps the folder\n---\n\nx\n")
                result = run_script(root, "check")
                self.assertEqual(result.returncode, 1, combined(result))
                self.assertIn(victim, result.stdout)
                shutil.rmtree(root)

    def test_version_flag_sets_one_version_everywhere(self) -> None:
        root = self.synced(nested=True)
        result = sync(root, "--version", "2.3.4", identity=False)
        self.assertEqual(result.returncode, 0, combined(result))
        self.assertEqual(load(root, ".claude-plugin/plugin.json")["version"], "2.3.4")
        self.assertEqual(load(root, ".claude-plugin/marketplace.json")["plugins"][0]["version"], "2.3.4")
        self.assertEqual(load(root, ".codex-plugin/plugin.json")["version"], "2.3.4")
        self.assertEqual(load(root, "package.json")["version"], "2.3.4")
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_a_hand_edited_version_in_any_manifest_fails_check_naming_it(self) -> None:
        root = self.synced()
        edits = {
            ".claude-plugin/plugin.json": lambda d: d.update(version="9.9.9"),
            ".claude-plugin/marketplace.json": lambda d: d["plugins"][0].update(version="9.9.9"),
            ".codex-plugin/plugin.json": lambda d: d.update(version="9.9.9"),
            "package.json": lambda d: d.update(version="9.9.9"),
        }
        # package.json is the first identity source, so sync treats an edit there as the new truth and the
        # other manifests are what check reports as out of date; every other manifest is named itself.
        for rel, edit in edits.items():
            with self.subTest(manifest=rel):
                path = root / rel
                original = path.read_text(encoding="utf-8")
                data = json.loads(original)
                edit(data)
                path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                result = run_script(root, "check")
                self.assertEqual(result.returncode, 1, combined(result))
                if rel == "package.json":
                    for other in MANIFESTS[:3]:
                        self.assertIn(f"out of date: {other}", result.stdout)
                else:
                    self.assertIn(f"out of date: {rel}", result.stdout)
                path.write_text(original, encoding="utf-8")
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_a_new_skill_fails_check_until_sync_adds_it_to_pi(self) -> None:
        root = self.synced()
        write_skill(root, "gamma")
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1, combined(result))
        self.assertIn("out of date: package.json", result.stdout)
        self.assertEqual(sync(root, identity=False).returncode, 0)
        self.assertEqual(load(root, "package.json")["pi"]["skills"], ["./skills/alpha", "./skills/beta", "./skills/gamma"])
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_nested_skill_md_switches_codex_to_thin_wrappers(self) -> None:
        root = self.synced(nested=True)
        codex = load(root, ".codex-plugin/plugin.json")
        self.assertEqual(codex["skills"], "./.codex-plugin/skills/")
        wrappers = sorted(p.name for p in (root / ".codex-plugin/skills").iterdir())
        self.assertEqual(wrappers, ["alpha", "beta"], "the vendored inner skill must not be advertised")
        for name, description in SKILLS.items():
            text = (root / f".codex-plugin/skills/{name}/SKILL.md").read_text(encoding="utf-8")
            match = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
            self.assertIsNotNone(match, text)
            self.assertEqual(match.group(1), name)
            self.assertEqual(json.loads(match.group(2)), description)
            self.assertIn(f"skills/{name}/SKILL.md", text)
            self.assertNotIn("CANONICAL BODY", text, "a wrapper must not copy the canonical body")
            self.assertLess(len(text.splitlines()), 20)
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_leaving_nested_mode_removes_the_wrappers(self) -> None:
        root = self.synced(nested=True)
        shutil.rmtree(root / "skills/alpha/vendor")
        self.assertEqual(run_script(root, "check").returncode, 1)
        result = sync(root, identity=False)
        self.assertEqual(result.returncode, 0, combined(result))
        self.assertEqual(load(root, ".codex-plugin/plugin.json")["skills"], "./skills/")
        self.assertFalse((root / ".codex-plugin/skills/alpha").exists())

    def test_removed_skill_makes_its_wrapper_stale_and_sync_removes_it(self) -> None:
        root = self.synced(nested=True)
        shutil.rmtree(root / "skills/beta")
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1, combined(result))
        self.assertIn("stale: .codex-plugin/skills/beta", result.stdout)
        self.assertIn("out of date: package.json", result.stdout)
        synced = sync(root, identity=False)
        self.assertIn("removed: .codex-plugin/skills/beta", synced.stdout)
        self.assertFalse((root / ".codex-plugin/skills/beta").exists())
        self.assertTrue((root / ".codex-plugin/skills/alpha/SKILL.md").is_file())
        self.assertEqual(load(root, "package.json")["pi"]["skills"], ["./skills/alpha"])
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_hand_written_wrapper_is_a_conflict_not_removed(self) -> None:
        root = self.synced(nested=True)
        write(root / ".codex-plugin/skills/mine/SKILL.md", "---\nname: mine\ndescription: hand written\n---\n")
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("conflict: .codex-plugin/skills/mine", result.stdout)
        self.assertEqual(sync(root, identity=False).returncode, 1)
        self.assertTrue((root / ".codex-plugin/skills/mine/SKILL.md").is_file())

    def test_stale_managed_opencode_plugin_is_removed_after_a_rename(self) -> None:
        root = self.synced()
        result = run_script(root, "sync", "--name", "renamed-kit")
        self.assertEqual(result.returncode, 0, combined(result))
        self.assertFalse((root / f".opencode/plugins/{NAME}.js").exists())
        self.assertTrue((root / ".opencode/plugins/renamed-kit.js").is_file())
        self.assertEqual(load(root, "package.json")["main"], "./.opencode/plugins/renamed-kit.js")
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_unmanaged_files_are_conflicts_and_sync_writes_nothing(self) -> None:
        for rel in (f".opencode/plugins/{NAME}.js", "index.js", ".opencode/lib/components.js"):
            with self.subTest(file=rel):
                root = make_repo(self.tmp / rel.replace("/", "_"))
                write(root / rel, "// hand written, no marker\nexport default {};\n")
                before = snapshot(root)
                result = sync(root)
                self.assertEqual(result.returncode, 1, combined(result))
                self.assertIn(f"conflict: {rel}", result.stdout)
                self.assertIn("nothing written", result.stdout)
                self.assertEqual(snapshot(root), before, "a conflict must leave the tree untouched")

    def test_check_reports_the_conflict_of_a_synced_repo(self) -> None:
        root = self.synced()
        write(root / "index.js", "export default {};\n")
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("conflict: index.js", result.stdout)

    def test_main_pointing_at_an_unmanaged_file_is_a_conflict(self) -> None:
        root = make_repo(self.tmp)
        write(root / "src/main.js", "export default {};\n")
        write(root / "package.json", json.dumps({"name": NAME, "main": "src/main.js"}))
        before = snapshot(root)
        result = sync(root)
        self.assertEqual(result.returncode, 1, combined(result))
        self.assertIn("package.json main", result.stdout)
        self.assertEqual(snapshot(root), before)

    def test_commonjs_package_is_a_conflict(self) -> None:
        root = make_repo(self.tmp)
        write(root / "package.json", json.dumps({"name": NAME, "type": "commonjs"}))
        before = snapshot(root)
        result = sync(root)
        self.assertEqual(result.returncode, 1, combined(result))
        self.assertEqual(snapshot(root), before)

    def test_unknown_json_keys_survive(self) -> None:
        root = make_repo(self.tmp)
        write(root / "package.json", json.dumps({
            "scripts": {"test": "echo hi"}, "keywords": ["x"], "customField": {"a": 1},
            "pi": {"extensions": ["./ext.js"]}, "files": ["custom/"],
        }))
        write(root / ".claude-plugin/plugin.json", json.dumps({"keywords": ["k"], "homepage": "https://example.test"}))
        write(root / ".codex-plugin/plugin.json", json.dumps({"interface": {"displayName": "Custom"}, "extra": 1}))
        result = sync(root)
        self.assertEqual(result.returncode, 0, combined(result))
        pkg = load(root, "package.json")
        self.assertEqual(pkg["scripts"], {"test": "echo hi"})
        self.assertEqual(pkg["customField"], {"a": 1})
        self.assertEqual(pkg["keywords"], ["x"])
        self.assertEqual(pkg["pi"]["extensions"], ["./ext.js"])
        self.assertEqual(pkg["files"][0], "custom/")
        self.assertIn("skills/", pkg["files"])
        claude = load(root, ".claude-plugin/plugin.json")
        self.assertEqual((claude["keywords"], claude["homepage"]), (["k"], "https://example.test"))
        codex = load(root, ".codex-plugin/plugin.json")
        self.assertEqual((codex["extra"], codex["interface"]), (1, {"displayName": "Custom"}))
        self.assertEqual(run_script(root, "check").returncode, 0)

    def test_files_list_includes_readme_and_pi_folder(self) -> None:
        pkg = load(self.synced(), "package.json")
        for entry in ("skills/", ".opencode/", "index.js", ".claude-plugin/", ".codex-plugin/", ".agents/", ".pi/", "README.md"):
            self.assertIn(entry, pkg["files"])


class SharedMarketplaceTests(TempCase):
    def make_shared(self) -> Path:
        root = make_repo(self.tmp, entry_points=False)
        write(root / "commands/hello.md", "---\ndescription: Say hello\n---\n\nHi\n")
        write(root / ".claude-plugin/marketplace.json", json.dumps({
            "name": "shared", "owner": {"name": "Me"},
            "plugins": [
                {"name": "first", "source": "./", "strict": False, "version": "0.1.0", "skills": ["./skills/alpha"],
                 "commands": ["./commands/hello.md"]},
                {"name": "second", "source": "./", "strict": False, "version": "0.1.0", "skills": ["./skills/beta/"]},
            ],
        }))
        return root

    def test_every_entry_gets_the_version_and_unlisted_skills_are_flagged(self) -> None:
        root = self.make_shared()
        write_skill(root, "gamma")
        result = sync(root, "--version", "1.2.3")
        self.assertEqual(result.returncode, 0, combined(result))
        self.assertEqual([e["version"] for e in load(root, ".claude-plugin/marketplace.json")["plugins"]], ["1.2.3", "1.2.3"])
        self.assertFalse((root / ".claude-plugin/plugin.json").exists(), "entries are the manifests: no plugin.json")
        self.assertIn("todo: skills/gamma is not listed", result.stdout)
        self.assertNotIn("skills/alpha is not listed", result.stdout)
        self.assertNotIn("skills/beta is not listed", result.stdout)
        check = run_script(root, "check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("missing: skills/gamma is not listed", check.stdout)

    def test_commands_of_marketplace_entries_need_host_counterparts(self) -> None:
        root = self.make_shared()
        sync(root)
        check = run_script(root, "check")
        self.assertEqual(check.returncode, 1)
        self.assertIn(".opencode/commands/hello.md", check.stdout)
        self.assertIn(".pi/prompts/hello.md", check.stdout)
        write_host_entry_points(root)
        (root / ".opencode/agents/helper.md").unlink()
        (root / ".opencode/agents/lead.md").unlink()
        self.assertEqual(sync(root, identity=False).returncode, 0)  # picks up the new .pi/prompts folder
        done = run_script(root, "check")
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_one_stale_entry_version_fails_check(self) -> None:
        root = self.make_shared()
        self.assertEqual(sync(root, "--version", "1.0.0").returncode, 0)
        market = load(root, ".claude-plugin/marketplace.json")
        market["plugins"][1]["version"] = "0.0.1"
        write(root / ".claude-plugin/marketplace.json", json.dumps(market, indent=2) + "\n")
        result = run_script(root, "check")
        self.assertIn("out of date: .claude-plugin/marketplace.json", result.stdout)


class EntryPointContentTests(TempCase):
    def test_claude_plugin_root_in_an_opencode_command_is_flagged(self) -> None:
        for rel in (".opencode/commands/hello.md", ".opencode/agents/helper.md", ".pi/prompts/hello.md"):
            with self.subTest(file=rel):
                root = self.synced()
                path = root / rel
                path.write_text(path.read_text(encoding="utf-8") + "\nLoad ${CLAUDE_PLUGIN_ROOT}/skills/alpha.\n", encoding="utf-8")
                result = run_script(root, "check")
                self.assertEqual(result.returncode, 1, combined(result))
                self.assertIn(f"{rel} uses ${{CLAUDE_PLUGIN_ROOT}}", result.stdout)
                shutil.rmtree(root)

    def test_pi_prompt_without_a_description_is_flagged(self) -> None:
        root = self.synced()
        write(root / ".pi/prompts/hello.md", "---\nargument-hint: x\n---\n\nHello\n")
        result = run_script(root, "check")
        self.assertEqual(result.returncode, 1)
        self.assertIn(".pi/prompts/hello.md needs a description", result.stdout)
        write(root / ".pi/prompts/hello.md", "No frontmatter at all\n")
        self.assertEqual(run_script(root, "check").returncode, 1)


class UsageErrorTests(TempCase):
    def expect_usage_error(self, result: subprocess.CompletedProcess[str], needle: str) -> None:
        self.assertEqual(result.returncode, 2, combined(result))
        self.assertIn(needle, result.stderr)

    def test_no_skills_directory(self) -> None:
        root = self.tmp / "empty"
        root.mkdir()
        self.expect_usage_error(sync(root), "skills")
        self.expect_usage_error(run_script(root, "check"), "skills")

    def test_skills_directory_without_any_skill(self) -> None:
        root = self.tmp / "none"
        (root / "skills").mkdir(parents=True)
        self.expect_usage_error(sync(root), "no skills found")

    def test_skill_without_frontmatter(self) -> None:
        root = make_repo(self.tmp)
        write(root / "skills/alpha/SKILL.md", "# no frontmatter\n")
        before = snapshot(root)
        self.expect_usage_error(sync(root), "no frontmatter")
        self.assertEqual(snapshot(root), before)

    def test_name_must_equal_folder(self) -> None:
        root = make_repo(self.tmp)
        write_skill(root, "other-name", folder="alpha")
        self.expect_usage_error(sync(root), "name must equal the folder name")

    def test_description_is_required(self) -> None:
        root = make_repo(self.tmp)
        write(root / "skills/alpha/SKILL.md", "---\nname: alpha\n---\n\nbody\n")
        self.expect_usage_error(sync(root), "description is required")

    def test_first_sync_needs_name_and_description(self) -> None:
        root = make_repo(self.tmp)
        self.expect_usage_error(run_script(root, "sync", "--description", "x"), "--name")
        self.expect_usage_error(run_script(root, "sync", "--name", NAME), "--description")
        self.assertFalse((root / "package.json").exists())

    def test_name_must_be_kebab_case(self) -> None:
        root = make_repo(self.tmp)
        for bad in ("Demo_Kit", "demo kit", "-demo", "demo--kit"):
            self.expect_usage_error(run_script(root, "sync", f"--name={bad}", "--description", "x"), "kebab-case")

    def test_version_must_be_semver(self) -> None:
        root = self.synced()
        before = snapshot(root)
        for bad in ("1.2", "v1.2.3", "latest"):
            self.expect_usage_error(sync(root, "--version", bad, identity=False), "not semantic")
        self.assertEqual(snapshot(root), before)

    def test_invalid_json_is_a_usage_error(self) -> None:
        root = make_repo(self.tmp)
        write(root / "package.json", "{not json")
        self.expect_usage_error(sync(root), "invalid JSON")

    def test_subcommand_is_required(self) -> None:
        result = subprocess.run([sys.executable, "-B", str(SCRIPT)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 2)


# --- Node contract -------------------------------------------------------------------------

DRIVER = """
import { pathToFileURL } from "node:url";
const [, , pluginPath, mode] = process.argv;
const plugin = (await import(pathToFileURL(pluginPath).href)).default;
const calls = [];
const draftFor = (domain) => ({
  add: (item) => calls.push({ domain, op: "add", item }),
  update: (id, fn) => {
    const info = {};
    fn(info);
    calls.push({ domain, op: "update", id, info });
  },
});
const domain = (name) => ({ transform: async (fn) => { await fn(draftFor(name)); } });
const ctx =
  mode === "full" ? { skill: domain("skill"), agent: domain("agent"), command: domain("command") }
  : mode === "partial" ? { skill: domain("skill"), agent: domain("agent") }
  : mode === "empty" ? {}
  : undefined;
const result = await plugin.setup(ctx);
console.log(JSON.stringify({ id: plugin.id, keys: Object.keys(plugin).sort(), result: result ?? null, calls }));
"""


@unittest.skipUnless(NODE, "node is not installed")
class NodeContractTests(TempCase):
    def run_driver(self, root: Path, mode: str) -> dict:
        driver = self.tmp / "driver.mjs"
        driver.write_text(DRIVER, encoding="utf-8")
        result = subprocess.run(
            [NODE, str(driver), str(root / f".opencode/plugins/{NAME}.js"), mode],
            capture_output=True, text=True, timeout=60, cwd=self.tmp,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_registers_top_level_skills_agents_and_commands(self) -> None:
        root = self.synced(nested=True)
        out = self.run_driver(root, "full")
        self.assertEqual(out["id"], NAME)
        self.assertEqual(out["id"], load(root, "package.json")["name"])
        self.assertEqual(out["keys"], ["id", "setup"], "non-default exports and extra keys confuse older hosts")
        skills = [c["item"] for c in out["calls"] if c["domain"] == "skill"]
        self.assertEqual(sorted(s["id"] for s in skills), ["alpha", "beta"], "nested SKILL.md must not register")
        alpha = next(s for s in skills if s["id"] == "alpha")
        self.assertEqual(alpha["description"], SKILLS["alpha"])
        self.assertEqual(alpha["path"], str(root / "skills/alpha/SKILL.md"))
        self.assertIn("CANONICAL BODY OF ALPHA", alpha["content"])
        self.assertNotIn("name: alpha", alpha["content"])
        agents = {c["id"]: c["info"] for c in out["calls"] if c["domain"] == "agent"}
        self.assertEqual({k: v["mode"] for k, v in agents.items()}, {"helper": "subagent", "lead": "primary"})
        self.assertEqual(agents["helper"]["description"], "Helps with things")
        self.assertEqual(agents["lead"]["system"], "You lead.")
        commands = [c["item"] for c in out["calls"] if c["domain"] == "command"]
        self.assertEqual([c["name"] for c in commands], ["hello"])
        self.assertEqual(commands[0]["description"], "Say hello")
        self.assertIn("$ARGUMENTS", commands[0]["template"])

    def test_skills_without_agents_or_commands_still_register(self) -> None:
        root = self.synced(entry_points=False)
        out = self.run_driver(root, "full")
        self.assertEqual([c["domain"] for c in out["calls"]], ["skill", "skill"])

    def test_host_without_the_domains_gets_an_inert_plugin(self) -> None:
        root = self.synced()
        for mode in ("empty", "partial", "none"):
            with self.subTest(ctx=mode):
                out = self.run_driver(root, mode)
                self.assertEqual(out["calls"], [])
                self.assertIsNone(out["result"])

    def test_a_rejected_component_does_not_disable_the_rest(self) -> None:
        root = self.synced()
        script = self.tmp / "reject.mjs"
        script.write_text(
            'import { pathToFileURL } from "node:url";\n'
            f"const plugin = (await import(pathToFileURL({json.dumps(str(root / f'.opencode/plugins/{NAME}.js'))}).href)).default;\n"
            "const seen = [];\n"
            "const domain = (name) => ({ transform: async (fn) => fn({ add: (i) => { if (i.id === 'alpha') throw new Error('no'); seen.push(i.id ?? i.name); }, update: (id) => seen.push(id) }) });\n"
            "await plugin.setup({ skill: domain('s'), agent: domain('a'), command: domain('c') });\n"
            "console.log(JSON.stringify(seen));\n",
            encoding="utf-8",
        )
        result = subprocess.run([NODE, str(script)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), ["beta", "helper", "lead", "hello"])


# --- native hosts --------------------------------------------------------------------------


def clean_env(home: Path, **extra: str) -> dict[str, str]:
    """A minimal environment: PATH plus throwaway locations, no inherited secrets."""
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_DATA_HOME": str(home / "data"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "XDG_STATE_HOME": str(home / "state"),
        "TMPDIR": str(home / "tmp"),
    }
    (home / "tmp").mkdir(parents=True, exist_ok=True)
    env.update(extra)
    return env


def inside_checkout(path: Path) -> bool:
    """True when an ancestor looks like a project: hosts walk upward and would load its config and skills."""
    markers = (".git", "skills", ".opencode", ".claude", ".agents", ".pi", "package.json")
    return any((p / marker).exists() for p in (path, *path.parents) for marker in markers)


def native_scratch(prefix: str) -> Path:
    # Outside any checkout: a project nested under a repository inherits that repository's host
    # config and skills, and a package cache nested under the source can recursively copy itself.
    for parent in (Path(tempfile.gettempdir()).resolve(), Path("/tmp"), Path.home()):
        if parent.is_dir() and not inside_checkout(parent):
            return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    raise RuntimeError("no scratch directory outside a git checkout")


def synced_fixture(scratch: Path, nested: bool) -> Path:
    root = make_repo(scratch / "src", nested=nested)
    result = sync(root)
    if result.returncode != 0:
        raise RuntimeError(combined(result))
    check = run_script(root, "check")
    if check.returncode != 0:
        raise RuntimeError(combined(check))
    return root


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def opencode_major() -> int:
    with tempfile.TemporaryDirectory(prefix="opencode-version-") as tmp:
        probe = subprocess.run([OPENCODE, "--version"], env=clean_env(Path(tmp)), capture_output=True, text=True, timeout=30)
    if probe.returncode != 0:
        raise RuntimeError(f"OpenCode version probe failed: {probe.stderr}")
    match = re.search(r"(\d+)\.\d+\.\d+", probe.stdout)
    return int(match.group(1)) if match else 0


class NativeBase:
    """Each concrete class builds a fixture once; `NESTED` adds a vendored SKILL.md inside alpha."""

    NESTED = False
    scratch: Path
    root: Path

    @classmethod
    def build_fixture(cls) -> None:
        cls.scratch = native_scratch("host-packaging-native-")
        cls.addClassCleanup(shutil.rmtree, cls.scratch, ignore_errors=True)
        cls.root = synced_fixture(cls.scratch, cls.NESTED)
        (cls.scratch / "project").mkdir()


@unittest.skipUnless(CLAUDE, "claude is not installed")
class ClaudeNativeTests(unittest.TestCase):
    def validate(self, nested: bool) -> None:
        scratch = native_scratch("host-packaging-claude-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        root = synced_fixture(scratch, nested)
        result = subprocess.run(
            [CLAUDE, "plugin", "validate", str(root), "--strict"],
            cwd=scratch, env=clean_env(scratch), capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_plain_layout_validates_strictly(self) -> None:
        self.validate(False)

    def test_nested_layout_validates_strictly(self) -> None:
        self.validate(True)


@unittest.skipUnless(CODEX, "codex is not installed")
class CodexNativeTests(NativeBase):
    def run_codex(self, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([CODEX, *args], env=env, cwd=env["HOME"], capture_output=True, text=True, timeout=180)

    def test_discovers_exactly_the_top_level_skills(self) -> None:
        scratch = native_scratch("host-packaging-codex-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        root = synced_fixture(scratch, self.NESTED)
        home, codex_home = scratch / "home", scratch / "codex"
        home.mkdir()
        codex_home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(codex_home)}
        if self.run_codex(env, "plugin", "--help").returncode != 0:
            self.skipTest("this codex build has no plugin command")
        added = self.run_codex(env, "plugin", "marketplace", "add", str(root))
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn(f"{NAME}@{NAME}", self.run_codex(env, "plugin", "list").stdout)
        installed = self.run_codex(env, "plugin", "add", f"{NAME}@{NAME}")
        self.assertEqual(installed.returncode, 0, installed.stderr)
        prompt = self.run_codex(env, "debug", "prompt-input", "hi")
        self.assertEqual(prompt.returncode, 0, prompt.stderr)
        discovered = set(re.findall(rf"{NAME}:([a-z0-9-]+)", prompt.stdout))
        self.assertEqual(discovered, set(SKILLS), prompt.stdout[-2000:])
        self.assertNotIn(f"{NAME}:inner", prompt.stdout)


class CodexPlainTests(CodexNativeTests, unittest.TestCase):
    NESTED = False


class CodexNestedTests(CodexNativeTests, unittest.TestCase):
    NESTED = True


@unittest.skipUnless(OPENCODE, "opencode is not installed")
@unittest.skipUnless(OPENCODE and opencode_major() >= 2, "OpenCode 2.x is required")
class OpenCodeNativeTests(NativeBase):
    server: subprocess.Popen[str]
    base: str
    auth: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.build_fixture()
        port = free_port()
        cls.base = f"http://127.0.0.1:{port}"
        env = clean_env(
            cls.scratch,
            OPENCODE_CONFIG_CONTENT=json.dumps({"plugin": [str(cls.root)]}),
            OPENCODE_SERVER_PASSWORD="test-only",
            OPENCODE_DISABLE_CLAUDE_CODE="1",
            OPENCODE_DISABLE_MODELS_FETCH="1",
            OPENCODE_DISABLE_FILEWATCHER="1",
        )
        cls.log = (cls.scratch / "server.log").open("w")
        cls.addClassCleanup(cls.log.close)
        cls.server = subprocess.Popen(
            [OPENCODE, "serve", "--hostname", "127.0.0.1", "--port", str(port)],
            cwd=cls.scratch / "project", env=env, stdout=cls.log, stderr=subprocess.STDOUT, text=True,
        )
        cls.addClassCleanup(cls.stop_server)
        cls.auth = "Basic " + base64.b64encode(b"opencode:test-only").decode()
        cls.skills = cls.wait_for("/api/skill", lambda data: any(s["id"] == "alpha" for s in data))
        cls.agents = cls.wait_for("/api/agent", lambda data: any(a["id"] == "helper" for a in data))
        cls.commands = cls.wait_for("/api/command", lambda data: any(c["name"] == "hello" for c in data))

    @classmethod
    def stop_server(cls) -> None:
        cls.server.terminate()
        try:
            cls.server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            cls.server.kill()
            cls.server.wait(timeout=15)

    @classmethod
    def get(cls, path: str) -> list[dict]:
        request = urllib.request.Request(cls.base + path, headers={"Authorization": cls.auth})
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)["data"]

    @classmethod
    def wait_for(cls, path: str, ready) -> list[dict]:
        deadline = time.monotonic() + 90
        last: object = None
        while time.monotonic() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError(f"opencode exited early:\n{(cls.scratch / 'server.log').read_text()}")
            try:
                data = cls.get(path)
                if ready(data):
                    return data
                last = data
            except (urllib.error.URLError, ConnectionError, TimeoutError) as err:
                last = err
            time.sleep(0.5)
        raise RuntimeError(f"{path} never became ready: {last!r}")

    def test_registers_exactly_the_top_level_skills(self) -> None:
        ours = sorted(s["id"] for s in self.skills if not s["path"].startswith("skill://"))
        self.assertEqual(ours, sorted(SKILLS))
        self.assertFalse([s for s in self.skills if "/vendor/" in s["path"] or s["id"] == "inner"])
        alpha = next(s for s in self.skills if s["id"] == "alpha")
        self.assertEqual(alpha["path"], str(self.root / "skills/alpha/SKILL.md"))
        self.assertEqual(alpha["description"], SKILLS["alpha"])

    def test_registers_agents_with_their_modes(self) -> None:
        modes = {a["id"]: a["mode"] for a in self.agents}
        self.assertEqual(modes.get("helper"), "subagent")
        self.assertEqual(modes.get("lead"), "primary")
        lead = next(a for a in self.agents if a["id"] == "lead")
        self.assertIn("You lead.", lead["system"])

    def test_registers_commands(self) -> None:
        self.assertIn("hello", {c["name"] for c in self.commands})


class OpenCodePlainTests(OpenCodeNativeTests, unittest.TestCase):
    NESTED = False


class OpenCodeNestedTests(OpenCodeNativeTests, unittest.TestCase):
    NESTED = True


@unittest.skipUnless(PI, "pi is not installed")
class PiNativeTests(NativeBase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build_fixture()
        cls.env = clean_env(cls.scratch, PI_CODING_AGENT_DIR=str(cls.scratch / "agent"), PI_OFFLINE="1")
        install = subprocess.run(
            [PI, "install", str(cls.root)], cwd=cls.scratch / "project", env=cls.env,
            capture_output=True, text=True, timeout=120,
        )
        if install.returncode != 0:
            raise RuntimeError(install.stdout + install.stderr)
        rpc = subprocess.run(
            [PI, "--mode", "rpc", "--no-session"], input='{"type":"get_commands"}\n',
            cwd=cls.scratch / "project", env=cls.env, capture_output=True, text=True, timeout=90,
        )
        cls.commands = []
        for line in rpc.stdout.splitlines():
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if message.get("command") == "get_commands":
                cls.commands = message["data"]["commands"]
        if not cls.commands:
            raise RuntimeError("no get_commands response:\n" + rpc.stdout + rpc.stderr)

    def test_loads_exactly_the_top_level_skills(self) -> None:
        skills = sorted(c["name"].removeprefix("skill:") for c in self.commands if c["source"] == "skill")
        self.assertEqual(skills, sorted(SKILLS))
        for command in self.commands:
            if command["source"] == "skill":
                self.assertEqual(command["sourceInfo"]["origin"], "package")
                self.assertNotIn("/vendor/", command["sourceInfo"]["path"])

    def test_loads_the_prompt_templates(self) -> None:
        prompts = {c["name"]: c for c in self.commands if c["source"] == "prompt"}
        self.assertEqual(set(prompts), {"hello"})
        self.assertEqual(prompts["hello"]["description"], "Say hello")
        self.assertEqual(prompts["hello"]["sourceInfo"]["origin"], "package")


class PiPlainTests(PiNativeTests, unittest.TestCase):
    NESTED = False


class PiNestedTests(PiNativeTests, unittest.TestCase):
    NESTED = True


if __name__ == "__main__":
    unittest.main()
