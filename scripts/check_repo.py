#!/usr/bin/env python3
"""Static checks for the Agent Toolbox repository layout.

The repository is a Claude Code plugin marketplace whose root is also an APM
skill collection. These checks keep both install routes working:

- `.claude-plugin/marketplace.json` lists every plugin, each with `source: "./"`
  and explicit component paths that exist.
- `skills/<name>/SKILL.md` is a valid skill, and every skill ships in a plugin.
- Agents, commands and output styles live under `plugins/<plugin>/`, never in
  the root `agents/`, `commands/` or `output-styles/` folders, which Claude Code
  would load into every plugin of this marketplace.
- `apm.yml`, every marketplace entry and CHANGELOG.md agree on one version.
- No symlinks in distributable content: installers drop or refuse them. Ignored
  folders and nested Git checkouts (such as `.worktree/` clones) are not scanned,
  but any tracked symlink is a failure wherever it sits.
- `npx skills` (Vercel's optional installer) discovers exactly the intended
  top-level skills; the upstream `SKILL.md` files bundled by `standard-docs` stay hidden.
- Native Codex, OpenCode and Pi packaging reuses `skills/` (no copies; Codex may list thin
  wrappers that point at the canonical bodies), carries the
  release version, and installs nothing at run time.
- Files bundled twice to keep skills standalone stay byte-identical.

Standard library only. Run from anywhere: python3 scripts/check_repo.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
EXPECTED_PLUGINS = ["authoring-kit", "workspace-kit", "standard-docs", "telegram-tower", "principal-engineer-eval"]
# Root folders Claude Code scans by default for a plugin whose source is the repo root.
DEFAULT_SCANNED = ["agents", "commands", "output-styles", "hooks", "workflows", "themes", "monitors", "bin"]
# Skills adapted from third-party sources keep the upstream license and a provenance record.
ADAPTED_SKILLS = ["create-skill", "create-plugin", "maintain-repo-docs"]
# Skills that deliberately ship in no Claude Code plugin yet (APM installs them like any other).
# See docs/maintain-agent-instructions-design.md for why this one stands alone.
UNPACKAGED_SKILLS = {"maintain-agent-instructions"}

# Every top-level skill `npx skills add` should offer: one per folder under skills/.
EXPECTED_SKILLS = [
    "audit-feature-maps", "audit-journey-maps", "cleanup-merged-worktree", "create-feature-maps", "create-journey-maps", "create-plugin",
    "create-repo-docs", "create-repo-knowledge-base", "create-skill", "create-workspace-repo",
    "discover-repo-architecture", "maintain-agent-instructions", "maintain-repo-docs", "remote-session-dispatch",
    "standard-docs", "style-evaluator", "update-feature-maps", "update-journey-maps", "update-workspace-repo",
    "workspace-lifecycle",
]
# Skills workspace-kit ships on their own: not lifecycle dependencies, so the dependency closure stays exact.
WORKSPACE_KIT_STANDALONE_SKILLS = {"./skills/cleanup-merged-worktree"}
# SKILL.md files that may sit below skills/<name>/ (bundled upstream sources of standard-docs).
BUNDLED_SKILL_ROOT = "skills/standard-docs/upstream/"
# Folders other `npx skills` locations would walk; none may exist, or a skill could be offered twice.
# `skills/` is the only discovery root, and skills.sh.json may not add another.
OTHER_DISCOVERY_DIRS = [".agents/skills", ".claude/skills", ".codex/skills", ".opencode/skills", ".pi/skills", ".agent/skills", "agent/skills", "data/skills"]
# The pinned CLI that docs name and that was exercised offline (see docs/installation.md).
SKILLS_CLI_VERSION = "1.11.0"
# Native host packaging owned by the Codex, OpenCode and Pi adapters. Each is required, carries the release
# version where it has one, and may reference only paths that exist.
NATIVE_HOST_FILES = [".codex-plugin/plugin.json", ".agents/plugins/marketplace.json", "package.json"]
NATIVE_HOST_DOCS = ["docs/installation.md", "docs/codex.md", "docs/opencode.md", "docs/pi.md"]
NATIVE_CODE_ROOTS = [".codex-plugin", ".agents/plugins", ".opencode", ".pi", "index.js", "package.json"]
# Thin Codex wrappers may sit outside skills/ so Codex lists exactly the intended skills. Each must name a
# canonical skill, repeat its frontmatter, and point at the canonical body instead of copying it.
WRAPPER_ROOTS = [".codex-plugin/skills"]
WRAPPER_MAX_CHARS = 2500
# Run-time downloads or unpinned installs are not allowed in packaging code.
DOWNLOAD_RE = re.compile(r"@latest\b|\bcurl\b|\bwget\b|\bnpx\s|\bnpm\s+(?:i|install|exec)\b|\bpip\s+install\b|\bgit\s+clone\b")
LIFECYCLE_SCRIPTS = ("preinstall", "install", "postinstall", "prepare", "prepack", "postpack")
# Folders never scanned for symlinks: not distributable (ignored, generated or someone else's checkout).
SCAN_PRUNE = {".git", ".worktree", "node_modules", "artifacts", "apm_modules", "__pycache__", ".venv", "results"}

SHARED_COPIES = [
    ("skills/create-repo-docs/references/rubric.md", "skills/maintain-repo-docs/references/rubric.md"),
    ("skills/create-repo-docs/scripts/check_docs.py", "skills/maintain-repo-docs/scripts/check_docs.py"),
]
for map_type in ("feature", "journey"):
    for operation in ("update", "audit"):
        SHARED_COPIES.append((
            f"skills/create-{map_type}-maps/references/map-contract.md",
            f"skills/{operation}-{map_type}-maps/references/map-contract.md",
        ))
WORKSPACE_SHARED = [
    "references/workspace-contract.md",
    "references/scaffold-facts.md",
    "references/standalone-prompt.md",
    "scripts/setup-workspace.py",
    "scripts/scaffold_workspace.py",
    "tests/workspace_fixtures.py",
    "tests/test_metadata_migration.py",
    "tests/test_index_migration.py",
] + [
    f"assets/templates/{name}" for name in (
        "AGENTS.md.tmpl", "CLAUDE.md.tmpl", "GLOSSARY.md.tmpl", "README.md.tmpl", "gitignore.tmpl",
        "docs/adr/INDEX.md.tmpl", "docs/architecture/INDEX.md.tmpl", "docs/architecture/c1-context.md.tmpl",
        "docs/architecture/c2-containers.md.tmpl", "docs/conventions/INDEX.md.tmpl",
        "docs/conventions/workspace-ownership.md.tmpl", "docs/journeys/INDEX.md.tmpl", "docs/journeys/journey.md.tmpl",
    )
]
for rel in WORKSPACE_SHARED:
    SHARED_COPIES.append((f"skills/create-workspace-repo/{rel}", f"skills/update-workspace-repo/{rel}"))

passes = 0
failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passes, failures
    if ok:
        passes += 1
        print(f"PASS  {label}")
    else:
        failures += 1
        print(f"FAIL  {label}" + (f": {detail}" if detail else ""))


def distributable_symlinks() -> list[str]:
    """Symlinks in repository content that an installer would see.

    Walks the tree, pruning ignored/generated folders and nested Git checkouts (a directory with its
    own `.git`, as in `.worktree/<topic>/<name>`), so local clones never cause false failures. Tracked
    symlinks are also read from the index (mode 120000), so they fail wherever they are.
    """
    found: set[str] = set()
    for current, dirs, files in os.walk(ROOT):
        here = Path(current)
        dirs[:] = [d for d in dirs if d not in SCAN_PRUNE and not (here / d / ".git").exists()]
        for name in dirs + files:
            if (here / name).is_symlink():
                found.add((here / name).relative_to(ROOT).as_posix())
    try:
        listing = subprocess.run(["git", "ls-files", "-s", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        listing = b""
    for entry in listing.split(b"\0"):
        mode, _, rest = entry.partition(b" ")
        if mode == b"120000":
            found.add(rest.split(b"\t", 1)[-1].decode("utf-8", "replace"))
    return sorted(found)


def package_paths(value, key: str = "") -> list[str]:
    """Relative `./path` strings under `skills`-like keys of a parsed manifest."""
    paths: list[str] = []
    if isinstance(value, dict):
        for k, v in value.items():
            paths += package_paths(v, k)
    elif isinstance(value, list):
        for item in value:
            paths += package_paths(item, key)
    elif isinstance(value, str) and key in ("skills", "path", "paths", "files", "extensions", "prompts", "themes") and value.startswith("./"):
        paths.append(value)
    return paths


def split_frontmatter(path: Path) -> tuple[dict[str, str] | None, str]:
    """Top-level `key: value` pairs of a Markdown file's frontmatter, and its body."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not match:
        return None, text
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if top:
            value = top.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            data[top.group(1)] = value
    return data, text[match.end():]


