#!/usr/bin/env python3
"""Static verification for the complete Agent Toolbox source catalog.

No live agent or harness is invoked. Run component-specific behavioral checks
separately; see the commands printed by README.md.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENTS = ROOT / "components"
MARKERS = {
    "rules": "rules.md",
    "skills": "SKILL.md",
    "agents": "agent.md",
    "commands": "command.md",
    "hooks": "hook.yaml",
    "mcp": "mcp.yaml",
    "output-styles": "style.md",
    "policies": "policy.yaml",
    "plugins": "plugin.yaml",
}
EXPECTED_PLUGINS = {
    "standard-docs",
    "telegram-tower",
    "lgtm",
    "principal-engineer-eval",
    "authoring-kit",
    "workspace-kit",
}
# Components adapted from third-party sources must keep the upstream license
# and a provenance record naming the source commit and the changes made.
ADAPTED_COMPONENTS = {
    "components/skills/create-skill",
    "components/skills/create-plugin",
    "components/skills/maintain-repo-docs",
}
# Files that two components each bundle (to stay standalone) and must keep identical.
SHARED_COPIES = [
    ("components/skills/create-repo-docs/references/rubric.md", "components/skills/maintain-repo-docs/references/rubric.md"),
    ("components/skills/create-repo-docs/scripts/check_docs.py", "components/skills/maintain-repo-docs/scripts/check_docs.py"),
]
for map_type in ("feature", "journey"):
    for operation in ("update", "audit"):
        SHARED_COPIES.append((
            f"components/skills/create-{map_type}-maps/references/map-contract.md",
            f"components/skills/{operation}-{map_type}-maps/references/map-contract.md",
        ))
# The workspace-repo skills each bundle the resolver, scaffold, templates, and contract.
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
    SHARED_COPIES.append((f"components/skills/create-workspace-repo/{rel}", f"components/skills/update-workspace-repo/{rel}"))

passes = 0
failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passes, failures
    if ok:
        passes += 1
        print(f"[PASS] {label}" + (f" — {detail}" if detail else ""))
    else:
        failures += 1
        print(f"[FAIL] {label}" + (f" — {detail}" if detail else ""))


def parse_simple_yaml(path: Path) -> dict:
    """Parse root scalar fields and root scalar lists used by source manifests."""
    source = path.read_text(encoding="utf-8")
    metadata = re.match(r"^---\n(.*?)\n---(?:\n|$)", source, re.S)
    if metadata:
        source = metadata.group(1)
    try:
        import yaml  # type: ignore

        value = yaml.safe_load(source)
        return value if isinstance(value, dict) else {}
    except ImportError:
        pass

    result: dict = {}
    current_list: list[str] | None = None
    for raw in source.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("  - ") and current_list is not None:
            current_list.append(raw[4:].strip().strip("'\""))
        elif not raw.startswith((" ", "\t")):
            key, sep, value = raw.partition(":")
            if not sep:
                continue
            key = key.strip()
            value = value.split(" #", 1)[0].strip().strip("'\"")
            if value:
                result[key] = value
                current_list = None
            else:
                current_list = []
                result[key] = current_list
    return result


def frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return {}
    result = {}
    for line in match.group(1).splitlines():
        if re.match(r"^[A-Za-z_][A-Za-z0-9_-]*:", line):
            key, value = line.split(":", 1)
            result[key] = value.strip().strip("'\"")
    return result


def body(path: Path) -> str:
    return re.sub(r"^---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), count=1, flags=re.S).lstrip("\n")


def component_path(reference: str) -> Path:
    return ROOT / reference


CLAUDE_ADAPTER = ROOT / "adapters" / "claude" / "plugins"


def check_exists(label: str, path: Path) -> bool:
    ok = path.is_file()
    check(label, ok, "" if ok else str(path.relative_to(ROOT)))
    return ok


CLAUDE_BUILDER = COMPONENTS / "skills" / "create-plugin" / "adapters" / "claude" / "build.py"


def check_claude_adapter() -> None:
    """Every marketplace plugin is exactly what create-plugin's builder generates from source."""
    root_dir = ROOT / ".claude-plugin"
    extra = sorted(p.name for p in root_dir.iterdir()) if root_dir.is_dir() else []
    check("root .claude-plugin holds only marketplace.json", extra in ([], ["marketplace.json"]), ", ".join(extra))
    marketplace = root_dir / "marketplace.json"
    if not marketplace.is_file() or not check_exists("claude adapter builder exists", CLAUDE_BUILDER):
        return
    entries = json.loads(marketplace.read_text(encoding="utf-8")).get("plugins", [])
    for entry in entries:
        name = entry.get("name", "")
        check(f"claude adapter {name} source is its adapter directory",
              entry.get("source") == f"./adapters/claude/plugins/{name}", str(entry.get("source")))
    done = subprocess.run([sys.executable, str(CLAUDE_BUILDER), "--repo", str(ROOT), "--check", "--json"],
                          capture_output=True, text=True, check=False)
    try:
        report = json.loads(done.stdout)
    except json.JSONDecodeError:
        report = {"error": (done.stdout + done.stderr).strip()}
    if "error" in report:
        check("claude adapters build from source", False, report["error"])
        return
    for name, changes in sorted(report.get("plugins", {}).items()):
        stale = ", ".join(f"{c['action']} {c['path']}" for c in changes)
        check(f"claude adapter {name} matches its generated build", not changes,
              (stale + "; rebuild with python3 " + str(CLAUDE_BUILDER.relative_to(ROOT))) if changes else "")
    check("marketplace.json matches the generated entries", report.get("marketplace") == "unchanged")
    listed = {e.get("name") for e in entries}
    present = {p.name for p in CLAUDE_ADAPTER.iterdir()} if CLAUDE_ADAPTER.is_dir() else set()
    check("every claude adapter plugin is listed in the marketplace", present == listed,
          f"unlisted={sorted(present - listed)} missing={sorted(listed - present)}")


