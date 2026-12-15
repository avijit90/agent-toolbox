#!/usr/bin/env python3
"""Write and check the packaging that ships one skills/ tree to Claude Code, Codex, OpenCode and Pi.

Each skill is written once, in skills/<name>/SKILL.md. This script owns the files
each host needs to install those skills, and keeps them in sync with the tree:

  Claude Code  .claude-plugin/plugin.json and marketplace.json (a standalone plugin), or the
               version of every entry in an existing shared-skills marketplace.json
  Codex        .codex-plugin/plugin.json and .agents/plugins/marketplace.json, plus thin
               .codex-plugin/skills/<name>/SKILL.md entry points when SKILL.md files are
               nested inside a skill (Codex scans recursively and would list them)
  OpenCode     package.json `main`, index.js, .opencode/plugins/<name>.js, .opencode/lib/components.js
  Pi           package.json `pi.skills` (one entry per skill) and `pi.prompts`

Usage:
  host_packaging.py sync  [--root DIR] [--name NAME] [--description TEXT] [--author NAME]
                          [--repository URL] [--license ID] [--version X.Y.Z]
  host_packaging.py check [--root DIR]

`sync` creates or updates the files and lists the entry points still to write by hand.
It never overwrites a file it did not write; on any conflict it writes nothing.
`check` changes nothing and exits 1 when a file is out of date or an entry point is
missing. Agents, commands and prompt templates differ per host, so they are written
by hand (see references/hosts.md); `check` only enforces that each one exists.

Standard library only. Exit codes: 0 ok, 1 drift or conflict, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "opencode"
MARKER = "Managed by create-plugin (scripts/host_packaging.py)."
WRAPPER_MARKER = "(Codex entry point)"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")


class UsageError(Exception):
    pass


@dataclass
class Plan:
    writes: dict[Path, str] = field(default_factory=dict)
    deletes: list[Path] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# --- reading -------------------------------------------------------------------------------


def load_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise UsageError(f"{path}: invalid JSON ({err})") from err
    if not isinstance(data, dict):
        raise UsageError(f"{path}: expected a JSON object")
    return data


def frontmatter(path: Path) -> dict[str, str] | None:
    """Top-level `key: value` pairs, with quoted values and `>`/`|` block scalars."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not match:
        return None
    data: dict[str, str] = {}
    last = None
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if top:
            last = top.group(1)
            value = top.group(2).strip()
            data[last] = "" if re.fullmatch(r"[>|][+-]?", value) else value
        elif last is not None and line.strip():
            data[last] = f"{data[last]} {line.strip()}".strip()
    for key, value in data.items():
        if len(value) >= 2 and value[0] == value[-1] == '"':
            try:
                data[key] = json.loads(value)
                continue
            except json.JSONDecodeError:
                pass
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            data[key] = value[1:-1]
    return data


def dump_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def skill_tree(root: Path) -> tuple[list[str], dict[str, str], list[Path]]:
    """Top-level skill names, their descriptions, and SKILL.md files nested deeper."""
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        raise UsageError(f"{skills_dir} does not exist: put each skill in skills/<name>/SKILL.md")
    names: list[str] = []
    descriptions: dict[str, str] = {}
    problems: list[str] = []
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith(".") or not (entry / "SKILL.md").is_file():
            continue
        meta = frontmatter(entry / "SKILL.md")
        if meta is None:
            problems.append(f"skills/{entry.name}/SKILL.md has no frontmatter")
            continue
        if meta.get("name") != entry.name:
            problems.append(f"skills/{entry.name}/SKILL.md: name must equal the folder name ({meta.get('name')!r})")
        if not meta.get("description"):
            problems.append(f"skills/{entry.name}/SKILL.md: description is required")
        if not NAME_RE.match(entry.name):
            problems.append(f"skills/{entry.name}: skill names are kebab-case")
        names.append(entry.name)
        descriptions[entry.name] = meta.get("description", "")
    if problems:
        raise UsageError("\n".join(problems))
    if not names:
        raise UsageError(f"no skills found: expected {skills_dir}/<name>/SKILL.md")
    nested = sorted(p for p in skills_dir.rglob("SKILL.md") if p.parent.parent != skills_dir)
    return names, descriptions, nested


