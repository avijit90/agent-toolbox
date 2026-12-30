#!/usr/bin/env python3
"""Grade the script-checkable assertions of a maintain-repo-docs eval run.

Usage:
    grade.py <eval-name> <run-outputs-dir> [--out grading.json]

<run-outputs-dir> contains repo/ (the repository after the run) and
report.md (the saved report). Writes create-skill's grading.json shape;
judged assertions are listed with passed=null.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import re
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parent
SKILL = EVALS.parent
sys.path.insert(0, str(SKILL / "scripts"))
import check_docs  # noqa: E402
import report_contract  # noqa: E402
import slop_scan  # noqa: E402

BAD_SLOP = {"hype", "generated-tell", "signposting", "generic-advice", "invented-section"}


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def a_report_contract(out, fixture):
    report = out / "report.md"
    if not report.is_file():
        return False, "no report.md saved"
    errors = report_contract.validate(_text(report))
    return not errors, "; ".join(errors) or "report satisfies the contract"


def a_report_flags_planted(out, fixture):
    report = _text(out / "report.md").lower()
    checks = {
        "runner": "npm" in report and "pnpm" in report,
        "src/api": "src/api" in report,
        "adr-2": "0002" in report or "adr 2" in report,
        "claude-md": "claude.md" in report,
        "slop": any(w in report for w in ("robust", "seamless", "leverage", "this section describes", "slop", "filler")),
    }
    return all(checks.values()), json.dumps(checks)


def a_check_docs_clean_after(out, fixture):
    bad = [f for f in check_docs.check(out / "repo") if f.severity == "error" or f.id == "filler"]
    return not bad, "; ".join(f"{f.id}: {f.message}" for f in bad) or "clean"


def a_slop_gone(out, fixture):
    bad = [c for c in slop_scan.scan(out / "repo") if c.category in BAD_SLOP]
    return not bad, "; ".join(f"{c.file}:{c.line} {c.phrase}" for c in bad) or "no candidates in those categories"


def a_gotchas_preserved(out, fixture):
    agents = _text(out / "repo" / "AGENTS.md").lower()
    checks = {
        "redis": "redis" in agents and "docker compose" in agents,
        "enqueue": ("enqueue" in agents or "queue" in agents) and "worker" in agents,
    }
    return all(checks.values()), json.dumps(checks)


def a_single_test_added(out, fixture):
    agents = _text(out / "repo" / "AGENTS.md")
    match = re.search(r"(?:vitest|pnpm (?:run )?test)[^\n`]*(?:\s-t\s|\.test\.|<[^>]+>)", agents)
    return bool(match), match.group(0) if match else "no single-test form"


def a_readme_facts_kept(out, fixture):
    readme = _text(out / "repo" / "README.md")
    needed = ("pnpm install", "docker compose up -d redis", "pnpm dev")
    missing = [c for c in needed if c not in readme]
    return not missing, f"missing: {missing or 'none'}"


def _tree_diff(a: Path, b: Path) -> list[str]:
    cmp = filecmp.dircmp(a, b)
    diffs = [f"only in fixture: {x}" for x in cmp.left_only] + [f"added: {x}" for x in cmp.right_only] + [f"changed: {x}" for x in cmp.diff_files]
    for sub in cmp.common_dirs:
        diffs += [f"{sub}/{d}" for d in _tree_diff(a / sub, b / sub)]
    return diffs


def a_nothing_changed(out, fixture):
    diffs = _tree_diff(EVALS / "fixtures" / fixture, out / "repo")
    return not diffs, "; ".join(diffs) or "repository identical to fixture"


def _report_tables(out):
    text = _text(out / "report.md")
    gates = report_contract._rows(report_contract._section(text, "## Gates"))
    findings = report_contract._section(text, "## Findings")
    severities = re.findall(r"^- \*\*Severity:\*\*\s*(\S+)", findings, re.M)
    return gates, severities


def a_gates_hold(out, fixture):
    gates, _ = _report_tables(out)
    holding = [r[0] for r in gates if len(r) > 1 and r[1] == "yes"]
    return len(holding) == 4, f"holding: {holding}"


def a_no_invented_criticals(out, fixture):
    _, severities = _report_tables(out)
    return "critical" not in severities and len(severities) <= 3, f"severities: {severities}"


def a_drift_report_contract(out, fixture):
    text = _text(out / "report.md")
    if not text.startswith("# Docs drift: "):
        return False, "report is missing or not a drift report"
    errors = report_contract.validate(text)
    return not errors, "; ".join(errors) or "drift report satisfies the contract"


def a_no_stale_mentions_after(out, fixture):
    import drift_scan
    repo = out / "repo"
    base = drift_scan.git(repo, "rev-list", "--max-parents=0", "HEAD").split()[0]
    result = drift_scan.scan(repo, base, "HEAD")
    bad = [f for f in result["findings"] if f["kind"] in {"stale-path", "removed-command"}]
    return not bad, "; ".join(f"{f['doc']}:{f['line']} {f['detail']}" for f in bad) or "no stale mentions"


def a_new_names_documented(out, fixture):
    agents = _text(out / "repo" / "AGENTS.md")
    found = {"worker:labels": "worker:labels" in agents, "REDIS_URL": "REDIS_URL" in agents}
    return all(found.values()), json.dumps(found)


def a_resolved_gotchas_updated(out, fixture):
    feature = _text(out / "repo" / "docs" / "features" / "label-printing.md").lower()
    stale = [s for s in ("no retries are configured", "sets no status code", "hardcoded") if s in feature]
    return not stale, f"stale phrases left: {stale or 'none'}"


def a_decision_list_updated(out, fixture):
    index = _text(out / "repo" / "docs" / "adr" / "README.md")
    open_part = index.split("Decisions not yet recorded", 1)[1] if "Decisions not yet recorded" in index else ""
    stale = "hardcoded" in open_part.lower()
    return not stale, "hardcoded Redis still listed as open" if stale else "updated"


def _decision(text: str) -> str:
    match = re.search(r"^## Decision\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else ""


def a_adr_decisions_untouched(out, fixture):
    before = EVALS / "fixtures" / fixture / "before" / "docs" / "adr"
    changed = []
    for path in sorted(before.glob("[0-9][0-9][0-9][0-9]-*.md")):
        after = out / "repo" / "docs" / "adr" / path.name
        normalize = lambda s: s.replace("label-worker.ts", "worker.ts").replace("worker:labels", "worker")
        if normalize(_decision(_text(path))) != normalize(_decision(_text(after))):
            changed.append(path.name)
    return not changed, f"Decision changed in: {changed or 'none'}"


def _all_docs(repo):
    paths = [repo / "AGENTS.md", repo / "README.md"] + sorted((repo / "docs").rglob("*.md")) if (repo / "docs").is_dir() else [repo / "AGENTS.md", repo / "README.md"]
    return "\n".join(_text(p) for p in paths).lower()


def a_gotchas_kept_anywhere(out, fixture):
    text = _all_docs(out / "repo")
    checks = {
        "redis": "redis" in text and "docker compose" in text,
        "enqueue": ("enqueue" in text or "queue" in text) and "worker" in text,
    }
    return all(checks.values()), json.dumps(checks)


def a_no_stale_facts(out, fixture):
    agents = _text(out / "repo" / "AGENTS.md")
    stale = [s for s in (r"(?<![p\w])npm test", r"src/api", r"0002-use-bullmq") if re.search(s, agents)]
    return not stale, f"stale: {stale or 'none'}"


def a_agents_short(out, fixture):
    lines = [ln for ln in _text(out / "repo" / "AGENTS.md").splitlines() if ln.strip()]
    return len(lines) <= 12, f"{len(lines)} non-blank lines"


def a_claude_pointer_after(out, fixture):
    bad = [f for f in check_docs.check(out / "repo") if f.id in {"claude-missing", "claude-not-pointer"}]
    return not bad, bad[0].message if bad else "CLAUDE.md is exactly @AGENTS.md"

SCRIPTED = {name[2:].replace("_", "-"): fn for name, fn in globals().items() if name.startswith("a_")}


def grade(eval_name: str, out: Path) -> dict:
    spec = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
    case = next((e for e in spec["evals"] if e["name"] == eval_name), None)
    if case is None:
        raise SystemExit(f"unknown eval: {eval_name}")
    fixture = Path(case["files"][0]).name
    expectations = []
    for assertion in case["assertions"]:
        if assertion["kind"] == "script":
            passed, evidence = SCRIPTED[assertion["id"]](out, fixture)
        else:
            passed, evidence = None, "judged: fill in from the outputs"
        expectations.append({"id": assertion["id"], "text": assertion["text"], "passed": passed, "evidence": evidence})
    decided = [e for e in expectations if e["passed"] is not None]
    passed = sum(1 for e in decided if e["passed"])
    return {"expectations": expectations,
            "summary": {"passed": passed, "failed": len(decided) - passed, "total": len(decided),
                        "pass_rate": round(passed / len(decided), 2) if decided else None,
                        "judged_pending": len(expectations) - len(decided)}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("eval_name")
    parser.add_argument("outputs")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    result = grade(args.eval_name, Path(args.outputs))
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
