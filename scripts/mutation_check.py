#!/usr/bin/env python3
"""Mutation/fault-injection check: prove the offline suites have teeth.

Each mutant copies the repository to a throwaway directory, breaks exactly one
behavior, then runs the suite that is supposed to catch it. A mutant is
"killed" when the suite exits non-zero. Surviving mutants are validation gaps.

A pristine baseline run of every referenced suite must pass first, so a copied
tree cannot be blamed for a kill.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import validate  # noqa: E402


@dataclass(frozen=True)
class Mutant:
    id: str
    description: str
    path: str
    suite: str
    find: str | None = None
    replace: str | None = None
    delete: bool = False
    copy_to: str | None = None


SUITES: dict[str, tuple[str, tuple[str, ...]]] = {
    "catalog": ("", (sys.executable, "scripts/check_repo.py")),
    "style-backend": (
        "skills/style-evaluator",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "style-smoke": ("", (sys.executable, "plugins/principal-engineer-eval/evals/smoke.py")),
    "create-repo-docs": (
        "skills/create-repo-docs",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "create-repo-knowledge-base": (
        "skills/create-repo-knowledge-base",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "maintain-agent-instructions": (
        "skills/maintain-agent-instructions",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "maintain-repo-docs": (
        "skills/maintain-repo-docs",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "create-skill": (
        "skills/create-skill",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "create-plugin": (
        "skills/create-plugin",
        (sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "create-workspace-repo": (
        "skills/create-workspace-repo",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
    "update-workspace-repo": (
        "skills/update-workspace-repo",
        (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ),
}

# Follow the package version so the release workflow does not have to edit
# this test fixture every time it bumps the manifests.
_VERSION_LINE = next(line for line in (ROOT / "apm.yml").read_text(encoding="utf-8").splitlines() if line.startswith("version:"))
_VERSION_PARTS = [int(part) for part in _VERSION_LINE.split('"')[1].split(".")]
_DRIFT_VERSION = ".".join(str(part) for part in [*_VERSION_PARTS[:2], _VERSION_PARTS[2] + 1])

MUTANTS = [
    Mutant(
        "catalog-broken-plugin-reference",
        "standard-docs marketplace entry points at a nonexistent skill",
        ".claude-plugin/marketplace.json",
        "catalog",
        find='"./skills/standard-docs"',
        replace='"./skills/not-standard-docs"',
    ),
    Mutant(
        "style-backend-swallows-nonzero-exit",
        "backend non-zero exit is treated as success",
        "skills/style-evaluator/scripts/agent_backend.py",
        "style-backend",
        find="if result.returncode != 0:",
        replace="if False:",
    ),
    Mutant(
        "skill-creator-backend-swallows-nonzero-exit",
        "create-skill backend non-zero exit is treated as success",
        "skills/create-skill/scripts/agent_backend.py",
        "create-skill",
        find="if result.returncode != 0:",
        replace="if False:",
    ),
    Mutant(
        "skill-creator-failure-scored-as-miss",
        "a failed trigger probe is counted as 'did not trigger'",
        "skills/create-skill/scripts/run_eval.py",
        "create-skill",
        find="query_errors[query].append(str(e))",
        replace="query_triggers[query].append(False)",
    ),
    Mutant(
        "plugin-check-ignores-missing-entry-points",
        "host_packaging check no longer reports a missing OpenCode/Pi command or agent counterpart",
        "skills/create-plugin/scripts/host_packaging.py",
        "create-plugin",
        find='                plan.missing.append(f"{rel} (counterpart of the Claude command /{name})")',
        replace="                pass",
    ),
    Mutant(
        "plugin-conflicts-do-not-block-writes",
        "host_packaging sync overwrites or half-writes the tree despite a conflict",
        "skills/create-plugin/scripts/host_packaging.py",
        "create-plugin",
        find="    if plan.conflicts:\n        for item in plan.conflicts:\n            print(f\"conflict: {item}\")\n        print(\"nothing written: resolve the conflicts above, then rerun sync\")\n        return 1\n",
        replace="    for item in plan.conflicts:\n        print(f\"conflict: {item}\")\n",
    ),
    Mutant(
        "plugin-pi-skills-omits-last-skill",
        "package.json pi.skills silently drops the last skill",
        "skills/create-plugin/scripts/host_packaging.py",
        "create-plugin",
        find='pi["skills"] = [f"./skills/{name}" for name in skills]',
        replace='pi["skills"] = [f"./skills/{name}" for name in skills[:-1]]',
    ),
    Mutant(
        "init-docs-pointer-check-weakened",
        "check_docs accepts a CLAUDE.md with content besides the pointer",
        "skills/create-repo-docs/scripts/check_docs.py",
        "create-repo-docs",
        find="if lines != [POINTER_LINE]:",
        replace="if not lines:",
    ),
    Mutant(
        "init-docs-command-check-disabled",
        "check_docs stops verifying package.json scripts",
        "skills/create-repo-docs/scripts/check_docs.py",
        "create-repo-docs",
        find="if script in scripts or (not explicit_run and script in PM_BUILTINS):",
        replace="if True:",
    ),
    Mutant(
        "reevaluate-report-summary-unchecked",
        "report contract stops comparing summary counts with the tables",
        "skills/maintain-repo-docs/scripts/report_contract.py",
        "maintain-repo-docs",
        find="if actual != value:",
        replace="if False:",
    ),
    Mutant(
        "reevaluate-slop-scan-reads-code",
        "slop scan stops skipping fenced code blocks",
        "skills/maintain-repo-docs/scripts/slop_scan.py",
        "maintain-repo-docs",
        find="in_fence = not in_fence",
        replace="in_fence = False",
    ),
    Mutant(
        "reevaluate-drift-ignores-renames",
        "drift scan stops treating renamed files as stale paths",
        "skills/maintain-repo-docs/scripts/drift_scan.py",
        "maintain-repo-docs",
        find='if status in {"D", "R"}}',
        replace='if status in {"D"}}',
    ),
    Mutant(
        "instructions-imports-read-code",
        "instruction inventory treats @mentions inside fenced code as imports",
        "skills/maintain-agent-instructions/scripts/inventory.py",
        "maintain-agent-instructions",
        find="in_fence = not in_fence",
        replace="in_fence = False",
    ),
    Mutant(
        "instructions-cycles-ignored",
        "instruction inventory stops reporting import cycles",
        "skills/maintain-agent-instructions/scripts/inventory.py",
        "maintain-agent-instructions",
        find="if state.get(nxt) == 1:",
        replace="if False:",
    ),
    Mutant(
        "instructions-audit-edits-pass",
        "grader stops failing audit-only runs that changed files",
        "skills/maintain-agent-instructions/evals/grade.py",
        "maintain-agent-instructions",
        find="return not changed, ",
        replace="return True, ",
    ),
    Mutant(
        "catalog-shared-rubric-drifts",
        "maintain-repo-docs' copy of the shared rubric diverges from create-repo-docs'",
        "skills/maintain-repo-docs/references/rubric.md",
        "catalog",
        find="| G4 No invention |",
        replace="| G4 No guessing |",
    ),
    Mutant(
        "knowledge-adr-numbering-unchecked",
        "check_knowledge accepts duplicate ADR identities",
        "skills/create-repo-knowledge-base/scripts/check_knowledge.py",
        "create-repo-knowledge-base",
        find="if len(numbers) != len(set(numbers)):",
        replace="if False:",
    ),
    Mutant(
        "knowledge-pointer-check-disabled",
        "check_knowledge stops requiring AGENTS.md pointers",
        "skills/create-repo-knowledge-base/scripts/check_knowledge.py",
        "create-repo-knowledge-base",
        find="if present[key] and target not in text:",
        replace="if False:",
    ),
    Mutant(
        "catalog-adapted-license-removed",
        "an adapted component loses its upstream license",
        "skills/create-plugin/LICENSE.txt",
        "catalog",
        delete=True,
    ),
    Mutant(
        "catalog-workspace-kit-missing-skill",
        "the workspace-kit plugin omits a skill its lifecycle depends on",
        ".claude-plugin/marketplace.json",
        "catalog",
        find='        "./skills/discover-repo-architecture",\n',
        replace="",
    ),
    Mutant(
        "catalog-version-drift",
        "apm.yml is bumped without the marketplace entries",
        "apm.yml",
        "catalog",
        find=_VERSION_LINE,
        replace=f'version: "{_DRIFT_VERSION}"',
    ),
    Mutant(
        "catalog-agent-in-default-folder",
        "an agent is copied into the root agents/ folder, which every plugin would load",
        "plugins/workspace-kit/agents/workspace-creator.md",
        "catalog",
        copy_to="agents/workspace-creator.md",
    ),
    Mutant(
        "workspace-resolver-skips-identity",
        "the resolver accepts a checkout whose remotes do not match the manifest",
        "skills/create-workspace-repo/scripts/setup-workspace.py",
        "create-workspace-repo",
        find="        if matched is None:\n",
        replace="        if False:\n",
    ),
    Mutant(
        "workspace-resolver-stale-override-falls-back",
        "a stale override is reported as missing instead of needing correction",
        "skills/create-workspace-repo/scripts/setup-workspace.py",
        "create-workspace-repo",
        find="        status = STALE\n",
        replace="        status = MISSING\n",
    ),
    Mutant(
        "workspace-resolver-ignores-git-root",
        "the resolver accepts a subdirectory of another checkout",
        "skills/create-workspace-repo/scripts/setup-workspace.py",
        "create-workspace-repo",
        find="    if os.path.realpath(top) != os.path.realpath(str(path)):",
        replace="    if False:",
    ),
    Mutant(
        "workspace-scaffold-overwrites-customized",
        "the scaffold refreshes a customized generated file instead of reporting a conflict",
        "skills/create-workspace-repo/scripts/scaffold_workspace.py",
        "create-workspace-repo",
        find='    return {**action, "action": "conflict", "reason": "edited since generated, and the generated content changed; kept as is"}',
        replace='    return {**action, "action": "update", "reason": "edited since generated, and the generated content changed; kept as is"}',
    ),
    Mutant(
        "workspace-scaffold-clobbers-user-files",
        "the scaffold treats a hand-written file as an untouched generated one",
        "skills/create-workspace-repo/scripts/scaffold_workspace.py",
        "create-workspace-repo",
        find='        return {**action, "action": "preserve", "reason": "user-owned: not generated by the scaffold"}',
        replace='        return {**action, "action": "update", "reason": "user-owned: not generated by the scaffold"}',
    ),
    Mutant(
        "workspace-resolver-casefolds-paths",
        "the resolver treats Team/App and team/app on a self-hosted forge as one repo",
        "skills/create-workspace-repo/scripts/setup-workspace.py",
        "create-workspace-repo",
        find='    if host in CASE_INSENSITIVE_HOSTS or host.endswith(".visualstudio.com"):\n',
        replace="    if True:\n",
    ),
    Mutant(
        "workspace-maintain-copies-resolver",
        "the maintenance scaffold starts copying the resolver into the workspace again",
        "skills/update-workspace-repo/scripts/scaffold_workspace.py",
        "update-workspace-repo",
        find='    planned.append(plan_gitignore(facts, ws))\n',
        replace='    planned.append(plan_gitignore(facts, ws))\n    planned.append(Planned(LEGACY_RESOLVER, "template", (SCRIPTS / "setup-workspace.py").read_bytes()))\n',
    ),
    Mutant(
        "workspace-maintain-plan-writes",
        "plan stops being a dry run, so changes land before the user sees the report",
        "skills/update-workspace-repo/scripts/scaffold_workspace.py",
        "update-workspace-repo",
        find='    applied = mode in {"create", "apply"}\n',
        replace='    applied = mode in {"create", "apply", "plan"}\n',
    ),
    Mutant(
        "style-smoke-drops-style-payload",
        "run_eval stops sending the treatment style",
        "skills/style-evaluator/scripts/run_eval.py",
        "style-smoke",
        find='    if unit["is_multi_turn"]:',
        replace='    style = None\n    if unit["is_multi_turn"]:',
    ),
]

IGNORE = shutil.ignore_patterns(
    ".git", ".worktree", "artifacts", "results", "__pycache__", "*.pyc", ".idea", "node_modules", ".pytest_cache"
)


def run_command(cwd: Path, command: tuple[str, ...], timeout: float) -> tuple[int | None, str]:
    env = validate.isolated_env(cwd / ".home", cwd / ".tmp")
    try:
        completed = subprocess.run(
            list(command), cwd=cwd, env=env, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return None, f"timeout after {timeout}s"
    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode, output[-1500:]


def apply_mutant(target_root: Path, mutant: Mutant) -> None:
    path = target_root / mutant.path
    if mutant.delete:
        path.unlink()
        return
    if mutant.copy_to:
        destination = target_root / mutant.copy_to
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        return
    text = path.read_text(encoding="utf-8")
    if mutant.find is None or mutant.replace is None:
        raise ValueError(f"{mutant.id}: find/replace missing")
    occurrences = text.count(mutant.find)
    if occurrences != 1:
        raise ValueError(f"{mutant.id}: expected exactly one match, found {occurrences}")
    path.write_text(text.replace(mutant.find, mutant.replace, 1), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kill injected bugs with the offline suites.")
    parser.add_argument("--only", action="append", default=[], metavar="ID")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--keep", action="store_true", help="Keep the temporary mutated trees")
    args = parser.parse_args(argv)

    mutants = MUTANTS
    if args.only:
        mutants = [m for m in mutants if m.id in set(args.only)]
        missing = sorted(set(args.only) - {m.id for m in mutants})
        if missing:
            parser.error(f"unknown mutant id(s): {', '.join(missing)}")
    if args.list:
        for mutant in MUTANTS:
            print(f"{mutant.id:42} {mutant.suite:14} {mutant.description}")
        return 0

    for mutant in mutants:
        if mutant.suite not in SUITES:
            parser.error(f"{mutant.id}: unknown suite {mutant.suite}")
        if not mutant.delete and not mutant.copy_to:
            target = ROOT / mutant.path
            if not target.is_file():
                parser.error(f"{mutant.id}: target missing: {mutant.path}")
            if mutant.find is None or target.read_text(encoding="utf-8").count(mutant.find) != 1:
                parser.error(f"{mutant.id}: find string must appear exactly once in {mutant.path}")

    work_root = Path(tempfile.mkdtemp(prefix="agent-toolbox-mutants-"))
    summary_dir = Path(os.environ.get("VALIDATION_RUN_DIR") or work_root)
    summary_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        for suite_id in dict.fromkeys(m.suite for m in mutants):
            cwd_rel, command = SUITES[suite_id]
            tree = work_root / f"baseline-{suite_id}"
            shutil.copytree(ROOT, tree, ignore=IGNORE, symlinks=True)
            code, output = run_command(tree / cwd_rel, command, args.timeout)
            ok = code == 0
            rows.append({"kind": "baseline", "suite": suite_id, "status": "PASS" if ok else "FAIL", "detail": "" if ok else output[-300:]})

        failed_baselines = {r["suite"] for r in rows if r["status"] != "PASS"}
        for index, mutant in enumerate(mutants, start=1):
            if mutant.suite in failed_baselines:
                rows.append({"kind": "mutation", "id": mutant.id, "suite": mutant.suite, "status": "INVALID", "detail": "baseline failed"})
                continue
            cwd_rel, command = SUITES[mutant.suite]
            tree = work_root / f"mutant-{index:02d}-{mutant.id}"
            shutil.copytree(ROOT, tree, ignore=IGNORE, symlinks=True)
            try:
                apply_mutant(tree, mutant)
            except (OSError, ValueError) as exc:
                rows.append({"kind": "mutation", "id": mutant.id, "suite": mutant.suite, "status": "INVALID", "detail": str(exc)})
                continue
            code, output = run_command(tree / cwd_rel, command, args.timeout)
            if code is None:
                status = "ERROR"
            elif code != 0:
                status = "KILLED"
            else:
                status = "SURVIVED"
            rows.append({"kind": "mutation", "id": mutant.id, "suite": mutant.suite, "status": status, "detail": "" if status == "KILLED" else output[-500:]})
            log_path = summary_dir / "mutation-logs" / f"{mutant.id}.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(output, encoding="utf-8")

        baseline_failures = [r for r in rows if r["kind"] == "baseline" and r["status"] != "PASS"]
        killed = sum(1 for r in rows if r["status"] == "KILLED")
        survived = [r for r in rows if r["status"] == "SURVIVED"]
        invalid = [r for r in rows if r["status"] in {"INVALID", "ERROR"}]

        print("Baselines:")
        for row in (r for r in rows if r["kind"] == "baseline"):
            print(f"  [{row['status']}] {row['suite']}")
        print("\nMutants:")
        for row in (r for r in rows if r["kind"] == "mutation"):
            print(f"  [{row['status']:8}] {row['id']} ({row['suite']})")
        print(f"\nmutations: {killed} killed, {len(survived)} survived, {len(invalid)} invalid")
        for row in survived:
            print(f"\nSURVIVED: {row['id']}\n{row['detail']}", file=sys.stderr)
        for row in invalid:
            print(f"\nINVALID/ERROR: {row['id']}\n{row['detail']}", file=sys.stderr)
        for row in baseline_failures:
            print(f"\nBASELINE FAILED: {row['suite']}\n{row['detail']}", file=sys.stderr)

        result = {
            "baselines": [r for r in rows if r["kind"] == "baseline"],
            "mutants": [r for r in rows if r["kind"] == "mutation"],
            "killed": killed,
            "survived": len(survived),
            "invalid": len(invalid),
        }
        (summary_dir / "mutation-summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"summary: {summary_dir / 'mutation-summary.json'}")
        return 0 if not (baseline_failures or survived or invalid) else 1
    finally:
        if not args.keep:
            shutil.rmtree(work_root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