# --- identity ------------------------------------------------------------------------------


@dataclass
class Identity:
    name: str
    description: str
    version: str
    author: str | None
    repository: str | None
    license: str | None


def resolve_identity(root: Path, args: argparse.Namespace) -> Identity:
    pkg = load_json(root / "package.json") or {}
    claude = load_json(root / ".claude-plugin" / "plugin.json") or {}
    codex = load_json(root / ".codex-plugin" / "plugin.json") or {}
    sources = (pkg, claude, codex)

    def first(key: str) -> str | None:
        for source in sources:
            value = source.get(key)
            if isinstance(value, str) and value:
                return value
        return None

    def author_name() -> str | None:
        for source in sources:
            value = source.get("author")
            if isinstance(value, str) and value:
                return value
            if isinstance(value, dict) and value.get("name"):
                return value["name"]
        return None

    def repository() -> str | None:
        value = pkg.get("repository")
        if isinstance(value, dict):
            value = value.get("url")
        if isinstance(value, str) and value:
            return value.removeprefix("git+")
        return first("repository")

    name = getattr(args, "name", None) or first("name")
    if not name:
        raise UsageError("first sync needs --name (kebab-case package name)")
    if not NAME_RE.match(name):
        raise UsageError(f"package name {name!r} must be kebab-case")
    description = getattr(args, "description", None) or first("description")
    if not description:
        raise UsageError("first sync needs --description (one sentence: what the package is for)")
    version = getattr(args, "version", None) or first("version") or "0.1.0"
    if not SEMVER_RE.match(version):
        raise UsageError(f"version {version!r} is not semantic (X.Y.Z)")
    return Identity(
        name=name,
        description=description,
        version=version,
        author=getattr(args, "author", None) or author_name(),
        repository=getattr(args, "repository", None) or repository(),
        license=getattr(args, "license", None) or first("license"),
    )


# --- planning ------------------------------------------------------------------------------


def plan_json(plan: Plan, path: Path, data: dict) -> None:
    current = load_json(path)
    if current != data:
        plan.writes[path] = dump_json(data)


def plan_managed(plan: Plan, root: Path, path: Path, text: str) -> None:
    """A file this script owns outright. Refuse to replace one it did not write."""
    if path.is_file():
        current = path.read_text(encoding="utf-8")
        if current == text:
            return
        if MARKER not in current:
            plan.conflicts.append(f"{path.relative_to(root)} exists and was not written by host_packaging.py")
            return
    plan.writes[path] = text


