#!/usr/bin/env python3
"""Validate a docs re-evaluation or drift report against references/report-format.md.

Usage:
    report_contract.py <report.md> [--json]

Exit status: 0 when the report satisfies the contract, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECTIONS = ["## Summary", "## Gates", "## Grades", "## Findings", "## Proposed changes"]
GATES = ["G1 Pointer", "G2 Files exist", "G3 Nothing lost", "G4 No invention"]
CRITERIA = ["Commands", "Architecture", "Conventions", "Gotchas", "Currency", "Economy", "One home per fact", "README usefulness"]
GRADES = {"A", "B", "C", "D", "F", "N/A"}
SEVERITIES = ["critical", "major", "minor"]


def _section(text: str, heading: str) -> str:
    start = text.find(heading + "\n")
    if start < 0:
        return ""
    start += len(heading) + 1
    nxt = [text.find(h + "\n", start) for h in SECTIONS if text.find(h + "\n", start) > 0]
    return text[start:min(nxt)] if nxt else text[start:]


def _rows(section: str) -> list[list[str]]:
    rows = []
    for line in section.splitlines():
        line = line.strip()
        if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", line):
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows[1:]  # drop header


def _summary_value(summary: str, label: str) -> str | None:
    match = re.search(rf"^- {re.escape(label)}:\s*(.+)$", summary, re.M)
    return match.group(1).strip() if match else None


def _findings(text: str, errors: list[str]) -> list[str]:
    """Validate numbered findings and return their numbers."""
    findings_text = _section(text, "## Findings")
    blocks = re.split(r"^### (\d+)\. ", findings_text, flags=re.M)
    numbers, bodies = blocks[1::2], blocks[2::2]
    if [int(n) for n in numbers] != list(range(1, len(numbers) + 1)):
        errors.append(f"findings must be numbered 1..N; found {numbers}")
    severities = []
    for number, body in zip(numbers, bodies):
        for field in ("File", "Severity", "Evidence", "Fix"):
            match = re.search(rf"^- \*\*{field}:\*\*\s*(\S.*)$", body, re.M)
            if not match:
                errors.append(f"finding {number} is missing **{field}:**")
            elif field == "Severity":
                value = match.group(1).strip()
                if value not in SEVERITIES:
                    errors.append(f"finding {number} has severity {value!r}; use one of {SEVERITIES}")
                severities.append(value)
    ranks = [SEVERITIES.index(s) for s in severities if s in SEVERITIES]
    if ranks != sorted(ranks):
        errors.append("findings must be ordered critical, then major, then minor")
    return numbers


DRIFT_SECTIONS = ["## Summary", "## Findings", "## Proposed changes"]


def validate_drift(text: str) -> list[str]:
    errors: list[str] = []
    positions = [text.find(h + "\n") for h in DRIFT_SECTIONS]
    for heading, pos in zip(DRIFT_SECTIONS, positions):
        if pos < 0:
            errors.append(f"missing section {heading!r}")
    if errors:
        return errors
    if positions != sorted(positions):
        errors.append("sections are out of order")
    numbers = _findings(text, errors)
    if not _section(text, "## Proposed changes").strip():
        errors.append("'## Proposed changes' is empty; write 'None.' if nothing should change")
    summary = _section(text, "## Summary")
    for label in ("Range", "Changed files", "Docs affected"):
        if _summary_value(summary, label) is None:
            errors.append(f"summary is missing '{label}'")
    actual = _summary_value(summary, "Findings")
    if actual != str(len(numbers)):
        errors.append(f"summary 'Findings' is {actual!r}; findings say {str(len(numbers))!r}")
    return errors


def validate(text: str) -> list[str]:
    if re.match(r"^# Docs drift: \S", text):
        return validate_drift(text)
    errors: list[str] = []
    if not re.match(r"^# Docs re-evaluation: \S", text):
        errors.append("report must start with '# Docs re-evaluation: <repo name>'")

    positions = [text.find(h + "\n") for h in SECTIONS]
    for heading, pos in zip(SECTIONS, positions):
        if pos < 0:
            errors.append(f"missing section {heading!r}")
    present = [p for p in positions if p >= 0]
    if present != sorted(present):
        errors.append("sections are out of order")
    if errors:
        return errors

    gates = _rows(_section(text, "## Gates"))
    gate_names = [r[0] for r in gates]
    if gate_names != GATES:
        errors.append(f"gates table must list exactly {GATES}; found {gate_names}")
    for row in gates:
        if len(row) < 3 or row[1] not in {"yes", "no"} or not row[2]:
            errors.append(f"gate row needs Holds yes/no and evidence: {row}")
    holding = sum(1 for r in gates if len(r) > 1 and r[1] == "yes")

    grades = _rows(_section(text, "## Grades"))
    names = [r[1] if len(r) > 1 else "" for r in grades]
    if names != CRITERIA:
        errors.append(f"grades table must list exactly {CRITERIA} in order; found {names}")
    graded = 0
    at_b = 0
    for row in grades:
        if len(row) < 4 or row[2] not in GRADES or not row[3]:
            errors.append(f"grade row needs a grade in {sorted(GRADES)} and evidence: {row}")
            continue
        if row[2] != "N/A":
            graded += 1
            at_b += row[2] in {"A", "B"}

    numbers = _findings(text, errors)
    failing = (len(gates) - holding) + (graded - at_b)
    if failing and not numbers:
        errors.append("gate failures or grades below B need at least one finding")

    proposed = _section(text, "## Proposed changes").strip()
    if not proposed:
        errors.append("'## Proposed changes' is empty; write 'None.' if nothing should change")

    summary = _section(text, "## Summary")
    expected = {
        "Gates holding": f"{holding} of 4",
        "Criteria at B or above": f"{at_b} of {graded}",
        "Findings": str(len(numbers)),
    }
    for label, value in expected.items():
        actual = _summary_value(summary, label)
        if actual != value:
            errors.append(f"summary '{label}' is {actual!r}; tables say {value!r}")
    for label in ("Files reviewed", "Checker"):
        if _summary_value(summary, label) is None:
            errors.append(f"summary is missing '{label}'")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    errors = validate(Path(args.report).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors}, indent=2))
    else:
        for e in errors:
            print(f"[FAIL] {e}")
        print("report contract: " + ("ok" if not errors else f"{len(errors)} error(s)"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
