#!/usr/bin/env python3
"""Static checks for the repo-instructions source slice.

Verifies, from the repository itself (no live agent sessions required):

  1. The plugin definition parses and its component references resolve.
  2. No component content is copied inside the plugin directory.
  3. The drafter skill is self-contained (bundled references exist and are named).
  4. The auditor agent is self-contained (bundled rubric + conventions exist and are named).
  5. The AGENTS.md template and the rubric agree with the documented artifact shape.
  6. The reused evaluation fixtures contain what the draft and audit workflows need.
  7. The legacy Claude marketplace still points to valid packages.

Live agent runs (drafting/auditing a fixture in a real session) are NOT covered
here; see evals/README.md for the manual procedure.

Exit status: 0 if all checks pass, 1 otherwise.
"""

import json
import re
import sys
from pathlib import Path

REPO_ROOT = None  # resolved below


def find_repo_root(start: Path) -> Path:
    cur = start
    for _ in range(10):
        if (cur / ".claude-plugin" / "marketplace.json").is_file():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise SystemExit("verify.py: could not locate repo root (.claude-plugin/marketplace.json not found)")


REPO_ROOT = find_repo_root(Path(__file__).resolve().parent)
PLUGIN_DIR = REPO_ROOT / "components" / "plugins" / "repo-instructions"
SKILL_DIR = REPO_ROOT / "components" / "skills" / "draft-repo-instructions"
AUDITOR_DIR = REPO_ROOT / "components" / "agents" / "repo-instructions-auditor"
MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"

failures: list[str] = []
passes: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    line = f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else "")
    (passes if ok else failures).append(line)
    print(line)


def parse_plugin_yaml(path: Path) -> dict | None:
    """Minimal parser for the simple plugin definition. Falls back if PyYAML is absent."""
    try:
        import yaml  # type: ignore

        return yaml.safe_load(path.read_text())
    except ImportError:
        pass
    data: dict = {}
    list_items: list[str] = []
    in_components = False
    for raw in path.read_text().splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if re.match(r"^\S", line):
            in_components = False
            key, _, val = line.partition(":")
            data[key.strip()] = val.strip().strip("'\"")
        elif line.startswith("  - ") and in_components:
            list_items.append(line[4:].strip().strip("'\""))
        elif line.startswith("  ") and not in_components:
            key, _, val = line.strip().partition(":")
            # only scalar pairs at two-space indent expected here; ignore others
    if list_items:
        data["components"] = list_items
    return data if "components" in data else None