def plan_claude(plan: Plan, root: Path, ident: Identity, skills: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Claude Code manifests. Returns the Claude command names, agent names and Claude-only components."""
    folder = root / ".claude-plugin"
    plugin_path, market_path = folder / "plugin.json", folder / "marketplace.json"
    plugin, market = load_json(plugin_path), load_json(market_path)
    shared = plugin is None and market is not None and any(
        isinstance(e, dict) and e.get("strict") is False for e in market.get("plugins", [])
    )
    commands: list[str] = []
    agents: list[str] = []
    claude_only: list[str] = []

    if shared:
        # A marketplace whose entries are the manifests: one repository version for every entry.
        market = json.loads(json.dumps(market))
        listed: set[str] = set()
        for entry in market.get("plugins", []):
            entry["version"] = ident.version
            listed.update(p.removeprefix("./skills/").rstrip("/") for p in entry.get("skills", []))
            commands += [Path(p).stem for p in entry.get("commands", [])]
            agents += [Path(p).stem for p in entry.get("agents", [])]
            for key in ("hooks", "mcpServers", "outputStyles", "lspServers"):
                if entry.get(key):
                    claude_only.append(f"{entry.get('name')}: {key}")
        for name in skills:
            if name not in listed:
                plan.missing.append(f"skills/{name} is not listed in any .claude-plugin/marketplace.json entry")
        plan_json(plan, market_path, market)
        return sorted(set(commands)), sorted(set(agents)), claude_only

    plugin = dict(plugin or {})
    plugin["name"] = ident.name
    plugin["version"] = ident.version
    plugin["description"] = ident.description
    if ident.author and "author" not in plugin:
        plugin["author"] = {"name": ident.author}
    if ident.repository and "repository" not in plugin:
        plugin["repository"] = ident.repository
    if ident.license and "license" not in plugin:
        plugin["license"] = ident.license
    plan_json(plan, plugin_path, plugin)

    market = json.loads(json.dumps(market)) if market else {
        "name": ident.name,
        "owner": {"name": ident.author or ident.name},
        "plugins": [],
    }
    market.setdefault("description", ident.description)
    entries = market.setdefault("plugins", [])
    entry = next((e for e in entries if isinstance(e, dict) and e.get("name") == ident.name), None)
    if entry is None:
        entry = {"name": ident.name, "source": "./"}
        entries.append(entry)
    entry["description"] = ident.description
    entry["version"] = ident.version
    plan_json(plan, market_path, market)

    commands = sorted(p.stem for p in (root / "commands").glob("*.md"))
    agents = sorted(p.stem for p in (root / "agents").glob("*.md"))
    for rel in ("hooks/hooks.json", ".mcp.json", ".lsp.json", "output-styles"):
        if (root / rel).exists():
            claude_only.append(rel)
    return commands, agents, claude_only


def wrapper_text(name: str, description: str) -> str:
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {json.dumps(description, ensure_ascii=False)}\n"
        "---\n\n"
        f"# {name} {WRAPPER_MARKER}\n\n"
        f"This is a thin Codex entry point. The skill itself lives in `skills/{name}/SKILL.md` at the root of this "
        f"plugin, three directories above this file's folder (`../../../skills/{name}/SKILL.md`).\n\n"
        "1. Read that canonical `SKILL.md` in full before doing anything else.\n"
        "2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other "
        f"skills) against `skills/{name}/`, not against this wrapper's folder.\n"
        "3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the "
        "description above.\n"
    )


def plan_codex(plan: Plan, root: Path, ident: Identity, skills: list[str], descriptions: dict[str, str],
               nested: list[Path]) -> None:
    wrappers_dir = root / ".codex-plugin" / "skills"
    use_wrappers = bool(nested)
    manifest = dict(load_json(root / ".codex-plugin" / "plugin.json") or {})
    manifest["name"] = ident.name
    manifest["version"] = ident.version
    manifest["description"] = ident.description
    if ident.author and "author" not in manifest:
        manifest["author"] = {"name": ident.author}
    if ident.repository and "repository" not in manifest:
        manifest["repository"] = ident.repository
    if ident.license and "license" not in manifest:
        manifest["license"] = ident.license
    manifest["skills"] = "./.codex-plugin/skills/" if use_wrappers else "./skills/"
    if "interface" not in manifest:
        interface = {
            "displayName": " ".join(part.capitalize() for part in ident.name.split("-")),
            "shortDescription": ident.description,
            "category": "Developer Tools",
        }
        if ident.author:
            interface["developerName"] = ident.author
        manifest["interface"] = interface
    plan_json(plan, root / ".codex-plugin" / "plugin.json", manifest)

    market_path = root / ".agents" / "plugins" / "marketplace.json"
    market = json.loads(json.dumps(load_json(market_path) or {
        "name": ident.name,
        "interface": {"displayName": manifest["interface"].get("displayName", ident.name)},
        "plugins": [],
    }))
    entries = market.setdefault("plugins", [])
    if not any(isinstance(e, dict) and e.get("name") == ident.name for e in entries):
        entries.append({
            "name": ident.name,
            "source": {"source": "local", "path": "./"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Developer Tools",
        })
    plan_json(plan, market_path, market)

    wanted = set(skills) if use_wrappers else set()
    for name in sorted(wanted):
        path = wrappers_dir / name / "SKILL.md"
        text = wrapper_text(name, descriptions[name])
        if path.is_file() and path.read_text(encoding="utf-8") != text and WRAPPER_MARKER not in path.read_text(encoding="utf-8"):
            plan.conflicts.append(f"{path.relative_to(root)} exists and is not a Codex entry point written by this script")
        elif not path.is_file() or path.read_text(encoding="utf-8") != text:
            plan.writes[path] = text
    if wrappers_dir.is_dir():
        for folder in sorted(p for p in wrappers_dir.iterdir() if p.is_dir() and p.name not in wanted):
            wrapper = folder / "SKILL.md"
            if wrapper.is_file() and WRAPPER_MARKER in wrapper.read_text(encoding="utf-8"):
                plan.deletes.append(folder)
            else:
                plan.conflicts.append(f"{folder.relative_to(root)} is not a Codex entry point written by this script")
    if use_wrappers:
        shown = ", ".join(str(p.relative_to(root)) for p in nested[:3])
        plan.notes.append(f"Codex lists skills through .codex-plugin/skills/ because SKILL.md files are nested inside skills ({shown})")


def plan_opencode_and_pi(plan: Plan, root: Path, ident: Identity, skills: list[str]) -> None:
    plugin_rel = f".opencode/plugins/{ident.name}.js"
    plugin_text = (ASSETS / "plugin.js").read_text(encoding="utf-8").replace("__PLUGIN_ID__", json.dumps(ident.name))
    plan_managed(plan, root, root / plugin_rel, plugin_text)
    plan_managed(plan, root, root / ".opencode/lib/components.js", (ASSETS / "components.js").read_text(encoding="utf-8"))
    index_text = (
        f"// {MARKER} Rerun its `sync` command instead of editing this file.\n"
        "// Directory-form entry point for OpenCode: a config entry that names this directory loads it.\n"
        f'export {{ default }} from "./{plugin_rel}";\n'
    )
    plan_managed(plan, root, root / "index.js", index_text)
    plugins_dir = root / ".opencode" / "plugins"
    if plugins_dir.is_dir():
        for stale in sorted(plugins_dir.glob("*.js")):
            if stale.name != f"{ident.name}.js" and MARKER in stale.read_text(encoding="utf-8"):
                plan.deletes.append(stale)

    pkg = dict(load_json(root / "package.json") or {})
    if pkg.get("type") not in (None, "module"):
        plan.conflicts.append(f"package.json type is {pkg['type']!r}; the OpenCode plugin is an ES module (type: module)")
    main = pkg.get("main")
    if main and main.removeprefix("./") != plugin_rel:
        target = root / main
        if not (target.is_file() and MARKER in target.read_text(encoding="utf-8")):
            plan.conflicts.append(f"package.json main already points at {main}, which this script did not write")
    pkg["name"] = ident.name
    pkg["version"] = ident.version
    pkg.setdefault("private", True)
    pkg["description"] = ident.description
    if ident.license and "license" not in pkg:
        pkg["license"] = ident.license
    if ident.author and "author" not in pkg:
        pkg["author"] = ident.author
    if ident.repository and "repository" not in pkg:
        pkg["repository"] = {"type": "git", "url": f"git+{ident.repository}" if ident.repository.startswith("https://") else ident.repository}
    pkg["type"] = "module"
    pkg["main"] = f"./{plugin_rel}"
    files = list(pkg.get("files", []))
    # sync always writes the Claude and Codex manifests, so list them unconditionally (idempotent).
    needed = ["skills/", ".opencode/", "index.js", ".claude-plugin/", ".codex-plugin/", ".agents/"]
    if (root / ".pi").is_dir():
        needed.append(".pi/")
    needed += [name for name in ("README.md", "CHANGELOG.md", "LICENSE") if (root / name).exists()]
    for entry in needed:
        if entry not in files:
            files.append(entry)
    pkg["files"] = files
    pi = dict(pkg.get("pi", {}))
    pi["skills"] = [f"./skills/{name}" for name in skills]
    if (root / ".pi" / "prompts").is_dir():
        pi["prompts"] = ["./.pi/prompts"]
    else:
        pi.pop("prompts", None)
    pkg["pi"] = pi
    plan_json(plan, root / "package.json", pkg)


def plan_entry_points(plan: Plan, root: Path, commands: list[str], agents: list[str], claude_only: list[str]) -> None:
    """Agents, commands and prompts are written per host by hand; only their presence is enforced."""
    for name in commands:
        for rel in (f".opencode/commands/{name}.md", f".pi/prompts/{name}.md"):
            if not (root / rel).is_file():
                plan.missing.append(f"{rel} (counterpart of the Claude command /{name})")
    for name in agents:
        rel = f".opencode/agents/{name}.md"
        if not (root / rel).is_file():
            plan.missing.append(f"{rel} (counterpart of the Claude agent {name})")
    for folder in (".opencode/commands", ".opencode/agents", ".pi/prompts"):
        for path in sorted((root / folder).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(root)
            if "CLAUDE_PLUGIN_ROOT" in text:
                plan.missing.append(f"{rel} uses ${{CLAUDE_PLUGIN_ROOT}}, which only Claude Code expands; load the skill by name")
            if folder == ".pi/prompts" and not (frontmatter(path) or {}).get("description"):
                plan.missing.append(f"{rel} needs a description in its frontmatter (Pi lists prompts by it)")
    if commands or agents:
        plan.notes.append(
            f"Codex plugins carry skills only: {len(commands)} command(s) and {len(agents)} agent(s) have no Codex entry point; their skills still load"
        )
    if agents:
        plan.notes.append("Pi has no subagents: Claude agents have no Pi counterpart; Pi prompts must say how they run without one")
    for item in claude_only:
        plan.notes.append(f"Claude Code only, no counterpart written for other hosts: {item}")


def build_plan(root: Path, args: argparse.Namespace) -> Plan:
    plan = Plan()
    skills, descriptions, nested = skill_tree(root)
    ident = resolve_identity(root, args)
    commands, agents, claude_only = plan_claude(plan, root, ident, skills)
    plan_codex(plan, root, ident, skills, descriptions, nested)
    plan_opencode_and_pi(plan, root, ident, skills)
    plan_entry_points(plan, root, commands, agents, claude_only)
    return plan


# --- commands ------------------------------------------------------------------------------


def rel(root: Path, path: Path) -> str:
    return str(path.relative_to(root))


def cmd_sync(root: Path, args: argparse.Namespace) -> int:
    plan = build_plan(root, args)
    if plan.conflicts:
        for item in plan.conflicts:
            print(f"conflict: {item}")
        print("nothing written: resolve the conflicts above, then rerun sync")
        return 1
    for path, text in sorted(plan.writes.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote: {rel(root, path)}")
    for path in plan.deletes:
        shutil.rmtree(path) if path.is_dir() else path.unlink()
        print(f"removed: {rel(root, path)}")
    if not plan.writes and not plan.deletes:
        print("packaging already up to date")
    for item in plan.notes:
        print(f"note: {item}")
    for item in plan.missing:
        print(f"todo: {item}")
    return 0


def cmd_check(root: Path, args: argparse.Namespace) -> int:
    plan = build_plan(root, args)
    problems = (
        [f"conflict: {item}" for item in plan.conflicts]
        + [f"out of date: {rel(root, path)}" for path in sorted(plan.writes)]
        + [f"stale: {rel(root, path)}" for path in plan.deletes]
        + [f"missing: {item}" for item in plan.missing]
    )
    for item in problems:
        print(item)
    for item in plan.notes:
        print(f"note: {item}")
    if problems:
        print(f"{len(problems)} problem(s); run `host_packaging.py sync` and write the missing entry points")
        return 1
    print("ok: Claude Code, Codex, OpenCode and Pi packaging is in sync with skills/")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sync = sub.add_parser("sync", help="create or update the packaging for every host")
    check = sub.add_parser("check", help="report drift without writing")
    for p in (sync, check):
        p.add_argument("--root", type=Path, default=Path.cwd(), help="repository root (default: current directory)")
    sync.add_argument("--name", help="package name, kebab-case (required on the first sync)")
    sync.add_argument("--description", help="one sentence: what the package is for (required on the first sync)")
    sync.add_argument("--version", help="release version to set everywhere (default: the current one, else 0.1.0)")
    sync.add_argument("--author")
    sync.add_argument("--repository", help="https URL of the repository")
    sync.add_argument("--license", help="SPDX identifier, for example MIT")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        return cmd_sync(root, args) if args.command == "sync" else cmd_check(root, args)
    except UsageError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
