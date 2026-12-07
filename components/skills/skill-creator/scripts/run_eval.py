#!/usr/bin/env python3
"""Run trigger evaluation for a skill description.

Tests whether a skill's description causes an agent to trigger (choose the
skill) for a set of queries. Each probe goes through the backend contract in
scripts/agent_backend.py, so any harness with an adapter can be measured.
Outputs results as JSON.

A backend failure is not a trigger miss: failed probes are counted separately
and excluded from the trigger rate. A query with no successful probe is marked
as an error and fails.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from scripts.agent_backend import SkillBackendError, probe_trigger, resolve_command
from scripts.utils import parse_skill_md


def run_eval(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    num_workers: int,
    timeout: int,
    backend_command: str,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
    model: str | None = None,
) -> dict:
    """Run the full eval set and return results."""
    query_triggers: dict[str, list[bool]] = {}
    query_errors: dict[str, list[str]] = {}
    query_items: dict[str, dict] = {}

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        future_to_item = {}
        for item in eval_set:
            query_items[item["query"]] = item
            query_triggers.setdefault(item["query"], [])
            query_errors.setdefault(item["query"], [])
            for _ in range(runs_per_query):
                future = executor.submit(
                    probe_trigger,
                    backend_command,
                    item["query"],
                    skill_name,
                    description,
                    model=model,
                    timeout=timeout,
                )
                future_to_item[future] = item

        for future in as_completed(future_to_item):
            query = future_to_item[future]["query"]
            try:
                query_triggers[query].append(future.result())
            except SkillBackendError as e:
                query_errors[query].append(str(e))
                print(f"Warning: backend probe failed: {e}", file=sys.stderr)

    results = []
    for query, item in query_items.items():
        triggers = query_triggers[query]
        errors = query_errors[query]
        should_trigger = item["should_trigger"]
        if triggers:
            trigger_rate = sum(triggers) / len(triggers)
            if should_trigger:
                did_pass = trigger_rate >= trigger_threshold
            else:
                did_pass = trigger_rate < trigger_threshold
        else:
            trigger_rate = None
            did_pass = False
        result = {
            "query": query,
            "should_trigger": should_trigger,
            "trigger_rate": trigger_rate,
            "triggers": sum(triggers),
            "runs": len(triggers),
            "errors": len(errors),
            "pass": did_pass,
        }
        if not triggers:
            result["error"] = errors[0] if errors else "no probes ran"
        results.append(result)

    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    errored = sum(1 for r in results if r["runs"] == 0)

    return {
        "skill_name": skill_name,
        "description": description,
        "results": results,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "errored": errored,
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Run trigger evaluation for a skill description")
    parser.add_argument("--eval-set", required=True, help="Path to eval set JSON file")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override description to test")
    parser.add_argument("--backend-command", default=None, help="Adapter command (default: $SKILL_EVAL_COMMAND)")
    parser.add_argument("--num-workers", type=int, default=10, help="Number of parallel workers")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per probe in seconds")
    parser.add_argument("--runs-per-query", type=int, default=3, help="Number of runs per query")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold")
    parser.add_argument("--model", default=None, help="Model identifier passed to the adapter")
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    eval_set = json.loads(Path(args.eval_set).read_text())
    skill_path = Path(args.skill_path)

    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        sys.exit(1)
    try:
        backend_command = resolve_command(args.backend_command)
    except SkillBackendError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(2)

    name, original_description, _ = parse_skill_md(skill_path)
    description = args.description or original_description

    if args.verbose:
        print(f"Evaluating: {description}", file=sys.stderr)

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        num_workers=args.num_workers,
        timeout=args.timeout,
        backend_command=backend_command,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
    )

    if args.verbose:
        summary = output["summary"]
        print(f"Results: {summary['passed']}/{summary['total']} passed, {summary['errored']} errored", file=sys.stderr)
        for r in output["results"]:
            status = "ERROR" if r["runs"] == 0 else ("PASS" if r["pass"] else "FAIL")
            rate_str = f"{r['triggers']}/{r['runs']}"
            print(f"  [{status}] rate={rate_str} expected={r['should_trigger']}: {r['query'][:70]}", file=sys.stderr)

    print(json.dumps(output, indent=2))
    if output["summary"]["errored"]:
        sys.exit(3)


if __name__ == "__main__":
    main()