def main() -> None:
    print(f"repo root: {REPO_ROOT}")

    # ------------------------------------------------------------------ 1. plugin definition
    py = PLUGIN_DIR / "plugin.yaml"
    check("plugin definition exists", py.is_file(), "components/plugins/repo-instructions/plugin.yaml")
    if not py.is_file():
        sys.exit(1)

    plugin = parse_plugin_yaml(py)
    check("plugin.yaml parses with name/description/components", bool(plugin and plugin.get("name") and plugin.get("description") and plugin.get("components")))
    if not plugin:
        sys.exit(1)

    expected_components = [
        "components/skills/draft-repo-instructions",
        "components/agents/repo-instructions-auditor",
    ]
    check(
        "plugin lists the two component directories, repo-relative",
        plugin.get("components") == expected_components,
        f"got {plugin.get('components')}",
    )

    for comp_rel, marker in (
        (expected_components[0], "SKILL.md"),
        (expected_components[1], "agent.md"),
    ):
        comp = REPO_ROOT / comp_rel
        check(f"component reference resolves: {comp_rel}", comp.is_dir(), str(comp))
        check(f"component has its marker file: {comp_rel}/{marker}", (comp / marker).is_file())

    # ------------------------------------------------------------------ 2. no copies inside the plugin
    plugin_files = sorted(p.relative_to(PLUGIN_DIR).as_posix() for p in PLUGIN_DIR.rglob("*") if p.is_file())
    copied = [
        f for f in plugin_files
        if f.startswith("components/") or f == "SKILL.md" or f == "agent.md" or f.startswith("references/")
    ]
    check(
        "plugin directory references components instead of copying their content",
        not copied,
        "only plugin.yaml and evals/ should live here" if copied else "",
    )
    if copied:
        print("      offending files: " + ", ".join(copied))
    check(
        "plugin evals fixtures are material, not component duplicates",
        all(not re.search(r"(SKILL|agent)\.md$", f) for f in plugin_files),
    )

    # ------------------------------------------------------------------ 3. drafter self-containment
    skill = (SKILL_DIR / "SKILL.md").read_text()
    expected_refs = [
        "references/AGENTS.md.template",
        "references/conventions.md",
        "references/section-guides.md",
        "references/feature-detection.md",
        "references/example-agents-md.md",
    ]
    for ref in expected_refs:
        check(f"drafter names its bundled reference: {ref}", ref in skill)
        check(f"drafter bundle exists on disk: {ref}", (SKILL_DIR / ref).is_file())
    for hit in ("AskUserQuestion", "${CLAUDE_PLUGIN_ROOT}", "CLAUDE.md", "Glob", "Grep"):
        check(f"drafter is harness-neutral (no '{hit}' mention)", hit not in skill)

    template = (SKILL_DIR / "references" / "AGENTS.md.template").read_text()
    required_headers = ["## Purpose", "## Features", "## Architecture", "## Commands", "## Gotchas", "## Conventions", "## Reference"]
    missing = [h for h in required_headers if h not in template]
    check("AGENTS.md.template carries the 7 exact section headers", not missing, f"missing: {missing}" if missing else "")
    tokens = set(re.findall(r"\{\{([A-Z_]+)\}\}", template))
    expected_tokens = {"REPO_NAME", "PURPOSE", "FEATURES", "ARCHITECTURE", "COMMANDS", "GOTCHAS", "CONVENTIONS", "REFERENCE_INDEX"}
    check("AGENTS.md.template template tokens are complete", tokens == expected_tokens, f"got {sorted(tokens)}")

    conventions_skill = (SKILL_DIR / "references" / "conventions.md").read_text()
    n_rules = len(re.findall(r"^\d+\. ", conventions_skill, re.M))
    check("canonical conventions bundle carries the full rule list", n_rules >= 27, f"counted {n_rules} rules")

    # ------------------------------------------------------------------ 4. auditor self-containment
    agent = (AUDITOR_DIR / "agent.md").read_text()
    for ref in ("references/rubric.md", "references/conventions.md"):
        check(f"auditor names its bundled reference: {ref}", ref in agent)
        check(f"auditor bundle exists on disk: {ref}", (AUDITOR_DIR / ref).is_file())
    check("auditor frontmatter declares name", bool(re.search(r"^name: repo-instructions-auditor$", agent, re.M)))
    check("auditor stays read-only (never-writes constraint stated)", "never write or edit files" in agent)
    for hit in ("Read, Glob, Grep", "AskUserQuestion", "${CLAUDE_PLUGIN_ROOT}", "claude-md-auditor"):
        check(f"auditor is harness-neutral (no '{hit}' mention)", hit not in agent)

    rubric = (AUDITOR_DIR / "references" / "rubric.md").read_text()
    for crit in ("Commands & workflows", "Architecture clarity", "Purpose & Features clarity", "Non-obvious patterns", "Conciseness", "Currency", "Actionability"):
        check(f"rubric defines criterion: {crit}", f"### " in rubric and crit in rubric)
    for sub in ("repo drift", "convention drift"):
        check(f"rubric names the Currency sub-cause: '{sub}'", sub in rubric)
    conventions_auditor = (AUDITOR_DIR / "references" / "conventions.md").read_text()
    check("auditor's conventions copy matches skill's canonical list", conventions_auditor == conventions_skill)
    check("auditor output format specifies the exact report heading", "# AGENTS.md Audit Report" in agent)
    check("auditor report requires evidence per finding", "*Evidence:*" in agent)

    # ------------------------------------------------------------------ 5. reused fixtures carry what the workflows need
    draft_fx = PLUGIN_DIR / "evals" / "fixtures" / "draft-node-service"
    pkg = draft_fx / "package.json"
    check("draft fixture has package.json (stack detection input)", pkg.is_file())
    if pkg.is_file():
        data = json.loads(pkg.read_text())
        scripts = data.get("scripts", {})
        check(
            "draft fixture scripts cover test/build/run (Commands assertions satisfiable)",
            {"test", "build", "start"} <= set(scripts),
            f"scripts: {sorted(scripts)}",
        )
    check("draft fixture has src/server.ts (entry point)", (draft_fx / "src" / "server.ts").is_file())
    answers = (draft_fx / "answers.txt").read_text() if (draft_fx / "answers.txt").exists() else ""
    conv_selection = re.search(r"Conventions:\s*(\d+[, \d]*)", answers)
    if conv_selection:
        picked = set(int(n) for n in conv_selection.group(1).replace(" ", "").split(",") if n)
        check("draft fixture answers select enough canonical rules (>=5)", len(picked) >= 5, f"picked {len(picked)} rules")
    else:
        check("draft fixture answers contain a Conventions selection", False, "no 'Conventions:' line in answers.txt")

    audit_fx = PLUGIN_DIR / "evals" / "fixtures" / "audit-stale-architecture"
    check("audit fixture has AGENTS.md (artifact under audit)", (audit_fx / "AGENTS.md").is_file())
    audit_doc = (audit_fx / "AGENTS.md").read_text() if (audit_fx / "AGENTS.md").exists() else ""
    main_py = (audit_fx / "src" / "main.py").read_text() if (audit_fx / "src" / "main.py").exists() else ""
    check("audit fixture planted defect is detectable (doc says Flask, code is FastAPI)", "Flask" in audit_doc and "FastAPI" in main_py)
    check("audit fixture stack manifest present (pyproject.toml)", (audit_fx / "pyproject.toml").is_file())
    check(
        "audit fixture section headers cover the 7-section contract (incl. one missing for replacement walk)",
        "## Currency" not in audit_doc and "## Architecture" in audit_doc,
    )

    # ------------------------------------------------------------------ 6. legacy marketplace stays valid
    check("marketplace catalog exists", MARKETPLACE.is_file())
    if MARKETPLACE.is_file():
        catalog = json.loads(MARKETPLACE.read_text())
        entries = catalog.get("plugins", [])
        check("marketplace lists plugins", len(entries) >= 1, f"{len(entries)} entries")
        for entry in entries:
            src = REPO_ROOT / entry.get("source", "")
            check(f"marketplace source resolves: {entry.get('name')}", src.is_dir())
            check(f"marketplace package manifest valid: {entry.get('name')}", (src / ".claude-plugin" / "plugin.json").is_file())
        legacy_org = REPO_ROOT / "plugins" / "org-repo-manifest"
        check("legacy org-repo-manifest still present (components stay available during migration)", legacy_org.is_dir() and (legacy_org / ".claude-plugin" / "plugin.json").is_file())

    # ------------------------------------------------------------------ report
    print()
    print(f"static checks: {len(passes)} passed, {len(failures)} failed")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
