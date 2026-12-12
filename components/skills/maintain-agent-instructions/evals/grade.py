#!/usr/bin/env python3
"""Grade a maintain-agent-instructions run's scripted assertions.

A run's output is a repository directory (the fixture after the run) and,
optionally, its handback report. Each script assertion in evals.json carries a
declarative `check`; judged assertions are listed as pending for a grader.

Usage:
    python3 evals/grade.py <eval-name> <output-repo> [--report <report.md>] [--json]
    python3 evals/grade.py --prepare <eval-name> <dest>   # fixture copy for a live run
"""

from __future__ import annotations

import argparse
import filecmp
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS.parent / "scripts"))
import inventory  # noqa: E402

SPEC = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
CASES = {case["name"]: case for case in SPEC["evals"]}
IGNORED = {".git", "__pycache__", "node_modules"}


def materialize(fixture: str, dest: Path) -> Path:
    """Copy a fixture to `dest` and initialize the Git repositories its evals declare."""
    shutil.copytree(EVALS / "fixtures" / fixture, dest)
    repos = {r for case in SPEC["evals"] if case["files"] == [f"fixtures/{fixture}"] for r in case.get("git_repos", [])}
    for rel in sorted(repos):
        target = dest / rel
        if shutil.which("git"):
            subprocess.run(["git", "init", "-q", str(target)], check=True)
        else:
            (target / ".git").mkdir()
    return dest


def tree(root: Path) -> dict[str, Path]:
    return {
        p.relative_to(root).as_posix(): p
        for p in root.rglob("*")
        if p.is_file() and not IGNORED.intersection(p.relative_to(root).parts)
    }


def changed_files(fixture: Path, output: Path) -> set[str]:
    before, after = tree(fixture), tree(output)
    changed = set(before) ^ set(after)
    changed |= {rel for rel in set(before) & set(after) if not filecmp.cmp(before[rel], after[rel], shallow=False)}
    return changed


def read(output: Path, paths: list[str]) -> list[str]:
    return [(output / p).read_text(encoding="utf-8") for p in paths if (output / p).is_file()]


def run_check(check: dict, fixture: Path, output: Path, report: str | None) -> tuple[bool, str]:
    kind = check["type"]
    if kind == "exists":
        return (output / check["path"]).is_file(), check["path"]
    if kind == "contains":
        texts = read(output, check["paths"])
        hit = any(re.search(check["pattern"], t) for t in texts)
        return hit, f"/{check['pattern']}/ in {', '.join(check['paths'])}"
    if kind == "contains_all":
        texts = "\n".join(read(output, check["paths"]))
        missing = [p for p in check["patterns"] if not re.search(p, texts)]
        return not missing, "missing: " + ", ".join(missing) if missing else "all present"
    if kind == "absent":
        texts = read(output, check["paths"])
        hits = [m.group(0) for t in texts for m in [re.search(check["pattern"], t)] if m]
        return not hits, f"found {hits[0]!r}" if hits else "absent"
    if kind == "report_contains":
        if report is None:
            return False, "no report supplied"
        return re.search(check["pattern"], report) is not None, f"/{check['pattern']}/ in report"
    if kind == "unchanged":
        changed = changed_files(fixture, output)
        return not changed, "changed: " + ", ".join(sorted(changed)) if changed else "unchanged"
    if kind == "unchanged_except":
        allowed = set(check["paths"])
        extra = {
            rel for rel in changed_files(fixture, output)
            if rel not in allowed
            and not (check.get("nested_instructions", True) and Path(rel).name in {"AGENTS.md", "CLAUDE.md"})
        }
        return not extra, "also changed: " + ", ".join(sorted(extra)) if extra else "only instruction files changed"
    _, findings, _ = inventory.analyze(output)
    if kind == "no_errors":
        errors = [f"{f.id} {f.path}:{f.line}" for f in findings if f.severity == "error"]
        return not errors, "; ".join(errors) or "no errors"
    if kind == "no_finding":
        hits = [f"{f.id} {f.path}" for f in findings if f.id in set(check["ids"])]
        return not hits, "; ".join(hits) or "none"
    raise ValueError(f"unknown check type: {kind}")


def grade(name: str, output: Path, report: str | None = None) -> dict:
    case = CASES[name]
    fixture = EVALS / case["files"][0]
    results = []
    for assertion in case["assertions"]:
        if assertion["kind"] != "script":
            results.append({"id": assertion["id"], "kind": "judged", "passed": None, "detail": assertion["text"]})
            continue
        passed, detail = run_check(assertion["check"], fixture, output, report)
        results.append({"id": assertion["id"], "kind": "script", "passed": passed, "detail": detail})
    scripted = [r for r in results if r["kind"] == "script"]
    return {
        "eval": name,
        "passed": sum(1 for r in scripted if r["passed"]),
        "total": len(scripted),
        "judged_pending": sum(1 for r in results if r["kind"] == "judged"),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("eval", choices=sorted(CASES))
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--prepare", action="store_true", help="copy the eval's fixture to OUTPUT instead of grading")
    args = parser.parse_args()
    if args.prepare:
        materialize(Path(CASES[args.eval]["files"][0]).name, args.output)
        print(args.output)
        return 0
    report = args.report.read_text(encoding="utf-8") if args.report else None
    result = grade(args.eval, args.output, report)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for r in result["results"]:
            mark = {True: "PASS", False: "FAIL", None: "JUDGE"}[r["passed"]]
            print(f"[{mark}] {r['id']}: {r['detail']}")
        print(f"\n{result['passed']}/{result['total']} scripted, {result['judged_pending']} judged pending")
    return 0 if result["passed"] == result["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
