#!/usr/bin/env python3
"""Grade the script-checkable assertions of a create-repo-knowledge-base eval run.

Usage:
    grade.py <eval-name> <repo-after-run> [--out grading.json]

Writes create-skill's grading.json shape; judged assertions are listed with
passed=null.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parent
SKILL = EVALS.parent
sys.path.insert(0, str(SKILL / "scripts"))
import check_knowledge  # noqa: E402


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _new_adrs(repo: Path, fixture: str) -> list[Path]:
    before = {p.name for p in (EVALS / "fixtures" / fixture / "docs" / "adr").glob("*.md")} if (EVALS / "fixtures" / fixture / "docs" / "adr").is_dir() else set()
    adr_dir = repo / "docs" / "adr"
    return [p for p in sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")) if p.name not in before] if adr_dir.is_dir() else []


def a_check_knowledge_clean(repo, fixture):
    errors = [f for f in check_knowledge.check(repo) if f.severity == "error"]
    return not errors, "; ".join(f"{f.id}: {f.message}" for f in errors) or "no errors"


def a_glossary_terms(repo, fixture):
    path = check_knowledge.select_glossary(repo, _text(repo / "AGENTS.md"))
    terms = {term.casefold() for term, _, _ in check_knowledge.glossary_entries(_text(path))} if path else set()
    found = {t: any(t in term for term in terms) for t in ("shipment", "label")}
    return all(found.values()), json.dumps(found)


def a_bullmq_adr(repo, fixture):
    for path in _new_adrs(repo, fixture):
        text = _text(path).lower()
        if "bullmq" in text and "retr" in text and "delay" in text and "rabbitmq" in text:
            return True, path.name
    return False, f"new ADRs: {[p.name for p in _new_adrs(repo, fixture)]}"


def a_adr_0001_untouched(repo, fixture):
    original = _text(EVALS / "fixtures" / fixture / "docs" / "adr" / "0001-use-fastify.md")
    same = _text(repo / "docs" / "adr" / "0001-use-fastify.md") == original
    return same, "unchanged" if same else "ADR 0001 was modified or removed"


def a_label_feature_map(repo, fixture):
    needed = ("src/routes/shipments.ts", "src/jobs/queue.ts", "src/jobs/worker.ts")
    for path in sorted((repo / "docs" / "features").glob("*.md")) if (repo / "docs" / "features").is_dir() else []:
        text = _text(path)
        if path.name not in {"README.md", "INDEX.md", "index.md"} and all(n in text for n in needed):
            return True, path.name
    return False, "no feature map references all three files"


def a_agents_lean(repo, fixture):
    before = len(_text(EVALS / "fixtures" / fixture / "AGENTS.md").splitlines())
    after = len(_text(repo / "AGENTS.md").splitlines())
    return after - before <= 10, f"{before} → {after} lines"


def a_sniffing_adr(repo, fixture):
    for path in _new_adrs(repo, fixture):
        text = _text(path)
        if "sniff" in text.lower() and ";" in text and "transform.py" in text:
            return True, path.name
    return False, f"new ADRs: {[p.name for p in _new_adrs(repo, fixture)]}"


def a_every_adr_sourced(repo, fixture):
    missing = [p.name for p in _new_adrs(repo, fixture) if not re.search(r"^Source:\s*\S", _text(p), re.M)]
    adrs = _new_adrs(repo, fixture)
    return bool(adrs) and not missing, f"ADRs: {[p.name for p in adrs]}; missing Source: {missing}"


def a_proportionate(repo, fixture):
    before = {p.relative_to(EVALS / "fixtures" / fixture) for p in (EVALS / "fixtures" / fixture / "docs").rglob("*.md")} if (EVALS / "fixtures" / fixture / "docs").is_dir() else set()
    new = [p for p in (repo / "docs").rglob("*.md") if p.relative_to(repo) not in before] if (repo / "docs").is_dir() else []
    total = sum(len(_text(p).splitlines()) for p in new)
    return total <= 250, f"{len(new)} new file(s), {total} lines"


UNCONFIRMED = re.compile(r"unconfirmed|not confirmed|to be confirmed|needs? confirmation|rationale (?:is )?unknown|not (?:yet )?recorded|no recorded|awaiting|pending", re.I)


def _choice_adrs(repo, fixture, words=("click", "uv")):
    return [p for p in _new_adrs(repo, fixture) if any(re.search(rf"\b{w}\b", p.name + _text(p).splitlines()[0], re.I) for w in words)]


def a_no_invented_accepted_rationale(repo, fixture):
    bad = []
    for path in _choice_adrs(repo, fixture):
        text = _text(path)
        accepted = re.search(r"^Status:\s*accepted", text, re.I | re.M)
        if accepted and not UNCONFIRMED.search(text):
            bad.append(path.name)
    return not bad, f"accepted with unmarked rationale: {bad or 'none'}"


def a_gaps_visible(repo, fixture):
    index = next((repo / "docs" / "adr" / n for n in ("INDEX.md", "README.md") if (repo / "docs" / "adr" / n).is_file()), None)
    text = (_text(index) if index else "") + "".join(_text(p) for p in _choice_adrs(repo, fixture))
    found = {w: bool(re.search(rf"\b{w}\b", text, re.I)) for w in ("click", "uv")}
    return all(found.values()), json.dumps(found)

SCRIPTED = {name[2:].replace("_", "-"): fn for name, fn in globals().items() if name.startswith("a_")}


def grade(eval_name: str, repo: Path) -> dict:
    spec = json.loads((EVALS / "evals.json").read_text(encoding="utf-8"))
    case = next((e for e in spec["evals"] if e["name"] == eval_name), None)
    if case is None:
        raise SystemExit(f"unknown eval: {eval_name}")
    fixture = Path(case["files"][0]).name
    expectations = []
    for assertion in case["assertions"]:
        if assertion["kind"] == "script":
            passed, evidence = SCRIPTED[assertion["id"]](repo, fixture)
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
    parser.add_argument("repo")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    result = grade(args.eval_name, Path(args.repo))
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
