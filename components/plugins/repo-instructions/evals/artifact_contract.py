#!/usr/bin/env python3
"""Deterministic artifact contract for the repo-instructions workflows.

This module does not run an agent. It defines what a *correct artifact* looks
like and provides a reference assembler plus validators that both the offline
suite and a future live-harness driver can reuse.

The validators turn the prose acceptance criteria in SKILL.md, agent.md, and
the rubric into executable checks:

  draft  — exact sections, <=150 lines, concrete features, detected commands,
           inline conventions selection, no unresolved template tokens
  audit  — exact report shape, per-criterion grades, summary count, evidence
           on every finding, sub-cause for below-B Currency, full replacements

Unsupported: no claim is made that a live agent follows the prose. That
requires a distribution adapter. See docs/validation-matrix.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SECTION_HEADERS = [
    "Purpose",
    "Features",
    "Architecture",
    "Commands",
    "Gotchas",
    "Conventions",
    "Reference",
]
AUDIT_CRITERIA = [
    "Commands & workflows",
    "Architecture clarity",
    "Purpose & Features clarity",
    "Non-obvious patterns",
    "Conciseness",
    "Currency",
    "Actionability",
]
GRADES = {"A", "B", "C", "D", "F", "N/A"}
BELOW_B = {"C", "D", "F"}
VAGUE_WORDS = re.compile(r"\b(stuff|things|various|misc|miscellaneous|utilities|etc\.?)\b", re.I)
NATIVE_TOKENS = ("AskUserQuestion", "${CLAUDE_PLUGIN_ROOT}", "CLAUDE.md", "Claude Code")
SOURCE_EXT = re.compile(r"\b[\w./-]+\.(?:ts|tsx|js|jsx|py|java|kt|go|rs|rb|cs)\b")
RULE_REF = re.compile(r"\bRule\s+(\d+)\b", re.I)
ANSWER_KEYS = ["Purpose", "Features", "Architecture", "Gotchas", "Conventions"]


def repo_root(start: Path) -> Path:
    cur = start.resolve()
    for _ in range(10):
        if (cur / "components").is_dir() and (cur / "README.md").is_file():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise RuntimeError(f"could not locate repo root from {start}")


def canonical_rules(path: Path) -> dict[int, str]:
    rules: dict[int, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^(\d+)\.\s+(.*\S)\s*$", line)
        if match:
            rules[int(match.group(1))] = match.group(2)
    return rules


def _expand_selection(raw: str) -> list[int]:
    numbers: list[int] = []
    for part in re.split(r"[,\s]+", raw.strip()):
        if not part:
            continue
        range_match = re.fullmatch(r"(\d+)-(\d+)", part)
        if range_match:
            start, end = int(range_match.group(1)), int(range_match.group(2))
            if start > end:
                raise ValueError(f"descending convention range: {part}")
            numbers.extend(range(start, end + 1))
        elif part.isdigit():
            numbers.append(int(part))
        else:
            raise ValueError(f"invalid convention selection token: {part!r}")
    return sorted(set(numbers))


def parse_answers(text: str) -> dict:
    """Parse the scripted answers file used by drafting fixtures."""
    result: dict = {key.lower(): [] for key in ANSWER_KEYS}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        header = re.match(r"^(Purpose|Features|Architecture|Gotchas|Conventions)\b[^:]*:\s*(.*)$", line)
        if header:
            current = header.group(1).lower()
            value = header.group(2).strip()
            if value:
                result[current].append(value)
            continue
        if line.lstrip().startswith("- "):
            if current is None:
                raise ValueError(f"bullet outside a section: {line!r}")
            result[current].append(line.lstrip()[2:].strip())
        elif current is not None and not result[current]:
            result[current].append(line.strip())
    purpose = " ".join(result.get("purpose", [])).strip()
    return {
        "purpose": purpose,
        "features": list(result.get("features", [])),
        "architecture": " ".join(result.get("architecture", [])).strip(),
        "gotchas": list(result.get("gotchas", [])),
        "conventions": _expand_selection(" ".join(result.get("conventions", []))),
    }


def node_commands(package_json: Path) -> list[str]:
    data = json.loads(package_json.read_text(encoding="utf-8"))
    scripts = data.get("scripts") or {}
    commands = ["npm install"]
    if "test" in scripts:
        commands.append("npm test")
    if "build" in scripts:
        commands.append("npm run build")
    if "start" in scripts:
        commands.append("npm start")
    return commands


def render_draft(fixture_dir: Path, *, template: Path, rules_path: Path, docs_dir: Path | None = None) -> str:
    """Assemble the reference draft from scripted answers + detected stack.

    This is a deterministic reference implementation of Step 5, used to prove
    the artifact contract is satisfiable. It is not an agent.
    """
    answers = parse_answers((fixture_dir / "answers.txt").read_text(encoding="utf-8"))
    rules = canonical_rules(rules_path)
    missing = [n for n in answers["conventions"] if n not in rules]
    if missing:
        raise ValueError(f"selected conventions not in canonical list: {missing}")

    package_json = fixture_dir / "package.json"
    if not package_json.is_file():
        raise ValueError(f"no package.json in {fixture_dir}")
    package = json.loads(package_json.read_text(encoding="utf-8"))

    conventions = "\n".join(f"- Rule {n}: {rules[n]}" for n in answers["conventions"])
    if docs_dir and docs_dir.is_dir():
        index = "\n".join(f"- `{p.relative_to(docs_dir).as_posix()}/`" for p in sorted(docs_dir.iterdir()) if p.is_dir())
        reference = index or "- _Docs directory exists; add an index._"
    else:
        reference = "- _No `docs/` directory yet; add one when documentation exists._"

    values = {
        "REPO_NAME": package.get("name") or fixture_dir.name,
        "PURPOSE": answers["purpose"],
        "FEATURES": "\n".join(f"- {item}" for item in answers["features"]),
        "ARCHITECTURE": answers["architecture"],
        "COMMANDS": "\n".join(node_commands(package_json)),
        "GOTCHAS": "\n".join(f"- {item}" for item in answers["gotchas"]),
        "CONVENTIONS": conventions,
        "REFERENCE_INDEX": reference,
    }
    text = template.read_text(encoding="utf-8")
    for token, value in values.items():
        text = text.replace("{{" + token + "}}", value)
    return text if text.endswith("\n") else text + "\n"


def _sections(text: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^## (.+?)\s*$", text, re.M))
    out = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append((match.group(1).strip(), text[match.end():end].strip()))
    return out


def _bullets(body: str) -> list[str]:
    return [line.strip()[2:].strip() for line in body.splitlines() if line.strip().startswith("- ")]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def validate_draft(
    text: str,
    *,
    required_commands: list[str] | None = None,
    canonical_rules: dict[int, str] | None = None,
) -> list[str]:
    errors: list[str] = []
    lines = text.splitlines()
    if len(lines) > 150:
        errors.append(f"draft has {len(lines)} lines; maximum is 150")
    if not text.lstrip().startswith("# "):
        errors.append("draft must start with a level-1 title")
    if "{{" in text or "}}" in text:
        errors.append("draft contains an unresolved template token")

    sections = _sections(text)
    names = [name for name, _ in sections]
    for header in SECTION_HEADERS:
        count = names.count(header)
        if count == 0:
            errors.append(f"missing exact section header '## {header}'")
        elif count > 1:
            errors.append(f"duplicate section header '## {header}'")
    extras = [name for name in names if name not in SECTION_HEADERS]
    if extras:
        errors.append(f"unexpected section header(s): {', '.join(extras)}")
    present = [name for name in names if name in SECTION_HEADERS]
    expected_order = [name for name in SECTION_HEADERS if name in present]
    if present != expected_order:
        errors.append(f"sections are out of order: {present}")

    by_name = {}
    for name, body in sections:
        by_name.setdefault(name, body)

    purpose = by_name.get("Purpose", "")
    if len(purpose.split()) < 8:
        errors.append("Purpose must be a substantive sentence, not a stub")
    if VAGUE_WORDS.search(purpose):
        errors.append("Purpose contains vague filler")

    features = _bullets(by_name.get("Features", ""))
    if len(features) < 2:
        errors.append("Features needs at least two concrete bullets")
    for feature in features:
        if len(feature.split()) < 3:
            errors.append(f"feature bullet is too vague: {feature!r}")
        elif VAGUE_WORDS.search(feature):
            errors.append(f"feature bullet uses vague filler: {feature!r}")

    architecture = by_name.get("Architecture", "")
    if not architecture:
        errors.append("Architecture is empty")
    elif not SOURCE_EXT.search(architecture):
        errors.append("Architecture must name at least one entry-point file")

    commands_body = by_name.get("Commands", "")
    fenced = re.search(r"```[^\n]*\n(.*?)```", commands_body, re.S)
    if not fenced:
        errors.append("Commands must contain a fenced command block")
    else:
        lines_cmd = {line.strip() for line in fenced.group(1).splitlines() if line.strip()}
        for command in required_commands or []:
            if command not in lines_cmd:
                errors.append(f"Commands is missing required command: {command}")

    if not _bullets(by_name.get("Gotchas", "")):
        errors.append("Gotchas needs at least one bullet")

    conventions = by_name.get("Conventions", "")
    bullets = _bullets(conventions)
    explicit = [int(n) for n in RULE_REF.findall(conventions)]
    referenced = set(explicit)
    rule_keys: dict[int, str] = {}
    if canonical_rules:
        rule_keys = {
            n: " ".join(_norm(rule_text).split()[:4])
            for n, rule_text in canonical_rules.items()
        }
        for bullet in bullets:
            normalized = _norm(bullet)
            for number, key in rule_keys.items():
                if key and key in normalized:
                    referenced.add(number)
        unknown = sorted(referenced - set(canonical_rules))
        if unknown:
            errors.append(f"Conventions references unknown rule numbers: {unknown}")
        for number in explicit:
            bullet = next((b for b in bullets if RULE_REF.search(b) and int(RULE_REF.search(b).group(1)) == number), None)
            if bullet is not None and rule_keys.get(number) and rule_keys[number] not in _norm(bullet):
                errors.append(f"Convention rule {number} is a number without its inline text")
    if len(referenced) < 5:
        errors.append(f"Conventions references {len(referenced)} canonical rules; minimum is 5")

    if not by_name.get("Reference", "").strip():
        errors.append("Reference is empty")

    for token in NATIVE_TOKENS:
        if token in text:
            errors.append(f"draft contains harness-specific token: {token}")
    return errors


def _grade_table(report: str) -> dict[str, str]:
    grades: dict[str, str] = {}
    for line in report.splitlines():
        row = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$", line)
        if not row:
            continue
        name, grade = row.group(1).strip(), row.group(2).strip()
        if name == "Criterion" or set(name) <= {"-", ":", " "}:
            continue
        grades[name] = grade
    return grades


def validate_audit_report(text: str) -> list[str]:
    errors: list[str] = []
    if "# AGENTS.md Audit Report" not in text:
        errors.append("report must contain the exact heading '# AGENTS.md Audit Report'")
    if "## Grades" not in text:
        errors.append("report must contain '## Grades'")
    if "**Summary:**" not in text:
        errors.append("report must contain a '**Summary:**' line")

    grades_section = re.search(r"^## Grades\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    grades = _grade_table(grades_section.group(1) if grades_section else "")
    for criterion in AUDIT_CRITERIA:
        if criterion not in grades:
            errors.append(f"Grades table is missing criterion: {criterion}")
        elif grades[criterion] not in GRADES:
            errors.append(f"invalid grade for {criterion}: {grades[criterion]!r}")
    extra = sorted(set(grades) - set(AUDIT_CRITERIA))
    if extra:
        errors.append(f"Grades table has invented criteria: {extra}")

    summary = re.search(r"\*\*Summary:\*\*\s+(\d+)\s+of\s+(\d+)\s+criteria below B\.", text)
    if not summary:
        errors.append("Summary must read '<X> of <N> criteria below B.'")
    else:
        reported, denominator = int(summary.group(1)), int(summary.group(2))
        scored = [g for g in grades.values() if g != "N/A"]
        actual = sum(1 for g in scored if g in BELOW_B)
        if denominator != len(scored):
            errors.append(f"Summary denominator {denominator} != scored criteria {len(scored)}")
        if reported != actual:
            errors.append(f"Summary count {reported} != actual below-B count {actual}")

    not_scored = re.search(r"^## Not scored.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not not_scored:
        errors.append("report must contain '## Not scored (with reason)'")
    else:
        for criterion, grade in grades.items():
            if grade == "N/A" and criterion not in not_scored.group(1):
                errors.append(f"N/A criterion lacks a reason in Not scored: {criterion}")

    findings = list(re.finditer(r"^(\d+)\.\s+\*\*(.+?)\*\*:\s*(.*)$", text, re.M))
    if not findings:
        errors.append("report must contain at least one numbered finding")
    if len(findings) > 10:
        errors.append(f"report lists {len(findings)} findings; maximum is 10")
    for index, match in enumerate(findings):
        next_finding = findings[index + 1].start() if index + 1 < len(findings) else len(text)
        next_heading = re.search(r"^## ", text[match.end():], re.M)
        next_section = match.end() + next_heading.start() if next_heading else len(text)
        block = text[match.start():min(next_finding, next_section)]
        if "*Reason:*" not in block:
            errors.append(f"finding {match.group(1)} lacks '*Reason:*'")
        if "*Evidence:*" not in block:
            errors.append(f"finding {match.group(1)} lacks '*Evidence:*'")

    if grades.get("Currency", "B") in BELOW_B:
        if "repo drift:" not in text and "convention drift:" not in text:
            errors.append("below-B Currency requires the 'repo drift' or 'convention drift' sub-cause")

    if "## Suggested replacements" not in text:
        errors.append("report must contain '## Suggested replacements'")
    replacement_headers = re.findall(r"^###\s+(.+?)\s*$", text, re.M)
    for header in replacement_headers:
        end = text.find("\n### ", text.find(f"### {header}") + 1)
        block = text[text.find(f"### {header}"):end if end > 0 else len(text)]
        fenced = re.search(r"```[^\n]*\n(.*?)```", block, re.S)
        if not fenced:
            errors.append(f"replacement for {header} is not a fenced full-section block")
        elif not re.search(rf"^##\s+{re.escape(header)}\s*$", fenced.group(1), re.M):
            errors.append(f"replacement for {header} does not start with '## {header}'")

    return errors


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Validate a produced AGENTS.md or audit report.")
    parser.add_argument("path", type=Path)
    parser.add_argument("--kind", choices=["draft", "audit"], required=True)
    args = parser.parse_args()
    ROOT = repo_root(Path(__file__).resolve().parent)
    content = args.path.read_text(encoding="utf-8")
    rules_path = ROOT / "components" / "skills" / "draft-repo-instructions" / "references" / "conventions.md"
    rules = canonical_rules(rules_path) if rules_path.is_file() else None
    problems = validate_draft(content, canonical_rules=rules) if args.kind == "draft" else validate_audit_report(content)
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        sys.exit(1)
    print(f"[PASS] {args.kind} artifact satisfies its contract: {args.path}")
