#!/usr/bin/env python3
"""Single offline validation entry point for Agent Toolbox.

Runs every deterministic check that ships with the source catalog and writes
machine-readable plus human-readable artifacts. No live agent, model, network,
or native adapter is involved.

Check classes are deliberately distinct:

  static       source-shape and inventory invariants
  unit         deterministic behavior of shipped scripts
  contract     artifact/report shape required by a component's contract
  integration  hermetic end-to-end runs against fake backends
  mutation     deliberately broken copies that the other suites must reject

A suite whose runtime is absent is reported SKIP, never PASS. Use
``--require-all`` (CI does) to make any skip fail the run.

Usage:
    python3 scripts/validate.py
    python3 scripts/validate.py --list
    python3 scripts/validate.py --only catalog-static --only style-evaluator-smoke
    python3 scripts/validate.py --require-all --artifact-dir artifacts/validation
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable


@dataclass(frozen=True)
class Suite:
    id: str
    category: str
    description: str
    command: tuple[str, ...]
    cwd: Path
    requires: tuple[str, ...] = ()


@dataclass
class SuiteResult:
    id: str
    category: str
    status: str
    exit_code: int | None
    duration_seconds: float
    detail: str
    log_path: str
    command: str


@dataclass
class RunResult:
    run_id: str
    results: list[SuiteResult]
    exit_code: int
    reason: str
    artifacts_dir: Path
    started_at: str
    finished_at: str
    setup: dict = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return {
            "pass": sum(1 for r in self.results if r.status == "PASS"),
            "fail": sum(1 for r in self.results if r.status == "FAIL"),
            "skip": sum(1 for r in self.results if r.status == "SKIP"),
            "total": len(self.results),
        }


class SuiteSelectionError(ValueError):
    """An --only/--skip id did not match the registry."""


def load_suites() -> list[Suite]:
    """The complete offline suite registry."""
    style = ROOT / "skills" / "style-evaluator"
    creator = ROOT / "skills" / "create-skill"
    create_plugin = ROOT / "skills" / "create-plugin"
    init_docs = ROOT / "skills" / "create-repo-docs"
    reevaluate = ROOT / "skills" / "maintain-repo-docs"
    knowledge = ROOT / "skills" / "create-repo-knowledge-base"
    instructions = ROOT / "skills" / "maintain-agent-instructions"
    lifecycle = ROOT / "skills" / "workspace-lifecycle"
    discovery = ROOT / "skills" / "discover-repo-architecture"
    workspace_init = ROOT / "skills" / "create-workspace-repo"
    workspace_maintain = ROOT / "skills" / "update-workspace-repo"
    return [
        Suite(
            "catalog-static",
            "static",
            "Marketplace entries, skill/agent/command frontmatter, plugin layout, version sync, shared copies, eval inventories",
            (PYTHON, "scripts/check_repo.py"),
            ROOT,
        ),
        Suite(
            "distribution-contract",
            "contract",
            "npx skills discovery rules, symlink scan pruning, native Codex/OpenCode/Pi manifest versions, paths and no-download rules, pinned installation docs; defects injected into repository copies",
            (PYTHON, "-B", "-m", "unittest", "tests.test_distribution", "-v"),
            ROOT,
        ),
        Suite(
            "codex-distribution-contract",
            "contract",
            "Codex manifests and canonical entry points; native discovery when Codex is installed",
            (PYTHON, "-B", "-m", "unittest", "tests.test_codex_distribution", "-v"),
            ROOT,
        ),
        Suite(
            "runtime-packages-contract",
            "contract",
            "OpenCode plugin API and Pi package contracts; native discovery when the CLIs are installed",
            (PYTHON, "-B", "-m", "unittest", "tests.test_runtime_packages", "-v"),
            ROOT,
            requires=("node", "npm"),
        ),
        Suite(
            "telegram-spec-invariants",
            "static",
            "Remote-session skill specification invariants (runtime unsupported)",
            (PYTHON, "plugins/telegram-tower/evals/spec_check.py"),
            ROOT,
        ),
        Suite(
            "style-evaluator-backend",
            "contract",
            "Backend adapter error paths and pipeline invariants",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            style,
        ),
        Suite(
            "style-evaluator-smoke",
            "integration",
            "Full evaluator pipeline against the deterministic fake backend",
            (PYTHON, "plugins/principal-engineer-eval/evals/smoke.py"),
            ROOT,
        ),
        Suite(
            "skill-creator-backend",
            "contract",
            "Create-skill backend contract, failure modes, trigger scoring, optimization loop on a fake",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            creator,
        ),
        Suite(
            "create-plugin-host-packaging",
            "integration",
            "host_packaging.py sync/check on fixture repos (idempotence, conflicts, versions, Codex wrappers, shared marketplaces, usage errors); OpenCode plugin contract on Node; native Claude Code, Codex, OpenCode and Pi discovery when installed",
            (PYTHON, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            create_plugin,
        ),
        Suite(
            "init-repo-docs-contract",
            "contract",
            "Reference README/AGENTS.md/CLAUDE.md outputs pass every scripted eval assertion; defect matrix",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            init_docs,
        ),
        Suite(
            "reevaluate-docs-contract",
            "contract",
            "Reference audit reports and fixed docs pass every scripted eval assertion; report-contract and slop-scan defect matrices",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            reevaluate,
        ),
        Suite(
            "setup-repo-knowledge-contract",
            "contract",
            "Reference glossary/ADR/feature-map outputs pass every scripted eval assertion; check_knowledge defect matrix",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            knowledge,
        ),
        Suite(
            "maintain-agent-instructions-contract",
            "contract",
            "Instruction inventory (imports, pointers, cycles, repetition, size); eval-set coverage; grader accepts good outputs and rejects defects",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            instructions,
        ),
        Suite(
            "workspace-lifecycle-contract",
            "contract",
            "Coordinator report gates, evidence rubrics, read-only snapshots, ownership and navigation defects; live trials reported separately",
            (PYTHON, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            lifecycle,
        ),
        Suite(
            "architecture-discovery-fixtures",
            "integration",
            "Architecture discovery eval fixtures: enforced convention, event boundary, preserved dirty and untracked sources; no agent benchmark",
            (PYTHON, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            discovery,
        ),
        Suite(
            "init-workspace-repo-contract",
            "integration",
            "Checkout resolver and workspace scaffold against temporary Git fixtures: create, overrides, worktrees, identity, update without overwriting edits, fresh clone",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            workspace_init,
        ),
        Suite(
            "maintain-workspace-repo-contract",
            "integration",
            "Maintenance flow with the update skill's bundled scripts: scaffolded and hand-written workspaces, plan before apply, preserved content/overrides/checkouts, legacy resolver removal without recreation, stable reruns, fresh clone",
            (PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"),
            workspace_maintain,
        ),
        Suite(
            "runner-self-tests",
            "unit",
            "This runner's own pass/fail/skip/timeout and artifact behavior",
            (PYTHON, "-m", "unittest", "tests.test_validate", "-v"),
            ROOT,
        ),
        Suite(
            "mutation",
            "mutation",
            "Deliberately broken copies must be rejected by the suites above",
            (PYTHON, "scripts/mutation_check.py"),
            ROOT,
        ),
    ]


def select_suites(suites: list[Suite], only: list[str], skip: list[str]) -> list[Suite]:
    known = {s.id for s in suites}
    unknown = sorted((set(only) | set(skip)) - known)
    if unknown:
        raise SuiteSelectionError(
            f"unknown suite id(s): {', '.join(unknown)}; known: {', '.join(sorted(known))}"
        )
    selected = suites
    if only:
        selected = [s for s in selected if s.id in set(only)]
    if skip:
        selected = [s for s in selected if s.id not in set(skip)]
    if not selected:
        raise SuiteSelectionError("no suites selected")
    return selected


def isolated_env(home: Path, tmp: Path) -> dict[str, str]:
    """Environment with a throwaway HOME/TMPDIR and no live-backend overrides."""
    home = Path(home).expanduser().resolve()
    tmp = Path(tmp).expanduser().resolve()
    home.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "HOME": str(home),
        "TMPDIR": str(tmp),
        "TMP": str(tmp),
        "TEMP": str(tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "NO_COLOR": "1",
        "CI": "1",
    })
    for key in ("AGENT_EVAL_COMMAND", "AGENT_EVAL_JUDGE_COMMAND", "FAKE_AGENT_LOG", "SKILL_EVAL_COMMAND", "FAKE_BACKEND_LOG"):
        env.pop(key, None)
    return env


def _tail(path: Path, limit: int = 240) -> str:
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    except OSError:
        return ""
    if not lines:
        return ""
    text = lines[-1]
    return text[-limit:]


def run_suites(
    suites: list[Suite],
    *,
    artifacts_dir: Path,
    timeout: float,
    require_all: bool,
    resolver=shutil.which,
    run_id: str | None = None,
) -> RunResult:
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path(artifacts_dir).expanduser().resolve() / run_id
    log_dir = run_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    env = isolated_env(run_dir / "home", run_dir / "tmp")
    env["VALIDATION_RUN_DIR"] = str(run_dir)

    started = datetime.now(timezone.utc).isoformat()
    started_monotonic = time.monotonic()
    results: list[SuiteResult] = []

    for suite in suites:
        log_path = log_dir / f"{suite.id}.log"
        command_text = " ".join(suite.command)
        missing = [tool for tool in suite.requires if resolver(tool) is None]
        if missing:
            detail = f"runtime unavailable: {', '.join(missing)}"
            log_path.write_text(f"SKIP: {detail}\n", encoding="utf-8")
            results.append(SuiteResult(
                suite.id, suite.category, "SKIP", None, 0.0, detail,
                str(log_path), command_text,
            ))
            continue

        suite_timeout = max(timeout, 7200.0) if suite.id == "mutation" else timeout
        start = time.monotonic()
        exit_code: int | None = None
        status = "FAIL"
        detail = ""
        try:
            with log_path.open("w", encoding="utf-8") as log:
                log.write(f"$ {command_text}\n# cwd: {suite.cwd}\n\n")
                log.flush()
                completed = subprocess.run(
                    list(suite.command),
                    cwd=suite.cwd,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=suite_timeout,
                    check=False,
                    text=True,
                )
                exit_code = completed.returncode
            if exit_code == 0:
                status = "PASS"
            else:
                detail = f"exit {exit_code}: {_tail(log_path)}"
        except subprocess.TimeoutExpired:
            detail = f"timeout after {suite_timeout}s"
            log_path.write_text(
                (log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else "")
                + f"\nFAIL: {detail}\n",
                encoding="utf-8",
            )
        except OSError as exc:
            detail = f"could not execute: {exc}"
            log_path.write_text(
                (log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else "")
                + f"\nFAIL: {detail}\n",
                encoding="utf-8",
            )
        duration = round(time.monotonic() - start, 3)
        results.append(SuiteResult(
            suite.id, suite.category, status, exit_code, duration, detail,
            str(log_path), command_text,
        ))

    finished = datetime.now(timezone.utc).isoformat()
    duration_total = round(time.monotonic() - started_monotonic, 3)
    run = RunResult(
        run_id=run_id,
        results=results,
        exit_code=0,
        reason="",
        artifacts_dir=run_dir,
        started_at=started,
        finished_at=finished,
        setup={
            "python": platform.python_version(),
            "python_executable": sys.executable,
            "node": _tool_version("node", resolver),
            "platform": platform.platform(),
            "repository": str(ROOT),
            "timeout_seconds": timeout,
            "require_all": require_all,
            "duration_seconds": duration_total,
        },
    )

    counts = run.counts()
    skipped = [r.id for r in results if r.status == "SKIP"]
    if counts["fail"]:
        run.exit_code = 1
        run.reason = f"{counts['fail']} suite(s) failed"
    elif require_all and skipped:
        run.exit_code = 1
        run.reason = f"unsupported runtime for suite(s): {', '.join(skipped)}"
    else:
        run.reason = "all selected suites passed" if not skipped else f"passed with {len(skipped)} skip(s)"
        run.exit_code = 0

    _write_summary(run)
    return run


def _tool_version(tool: str, resolver) -> str | None:
    if resolver(tool) is None:
        return None
    try:
        completed = subprocess.run(
            [tool, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (completed.stdout or completed.stderr).strip().splitlines()[0] if (completed.stdout or completed.stderr).strip() else None


def _write_summary(run: RunResult) -> None:
    run_dir = run.artifacts_dir
    counts = run.counts()
    payload = {
        "run_id": run.run_id,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
        "exit_code": run.exit_code,
        "reason": run.reason,
        "setup": run.setup,
        "counts": counts,
        "unsupported": [r.id for r in run.results if r.status == "SKIP"],
        "suites": [
            {
                "id": r.id,
                "category": r.category,
                "status": r.status,
                "exit_code": r.exit_code,
                "duration_seconds": r.duration_seconds,
                "detail": r.detail,
                "log": str(Path(r.log_path).relative_to(run_dir)),
                "command": r.command,
            }
            for r in run.results
        ],
    }
    (run_dir / "summary.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Offline validation summary",
        "",
        f"- **Run:** `{run.run_id}`",
        f"- **Result:** {run.exit_code} — {run.reason}",
        f"- **Counts:** {counts['pass']} passed, {counts['fail']} failed, {counts['skip']} skipped",
        f"- **Python:** {run.setup.get('python')}",
        f"- **Node:** {run.setup.get('node') or 'unavailable'}",
        f"- **Platform:** {run.setup.get('platform')}",
        f"- **Duration:** {run.setup.get('duration_seconds')}s",
        "",
        "Unsupported or skipped capabilities cannot count as passes."
        + (f" Skipped: {', '.join(payload['unsupported'])}." if payload["unsupported"] else ""),
        "",
        "| Suite | Status | Category | Duration | Detail |",
        "|---|---|---|---|---|",
    ]
    for r in run.results:
        detail = r.detail.replace("|", "\\|")
        lines.append(f"| {r.id} | {r.status} | {r.category} | {r.duration_seconds}s | {detail} |")
    lines.append("")
    (run_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run every offline Agent Toolbox check.")
    parser.add_argument("--list", action="store_true", help="List suites and exit")
    parser.add_argument("--only", action="append", default=[], metavar="ID", help="Run only these suite ids")
    parser.add_argument("--skip", action="append", default=[], metavar="ID", help="Skip these suite ids")
    parser.add_argument("--require-all", action="store_true", help="Fail if a required runtime is unavailable")
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=ROOT / "artifacts" / "validation",
        help="Directory for per-suite logs and summaries",
    )
    parser.add_argument("--timeout", type=float, default=300.0, help="Per-suite timeout in seconds")
    args = parser.parse_args(argv)

    suites = load_suites()
    if args.list:
        for suite in suites:
            requires = f" [requires: {', '.join(suite.requires)}]" if suite.requires else ""
            print(f"{suite.id:36} {suite.category:12} {suite.description}{requires}")
        return 0

    try:
        selected = select_suites(suites, args.only, args.skip)
    except SuiteSelectionError as exc:
        parser.error(str(exc))

    run = run_suites(
        selected,
        artifacts_dir=args.artifact_dir,
        timeout=args.timeout,
        require_all=args.require_all,
    )

    width = max(len(r.id) for r in run.results)
    for r in run.results:
        suffix = f" — {r.detail}" if r.detail else ""
        print(f"[{r.status}] {r.id:<{width}} {r.duration_seconds:>6.2f}s{suffix}")
    counts = run.counts()
    print(
        f"\n{counts['pass']} passed, {counts['fail']} failed, "
        f"{counts['skip']} skipped, {counts['total']} total"
    )
    print(f"Artifacts: {run.artifacts_dir}")
    if run.exit_code != 0:
        print(f"FAILED: {run.reason}", file=sys.stderr)
    return run.exit_code


if __name__ == "__main__":
    sys.exit(main())
