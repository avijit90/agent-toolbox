#!/usr/bin/env python3
"""Structural checks for a repository's docs/ knowledge base.

Checks docs/GLOSSARY.md, docs/adr/, and docs/features/ when they exist, and
that AGENTS.md points at each one. It checks shape and references, not whether
a definition or rationale is true; the skill's evidence rule covers that.

Usage:
    check_knowledge.py <repo-dir> [--json]

Exit status: 0 when there are no errors (warnings allowed), 1 otherwise,
2 on bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ADR_NAME = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
ADR_STATUS = re.compile(r"^Status:\s*(proposed|accepted|deprecated|superseded by \S.*)\s*$", re.I | re.M)
ADR_SECTIONS = ("## Context", "## Decision", "## Consequences")
FEATURE_SECTIONS = ("## Entry points", "## Flow", "## Key files", "## Tests")
GLOSSARY_ENTRY = re.compile(r"^- \*\*([^*]+)\*\*:\s*(.*)$")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
REPO_PATH = re.compile(r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?)`")
NON_ADR_FILES = {"README.md", "template.md", "adr-template.md", "0000-template.md"}


@dataclass
class Finding:
    id: str
    severity: str
    file: str
    message: str


def _rel(repo: Path, path: Path) -> str:
    return str(path.relative_to(repo))


def _outside_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check_links_and_paths(repo: Path, path: Path, out: list[Finding]) -> None:
    text = _outside_code(path.read_text(encoding="utf-8"))
    for target in LINK.findall(text):
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        local = target.split("#", 1)[0]
        if local and not (path.parent / local).resolve().exists():
            out.append(Finding("broken-link", "error", _rel(repo, path), f"link target does not exist: {target}"))
    for ref in sorted(set(REPO_PATH.findall(text))):
        first = ref.split("/", 1)[0]
        if (repo / first).exists() and not (repo / ref.rstrip("/")).exists():
            out.append(Finding("stale-path", "error", _rel(repo, path), f"`{ref}` does not exist"))


def check_glossary(repo: Path, out: list[Finding]) -> bool:
    path = repo / "docs" / "GLOSSARY.md"
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    rel = _rel(repo, path)
    if not text.startswith("# "):
        out.append(Finding("glossary-title", "error", rel, "GLOSSARY.md must start with a level-1 title"))
    entries = [GLOSSARY_ENTRY.match(ln) for ln in text.splitlines()]
    entries = [m for m in entries if m]
    if not entries:
        out.append(Finding("glossary-empty", "error", rel, "no entries in the form `- **Term**: definition`"))
        return True
    terms = [m.group(1).strip() for m in entries]
    lowered = [t.lower() for t in terms]
    dupes = sorted({t for t in lowered if lowered.count(t) > 1})
    if dupes:
        out.append(Finding("glossary-duplicate", "error", rel, f"duplicate terms: {dupes}"))
    if lowered != sorted(lowered):
        out.append(Finding("glossary-unsorted", "error", rel, "entries must be sorted alphabetically"))
    for term, match in zip(terms, entries):
        if len(match.group(2).split()) < 4:
            out.append(Finding("glossary-thin", "error", rel, f"definition of {term!r} is too short to be useful"))
    check_links_and_paths(repo, path, out)
    return True


def check_adrs(repo: Path, out: list[Finding]) -> bool:
    adr_dir = repo / "docs" / "adr"
    if not adr_dir.is_dir():
        return False
    records = []
    for path in sorted(adr_dir.glob("*.md")):
        if path.name in NON_ADR_FILES:
            continue
        rel = _rel(repo, path)
        match = ADR_NAME.match(path.name)
        if not match:
            out.append(Finding("adr-filename", "error", rel, "ADR files must be named NNNN-kebab-case-title.md"))
            continue
        number = int(match.group(1))
        records.append((number, path))
        text = path.read_text(encoding="utf-8")
        title = re.match(r"^# (\d+)\. \S", text)
        if not title or int(title.group(1)) != number:
            out.append(Finding("adr-title", "error", rel, f"title must be '# {number}. <Title>'"))
        if not ADR_STATUS.search(text):
            out.append(Finding("adr-status", "error", rel, "needs 'Status: proposed|accepted|deprecated|superseded by NNNN'"))
        missing = [s for s in ADR_SECTIONS if s not in text]
        if missing:
            # Older ADRs may predate the template; never rewrite history to satisfy a check.
            out.append(Finding("adr-sections", "warn", rel, f"missing sections: {missing}"))
        check_links_and_paths(repo, path, out)
    numbers = [n for n, _ in records]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        out.append(Finding("adr-numbering", "error", "docs/adr", f"ADR numbers must run 1..N without gaps or repeats; found {numbers}"))
    index = adr_dir / "README.md"
    if records:
        if not index.is_file():
            out.append(Finding("adr-index-missing", "error", "docs/adr/README.md", "docs/adr/README.md must index every ADR"))
        else:
            listed = set(LINK.findall(index.read_text(encoding="utf-8")))
            for _, path in records:
                if path.name not in listed:
                    out.append(Finding("adr-not-indexed", "error", "docs/adr/README.md", f"{path.name} is not linked from the index"))
            check_links_and_paths(repo, index, out)
    return True


def check_features(repo: Path, out: list[Finding]) -> bool:
    feature_dir = repo / "docs" / "features"
    if not feature_dir.is_dir():
        return False
    maps = [p for p in sorted(feature_dir.glob("*.md")) if p.name != "README.md"]
    for path in maps:
        rel = _rel(repo, path)
        text = path.read_text(encoding="utf-8")
        if not text.startswith("# "):
            out.append(Finding("feature-title", "error", rel, "feature map must start with a level-1 title"))
        missing = [s for s in FEATURE_SECTIONS if s not in text]
        if missing:
            out.append(Finding("feature-sections", "error", rel, f"missing sections: {missing}"))
        if len(text.splitlines()) > 120:
            out.append(Finding("feature-long", "warn", rel, "over 120 lines; consider splitting the feature"))
        check_links_and_paths(repo, path, out)
    index = feature_dir / "README.md"
    if maps:
        if not index.is_file():
            out.append(Finding("feature-index-missing", "error", "docs/features/README.md", "docs/features/README.md must list every feature map"))
        else:
            listed = set(LINK.findall(index.read_text(encoding="utf-8")))
            for path in maps:
                if path.name not in listed:
                    out.append(Finding("feature-not-indexed", "error", "docs/features/README.md", f"{path.name} is not linked from the index"))
    return True


def check_pointers(repo: Path, present: dict[str, bool], out: list[Finding]) -> None:
    agents = repo / "AGENTS.md"
    if not agents.is_file():
        if any(present.values()):
            out.append(Finding("agents-missing", "warn", "AGENTS.md", "no AGENTS.md to point at the knowledge base"))
        return
    text = agents.read_text(encoding="utf-8")
    targets = {"glossary": "docs/GLOSSARY.md", "adr": "docs/adr", "features": "docs/features"}
    for key, target in targets.items():
        if present[key] and target not in text:
            out.append(Finding("pointer-missing", "error", "AGENTS.md", f"AGENTS.md does not point at {target}"))


def check(repo: Path) -> list[Finding]:
    out: list[Finding] = []
    present = {
        "glossary": check_glossary(repo, out),
        "adr": check_adrs(repo, out),
        "features": check_features(repo, out),
    }
    if not any(present.values()):
        out.append(Finding("nothing-to-check", "error", "docs", "no docs/GLOSSARY.md, docs/adr/, or docs/features/ found"))
    check_pointers(repo, present, out)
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
    findings = check(repo)
    errors = [f for f in findings if f.severity == "error"]
    if args.json:
        print(json.dumps({"ok": not errors, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f"[{f.severity.upper():5}] {f.id:20} {f.file}: {f.message}")
        print(f"{len(errors)} error(s), {len(findings) - len(errors)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
