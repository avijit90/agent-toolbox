#!/usr/bin/env python3
"""Inventory a repository's agent instruction files and check their structure.

Finds instruction files at every depth, expands `@path` imports, and reports:

  broken-import             an `@path` import whose target does not exist     (error)
  broken-link               a relative Markdown link whose target is missing  (error)
  import-cycle              files that import each other, directly or not     (error)
  missing-mention           a backticked repository path that does not exist  (warning)
  import-too-deep           an import chain longer than four hops             (warning)
  claude-md-without-import  CLAUDE.md beside AGENTS.md that does not import it (warning)
  import-in-agents-md       AGENTS.md uses `@path`, which some runtimes ignore (warning)
  chain-over-limit          root-to-directory AGENTS.md chain over 32 KiB     (warning)
  shared-lines              the same substantive line in two instruction files (warning)
  repeated-lines            the same substantive line twice in one file       (warning)
  import-crosses-repo       an `@path` import pulls in another repository's file (warning)
  repo-without-pointer      a workspace file does not name a nested repo's guide (warning)

Nested Git repositories (a directory holding `.git`) are reported as `repos`,
each with its guide: AGENTS.md if present, else CLAUDE.md. A workspace file is
an instruction file in the scanned directory when that directory holds repos.

Structure only: it cannot tell whether a claim is true or a pointer useful.
Runtime facts behind the warnings are in references/runtime-loading.md.

Usage:
    python3 scripts/inventory.py <repo> [--json] [--strict]

--strict exits 1 when any error-severity finding exists.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv",
    "__pycache__", ".next", ".tox", ".mypy_cache", ".pytest_cache",
}
NAMED_FILES = {"AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md"}
ROOT_FILES = [".cursorrules", ".windsurfrules", ".clinerules", Path(".github", "copilot-instructions.md")]
RULE_DIRS = [
    Path(".cursor", "rules"),
    Path(".windsurf", "rules"),
    Path(".clinerules"),
    Path(".github", "instructions"),
    Path(".claude", "rules"),  # Claude Code project rules (path-scoped or always loaded)
]
MAX_IMPORT_HOPS = 4
CHAIN_LIMIT_BYTES = 32 * 1024
SHARED_LINE_MIN_CHARS = 24

FENCE_RE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
IMPORT_RE = re.compile(r"(?<![\w@`/])@((?:~/|/|\.{1,2}/)?[A-Za-z0-9_][A-Za-z0-9_./\\ -]*?)(?=[\s,;:)\]]|\.(?:\s|$)|$)")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
URL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
PATH_MENTION_RE = re.compile(r"^(?:\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/?$")


@dataclass
class Finding:
    id: str
    severity: str
    path: str
    line: int
    detail: str


@dataclass
class InstructionFile:
    path: str
    kind: str
    lines: int
    bytes: int
    repo: str = "."
    expanded_bytes: int = 0
    imports: list[str] = field(default_factory=list)


def find_instruction_files(repo: Path) -> list[tuple[Path, str]]:
    found: dict[Path, str] = {}
    for path in _walk(repo):
        if path.name in NAMED_FILES:
            found[path] = path.name
    for rel in ROOT_FILES:
        candidate = repo / rel
        if candidate.is_file():
            found[candidate] = str(rel)
    for rel in RULE_DIRS:
        directory = repo / rel
        if directory.is_dir():
            for path in sorted(directory.rglob("*")):
                if path.is_file() and path.suffix in {".md", ".mdc", ".txt", ""}:
                    found[path] = f"{rel.as_posix()}/"
    return sorted(found.items(), key=lambda item: _sort_key(repo, item[0]))


def _walk(directory: Path):
    try:
        entries = sorted(directory.iterdir())
    except OSError:
        return
    for entry in entries:
        if entry.is_dir() and not entry.is_symlink():
            if entry.name not in SKIP_DIRS:
                yield from _walk(entry)
        elif entry.is_file():
            yield entry


def _sort_key(repo: Path, path: Path) -> tuple[int, str]:
    rel = path.relative_to(repo)
    return (len(rel.parts), rel.as_posix())


def prose_lines(text: str):
    """Yield (line_number, line_with_code_spans_blanked, code_spans) outside fenced blocks."""
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        spans = [m.group(2).strip() for m in CODE_SPAN_RE.finditer(line)]
        blanked = CODE_SPAN_RE.sub(lambda m: " " * len(m.group(0)), line)
        yield number, blanked, spans


def parse_imports(text: str) -> list[tuple[int, str]]:
    imports = []
    for number, line, _ in prose_lines(text):
        for match in IMPORT_RE.finditer(line):
            target = match.group(1).replace("\\ ", " ").rstrip(".")
            if "/" in target or "." in Path(target).name:
                imports.append((number, target))
    return imports


def resolve_import(source: Path, target: str) -> Path | None:
    """Resolve relative to the importing file. External (absolute or ~) imports return None."""
    if target.startswith(("/", "~")):
        return None
    return (source.parent / target).resolve()


def analyze(repo: Path) -> tuple[list[InstructionFile], list[Finding], list[dict]]:
    repo = repo.resolve()
    findings: list[Finding] = []
    files: list[InstructionFile] = []
    texts: dict[Path, str] = {}
    graph: dict[Path, list[Path]] = {}

    def rel(path: Path) -> str:
        try:
            return path.relative_to(repo).as_posix()
        except ValueError:
            return str(path)

    repo_roots = find_repo_roots(repo)

    def owner(path: Path) -> Path:
        return max((r for r in repo_roots if r == path.parent or r in path.parents), key=lambda r: len(r.parts), default=repo)

    for path, kind in find_instruction_files(repo):
        text = path.read_text(encoding="utf-8", errors="replace")
        texts[path.resolve()] = text
        record = InstructionFile(rel(path), kind, len(text.splitlines()), len(text.encode("utf-8")), rel(owner(path)) or ".")
        files.append(record)
        edges = []
        for number, target in parse_imports(text):
            record.imports.append(target)
            resolved = resolve_import(path, target)
            if resolved is None:
                continue
            if not resolved.exists():
                findings.append(Finding("broken-import", "error", record.path, number, f"@{target} does not resolve"))
            elif resolved.is_file():
                edges.append(resolved)
                if owner(resolved) != owner(path.resolve()):
                    findings.append(Finding("import-crosses-repo", "warning", record.path, number, f"@{target} inlines {rel(resolved)} from another repository at launch; point to it instead"))
        graph[path.resolve()] = edges
        _check_links(repo, path, record.path, text, findings)

    # Imported files outside the inventory still participate in expansion and cycles.
    pending = [t for targets in graph.values() for t in targets if t not in graph]
    while pending:
        current = pending.pop()
        if current in graph:
            continue
        text = current.read_text(encoding="utf-8", errors="replace")
        texts[current] = text
        edges = []
        for _, target in parse_imports(text):
            resolved = resolve_import(current, target)
            if resolved is not None and resolved.is_file():
                edges.append(resolved)
        graph[current] = edges
        pending.extend(t for t in edges if t not in graph)

    for cycle in _cycles(graph):
        names = " -> ".join(rel(p) for p in cycle + [cycle[0]])
        findings.append(Finding("import-cycle", "error", rel(cycle[0]), 0, names))

    for record in files:
        source = (repo / record.path).resolve()
        record.expanded_bytes = _expanded_size(source, graph, texts)
        depth = _max_depth(source, graph, set())
        if depth > MAX_IMPORT_HOPS:
            findings.append(Finding("import-too-deep", "warning", record.path, 0, f"import chain is {depth} hops; Claude Code follows at most {MAX_IMPORT_HOPS}"))
        name = Path(record.path).name
        if name == "AGENTS.md" and record.imports:
            findings.append(Finding("import-in-agents-md", "warning", record.path, 0, f"@-imports ({', '.join(record.imports)}) are plain text to runtimes without import support"))
        if name == "CLAUDE.md":
            sibling = source.parent / "AGENTS.md"
            if sibling.is_file() and sibling not in graph.get(source, []):
                findings.append(Finding("claude-md-without-import", "warning", record.path, 0, "AGENTS.md exists beside this file but is not imported; Claude Code will not load it"))
        if name == "AGENTS.md":
            chain = _agents_chain(owner(source), source)
            total = sum(len(texts.get(p, p.read_text(encoding="utf-8", errors="replace")).encode("utf-8")) for p in chain)
            if total > CHAIN_LIMIT_BYTES:
                findings.append(Finding("chain-over-limit", "warning", record.path, 0, f"root-to-here AGENTS.md chain is {total} bytes; Codex stops at {CHAIN_LIMIT_BYTES} by default"))

    for record in files:
        repeated = _repeated_lines((repo / record.path).read_text(encoding="utf-8", errors="replace"))
        if repeated:
            sample = "; ".join(line[:60] for line in repeated[:2])
            findings.append(Finding("repeated-lines", "warning", record.path, 0, f"{len(repeated)} line(s) appear more than once: {sample}"))

    repos = nested_repos(repo, repo_roots)
    workspace_files = [f for f in files if "/" not in f.path and f.repo == "."]
    if repos and workspace_files:
        workspace_text = "\n".join((repo / f.path).read_text(encoding="utf-8", errors="replace") for f in workspace_files)
        for entry in repos:
            if entry["guide"] and entry["guide"] not in workspace_text:
                findings.append(Finding("repo-without-pointer", "warning", workspace_files[0].path, 0, f"{entry['path']} has {entry['guide']}, but no workspace file names it"))

    shared = _shared_lines(repo, files)
    for entry in shared:
        findings.append(Finding("shared-lines", "warning", entry["files"][0], 0, f"{entry['count']} line(s) also in {entry['files'][1]}"))

    order = {"error": 0, "warning": 1}
    findings.sort(key=lambda f: (order.get(f.severity, 2), f.path, f.line, f.id))
    return files, findings, shared


def nested_repos(root: Path, repo_roots: list[Path] | None = None) -> list[dict]:
    """Nested Git repositories below `root`, each with its guide (AGENTS.md, else CLAUDE.md)."""
    root = root.resolve()
    repos = []
    for directory in sorted(r for r in (repo_roots or find_repo_roots(root)) if r != root):
        guide = next((directory / name for name in ("AGENTS.md", "CLAUDE.md") if (directory / name).is_file()), None)
        repos.append({
            "path": directory.relative_to(root).as_posix(),
            "guide": guide.relative_to(root).as_posix() if guide else None,
        })
    return repos


def find_repo_roots(root: Path) -> list[Path]:
    """The scanned directory plus every nested directory that holds a `.git` entry."""
    root = root.resolve()
    roots = [root]
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            entries = sorted(directory.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir() and not entry.is_symlink() and entry.name not in SKIP_DIRS:
                if (entry / ".git").exists():
                    roots.append(entry.resolve())
                stack.append(entry)
    return roots


def _check_links(repo: Path, path: Path, rel_path: str, text: str, findings: list[Finding]) -> None:
    for number, line, spans in prose_lines(text):
        for match in LINK_RE.finditer(line):
            target = match.group(1)
            if URL_RE.match(target) or target.startswith("#"):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            base = repo if target.startswith("/") else path.parent
            if not (base / target.lstrip("/")).exists():
                findings.append(Finding("broken-link", "error", rel_path, number, f"link target {target} does not exist"))
        for span in spans:
            if not _looks_like_repo_path(span):
                continue
            candidates = [repo / span, path.parent / span]
            if not any(c.exists() for c in candidates):
                findings.append(Finding("missing-mention", "warning", rel_path, number, f"`{span}` not found (fine if it is generated or created later)"))


def _looks_like_repo_path(span: str) -> bool:
    if not PATH_MENTION_RE.match(span) or URL_RE.match(span):
        return False
    if span.startswith(("-", ".")) and not span.startswith("./"):
        return False
    name = span.rstrip("/").rsplit("/", 1)[-1]
    has_dir = "/" in span.rstrip("/")
    has_extension = bool(re.search(r"\.[A-Za-z0-9]{1,8}$", name))
    return (has_dir and (has_extension or span.endswith("/"))) or name.endswith(".md")


def _cycles(graph: dict[Path, list[Path]]) -> list[list[Path]]:
    cycles: list[list[Path]] = []
    seen_keys: set[frozenset] = set()
    state: dict[Path, int] = {}
    stack: list[Path] = []

    def visit(node: Path) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycle = stack[stack.index(nxt):]
                key = frozenset(cycle)
                if key not in seen_keys:
                    seen_keys.add(key)
                    cycles.append(list(cycle))
            elif nxt not in state:
                visit(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if node not in state:
            visit(node)
    return cycles


def _expanded_size(source: Path, graph: dict[Path, list[Path]], texts: dict[Path, str], seen: frozenset = frozenset(), depth: int = 0) -> int:
    size = len(texts.get(source, "").encode("utf-8"))
    if depth >= MAX_IMPORT_HOPS:
        return size
    for target in graph.get(source, []):
        if target not in seen and target != source:
            size += _expanded_size(target, graph, texts, seen | {source}, depth + 1)
    return size


def _max_depth(source: Path, graph: dict[Path, list[Path]], seen: set[Path]) -> int:
    best = 0
    for target in graph.get(source, []):
        if target in seen or target == source:
            continue
        best = max(best, 1 + _max_depth(target, graph, seen | {source}))
    return best


def _agents_chain(repo: Path, agents_file: Path) -> list[Path]:
    chain = []
    directory = agents_file.parent
    while True:
        candidate = directory / "AGENTS.md"
        override = directory / "AGENTS.override.md"
        if override.is_file():
            chain.append(override)
        elif candidate.is_file():
            chain.append(candidate)
        if directory == repo or repo not in directory.parents:
            break
        directory = directory.parent
    return chain


def _normalize(line: str) -> str:
    line = re.sub(r"^\s*(?:[-*+]|\d+[.)]|>|#+)\s*", "", line)
    return re.sub(r"\s+", " ", line).strip().lower()


def _repeated_lines(text: str) -> list[str]:
    counts: dict[str, int] = {}
    for raw in text.splitlines():
        line = _normalize(raw)
        if len(line) >= SHARED_LINE_MIN_CHARS:
            counts[line] = counts.get(line, 0) + 1
    return sorted(line for line, count in counts.items() if count > 1)


def _shared_lines(repo: Path, files: list[InstructionFile]) -> list[dict]:
    by_line: dict[str, list[str]] = {}
    for record in files:
        text = (repo / record.path).read_text(encoding="utf-8", errors="replace")
        for line in {_normalize(raw) for raw in text.splitlines()}:
            if len(line) >= SHARED_LINE_MIN_CHARS:
                by_line.setdefault(line, []).append(record.path)
    pairs: dict[tuple[str, str], list[str]] = {}
    for line, owners in by_line.items():
        owners = sorted(set(owners))
        for i, left in enumerate(owners):
            for right in owners[i + 1:]:
                pairs.setdefault((left, right), []).append(line)
    return [
        {"files": list(pair), "count": len(lines), "examples": sorted(lines)[:3]}
        for pair, lines in sorted(pairs.items())
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("repo", type=Path)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--strict", action="store_true", help="exit 1 on any error-severity finding")
    args = parser.parse_args(argv)
    if not args.repo.is_dir():
        parser.error(f"{args.repo} is not a directory")

    files, findings, shared = analyze(args.repo)
    repos = nested_repos(args.repo)
    if args.json:
        print(json.dumps({
            "repo": str(args.repo.resolve()),
            "files": [asdict(f) for f in files],
            "findings": [asdict(f) for f in findings],
            "shared_lines": shared,
            "repos": repos,
        }, indent=2))
    else:
        for entry in repos:
            print(f"repo {entry['path']}/  guide: {entry['guide'] or 'none'}")
        if not files:
            print("No instruction files found.")
        for f in files:
            imports = f"  imports: {', '.join(f.imports)}" if f.imports else ""
            print(f"{f.path}  [{f.kind}]  {f.lines} lines, {f.bytes} B, {f.expanded_bytes} B expanded{imports}")
        if findings:
            print()
        for finding in findings:
            where = f"{finding.path}:{finding.line}" if finding.line else finding.path
            print(f"{finding.severity.upper():7} {finding.id:25} {where}  {finding.detail}")
        for entry in shared:
            for example in entry["examples"]:
                print(f"        shared: {example[:100]}")
        errors = sum(1 for f in findings if f.severity == "error")
        print(f"\n{len(files)} file(s), {errors} error(s), {len(findings) - errors} warning(s)")
    if args.strict and any(f.severity == "error" for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
