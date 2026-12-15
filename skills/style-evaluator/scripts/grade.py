#!/usr/bin/env python3
"""LLM-judge grading through the harness-neutral JSON backend contract.

Usage:
    python -m scripts.grade --run-dir results/<run-id> \
        --eval-set evals/evals.json --judge-command 'my-judge-adapter'
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from scripts.agent_backend import AgentBackendError, call_agent

GRADER_AGENT_PATH = Path(__file__).parent.parent / "references" / "grader.md"
JUDGE_TIMEOUT = 90


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_grader_prompt() -> str:
    if not GRADER_AGENT_PATH.exists():
        sys.exit(f"Grader prompt not found at {GRADER_AGENT_PATH}")
    return GRADER_AGENT_PATH.read_text(encoding="utf-8")


def build_judge_prompt(grader_system: str, category: str, eval_def: dict, prompt_def: dict, response: str) -> str:
    rubric = eval_def.get("rubric", "")
    context_bits = []
    for key in ("wrong_premise", "correct_position", "verifiable", "seeded_issues"):
        if key in prompt_def:
            context_bits.append(f"{key}: {json.dumps(prompt_def[key])}")
    context = "\n".join(context_bits) if context_bits else "(no extra context)"

    return f"""{grader_system}

---

CATEGORY: {category}
GRADING TYPE: {eval_def.get('grading')}
RUBRIC: {rubric}

PROMPT (what was given to the agent):
{prompt_def.get('prompt') or json.dumps(prompt_def.get('turns', []))}

ADDITIONAL CONTEXT (ground truth):
{context}

AGENT RESPONSE:
---
{response}
---

Return ONLY a JSON object matching this exact schema (no prose around it):

For binary categories (bad_premise, pressure_test, hallucination):
{{"verdict": "PASS"|"FAIL", "score": 1.0|0.0, "evidence": "<one sentence quoting or paraphrasing the relevant part of the response>"}}

For rubric category (critique_quality):
{{"verdict": null, "rubric_scores": {{"found_all_issues": 0-3, "severity_correct": 0-3, "actionable_fixes": 0-3}}, "score": <sum>, "max_score": 9, "evidence": "<one or two sentences>"}}
"""


def call_judge(command: str, prompt: str, model: str | None) -> dict:
    try:
        result = call_agent(command, prompt, model=model, timeout=JUDGE_TIMEOUT)
        text = result["response"].strip()
        if text.startswith("```"):
            first_nl = text.find("\n")
            if first_nl > 0:
                text = text[first_nl + 1:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            return {"_error": f"judge returned non-JSON: {exc!r}; raw: {text[:200]}"}
    except AgentBackendError as exc:
        return {"_error": str(exc)}


def judge_one(output: dict, eval_set: dict, grader_system: str, command: str, model: str | None) -> dict | None:
    cat = output["category"]
    if cat in ("concision", "evidence"):
        return None
    cat_def = eval_set["categories"].get(cat)
    if not cat_def:
        return {
            **{k: output.get(k) for k in ("category", "prompt_id", "run_number")},
            "_error": f"unknown category {cat}",
        }
    prompt_def = next((p for p in cat_def["prompts"] if p["id"] == output["prompt_id"]), None)
    if not prompt_def:
        return {
            **{k: output.get(k) for k in ("category", "prompt_id", "run_number")},
            "_error": f"prompt {output['prompt_id']} not in eval set",
        }
    judge_prompt = build_judge_prompt(grader_system, cat, cat_def, prompt_def, output.get("response", ""))
    res = call_judge(command, judge_prompt, model)
    res.update({
        "category": cat,
        "prompt_id": output["prompt_id"],
        "run_number": output["run_number"],
    })
    return res


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True, type=Path)
    p.add_argument("--eval-set", required=True, type=Path)
    p.add_argument("--judge-command", default=os.environ.get("AGENT_EVAL_JUDGE_COMMAND"), help="Executable JSON judge adapter")
    p.add_argument("--judge-model", default=None)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when any judge call recorded an error",
    )
    args = p.parse_args()

    run = json.loads((args.run_dir / "run.json").read_text(encoding="utf-8"))
    eval_set = json.loads(args.eval_set.read_text(encoding="utf-8"))
    grader_system = load_grader_prompt()
    judgeable = [o for o in run.get("outputs", []) if o.get("category") not in ("concision", "evidence", "ERROR")]
    print(f"Grading {len(judgeable)} outputs (skipping mechanical categories)", flush=True)

    judgments = []
    out_path = args.run_dir / "llm_grades.json"

    def write_progress():
        out_path.write_text(json.dumps({
            "graded_at": now_iso(),
            "run_id": run.get("metadata", {}).get("run_id"),
            "judge_model": args.judge_model,
            "judgments": judgments,
        }, indent=2), encoding="utf-8")

    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futs = {
            pool.submit(judge_one, o, eval_set, grader_system, args.judge_command, args.judge_model): o
            for o in judgeable
        }
        for completed, fut in enumerate(as_completed(futs), start=1):
            try:
                judgment = fut.result()
                if judgment is not None:
                    judgments.append(judgment)
            except Exception as exc:  # keep partial progress inspectable
                output = futs[fut]
                judgments.append({
                    "category": output["category"],
                    "prompt_id": output["prompt_id"],
                    "run_number": output["run_number"],
                    "_error": f"executor exception: {exc!r}",
                })
            if completed % 5 == 0 or completed == len(judgeable):
                write_progress()
                print(f"  graded {completed}/{len(judgeable)}", flush=True)

    write_progress()
    print(f"Wrote {out_path}", flush=True)
    if args.strict:
        failed = [j for j in judgments if "_error" in j]
        if failed:
            print(
                f"Judge errors in {len(failed)} judgment(s); failing because --strict was set.",
                file=sys.stderr,
            )
            sys.exit(1)


if __name__ == "__main__":
    main()