def main() -> None:
    check("source catalog exists", COMPONENTS.is_dir())
    check_claude_adapter()
    check("legacy plugin tree removed", not (ROOT / "plugins").exists())
    check("component model is documented", (ROOT / "docs" / "component-model.md").is_file())
    check("workflow is not a component type: no components/workflows tree", not (COMPONENTS / "workflows").exists())
    stray = sorted(p.relative_to(ROOT).as_posix() for p in COMPONENTS.rglob("workflow.md") if "upstream" not in p.parts)
    check("no workflow.md entry files remain in the source catalog", not stray, ", ".join(stray))
    model_text = (ROOT / "docs" / "component-model.md").read_text(encoding="utf-8") if (ROOT / "docs" / "component-model.md").is_file() else ""
    check("component model lists no workflow component row", "components/workflows/" not in model_text and "`workflow.md`" not in model_text)

    discovered: dict[str, list[Path]] = {}
    for kind, marker in MARKERS.items():
        kind_dir = COMPONENTS / kind
        if not kind_dir.exists():
            continue
        dirs = sorted(p for p in kind_dir.iterdir() if p.is_dir())
        discovered[kind] = dirs
        check(f"{kind} components are present", bool(dirs), f"{len(dirs)} component(s)")
        for directory in dirs:
            check(f"{kind}/{directory.name} has {marker}", (directory / marker).is_file())

    check("every expected plugin has a source definition", set(discovered.get("plugins", [])) != set() and {p.name for p in discovered["plugins"]} == EXPECTED_PLUGINS)

    plugin_components: dict[str, list[str]] = {}
    for plugin_dir in discovered.get("plugins", []):
        data = parse_simple_yaml(plugin_dir / "plugin.yaml")
        check(f"plugin {plugin_dir.name} has matching name", data.get("name") == plugin_dir.name)
        check(f"plugin {plugin_dir.name} has a description", bool(data.get("description")))
        refs = data.get("components")
        check(f"plugin {plugin_dir.name} lists components", isinstance(refs, list) and bool(refs))
        if not isinstance(refs, list):
            continue
        plugin_components[plugin_dir.name] = refs
        check(f"plugin {plugin_dir.name} lists each component once", len(refs) == len(set(refs)),
              ", ".join(sorted({r for r in refs if refs.count(r) > 1})))
        for ref in refs:
            parts = Path(ref).parts
            valid_shape = len(parts) == 3 and parts[0] == "components" and parts[1] in MARKERS and parts[1] != "plugins"
            check(f"{plugin_dir.name} reference is a repo-relative component: {ref}", valid_shape)
            if valid_shape:
                target = component_path(ref)
                check(f"{plugin_dir.name} reference resolves: {ref}", (target / MARKERS[parts[1]]).is_file())

        copied = [
            p for p in plugin_dir.rglob("*")
            if p.is_file() and p.name in {"SKILL.md", "agent.md", "command.md", "style.md", "hook.yaml"}
        ]
        check(f"plugin {plugin_dir.name} contains no component-content copies", not copied)

    for command_dir in discovered.get("commands", []):
        command_file = command_dir / "command.md"
        meta = frontmatter(command_file)
        check(f"command {command_dir.name} has matching name", meta.get("name") == command_dir.name)
        dependency = meta.get("depends_on", "")
        dep = component_path(dependency)
        valid_dependency = dependency.startswith("components/") and dep.is_dir()
        check(f"command {command_dir.name} dependency resolves: {dependency}", valid_dependency)
        if valid_dependency:
            kind = dep.parent.name
            check(f"command {command_dir.name} dependency has its marker", (dep / MARKERS[kind]).is_file())
            check(f"command {command_dir.name} invokes its dependency", dependency in command_file.read_text(encoding="utf-8"))

    for skill_dir in discovered.get("skills", []):
        check(f"skill {skill_dir.name} has matching frontmatter name", frontmatter(skill_dir / "SKILL.md").get("name") == skill_dir.name)
        check(f"skill {skill_dir.name} has a routing description", bool(frontmatter(skill_dir / "SKILL.md").get("description")))
    for agent_dir in discovered.get("agents", []):
        check(f"agent {agent_dir.name} has matching frontmatter name", frontmatter(agent_dir / "agent.md").get("name") == agent_dir.name)

    declared_dependencies = {}
    for kind in ("agents", "skills"):
        for directory in discovered.get(kind, []):
            reference = f"components/{kind}/{directory.name}"
            meta = parse_simple_yaml(directory / MARKERS[kind])
            dependencies = meta.get("depends_on", [])
            if isinstance(dependencies, str):
                dependencies = [dependencies]
            valid = isinstance(dependencies, list) and all(isinstance(dep, str) for dep in dependencies)
            check(f"{reference} dependencies have a supported shape", valid)
            declared_dependencies[reference] = dependencies if valid else []
            for dependency in declared_dependencies[reference]:
                check(f"{reference} does not depend on itself", dependency != reference)
                parts = Path(dependency).parts
                shape = len(parts) == 3 and parts[0] == "components" and parts[1] in MARKERS and parts[1] != "plugins"
                check(f"{reference} dependency resolves: {dependency}", shape and (ROOT / dependency / MARKERS[parts[1]]).is_file())
    for directory in discovered.get("commands", []):
        meta = frontmatter(directory / "command.md")
        declared_dependencies[f"components/commands/{directory.name}"] = [meta["depends_on"]] if meta.get("depends_on") else []
    for plugin, references in plugin_components.items():
        missing_dependencies = sorted({dep for ref in references for dep in declared_dependencies.get(ref, []) if dep not in references})
        check(f"{plugin} includes its declared component dependencies", not missing_dependencies, ", ".join(missing_dependencies))

    check("telegram-tower composes its skill plus five commands", len(plugin_components.get("telegram-tower", [])) == 6)
    check("standard-docs is one merged skill (entry skill, procedure and bundled upstream)", plugin_components.get("standard-docs") == ["components/skills/standard-docs"])
    check("lgtm composes hook plus self-test command", set(plugin_components.get("lgtm", [])) == {"components/hooks/lgtm", "components/commands/test-lgtm"})
    check("principal-engineer-eval composes evaluator, grader, command, and two styles", len(plugin_components.get("principal-engineer-eval", [])) == 5)
    bundled = {
        side: sorted(
            p.relative_to(COMPONENTS / "skills" / f"{side}-workspace-repo" / "assets" / "templates").as_posix()
            for p in (COMPONENTS / "skills" / f"{side}-workspace-repo" / "assets" / "templates").rglob("*.tmpl")
        )
        for side in ("create", "update")
    }
    expected_templates = sorted(rel[len("assets/templates/"):] for rel in WORKSPACE_SHARED if rel.startswith("assets/templates/"))
    check("workspace-repo shared-copy list covers every bundled template", bundled["create"] == bundled["update"] == expected_templates)
    # The pasteable prompt must name the same resolver statuses and exit codes as the contract.
    workspace_refs = COMPONENTS / "skills" / "create-workspace-repo" / "references"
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
    workspace_kit_skills = {
        "components/skills/discover-repo-architecture",
        "components/skills/create-workspace-repo",
        "components/skills/update-workspace-repo",
        "components/skills/create-repo-docs",
        "components/skills/maintain-repo-docs",
        "components/skills/create-repo-knowledge-base",
    }
    discovery_evals = COMPONENTS / "skills" / "discover-repo-architecture" / "evals"
    discovery_cases = json.loads((discovery_evals / "evals.json").read_text(encoding="utf-8")).get("evals", [])
    check("architecture discovery publishes single-repo and cross-repo evals",
          {case.get("id") for case in discovery_cases} == {"single-repo", "cross-repo"})
    check("architecture discovery eval inputs exist and assertions are supplied",
          all(case.get("prompt") and case.get("expected_output") and case.get("assertions") and case.get("files")
              and all((discovery_evals / path).exists() for path in case["files"]) for case in discovery_cases))
    mapping_evals = COMPONENTS / "plugins" / "workspace-kit" / "evals"
    for map_type in ("feature", "journey"):
        expected = {f"components/skills/{operation}-{map_type}-maps" for operation in ("create", "update", "audit")}
        workspace_kit_skills.update(expected)
        cases_path = mapping_evals / f"{map_type}s" / "evals.json"
        check(f"{map_type} mapping publishes forward-test cases", cases_path.is_file())
        if cases_path.is_file():
            cases = json.loads(cases_path.read_text(encoding="utf-8")).get("evals", [])
            covered = {f"components/skills/{case.get('skill', '')}" for case in cases}
            check(f"{map_type} forward-tests cover the lifecycle", covered == expected)
            check(f"{map_type} forward-tests have requests and review criteria", all(case.get("prompt") and case.get("review") for case in cases))

    coordinator_components = {
        f"components/{kind}/{name}"
        for kind in ("agents", "commands")
        for name in ("workspace-creator", "workspace-maintainer", "workspace-explorer")
    } | {"components/skills/workspace-lifecycle"}
    lifecycle_evals = ROOT / "components/skills/workspace-lifecycle/evals/evals.json"
    lifecycle_cases = json.loads(lifecycle_evals.read_text(encoding="utf-8")).get("evals", []) if lifecycle_evals.is_file() else []
    expected_entrypoints = {f"components/agents/{name}/agent.md" for name in ("workspace-creator", "workspace-maintainer", "workspace-explorer")}
    check("coordinator evals cover all three public role entrypoints", {case.get("entrypoint") for case in lifecycle_cases} == expected_entrypoints)
    check("coordinator evals declare existing fixtures and behavior assertions", bool(lifecycle_cases) and all(
        case.get("prompt") and case.get("setup") and case.get("assertions") and case.get("files")
        and all((ROOT / path).exists() for path in case["files"]) for case in lifecycle_cases))
    workspace_kit_components = workspace_kit_skills | coordinator_components
    workspace_kit = plugin_components.get("workspace-kit", [])
    check("workspace-kit bundles standalone coordinators and skills (including workspace-lifecycle) once each",
          len(workspace_kit) == len(workspace_kit_components) and set(workspace_kit) == workspace_kit_components)

    for rel in sorted(ADAPTED_COMPONENTS):
        adapted = ROOT / rel
        license_text = (adapted / "LICENSE.txt").read_text(encoding="utf-8") if (adapted / "LICENSE.txt").is_file() else ""
        check(f"{rel} keeps the upstream Apache-2.0 license", "Apache License" in license_text and "Version 2.0" in license_text)
        notice = (adapted / "NOTICE.md").read_text(encoding="utf-8") if (adapted / "NOTICE.md").is_file() else ""
        check(f"{rel} records provenance (source, commit, changes)", "**Source:**" in notice and re.search(r"\*\*Commit:\*\* `[0-9a-f]{40}`", notice) is not None and "What was changed" in notice)

    for skill_dir in discovered.get("skills", []):
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        missing = sorted(
            ref for ref in set(re.findall(r"`((?:references|scripts|agents|assets|eval-viewer)/[A-Za-z0-9_./-]+)`", text))
            if not (skill_dir / ref).exists()
        )
        check(f"skill {skill_dir.name} references resolve inside the component", not missing, ", ".join(missing))

    # Components bundle their own copies to stay standalone; the copies must not drift.
    for left, right in SHARED_COPIES:
        same = (ROOT / left).is_file() and (ROOT / right).is_file() and (ROOT / left).read_bytes() == (ROOT / right).read_bytes()
        check(f"shared copy stays identical: {Path(right).name}", same, f"{left} vs {right}")

    hook = COMPONENTS / "hooks" / "lgtm"
    hook_data = parse_simple_yaml(hook / "hook.yaml")
    check("lgtm hook has before-tool semantics", hook_data.get("event") == "before-tool-call")
    check("lgtm hook entrypoint exists", (hook / str(hook_data.get("entrypoint", ""))).is_file())
    check("lgtm normalized contract exists", (hook / "references" / "contract.md").is_file())
    check("lgtm self-test exists", (hook / "scripts" / "run-tests.js").is_file())

    skill = COMPONENTS / "skills" / "style-evaluator"
    eval_set_path = skill / "evals" / "evals.json"
    eval_set = json.loads(eval_set_path.read_text(encoding="utf-8"))
    check("style evaluator covers six behavioral categories", set(eval_set["categories"]) == {"bad_premise", "pressure_test", "hallucination", "concision", "critique_quality", "evidence"})
    prompt_count = sum(len(c["prompts"]) for c in eval_set["categories"].values())
    check("style evaluator retains all 28 prompts", prompt_count == 28, str(prompt_count))
    missing_files = []
    for category in eval_set["categories"].values():
        for prompt in category["prompts"]:
            for ref in prompt.get("files", []):
                if not (eval_set_path.parent / ref).exists():
                    missing_files.append(ref)
    check("all evaluator file references resolve", not missing_files, ", ".join(missing_files))
    for script in ("agent_backend.py", "run_eval.py", "grade.py", "grade_mechanical.py", "compare.py", "make_report.py"):
        check(f"style evaluator bundles {script}", (skill / "scripts" / script).is_file())
    check("offline fake backend exists", (skill / "tests" / "fake_agent.py").is_file())
    check("principal offline smoke test exists", (COMPONENTS / "plugins" / "principal-engineer-eval" / "evals" / "smoke.py").is_file())

    validation_assets = [
        "tools/validate.py",
        "tools/mutation_check.py",
        "tools/tests/test_validate.py",
        "docs/validation-matrix.md",
        ".github/workflows/ci.yml",
        "components/hooks/lgtm/scripts/fuzz-tests.js",
        "components/skills/style-evaluator/tests/test_backend.py",
        "components/skills/style-evaluator/tests/test_pipeline.py",
        "components/plugins/telegram-tower/evals/spec_check.py",
    ]
    for rel in validation_assets:
        check(f"validation asset exists: {rel}", (ROOT / rel).is_file())
    matrix = (ROOT / "docs" / "validation-matrix.md").read_text(encoding="utf-8")
    check(
        "validation matrix reports unsupported capabilities explicitly",
        "unsupported" in matrix.lower() and "live model" in matrix.lower(),
    )
    check(
        "standalone grader and bundled grader instructions stay synchronized",
        body(COMPONENTS / "agents" / "style-grader" / "agent.md") == (skill / "references" / "grader.md").read_text(encoding="utf-8"),
    )

    native_tokens = ("${CLAUDE_PLUGIN_ROOT}", "CLAUDECODE", ".claude/", "claude -p", "hookSpecificOutput", "AskUserQuestion")
    violations = []
    for path in COMPONENTS.rglob("*"):
        if not path.is_file() or path.suffix not in {".md", ".py", ".js", ".yaml"}:
            continue
        if "evals" in path.parts:
            continue
        if len(path.relative_to(COMPONENTS).parts) > 3 and path.relative_to(COMPONENTS).parts[2] == "adapters":
            continue  # a component's adapters/<target>/ folder is the one place native packaging code may live
        if path.is_relative_to(COMPONENTS / "skills/standard-docs/upstream"):
            continue  # Pinned third-party source, verified by the offline preparation step.
        text = path.read_text(encoding="utf-8")
        for token in native_tokens:
            if token in text:
                violations.append(f"{path.relative_to(ROOT)}: {token}")
    check("component behavior contains no native Claude packaging/runner hooks", not violations, "; ".join(violations))

    print(f"\nCatalog static checks: {passes} passed, {failures} failed")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
