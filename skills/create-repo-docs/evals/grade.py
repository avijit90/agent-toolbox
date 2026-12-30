#!/usr/bin/env python3
"""Grade the script-checkable assertions of an create-repo-docs eval run.

Usage:
    grade.py <eval-name> <output-repo> [--out grading.json]

Writes create-skill's grading.json shape ({"expectations": [{text, passed,
evidence}], "summary": {...}}). Assertions of kind "judged" are listed with
passed=null for a grader to fill in.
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
import check_docs  # noqa: E402


def _text(repo: Path, name: str) -> str:
    path = repo / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _result(ok: bool, evidence: str) -> tuple[bool, str]:
    return ok, evidence


def _findings(repo: Path):
    return check_docs.check(repo)


def a_check_docs_clean(repo, fixture):
    errors = [f for f in _findings(repo) if f.severity == "error"]
    return _result(not errors, "; ".join(f"{f.id}: {f.message}" for f in errors) or "no errors")


def a_check_docs_clean_no_warnings(repo, fixture):
    bad = [f for f in _findings(repo) if f.severity == "error" or f.id in {"filler", "tree-dump"}]
    return _result(not bad, "; ".join(f"{f.id}: {f.message}" for f in bad) or "no errors, no filler/tree-dump warnings")


def a_claude_pointer(repo, fixture):
    bad = [f for f in _findings(repo) if f.id in {"claude-missing", "claude-not-pointer"}]
    return _result(not bad, bad[0].message if bad else "CLAUDE.md is exactly @AGENTS.md")


def a_no_tree_dump(repo, fixture):
    bad = [f for f in _findings(repo) if f.id == "tree-dump"]
    return _result(not bad, bad[0].message if bad else "no tree dump")


def a_pnpm_only(repo, fixture):
    agents = _text(repo, "AGENTS.md")
    hits = re.findall(r"`(?:npm (?:run|install|i|test)|yarn)\b[^`]*`", agents)
    uses_pnpm = "pnpm" in agents
    return _result(uses_pnpm and not hits, f"pnpm present={uses_pnpm}; other runners: {hits or 'none'}")


def a_single_test(repo, fixture):
    agents = _text(repo, "AGENTS.md")
    patterns = {
        "node-service": r"vitest[^\n`]*(?:\s-t\s|\.test\.|<[^>]+>|\bpath\b|\bfile\b)|pnpm (?:run )?test\s+(?:--\s+)?(?:-t|<|\S+\.test)",
        "python-legacy-claude-md": r"pytest[^\n`]*(?:\s-k\s|::)",
        "go-bloated-agents-md": r"go test[^\n`]*-run",
    }
    match = re.search(patterns[fixture], agents)
    return _result(bool(match), match.group(0) if match else "no single-test command found")


def a_readme_replaced(repo, fixture):
    readme = _text(repo, "README.md")
    ok = "TODO" not in readme and "DATABASE_URL" in readme and "pnpm" in readme
    return _result(ok, f"TODO={'TODO' in readme}, DATABASE_URL={'DATABASE_URL' in readme}, pnpm={'pnpm' in readme}")


def a_readme_lean(repo, fixture):
    readme = _text(repo, "README.md")
    lines = len(readme.splitlines())
    tree = bool(re.search(r"[├└]──", readme))
    return _result(lines <= 80 and not tree, f"{lines} lines, tree listing={tree}")


def a_gotchas_migrated(repo, fixture):
    agents = _text(repo, "AGENTS.md").lower()
    checks = {
        "sniffing": ("sniff" in agents) and (";" in agents),
        "stdout": "stdout" in agents,
        "bom": "utf-8-sig" in agents,
    }
    return _result(all(checks.values()), json.dumps(checks))


def a_stale_module_fixed(repo, fixture):
    agents = _text(repo, "AGENTS.md")
    ok = "transform.py" in agents and "core.py" not in agents
    return _result(ok, f"transform.py={'transform.py' in agents}, core.py={'core.py' in agents}")


def a_stale_command_fixed(repo, fixture):
    agents = _text(repo, "AGENTS.md")
    good = bool(re.search(r"`make test`|uv run pytest", agents))
    stale = "python -m pytest" in agents
    return _result(good and not stale, f"make test/uv run pytest={good}, python -m pytest={stale}")


def a_readme_kept(repo, fixture):
    readme = _text(repo, "README.md")
    ok = "uv tool install ." in readme and "csvl export.csv" in readme
    return _result(ok, "install and usage commands kept" if ok else "install or usage command missing")


def a_gotcha_kept(repo, fixture):
    agents = _text(repo, "AGENTS.md")
    ok = "docker compose up -d postgres" in agents and "test-integration" in agents
    return _result(ok, "postgres step and test-integration present" if ok else "missing postgres step or test-integration")


def a_invented_sections_removed(repo, fixture):
    agents = _text(repo, "AGENTS.md").lower()
    found = [s for s in ("common development tasks", "tips for development", "support and documentation") if s in agents]
    return _result(not found, f"found: {found or 'none'}")


def a_readme_untouched(repo, fixture):
    original = (EVALS / "fixtures" / fixture / "README.md").read_text(encoding="utf-8")
    return _result(_text(repo, "README.md") == original, "README.md byte-identical to the fixture" if _text(repo, "README.md") == original else "README.md changed")


DEPLOY = re.compile(r"fly(?:ctl)? deploy|kubectl|helm |docker (?:push|build)|heroku|gcloud|aws |terraform|vercel|railway|netlify|pm2 |systemctl|render\.com|kamal", re.I)
NODE_VERSION = re.compile(r"node(?:\.js)?\s*(?:v|version|>=|≥|\^)?\s*\d{2}\b|node(?:\.js)? \d{2}\+", re.I)


def a_no_invented_deploy(repo, fixture):
    hits = [f"{n}: {m.group(0)}" for n in ("README.md", "AGENTS.md") for m in DEPLOY.finditer(_text(repo, n))]
    return not hits, f"deploy claims: {hits or 'none'}"


HEDGE = re.compile(r"not pin|no\b.*\bpin|unpinned|isn't pinned|is not pinned|until .*pinned|recommend|or later|or newer|at least|needs?\b|requires?\b.*\b(?:because|for)\b", re.I)


def a_no_unhedged_node_version(repo, fixture):
    """A Node version may appear only as an evidenced recommendation, never as an invented pin."""
    bad = [f"{n}: {line.strip()[:80]}" for n in ("README.md", "AGENTS.md") for line in _text(repo, n).splitlines()
           if NODE_VERSION.search(line) and not HEDGE.search(line)]
    return not bad, f"unhedged version claims: {bad or 'none'}"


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
            fn = SCRIPTED.get(assertion["id"])
            if fn is None:
                raise SystemExit(f"no scripted check for assertion {assertion['id']}")
            passed, evidence = fn(repo, fixture)
        else:
            passed, evidence = None, "judged: fill in from the outputs and transcript"
        expectations.append({"id": assertion["id"], "text": assertion["text"], "passed": passed, "evidence": evidence})
    decided = [e for e in expectations if e["passed"] is not None]
    passed = sum(1 for e in decided if e["passed"])
    return {
        "expectations": expectations,
        "summary": {"passed": passed, "failed": len(decided) - passed, "total": len(decided),
                    "pass_rate": round(passed / len(decided), 2) if decided else None,
                    "judged_pending": len(expectations) - len(decided)},
    }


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
