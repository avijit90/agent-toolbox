#!/usr/bin/env python3
"""Deterministic checks for a repository's README.md / AGENTS.md / CLAUDE.md.

The checks encode the parts of references/rubric.md that a script can decide:
the CLAUDE.md pointer, presence, length, placeholders, links, package/make/just
commands, the package manager, backticked repo paths, filler, tree dumps, and
README/AGENTS.md duplication.
They never judge prose quality; the rubric's judged criteria cover that.

Usage:
    check_docs.py <repo-dir> [--json] [--max-agents-lines N]

Exit status: 0 when there are no errors (warnings allowed), 1 otherwise,
2 on bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

DEFAULT_MAX_AGENTS_LINES = 200
SOFT_AGENTS_LINES = 150
TREE_DUMP_LINES = 15

PLACEHOLDER = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|<fill[^>]*>|lorem ipsum", re.I)
FILLER = (
    "write clean code",
    "follow best practices",
    "handle errors appropriately",
    "write unit tests for all",
    "provide helpful error messages",
    "common development tasks",
    "tips for development",
    "support and documentation",
    "never include sensitive information",
)
POINTER_LINE = "@AGENTS.md"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
IMPORT = re.compile(r"(?:^|\s)@([A-Za-z0-9_./-]+\.md)\b")
JS_RUN = re.compile(r"`(npm run|pnpm run|yarn run|bun run|pnpm|yarn)\s+([A-Za-z0-9:_.-]+)")
MAKE_RUN = re.compile(r"`make\s+([A-Za-z0-9_.-]+)")
JUST_RUN = re.compile(r"`just\s+([A-Za-z0-9_-]+)")
REPO_PATH = re.compile(r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?)`")
NPM_USE = re.compile(r"`npm (?:run|install|i|test|ci)\b[^`]*`")
# Subcommands a bare `pnpm X` / `yarn X` may name without X being a script.
PM_BUILTINS = {"install", "i", "add", "remove", "exec", "dlx", "test", "update", "outdated", "why", "list", "ls", "init", "create", "audit", "link"}


@dataclass
class Finding:
    id: str
    severity: str  # "error" | "warn"
    file: str
    message: str


def _read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def _outside_code(text: str) -> str:
    """Text with fenced code blocks removed (links inside code are examples)."""
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check_pointer(repo: Path, out: list[Finding]) -> None:
    text = _read(repo / "CLAUDE.md")
    if text is None:
        out.append(Finding("claude-missing", "error", "CLAUDE.md", "CLAUDE.md does not exist"))
        return
    lines = [ln.strip() for ln in _strip_comments(text).splitlines() if ln.strip()]
    if lines != [POINTER_LINE]:
        out.append(Finding(
            "claude-not-pointer", "error", "CLAUDE.md",
            f"CLAUDE.md must contain only the line `{POINTER_LINE}` (comments allowed); found {len(lines)} content line(s)",
        ))


def check_presence(repo: Path, out: list[Finding]) -> tuple[str | None, str | None]:
    agents = _read(repo / "AGENTS.md")
    readme = _read(repo / "README.md")
    if agents is None:
        out.append(Finding("agents-missing", "error", "AGENTS.md", "AGENTS.md does not exist"))
    elif not agents.strip():
        out.append(Finding("agents-empty", "error", "AGENTS.md", "AGENTS.md is empty"))
    if readme is None:
        out.append(Finding("readme-missing", "error", "README.md", "README.md does not exist"))
    elif not readme.lstrip().startswith("# "):
        out.append(Finding("readme-title", "error", "README.md", "README.md must start with a level-1 title"))
    return agents, readme


def check_length(agents: str, max_lines: int, out: list[Finding]) -> None:
    count = len(agents.splitlines())
    if count > max_lines:
        out.append(Finding("agents-too-long", "error", "AGENTS.md", f"{count} lines exceeds the {max_lines}-line ceiling; move detail into docs/ behind pointers"))
    elif count > SOFT_AGENTS_LINES:
        out.append(Finding("agents-long", "warn", "AGENTS.md", f"{count} lines; aim for {SOFT_AGENTS_LINES} or fewer"))


def check_placeholders(name: str, text: str, out: list[Finding]) -> None:
    for number, line in enumerate(text.splitlines(), 1):
        match = PLACEHOLDER.search(line)
        if match:
            out.append(Finding("placeholder", "error", name, f"line {number}: unresolved placeholder {match.group(0)!r}"))


def check_links(repo: Path, name: str, text: str, out: list[Finding]) -> None:
    body = _outside_code(text)
    targets = [m.group(1) for m in LINK.finditer(body)]
    if name == "AGENTS.md":
        targets += [m.group(1) for m in IMPORT.finditer(body)]
    for target in targets:
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        path = target.split("#", 1)[0]
        if path and not (repo / path).exists():
            out.append(Finding("broken-link", "error", name, f"link target does not exist: {target}"))


def _package_scripts(repo: Path) -> set[str] | None:
    text = _read(repo / "package.json")
    if text is None:
        return None
    try:
        return set((json.loads(text).get("scripts") or {}).keys())
    except json.JSONDecodeError:
        return None


def _make_targets(repo: Path) -> set[str] | None:
    text = _read(repo / "Makefile")
    if text is None:
        return None
    return set(re.findall(r"^([A-Za-z0-9_.-]+):(?!=)", text, re.M))


def _just_recipes(repo: Path) -> set[str] | None:
    text = _read(repo / "justfile") or _read(repo / "Justfile")
    if text is None:
        return None
    return set(re.findall(r"^@?([A-Za-z0-9_-]+)(?:\s[^:\n]*)?:(?!=)", text, re.M))


def check_commands(repo: Path, name: str, text: str, out: list[Finding]) -> None:
    scripts = _package_scripts(repo)
    if scripts is not None:
        for runner, script in JS_RUN.findall(text):
            explicit_run = runner.endswith("run")
            if script in scripts or (not explicit_run and script in PM_BUILTINS):
                continue
            out.append(Finding("unknown-command", "error", name, f"`{runner} {script}` is not a script in package.json"))
    targets = _make_targets(repo)
    if targets is not None:
        for target in MAKE_RUN.findall(text):
            if target not in targets:
                out.append(Finding("unknown-command", "error", name, f"`make {target}` is not a Makefile target"))
    recipes = _just_recipes(repo)
    if recipes is not None:
        for recipe in JUST_RUN.findall(text):
            if recipe not in recipes:
                out.append(Finding("unknown-command", "error", name, f"`just {recipe}` is not a justfile recipe"))


def _package_manager(repo: Path) -> str | None:
    text = _read(repo / "package.json")
    if text:
        try:
            declared = (json.loads(text).get("packageManager") or "").split("@", 1)[0]
        except json.JSONDecodeError:
            declared = ""
        if declared:
            return declared
    for lockfile, manager in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun")):
        if (repo / lockfile).is_file():
            return manager
    return None


def check_runner(repo: Path, name: str, text: str, out: list[Finding]) -> None:
    manager = _package_manager(repo)
    if manager and manager != "npm":
        for match in NPM_USE.findall(text):
            out.append(Finding("wrong-runner", "error", name, f"{match} but the repo uses {manager}"))


def optional_path(value: str) -> str:
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts or value.startswith("~") or "\\" in value or ":" in value:
        raise argparse.ArgumentTypeError("optional paths must be exact repo-relative paths")
    return path.as_posix().rstrip("/")


def check_paths(repo: Path, name: str, text: str, out: list[Finding], optional_paths: set[str] | None = None) -> None:
    """Backticked repo-relative paths whose first segment exists must exist."""
    for path in sorted(set(REPO_PATH.findall(_outside_code(text)))):
        if path.rstrip("/") in (optional_paths or set()):
            continue
        first = path.split("/", 1)[0]
        if (repo / first).exists() and not (repo / path.rstrip("/")).exists():
            out.append(Finding("stale-path", "error", name, f"`{path}` does not exist"))


def check_filler(name: str, text: str, out: list[Finding]) -> None:
    lowered = text.lower()
    for phrase in FILLER:
        if phrase in lowered:
            out.append(Finding("filler", "warn", name, f"generic filler: {phrase!r}"))


def check_tree_dump(agents: str, out: list[Finding]) -> None:
    for block in re.findall(r"```[^\n]*\n(.*?)```", agents, flags=re.S):
        tree_lines = [ln for ln in block.splitlines() if re.search(r"[├└│]", ln)]
        if len(tree_lines) > TREE_DUMP_LINES:
            out.append(Finding("tree-dump", "warn", "AGENTS.md", f"{len(tree_lines)}-line directory tree; describe the big picture instead of listing files"))


def check_duplication(agents: str, readme: str, out: list[Finding]) -> None:
    def substantive(text: str) -> set[str]:
        return {
            re.sub(r"\s+", " ", ln.strip().lstrip("-*> ").strip())
            for ln in _outside_code(text).splitlines()
            if len(ln.strip()) >= 60 and not ln.strip().startswith(("#", "|"))
        }
    shared = substantive(agents) & substantive(readme)
    if len(shared) > 3:
        out.append(Finding("duplicated-prose", "warn", "AGENTS.md", f"{len(shared)} lines repeated verbatim from README.md; give each fact one home and link to it"))


def check(repo: Path, max_agents_lines: int = DEFAULT_MAX_AGENTS_LINES, optional_paths: tuple[str, ...] = ()) -> list[Finding]:
    findings: list[Finding] = []
    check_pointer(repo, findings)
    agents, readme = check_presence(repo, findings)
    if agents:
        check_length(agents, max_agents_lines, findings)
        check_tree_dump(agents, findings)
    for name, text in (("AGENTS.md", agents), ("README.md", readme)):
        if text:
            check_placeholders(name, text, findings)
            check_links(repo, name, text, findings)
            check_commands(repo, name, text, findings)
            check_runner(repo, name, text, findings)
            check_paths(repo, name, text, findings, {optional_path(value) for value in optional_paths})
            check_filler(name, text, findings)
    if agents and readme:
        check_duplication(agents, readme, findings)
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", help="Repository root containing the three files")
    parser.add_argument("--json", action="store_true", help="Print findings as JSON")
    parser.add_argument("--max-agents-lines", type=int, default=DEFAULT_MAX_AGENTS_LINES)
    parser.add_argument("--optional-path", action="append", type=optional_path, default=[], help="exact optional local/generated path; suppress only its backticked existence check, never broken Markdown links")
    args = parser.parse_args(argv)

    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"not a directory: {repo}", file=sys.stderr)
        return 2
    findings = check(repo, args.max_agents_lines, tuple(args.optional_path))
    errors = [f for f in findings if f.severity == "error"]
    if args.json:
        print(json.dumps({"ok": not errors, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f"[{f.severity.upper():5}] {f.id:18} {f.file}: {f.message}")
        print(f"{len(errors)} error(s), {len(findings) - len(errors)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