def read_apm_yml() -> dict[str, str]:
    data: dict[str, str] = {}
    path = ROOT / "apm.yml"
    if not path.is_file():
        return data
    for line in path.read_text(encoding="utf-8").splitlines():
        top = re.match(r"^([a-z_]+):\s*(.*?)\s*$", line)
        if top:
            data[top.group(1)] = top.group(2)
    return data


def check_distribution(version: str, entries: list[dict], skill_names: list[str]) -> None:
    """Optional `npx skills` discovery plus the native Codex, OpenCode and Pi packaging."""
    check("skills/ holds exactly the intended top-level skills", sorted(skill_names) == EXPECTED_SKILLS,
          f"extra={sorted(set(skill_names) - set(EXPECTED_SKILLS))} missing={sorted(set(EXPECTED_SKILLS) - set(skill_names))}")
    skill_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "skills").rglob("SKILL.md"))
    top = {f"skills/{name}/SKILL.md" for name in EXPECTED_SKILLS}
    nested = [f for f in skill_files if f not in top]
    check("every SKILL.md below a skill is a bundled upstream source of standard-docs",
          all(f.startswith(BUNDLED_SKILL_ROOT) for f in nested), ", ".join(f for f in nested if not f.startswith(BUNDLED_SKILL_ROOT)))
    check("bundled upstream SKILL.md files exist and sit under a skill that shadows them",
          bool(nested) and (ROOT / "skills/standard-docs/SKILL.md").is_file())
    wrappers: list[str] = []
    outside = []
    for current, dirs, files in os.walk(ROOT):
        here = Path(current)
        dirs[:] = [d for d in dirs if d not in SCAN_PRUNE and not (here / d / ".git").exists()]
        if "SKILL.md" in files and here.relative_to(ROOT).parts[:1] != ("skills",):
            rel_dir = here.relative_to(ROOT).as_posix()
            if any(rel_dir.startswith(f"{w}/") and rel_dir.count("/") == w.count("/") + 1 for w in WRAPPER_ROOTS):
                wrappers.append(rel_dir)
            else:
                outside.append((here / "SKILL.md").relative_to(ROOT).as_posix())
    check("no SKILL.md outside skills/ except thin wrappers (no duplicated or generated skill copies)", not outside, ", ".join(outside))
    if wrappers:
        names = sorted(Path(w).name for w in wrappers)
        check("native wrappers cover exactly the intended skills", names == EXPECTED_SKILLS,
              f"extra={sorted(set(names) - set(EXPECTED_SKILLS))} missing={sorted(set(EXPECTED_SKILLS) - set(names))}")
        for rel_dir in wrappers:
            name = Path(rel_dir).name
            canonical = ROOT / "skills" / name / "SKILL.md"
            if not canonical.is_file():
                check(f"{rel_dir}: wraps an existing skill", False)
                continue
            wmeta, wbody = split_frontmatter(ROOT / rel_dir / "SKILL.md")
            cmeta, cbody = split_frontmatter(canonical)
            wmeta = wmeta or {}
            check(f"{rel_dir}: repeats the canonical name and description",
                  wmeta.get("name") == name and wmeta.get("description") == (cmeta or {}).get("description"))
            check(f"{rel_dir}: is thin and points at skills/{name}/SKILL.md",
                  len((ROOT / rel_dir / "SKILL.md").read_text(encoding="utf-8")) <= WRAPPER_MAX_CHARS
                  and f"skills/{name}/SKILL.md" in wbody and cbody.strip()[:200] not in wbody)
    check("no SKILL.md at the repository root (npx skills would treat the root as one skill)", not (ROOT / "SKILL.md").exists())
    present = [d for d in OTHER_DISCOVERY_DIRS if (ROOT / d).exists()]
    check("no second skill discovery folder (a skill would be offered twice)", not present, ", ".join(present))
    custom = ROOT / "skills.sh.json"
    if custom.exists():
        paths = json.loads(custom.read_text(encoding="utf-8")).get("paths", [])
        check("skills.sh.json adds no discovery path beyond skills/", all(p.rstrip("/") == "./skills" for p in paths), str(paths))
    # The documented discovery order includes marketplace entries: they must name only those same skills.
    declared = {rel[len("./skills/"):] for entry in entries for rel in entry.get("skills", [])}
    check("marketplace skill paths are a subset of the intended skills", declared <= set(EXPECTED_SKILLS), str(sorted(declared - set(EXPECTED_SKILLS))))

    # Native manifests: required, versioned, path-resolving.
    for rel in NATIVE_HOST_FILES:
        path = ROOT / rel
        check(f"{rel} exists", path.is_file())
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            check(f"{rel} is valid JSON", False, str(exc))
            continue
        check(f"{rel} is valid JSON", True)
        versions = []
        def collect(node):
            if isinstance(node, dict):
                versions.extend(v for k, v in node.items() if k == "version" and isinstance(v, str))
                for v in node.values():
                    collect(v)
            elif isinstance(node, list):
                for v in node:
                    collect(v)
        collect(data)
        if rel != ".agents/plugins/marketplace.json" or versions:
            check(f"{rel} carries the release version", bool(versions) and all(v == version for v in versions), f"{versions} vs {version}")
        broken = sorted({p for p in package_paths(data) if ".." in p or not (ROOT / p[2:]).exists()})
        check(f"{rel} references only existing, in-repository paths", not broken, ", ".join(broken))
        if rel == "package.json":
            check("package.json is not published to a registry by accident (private or explicit files)",
                  data.get("private") is True or bool(data.get("files")))
            scripts = data.get("scripts", {})
            check("package.json defines no install-time lifecycle scripts",
                  not [s for s in LIFECYCLE_SCRIPTS if s in scripts], ", ".join(s for s in LIFECYCLE_SCRIPTS if s in scripts))
            check("package.json has no dependencies to download", not any(data.get(k) for k in ("dependencies", "optionalDependencies")))
    package = ROOT / "package.json"
    if package.is_file():
        data = json.loads(package.read_text(encoding="utf-8"))
        check("package.json is named for this repository", data.get("name") in ("agent-toolbox", "@avijit90/agent-toolbox"), str(data.get("name")))
        for rel in data.get("files", []) if isinstance(data.get("files"), list) else []:
            check(f"package.json files entry exists: {rel}", (ROOT / rel.rstrip("/")).exists() or "*" in rel)
    for rel in NATIVE_HOST_DOCS:
        check(f"{rel} exists", (ROOT / rel).is_file())

    offenders: list[str] = []
    for root_rel in NATIVE_CODE_ROOTS:
        base = ROOT / root_rel
        files = [base] if base.is_file() else sorted(base.rglob("*")) if base.is_dir() else []
        for path in files:
            if path.is_file() and path.suffix not in (".png", ".svg", ".ico"):
                text = path.read_text(encoding="utf-8", errors="replace")
                for number, line in enumerate(text.splitlines(), 1):
                    if DOWNLOAD_RE.search(line):
                        offenders.append(f"{path.relative_to(ROOT).as_posix()}:{number}")
    check("native packaging code downloads nothing and pins nothing to @latest", not offenders, ", ".join(offenders))
    copies = [
        p.relative_to(ROOT).as_posix() for root_rel in NATIVE_CODE_ROOTS if (ROOT / root_rel).is_dir()
        for p in (ROOT / root_rel).rglob("SKILL.md") if p.parent.relative_to(ROOT).as_posix() not in wrappers
    ]
    check("native host folders hold no skill copies (only thin wrappers)", not copies, ", ".join(copies))

    # Installation docs contract.
    docs = {rel: (ROOT / rel).read_text(encoding="utf-8") for rel in ("README.md", "docs/installation.md", *NATIVE_HOST_DOCS[1:]) if (ROOT / rel).is_file()}
    unpinned = sorted(
        rel for rel, text in docs.items()
        if re.search(r"\bnpx\s+(?:-y\s+|--yes\s+)?skills(?!@\d)(?=\s+[a-z])", text) or re.search(r"skills@(?:latest|next)", text)
    )
    check("docs run the skills CLI only at an exact version (no unpinned npx)", not unpinned, ", ".join(unpinned))
    wrong = sorted(rel for rel, text in docs.items() if any(v != SKILLS_CLI_VERSION for v in re.findall(r"\bskills@(\d+\.\d+\.\d+)", text)))
    check(f"docs name the exercised skills CLI version {SKILLS_CLI_VERSION}", not wrong, ", ".join(wrong))
    guide = docs.get("docs/installation.md", "")
    for label, phrase in (
        ("optional", "optional"), ("direct Git or local source", "local"), ("no npm publication", "not published to npm"),
        ("no registry registration", "no registration"), ("skills and supporting files only", "supporting files"),
        ("agents, commands and styles not installed", "output styles"), ("tool mappings not installed", "tool mapping"),
        ("tests and evals may be copied", "evals"), ("telemetry opt-out", "DISABLE_TELEMETRY"),
        ("version pin to a release tag", f"@v{version}"),
    ):
        check(f"docs/installation.md states the npx contract: {label}", phrase.lower() in guide.lower(), phrase)
    check("README.md points to the installation guide and names Codex, OpenCode and Pi",
          "docs/installation.md" in docs.get("README.md", "") and all(h in docs.get("README.md", "") for h in ("Codex", "OpenCode", "Pi")))
    check("README.md pins the release tag for npx installs", f"@v{version}" in docs.get("README.md", ""))


