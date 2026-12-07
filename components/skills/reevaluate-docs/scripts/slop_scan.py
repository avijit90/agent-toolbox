#!/usr/bin/env python3
"""Find phrase-level slop candidates in a repository's docs.

Scans AGENTS.md, CLAUDE.md, README.md (root and nested), other agents' rule
files, and Markdown under docs/. Fenced code blocks and inline code are
ignored. Every hit is a candidate: judge it in context using
references/slop-patterns.md before reporting it.

Usage:
    slop_scan.py <repo-dir> [--json]

Exit status: 0 always for a valid directory (findings are candidates, not
failures), 2 on bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

CATEGORIES: dict[str, tuple[str, ...]] = {
    "generic-advice": (
        r"write clean code", r"follow(?:ing)? best practices", r"handle errors appropriately",
        r"write (?:unit )?tests for (?:all )?new", r"use meaningful (?:variable )?names",
        r"keep (?:the )?code (?:clean|readable|maintainable)",
    ),
    "invented-section": (
        r"^#+\s*common development tasks", r"^#+\s*tips for development", r"^#+\s*support and documentation",
    ),
    "signposting": (
        r"this (?:section|document) (?:describes|explains|covers|provides)", r"below you will find",
        r"in this (?:section|document),? we will", r"it(?:'s| is) worth noting(?: that)?",
        r"it is important to note(?: that)?",
    ),
    "hype": (
        r"\brobust\b", r"\bseamless(?:ly)?\b", r"\bpowerful\b", r"\bcomprehensive\b", r"\bcutting[- ]edge\b",
        r"\bblazing(?:ly)? fast\b", r"\beffortless(?:ly)?\b", r"\bworld[- ]class\b", r"\bstate[- ]of[- ]the[- ]art\b",
    ),
    "generated-tell": (
        r"\bdelve\b", r"\bleverag(?:e|es|ing)\b", r"\butiliz(?:e|es|ing)\b", r"\bharness(?:es|ing)? the\b",
        r"\bunlock(?:s|ing)? the\b", r"\bempower(?:s|ing)?\b", r"\bstreamlin(?:e|es|ed|ing)\b",
        r"navigat(?:e|ing) the complexit", r"a testament to", r"in today's fast[- ]paced",
    ),
    "padding": (
        r"\bin order to\b", r"please make sure to", r"\bbasically\b", r"\bessentially\b",
    ),
}
COMPILED = {cat: [re.compile(p, re.I | re.M) for p in pats] for cat, pats in CATEGORIES.items()}

ROOT_FILES = ("AGENTS.md", "CLAUDE.md", "README.md", "GEMINI.md", ".cursorrules", ".windsurfrules", ".clinerules")
NESTED_NAMES = {"AGENTS.md", "CLAUDE.md"}
RULE_DIRS = (".cursor/rules", ".windsurf/rules")
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "target"}


@dataclass
class Candidate:
    file: str
    line: int
    category: str
    phrase: str
    text: str


def docs_in_scope(repo: Path) -> list[Path]:
    found: set[Path] = set()
    for name in ROOT_FILES:
        if (repo / name).is_file():
            found.add(repo / name)
    copilot = repo / ".github" / "copilot-instructions.md"
    if copilot.is_file():
        found.add(copilot)
    for rel in RULE_DIRS:
        if (repo / rel).is_dir():
            found.update(p for p in (repo / rel).rglob("*") if p.is_file())
    if (repo / "docs").is_dir():
        found.update(p for p in (repo / "docs").rglob("*.md") if p.is_file())
    for path in repo.rglob("*"):
        if path.name in NESTED_NAMES and path.is_file() and not (set(path.relative_to(repo).parts) & SKIP_DIRS):
            found.add(path)
    return sorted(found)


def prose_lines(text: str):
    """Yield (line_number, line) outside fenced code, with inline code blanked."""
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield number, re.sub(r"`[^`]*`", "``", line)


def scan(repo: Path) -> list[Candidate]:
    out: list[Candidate] = []
    for path in docs_in_scope(repo):
        rel = str(path.relative_to(repo))
        for number, line in prose_lines(path.read_text(encoding="utf-8", errors="replace")):
            for category, patterns in COMPILED.items():
                for pattern in patterns:
                    match = pattern.search(line)
                    if match:
                        out.append(Candidate(rel, number, category, match.group(0), line.strip()[:160]))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"not a directory: {repo}", file=sys.stderr)
        return 2
    candidates = scan(repo)
    if args.json:
        print(json.dumps({"files": [str(p.relative_to(repo)) for p in docs_in_scope(repo)],
                          "candidates": [asdict(c) for c in candidates]}, indent=2))
    else:
        for c in candidates:
            print(f"{c.file}:{c.line}: [{c.category}] {c.phrase!r}: {c.text}")
        print(f"{len(candidates)} candidate(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
