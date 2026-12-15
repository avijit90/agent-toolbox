#!/usr/bin/env python3
"""Structural checks for a repository's knowledge base.

Checks the glossary or glossary map, docs/adr/, and the selected
implementation-map directory when they exist. Agent guidance must point at
each one. The skill's evidence rule covers whether a definition or rationale
is true.

Usage:
    check_knowledge.py <repo-dir> [--glossary <path>] [--implementation-dir <path>] [--json]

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
from urllib.parse import unquote

ADR_NAME = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
ADR_STATUS = re.compile(r"^Status:\s*(proposed|accepted|rejected|deprecated|superseded by \S.*)\s*$", re.I | re.M)
ADR_SECTIONS = ("## Context", "## Decision", "## Consequences")
DEFAULT_IMPLEMENTATION_DIR = "docs/features"
FEATURE_SECTIONS = ("## Entry points", "## Flow", "## Key files", "## Tests")
GLOSSARY_ENTRY = re.compile(r"^(- )?\*\*([^*]+)\*\*:[ \t]*(.*)$")
GLOSSARY_NOTE = re.compile(r"^(_Avoid_|\*Avoid\*):", re.I)
GLOSSARY_MAP = "GLOSSARY-MAP.md"
GLOSSARY_DESTINATIONS = (
    (GLOSSARY_MAP, f"docs/{GLOSSARY_MAP}"),
    ("docs/GLOSSARY.md", "GLOSSARY.md"),
)
LINK = re.compile(r"\[[^\]]*\]\((<[^>\n]+>|[^)\s]+)\)")
REPO_PATH = re.compile(r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?)`")
NON_ADR_FILES = {"INDEX.md", "README.md", "index.md", "template.md", "adr-template.md", "0000-template.md"}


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


def _local_link_path(target: str) -> str:
    target = target.removeprefix("<").removesuffix(">")
    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("//"):
        return ""
    return unquote(target.partition("#")[0])


def check_links_and_paths(repo: Path, path: Path, out: list[Finding]) -> None:
    text = _outside_code(path.read_text(encoding="utf-8"))
    for target in LINK.findall(text):
        local = _local_link_path(target)
        if local and not (path.parent / local).resolve().exists():
            out.append(Finding("broken-link", "error", _rel(repo, path), f"link target does not exist: {target}"))
    for ref in sorted(set(REPO_PATH.findall(text))):
        first = ref.split("/", 1)[0]
        if (repo / first).exists() and not (repo / ref.rstrip("/")).exists():
            out.append(Finding("stale-path", "error", _rel(repo, path), f"`{ref}` does not exist"))


def glossary_entries(text: str) -> list[tuple[str, str, bool]]:
    entries = []
    continuation = None
    for line in _outside_code(text).splitlines():
        line = line.strip()
        match = GLOSSARY_ENTRY.fullmatch(line)
        if match:
            bullet, term, inline = match.groups()
            definition = [inline] if inline else []
            entries.append((term.strip(), definition, bool(bullet)))
            continuation = None if bullet else definition
        elif not line or line.startswith(("#", "- ")) or GLOSSARY_NOTE.match(line):
            continuation = None
        elif continuation is not None:
            continuation.append(line)
    return [(term, " ".join(definition), bullet) for term, definition, bullet in entries]


def check_glossary(repo: Path, path: Path, out: list[Finding]) -> None:
    text = path.read_text(encoding="utf-8")
    rel = _rel(repo, path)
    if not text.startswith("# "):
        out.append(Finding("glossary-title", "error", rel, "glossary must start with a level-1 title"))
    entries = glossary_entries(text)
    if not entries:
        out.append(Finding("glossary-empty", "error", rel, "no entries in the form **Term**: or - **Term**: definition"))
    lowered = [term.casefold() for term, _, _ in entries]
    dupes = sorted({t for t in lowered if lowered.count(t) > 1})
    if dupes:
        out.append(Finding("glossary-duplicate", "error", rel, f"duplicate terms: {dupes}"))
    if all(bullet for _, _, bullet in entries) and lowered != sorted(lowered):
        out.append(Finding("glossary-unsorted", "error", rel, "entries must be sorted alphabetically"))
    for term, definition, _ in entries:
        if len(definition.split()) < 4:
            out.append(Finding("glossary-thin", "error", rel, f"definition of {term!r} is too short to be useful"))
    check_links_and_paths(repo, path, out)


def check_glossary_map(repo: Path, path: Path, out: list[Finding]) -> None:
    text = _outside_code(path.read_text(encoding="utf-8"))
    rel = _rel(repo, path)
    if not text.startswith("# "):
        out.append(Finding("glossary-map-title", "error", rel, "glossary map must start with a level-1 title"))
    contexts = re.search(r"^## Contexts[ \t]*\n(.*?)(?=^#{1,2} |\Z)", text, re.I | re.M | re.S)
    destinations = set()
    for target in LINK.findall(contexts[1] if contexts else text):
        local = Path(_local_link_path(target))
        destination = (path.parent / local).resolve()
        if (local.is_absolute() or local.suffix.lower() != ".md"
                or not destination.is_relative_to(repo)
                or destination.name.casefold() == GLOSSARY_MAP.casefold()
                or destination.is_dir()):
            out.append(Finding("glossary-map-target", "error", rel, f"context must link to a glossary in this repository: {target}"))
            continue
        destinations.add(destination)
    if len(destinations) < 2:
        out.append(Finding("glossary-map-contexts", "error", rel, "link at least two distinct context glossaries"))
    check_links_and_paths(repo, path, out)
    for destination in sorted(destinations):
        if destination.is_file():
            check_glossary(repo, destination, out)


def _glossary_pointer(text: str, target: str) -> bool:
    if any(Path(_local_link_path(link)).as_posix() == target for link in LINK.findall(text)):
        return True
    # Keep existing pointers written as plain paths or inline code.
    pattern = rf"(?<![\w./-])(?:\./)?{re.escape(target)}(?![\w/-]|\.[\w.])"
    return re.search(pattern, LINK.sub("", text)) is not None


def select_glossary(repo: Path, guidance: str) -> Path | None:
    for group in GLOSSARY_DESTINATIONS:
        paths = (repo / spelling for name in group for spelling in (name, name.lower()))
        existing = [path for path in paths if path.is_file()]
        if existing:
            return next((path for path in existing if _glossary_pointer(guidance, _rel(repo, path))), existing[0])
    return None


def navigation_index(directory: Path) -> Path:
    candidates = [directory / name for name in ("INDEX.md", "README.md", "index.md")]
    entries = {p.name: p for p in directory.iterdir() if p.is_file()}
    return next((entries[path.name] for path in candidates if path.name in entries), candidates[0])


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
            out.append(Finding("adr-status", "error", rel, "needs 'Status: proposed|accepted|rejected|deprecated|superseded by NNNN'"))
        missing = [s for s in ADR_SECTIONS if s not in text]
        if missing:
            # Older ADRs may predate the template; never rewrite history to satisfy a check.
            out.append(Finding("adr-sections", "warn", rel, f"missing sections: {missing}"))
        check_links_and_paths(repo, path, out)
    numbers = [n for n, _ in records]
    if len(numbers) != len(set(numbers)):
        out.append(Finding("adr-numbering", "error", "docs/adr", f"ADR identities must be unique; found repeated numbers in {numbers}"))
    elif numbers and numbers != list(range(min(numbers), max(numbers) + 1)):
        out.append(Finding("adr-numbering-gap", "warn", "docs/adr", f"historical ADR numbering has gaps: {numbers}; preserve identities and number new records after the highest existing number"))
    index = navigation_index(adr_dir)
    if sum(p.is_file() and p.name in {"INDEX.md", "README.md", "index.md"} for p in adr_dir.iterdir()) > 1:
        out.append(Finding("index-duplicate", "error", _rel(repo, adr_dir), "multiple navigation indexes; reconcile one canonical index and repair links"))
    if records:
        if not index.is_file():
            out.append(Finding("adr-index-missing", "error", "docs/adr/INDEX.md", "INDEX.md must index every ADR (an established README.md index is also supported)"))
        else:
            listed = set(LINK.findall(index.read_text(encoding="utf-8")))
            for _, path in records:
                if path.name not in listed:
                    out.append(Finding("adr-not-indexed", "error", _rel(repo, index), f"{path.name} is not linked from the index"))
            check_links_and_paths(repo, index, out)
    return True


def check_features(repo: Path, out: list[Finding], implementation_dir: str) -> bool:
    feature_dir = repo / implementation_dir
    if not feature_dir.is_dir():
        return False
    maps = [p for p in sorted(feature_dir.glob("*.md")) if p.name not in {"README.md", "INDEX.md", "index.md"}]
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
    index = navigation_index(feature_dir)
    if sum(p.is_file() and p.name in {"INDEX.md", "README.md", "index.md"} for p in feature_dir.iterdir()) > 1:
        out.append(Finding("index-duplicate", "error", _rel(repo, feature_dir), "multiple navigation indexes; reconcile one canonical index and repair links"))
    if maps:
        if not index.is_file():
            out.append(Finding("feature-index-missing", "error", _rel(repo, index), "index must list every implementation map"))
        else:
            listed = set(LINK.findall(index.read_text(encoding="utf-8")))
            for path in maps:
                if path.name not in listed:
                    out.append(Finding("feature-not-indexed", "error", _rel(repo, index), f"{path.name} is not linked from the index"))
    return True


def check_pointers(
    guidance: Path, text: str | None, glossary: str | None, present: dict[str, bool],
    out: list[Finding], implementation_dir: str,
) -> None:
    if text is None:
        if glossary or any(present.values()):
            out.append(Finding("agents-missing", "warn", "AGENTS.md", "no AGENTS.md or CLAUDE.md to point at the knowledge base"))
        return
    if glossary and not _glossary_pointer(text, glossary):
        out.append(Finding("pointer-missing", "error", guidance.name, f"{guidance.name} does not point at {glossary}"))
    targets = {"adr": "docs/adr", "features": implementation_dir}
    for key, target in targets.items():
        if present[key] and target not in text:
            out.append(Finding("pointer-missing", "error", guidance.name, f"{guidance.name} does not point at {target}"))


def check(repo: Path, implementation_dir: str = DEFAULT_IMPLEMENTATION_DIR, glossary: Path | None = None) -> list[Finding]:
    repo = repo.resolve()
    out: list[Finding] = []
    guidance = repo / "AGENTS.md"
    if not guidance.is_file() and (repo / "CLAUDE.md").is_file():
        guidance = repo / "CLAUDE.md"
    guidance_text = _outside_code(guidance.read_text(encoding="utf-8")) if guidance.is_file() else None
    destination = repo / glossary if glossary else select_glossary(repo, guidance_text or "")
    glossary_target = None
    if destination:
        if not destination.is_file() or not destination.resolve().is_relative_to(repo):
            out.append(Finding("glossary-missing", "error", str(glossary or _rel(repo, destination)), "expected a glossary or glossary map file within the repository"))
        else:
            glossary_target = _rel(repo, destination)
            if destination.name.casefold() == GLOSSARY_MAP.casefold():
                check_glossary_map(repo, destination, out)
            else:
                check_glossary(repo, destination, out)
    present = {
        "adr": check_adrs(repo, out),
        "features": check_features(repo, out, implementation_dir),
    }
    if destination is None and not any(present.values()):
        out.append(Finding("nothing-to-check", "error", "docs", f"no glossary, glossary map, docs/adr/, or {implementation_dir}/ found"))
    check_pointers(guidance, guidance_text, glossary_target, present, out, implementation_dir)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo")
    parser.add_argument("--glossary", type=Path, help="glossary or glossary map file relative to the repository")
    parser.add_argument(
        "--implementation-dir",
        type=Path,
        default=Path(DEFAULT_IMPLEMENTATION_DIR),
        help="implementation-map directory relative to the repository (default: %(default)s)",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"not a directory: {repo}", file=sys.stderr)
        return 2
    implementation_dir = args.implementation_dir
    if not implementation_dir.parts or implementation_dir.is_absolute() or ".." in implementation_dir.parts:
        print("--implementation-dir must name a directory within the repository", file=sys.stderr)
        return 2
    if args.glossary is not None and (
            not args.glossary.parts or args.glossary.is_absolute() or ".." in args.glossary.parts):
        print("--glossary must name a file within the repository", file=sys.stderr)
        return 2
    findings = check(repo, implementation_dir.as_posix(), args.glossary)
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