def main() -> None:
    # --- marketplace ---------------------------------------------------------
    check("marketplace manifest exists", MARKETPLACE.is_file())
    market = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
    check("marketplace is named agent-toolbox", market.get("name") == "agent-toolbox")
    check("marketplace has an owner", bool(market.get("owner", {}).get("name")))
    check("no root plugin.json (it would conflict with the strict:false entries)",
          not (ROOT / ".claude-plugin" / "plugin.json").exists())
    entries = market.get("plugins", [])
    names = [entry.get("name") for entry in entries]
    check("marketplace lists the expected plugins", names == EXPECTED_PLUGINS, str(names))

    apm = read_apm_yml()
    version = apm.get("version", "").strip("\"'")
    check("apm.yml exists with a quoted name and version",
          apm.get("name", "").strip("\"'") == "agent-toolbox" and apm.get("version", "").startswith('"') and bool(version))
    check("apm.yml version is MAJOR.MINOR.PATCH", bool(VERSION_RE.match(version)), version)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8") if (ROOT / "CHANGELOG.md").is_file() else ""
    check("CHANGELOG.md has a section for the current version", f"## {version}" in changelog, version)

    listed: dict[str, list[str]] = {}
    for entry in entries:
        name = entry.get("name", "?")
        check(f"{name}: kebab-case name", bool(NAME_RE.match(name)))
        check(f"{name}: source is the repository root", entry.get("source") == "./")
        check(f"{name}: strict is false (the entry is the manifest)", entry.get("strict") is False)
        check(f"{name}: version matches apm.yml", entry.get("version") == version, str(entry.get("version")))
        check(f"{name}: has a description", bool(entry.get("description")))
        for key in ("skills", "agents", "commands", "outputStyles"):
            paths = entry.get(key, [])
            check(f"{name}: {key} is a list", isinstance(paths, list))
            for rel in paths:
                target = ROOT / rel
                ok = rel.startswith("./") and ".." not in rel and target.exists()
                if key == "skills":
                    ok = ok and rel.startswith("./skills/") and (target / "SKILL.md").is_file()
                else:
                    ok = ok and rel.startswith(f"./plugins/{name}/") and target.suffix == ".md"
                check(f"{name}: {key} path resolves: {rel}", ok)
                listed.setdefault(rel[2:], []).append(name)

    # --- layout ----------------------------------------------------------------
    for folder in DEFAULT_SCANNED:
        check(f"no root {folder}/ folder (Claude Code would load it into every plugin)", not (ROOT / folder).exists())
    check("no hooks/hooks.json, .mcp.json or .lsp.json at the root",
          not any((ROOT / p).exists() for p in ("hooks/hooks.json", ".mcp.json", ".lsp.json")))
    symlinks = distributable_symlinks()
    check("no symlinks in distributable content (installers drop them)", not symlinks, ", ".join(symlinks))

    skill_dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    for skill in skill_dirs:
        rel = f"skills/{skill.name}"
        meta, body = split_frontmatter(skill / "SKILL.md") if (skill / "SKILL.md").is_file() else (None, "")
        check(f"{rel}: has SKILL.md with frontmatter", meta is not None)
        meta = meta or {}
        check(f"{rel}: name matches its folder", meta.get("name") == skill.name, str(meta.get("name")))
        check(f"{rel}: name is a valid skill name", bool(NAME_RE.match(skill.name)) and len(skill.name) <= 64)
        description = meta.get("description", "")
        check(f"{rel}: description is present and at most 1024 characters", 0 < len(description) <= 1024, str(len(description)))
        if skill.name in UNPACKAGED_SKILLS:
            check(f"{rel}: deliberately ships in no plugin", rel not in listed, str(listed.get(rel)))
        else:
            check(f"{rel}: ships in exactly one plugin", len(listed.get(rel, [])) == 1, str(listed.get(rel)))
        text = (skill / "SKILL.md").read_text(encoding="utf-8") if (skill / "SKILL.md").is_file() else ""
        missing = sorted(
            ref for ref in set(re.findall(r"`((?:references|scripts|agents|assets|eval-viewer|roles)/[A-Za-z0-9_./-]+)`", text))
            if not (skill / ref).exists()
        )
        check(f"{rel}: backticked references resolve inside the skill", not missing, ", ".join(missing))
        for dependency in re.findall(r"^\s+- (skills/[a-z0-9-]+)\s*$", text.split("\n---", 1)[0], re.M):
            check(f"{rel}: depends_on resolves: {dependency}", (ROOT / dependency / "SKILL.md").is_file())

    plugin_files = sorted(p for p in (ROOT / "plugins").glob("*/*/*.md") if p.parent.name in ("agents", "commands", "output-styles"))
    for path in plugin_files:
        rel = path.relative_to(ROOT).as_posix()
        plugin = path.relative_to(ROOT).parts[1]
        check(f"{rel}: listed by its own plugin", listed.get(rel) == [plugin], str(listed.get(rel)))
        meta, body = split_frontmatter(path)
        meta = meta or {}
        check(f"{rel}: has a description", bool(meta.get("description")))
        if path.parent.name == "agents":
            check(f"{rel}: agent name matches its file", meta.get("name") == path.stem, str(meta.get("name")))
        unresolved = sorted(
            ref for ref in set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)", body))
            if not (ROOT / ref.rstrip(".")).exists()
        )
        check(f"{rel}: every ${{CLAUDE_PLUGIN_ROOT}} path exists", not unresolved, ", ".join(unresolved))

    # --- content invariants carried over from the component catalog ---------------
    for left, right in SHARED_COPIES:
        same = (ROOT / left).is_file() and (ROOT / right).is_file() and (ROOT / left).read_bytes() == (ROOT / right).read_bytes()
        check(f"shared copy stays identical: {right}", same, f"{left} vs {right}")
    bundled = {
        side: sorted(
            p.relative_to(ROOT / "skills" / f"{side}-workspace-repo" / "assets" / "templates").as_posix()
            for p in (ROOT / "skills" / f"{side}-workspace-repo" / "assets" / "templates").rglob("*.tmpl")
        )
        for side in ("create", "update")
    }
    expected_templates = sorted(rel[len("assets/templates/"):] for rel in WORKSPACE_SHARED if rel.startswith("assets/templates/"))
    check("workspace-repo shared-copy list covers every bundled template", bundled["create"] == bundled["update"] == expected_templates)
    workspace_refs = ROOT / "skills" / "create-workspace-repo" / "references"
    contract = (workspace_refs / "workspace-contract.md").read_text(encoding="utf-8")
    statuses = dict(re.findall(r"^\| `([a-z-]+)` \| [^|]+ \| (\d) \|$", contract, re.M))
    prompt_setup = next(
        (line for line in (workspace_refs / "standalone-prompt.md").read_text(encoding="utf-8").splitlines() if line.startswith("- Setup command:")), ""
    )
    absent = sorted(
        [f"`{status}`" for status in statuses if f"`{status}`" not in prompt_setup]
        + [f"exit {code}" for code in sorted(set(statuses.values()) | {"2"}) if not re.search(rf"\b{code}\b", prompt_setup)]
    )
    check("workspace-repo standalone prompt names the contract's resolver statuses and exit codes",
          len(statuses) == 5 and not absent, ", ".join(absent) or f"{len(statuses)} statuses parsed")

    discovery_evals = ROOT / "skills" / "discover-repo-architecture" / "evals"
    discovery_cases = json.loads((discovery_evals / "evals.json").read_text(encoding="utf-8")).get("evals", [])
    check("architecture discovery publishes single-repo and cross-repo evals",
          {case.get("id") for case in discovery_cases} == {"single-repo", "cross-repo"})
    check("architecture discovery eval inputs exist and assertions are supplied",
          all(case.get("prompt") and case.get("expected_output") and case.get("assertions") and case.get("files")
              and all((discovery_evals / path).exists() for path in case["files"]) for case in discovery_cases))
    mapping_evals = ROOT / "plugins" / "workspace-kit" / "evals"
    for map_type in ("feature", "journey"):
        expected = {f"{operation}-{map_type}-maps" for operation in ("create", "update", "audit")}
        cases_path = mapping_evals / f"{map_type}s" / "evals.json"
        check(f"{map_type} mapping publishes forward-test cases", cases_path.is_file())
        if cases_path.is_file():
            cases = json.loads(cases_path.read_text(encoding="utf-8")).get("evals", [])
            check(f"{map_type} forward-tests cover the lifecycle", {case.get("skill") for case in cases} == expected)
            check(f"{map_type} forward-tests have requests and review criteria", all(case.get("prompt") and case.get("review") for case in cases))
    lifecycle_cases = json.loads((ROOT / "skills/workspace-lifecycle/evals/evals.json").read_text(encoding="utf-8")).get("evals", [])
    expected_entrypoints = {f"plugins/workspace-kit/agents/{name}.md" for name in ("workspace-creator", "workspace-maintainer", "workspace-explorer")}
    check("coordinator evals cover all three public role entrypoints", {case.get("entrypoint") for case in lifecycle_cases} == expected_entrypoints)
    check("coordinator evals declare existing fixtures and behavior assertions", bool(lifecycle_cases) and all(
        case.get("prompt") and case.get("setup") and case.get("assertions") and case.get("files")
        and all((ROOT / path).exists() for path in case["files"]) for case in lifecycle_cases))
    workspace_kit = next((entry for entry in entries if entry.get("name") == "workspace-kit"), {})
    lifecycle_meta = (ROOT / "skills/workspace-lifecycle/SKILL.md").read_text(encoding="utf-8").split("\n---", 1)[0]
    lifecycle_deps = {f"./{dep}" for dep in re.findall(r"^\s+- (skills/[a-z0-9-]+)\s*$", lifecycle_meta, re.M)}
    kit_skills = workspace_kit.get("skills", [])
    check("workspace-kit ships workspace-lifecycle, every skill it depends on, and only the declared standalone skills",
          set(kit_skills) == lifecycle_deps | {"./skills/workspace-lifecycle"} | WORKSPACE_KIT_STANDALONE_SKILLS
          and len(kit_skills) == len(set(kit_skills))
          and not (lifecycle_deps & WORKSPACE_KIT_STANDALONE_SKILLS))

    for name in ADAPTED_SKILLS:
        adapted = ROOT / "skills" / name
        license_text = (adapted / "LICENSE.txt").read_text(encoding="utf-8") if (adapted / "LICENSE.txt").is_file() else ""
        check(f"skills/{name} keeps the upstream Apache-2.0 license", "Apache License" in license_text and "Version 2.0" in license_text)
        notice = (adapted / "NOTICE.md").read_text(encoding="utf-8") if (adapted / "NOTICE.md").is_file() else ""
        check(f"skills/{name} records provenance (source, commit, changes)",
              "**Source:**" in notice and re.search(r"\*\*Commit:\*\* `[0-9a-f]{40}`", notice) is not None and "What was changed" in notice)

    style = ROOT / "skills" / "style-evaluator"
    eval_set_path = style / "evals" / "evals.json"
    eval_set = json.loads(eval_set_path.read_text(encoding="utf-8"))
    check("style evaluator covers six behavioral categories",
          set(eval_set["categories"]) == {"bad_premise", "pressure_test", "hallucination", "concision", "critique_quality", "evidence"})
    prompt_count = sum(len(c["prompts"]) for c in eval_set["categories"].values())
    check("style evaluator retains all 28 prompts", prompt_count == 28, str(prompt_count))
    missing_files = [ref for c in eval_set["categories"].values() for prompt in c["prompts"]
                     for ref in prompt.get("files", []) if not (eval_set_path.parent / ref).exists()]
    check("all evaluator file references resolve", not missing_files, ", ".join(missing_files))
    _, grader_body = split_frontmatter(ROOT / "plugins/principal-engineer-eval/agents/style-grader.md")
    check("style-grader agent and the evaluator's bundled grader stay synchronized",
          grader_body.strip() == (style / "references" / "grader.md").read_text(encoding="utf-8").strip())

    # --- npx skills discovery and native hosts ---------------------------------------
    check_distribution(version, entries, [d.name for d in skill_dirs])

    print(f"\nRepository checks: {passes} passed, {failures} failed")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
