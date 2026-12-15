#!/usr/bin/env python3
"""Tests for the OpenCode and Pi packages.

Three layers, all offline and model-free:

1. Package metadata: version alignment, manifest paths, no symlinks.
2. The Node contract tests in tests/runtime/ (needs `node`).
3. Native discovery with the installed CLIs, each in a throwaway home/config:
   OpenCode serves its skill/agent/command lists over its local HTTP API, Pi
   answers `get_commands` over RPC. No model is called and no credentials are
   passed; the child environment is built from scratch rather than inherited.

A layer whose runtime is missing is skipped, never passed.
"""

from __future__ import annotations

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

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
OPENCODE = shutil.which("opencode")
PI = shutil.which("pi")

# Skills that OpenCode registers itself; ours are the ones with a real file path.
OPENCODE_BUILTIN_SKILLS = {"browser", "opencode", "report"}
EXPECTED_COMMANDS = {"workspace-creator", "workspace-maintainer", "workspace-explorer", "eval-style"}


def top_level_skills() -> list[str]:
    return sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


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


def native_scratch(prefix: str) -> Path:
    # A project nested under the source inherits its host config, and a package
    # cache nested under the source can recursively copy itself on installation.
    parent = Path(tempfile.gettempdir()).resolve()
    if parent.is_relative_to(ROOT):
        parent = ROOT.parent
    return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))


class PackageMetadataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))

    def test_version_matches_apm_and_marketplace(self) -> None:
        apm = re.search(r'^version:\s*"?([^"\n]+)"?', (ROOT / "apm.yml").read_text(encoding="utf-8"), re.M)
        self.assertIsNotNone(apm)
        self.assertEqual(self.pkg["version"], apm.group(1))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        for entry in market["plugins"]:
            self.assertEqual(entry["version"], self.pkg["version"], entry["name"])

    def test_private_so_it_cannot_be_published_to_npm_by_accident(self) -> None:
        self.assertIs(self.pkg["private"], True)

    def test_opencode_entrypoints_resolve(self) -> None:
        self.assertTrue((ROOT / self.pkg["main"]).is_file())
        self.assertTrue((ROOT / "index.js").is_file())

    def test_pi_manifest_points_at_real_resources(self) -> None:
        pi = self.pkg["pi"]
        self.assertEqual(set(pi), {"skills", "prompts"}, "no extension is declared: none is needed")
        # Explicit directories, not "./skills": Pi would then also load the vendored copies nested
        # under skills/standard-docs/upstream. A new skill must be added here (this test enforces it).
        self.assertEqual(pi["skills"], [f"./skills/{name}" for name in top_level_skills()])
        for entry in pi["skills"]:
            self.assertTrue((ROOT / entry / "SKILL.md").is_file(), entry)
        prompts = ROOT / pi["prompts"][0]
        self.assertTrue(prompts.is_dir())
        self.assertEqual({p.stem for p in prompts.glob("*.md")}, EXPECTED_COMMANDS)

    def test_prompts_and_commands_stay_in_parity(self) -> None:
        commands = {p.stem for p in (ROOT / ".opencode/commands").glob("*.md")}
        prompts = {p.stem for p in (ROOT / ".pi/prompts").glob("*.md")}
        self.assertEqual(commands, prompts)
        self.assertEqual(commands, EXPECTED_COMMANDS)

    def test_prompts_have_descriptions_and_argument_placeholder(self) -> None:
        for path in (ROOT / ".pi/prompts").glob("*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertRegex(text, r"(?m)^description: ", path.name)
            self.assertIn("$ARGUMENTS", text, path.name)
            self.assertNotIn("CLAUDE_PLUGIN_ROOT", text, path.name)

    def test_pi_workspace_prompts_do_not_overclaim_delegation(self) -> None:
        for name in ("workspace-creator", "workspace-maintainer", "workspace-explorer"):
            text = (ROOT / ".pi/prompts" / f"{name}.md").read_text(encoding="utf-8")
            self.assertIn("self-review", text)
            self.assertIn("PARTIAL", text)

    def test_no_symlinks_in_new_trees(self) -> None:
        for tree in (".opencode", ".pi", "tests/runtime"):
            for path in (ROOT / tree).rglob("*"):
                self.assertFalse(path.is_symlink(), path)
        self.assertFalse((ROOT / "index.js").is_symlink())

    def test_docs_state_scope_and_limits(self) -> None:
        for name, needles in {
            "opencode.md": ("self-review", "output style", "remote-session-dispatch"),
            "pi.md": ("self-review", "PARTIAL", "output style", "remote-session-dispatch"),
        }.items():
            path = ROOT / "docs" / name
            self.assertTrue(path.is_file(), name)
            text = path.read_text(encoding="utf-8").lower()
            for needle in needles:
                self.assertIn(needle.lower(), text, f"{name} must mention {needle}")


@unittest.skipUnless(NODE, "node is not installed")
class NodeContractTests(unittest.TestCase):
    def test_opencode_plugin_contract(self) -> None:
        result = subprocess.run(
            [NODE, "--test", str(ROOT / "tests/runtime/opencode_plugin.test.mjs")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


@unittest.skipUnless(shutil.which("npm"), "npm is not installed")
class PackageArchiveTests(unittest.TestCase):
    def test_archive_contains_runtime_files_and_excludes_checkout_state(self) -> None:
        with tempfile.TemporaryDirectory(prefix="agent-toolbox-pack-") as tmp:
            env = clean_env(Path(tmp), NPM_CONFIG_USERCONFIG=str(Path(tmp) / "empty.npmrc"))
            result = subprocess.run(
                ["npm", "pack", "--dry-run", "--json", "--ignore-scripts", "--cache", str(Path(tmp) / "npm-cache")],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            files = {entry["path"] for entry in json.loads(result.stdout)[0]["files"]}
        required = {
            "package.json", "index.js", ".opencode/plugins/agent-toolbox.js", ".opencode/lib/components.js",
            "plugins/principal-engineer-eval/agents/style-grader.md",
            "plugins/principal-engineer-eval/output-styles/radical-candor-v1.md",
            "plugins/principal-engineer-eval/output-styles/radical-candor-v2.md",
        }
        required.update(f"skills/{name}/SKILL.md" for name in top_level_skills())
        required.update(f".pi/prompts/{name}.md" for name in EXPECTED_COMMANDS)
        self.assertLessEqual(required, files)
        self.assertFalse(any(path.startswith((".worktree/", ".git/", "artifacts/", "node_modules/")) for path in files))
        pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        prefixes = tuple(entry.rstrip("/") + "/" for entry in pkg["files"] if entry.endswith("/"))
        single_files = {entry for entry in pkg["files"] if not entry.endswith("/")} | {"package.json"}
        self.assertFalse({path for path in files if path not in single_files and not path.startswith(prefixes)})


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def opencode_major() -> int:
    # Even --version opens the host log. Probe in isolation too, otherwise a
    # read-only real HOME can silently skip a CLI that is actually installed.
    with tempfile.TemporaryDirectory(prefix="opencode-version-") as tmp:
        probe = subprocess.run(
            [OPENCODE, "--version"], env=clean_env(Path(tmp)),
            capture_output=True, text=True, timeout=30,
        )
    if probe.returncode != 0:
        raise RuntimeError(f"OpenCode version probe failed: {probe.stderr}")
    out = probe.stdout
    match = re.search(r"(\d+)\.\d+\.\d+", out)
    return int(match.group(1)) if match else 0


@unittest.skipUnless(OPENCODE, "opencode is not installed")
@unittest.skipUnless(OPENCODE and opencode_major() >= 2, "OpenCode 2.x is required")
class OpenCodeNativeDiscoveryTests(unittest.TestCase):
    """Load the package through a real OpenCode 2.x server in a throwaway home."""

    server: subprocess.Popen[str]
    base: str
    auth: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = native_scratch("opencode-native-")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, ignore_errors=True)
        (cls.tmp / "project").mkdir()
        port = free_port()
        cls.base = f"http://127.0.0.1:{port}"
        env = clean_env(
            cls.tmp,
            OPENCODE_CONFIG_CONTENT=json.dumps({"plugin": [str(ROOT)]}),
            OPENCODE_SERVER_PASSWORD="test-only",
            OPENCODE_DISABLE_CLAUDE_CODE="1",
            OPENCODE_DISABLE_MODELS_FETCH="1",
            OPENCODE_DISABLE_FILEWATCHER="1",
        )
        cls.log = (cls.tmp / "server.log").open("w")
        cls.addClassCleanup(cls.log.close)
        cls.server = subprocess.Popen(
            [OPENCODE, "serve", "--hostname", "127.0.0.1", "--port", str(port)],
            cwd=cls.tmp / "project",
            env=env,
            stdout=cls.log,
            stderr=subprocess.STDOUT,
            text=True,
        )
        cls.addClassCleanup(cls.stop_server)
        import base64

        cls.auth = "Basic " + base64.b64encode(b"opencode:test-only").decode()
        cls.skills = cls.wait_for("/api/skill", lambda data: any(s["id"] == "workspace-lifecycle" for s in data))
        cls.agents = cls.get("/api/agent")
        cls.commands = cls.wait_for("/api/command", lambda data: any(c["name"] == "eval-style" for c in data))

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
        """Lists fill a moment after the server starts accepting connections."""
        deadline = time.monotonic() + 90
        last: object = None
        while time.monotonic() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError(f"opencode exited early:\n{(cls.tmp / 'server.log').read_text()}")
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
        self.assertEqual(ours, top_level_skills())
        self.assertEqual({s["id"] for s in self.skills} - set(ours), OPENCODE_BUILTIN_SKILLS)
        self.assertFalse([s for s in self.skills if "/upstream/" in s["path"]])

    def test_skill_payload_points_at_the_canonical_files(self) -> None:
        lifecycle = next(s for s in self.skills if s["id"] == "workspace-lifecycle")
        self.assertEqual(lifecycle["path"], str(ROOT / "skills/workspace-lifecycle/SKILL.md"))
        self.assertTrue(lifecycle["description"])
        self.assertNotIn("name: workspace-lifecycle", lifecycle["content"])

    def test_registers_agents_with_expected_modes(self) -> None:
        modes = {a["id"]: a["mode"] for a in self.agents}
        for name in ("workspace-creator", "workspace-maintainer", "workspace-explorer"):
            self.assertEqual(modes.get(name), "all", name)
        self.assertEqual(modes.get("style-grader"), "subagent")
        self.assertEqual(modes.get("radical-candor-v1"), "primary")
        self.assertEqual(modes.get("radical-candor-v2"), "primary")
        creator = next(a for a in self.agents if a["id"] == "workspace-creator")
        self.assertIn("workspace-lifecycle", creator["system"])

    def test_registers_commands(self) -> None:
        self.assertTrue(EXPECTED_COMMANDS <= {c["name"] for c in self.commands})


    def test_host_still_provides_the_tools_the_agent_prompts_name(self) -> None:
        """The coordinator prompts call the `skill` and `subagent` tools; ask the host for its tool ids."""
        probe = self.tmp / "probe"
        probe.mkdir()
        out = self.tmp / "tools.json"
        (probe / "package.json").write_text('{"name":"tool-probe","type":"module","main":"index.js"}')
        (probe / "index.js").write_text(
            "import fs from 'node:fs';\n"
            "export default { id: 'tool-probe', setup: async (ctx) => {\n"
            f"  const tools = await ctx.tool.list();\n  fs.writeFileSync({json.dumps(str(out))}, JSON.stringify(tools.map((t) => t.id ?? t.name ?? t)));\n"
            "}};\n"
        )
        (self.tmp / "probe-home").mkdir(exist_ok=True)
        env = clean_env(
            self.tmp / "probe-home",
            OPENCODE_CONFIG_CONTENT=json.dumps({"plugin": [str(probe)]}),
            OPENCODE_DISABLE_CLAUDE_CODE="1",
            OPENCODE_DISABLE_MODELS_FETCH="1",
        )
        subprocess.run(
            [OPENCODE, "--standalone", "debug", "agents"],
            cwd=self.tmp / "project",
            env=env,
            capture_output=True,
            timeout=120,
        )
        self.assertTrue(out.is_file(), "probe plugin did not run")
        tools = set(json.loads(out.read_text()))
        self.assertLessEqual({"skill", "subagent", "read", "edit", "write", "shell", "grep", "glob"}, tools)


@unittest.skipUnless(PI, "pi is not installed")
class PiNativeDiscoveryTests(unittest.TestCase):
    """Install the package into a scratch Pi agent dir and list what Pi loads."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = native_scratch("pi-native-")
        (cls.tmp / "project").mkdir()
        cls.env = clean_env(cls.tmp, PI_CODING_AGENT_DIR=str(cls.tmp / "agent"), PI_OFFLINE="1")
        install = subprocess.run(
            [PI, "install", str(ROOT)], cwd=cls.tmp / "project", env=cls.env, capture_output=True, text=True, timeout=120
        )
        if install.returncode != 0:
            raise RuntimeError(install.stdout + install.stderr)
        rpc = subprocess.run(
            [PI, "--mode", "rpc", "--no-session"],
            input='{"type":"get_commands"}\n',
            cwd=cls.tmp / "project",
            env=cls.env,
            capture_output=True,
            text=True,
            timeout=90,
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

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_loads_exactly_the_top_level_skills(self) -> None:
        skills = sorted(c["name"].removeprefix("skill:") for c in self.commands if c["source"] == "skill")
        self.assertEqual(skills, top_level_skills())
        for command in self.commands:
            if command["source"] == "skill":
                self.assertEqual(command["sourceInfo"]["origin"], "package")
                self.assertNotIn("/upstream/", command["sourceInfo"]["path"])

    def test_loads_the_prompt_templates(self) -> None:
        prompts = {c["name"]: c for c in self.commands if c["source"] == "prompt"}
        self.assertEqual(set(prompts), EXPECTED_COMMANDS)
        for prompt in prompts.values():
            self.assertTrue(prompt["description"])
            self.assertEqual(prompt["sourceInfo"]["origin"], "package")

    def test_package_adds_no_extensions(self) -> None:
        from_package = [c for c in self.commands if c["source"] == "extension" and c["sourceInfo"].get("origin") == "package"]
        self.assertEqual(from_package, [])

    def test_pi_list_reports_the_package(self) -> None:
        result = subprocess.run(
            [PI, "list"], cwd=self.tmp / "project", env=self.env, capture_output=True, text=True, timeout=60
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(ROOT), result.stdout)


if __name__ == "__main__":
    unittest.main()
