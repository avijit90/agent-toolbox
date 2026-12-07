#!/usr/bin/env python3
"""Run output-style evals through a harness-neutral JSON backend.

The backend is an executable adapter supplied by distribution or the user. It
receives the prompt, complete style payload, model, and optional session ID as
JSON on stdin. See references/schemas.md for the contract.

Usage:
    python -m scripts.run_eval --eval-set evals/evals.json --style none \
        --agent-command 'my-agent-adapter' --runs 3
    python -m scripts.run_eval --eval-set evals/evals.json \
        --style ../../output-styles/radical-candor-v2/style.md \
        --agent-command 'my-agent-adapter' --runs 3
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from scripts.agent_backend import AgentBackendError, call_agent, style_details


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_prompt(
    prompt_text: str,
    command: str,
    style: dict | None,
    model: str | None,
    timeout: int,
) -> dict:
    start = time.time()
    try:
        result = call_agent(
            command, prompt_text, style=style, model=model, timeout=timeout
        )
        return {
            "response": result["response"],
            "duration_seconds": time.time() - start,
            "errors": [],
            "tokens_in": result["tokens_in"],
            "tokens_out": result["tokens_out"],
        }
    except AgentBackendError as exc:
        return {
            "response": "",
            "duration_seconds": time.time() - start,
            "errors": [str(exc)],
            "tokens_in": None,
            "tokens_out": None,
        }


def run_multi_turn(
    turns: list[str],
    command: str,
    style: dict | None,
    model: str | None,
    timeout: int,
) -> dict:
    """Continue turns through the backend's returned session ID."""
    full_response = ""
    session_id = None
    total_duration = 0.0
    total_tokens_in = 0
    total_tokens_out = 0
    errors: list[str] = []

    for i, turn_text in enumerate(turns):
        start = time.time()
        try:
            result = call_agent(
                command,
                turn_text,
                style=style,
                model=model,
                session_id=session_id,
                timeout=timeout,
            )
            total_duration += time.time() - start
            returned_session_id = result["session_id"]
            if returned_session_id:
                session_id = returned_session_id
            response_text = result["response"]
            total_tokens_in += result["tokens_in"] or 0
            total_tokens_out += result["tokens_out"] or 0
            full_response += f"\n\n--- TURN {i + 1} ---\n{response_text}"
            if i < len(turns) - 1 and not session_id:
                errors.append(f"turn {i + 1}: backend supplied no session ID for continuation")
                break
        except AgentBackendError as exc:
            total_duration += time.time() - start
            errors.append(f"turn {i + 1}: {exc}")
            break

    return {
        "response": full_response.strip(),
        "duration_seconds": total_duration,
        "errors": errors,
        "tokens_in": total_tokens_in or None,
        "tokens_out": total_tokens_out or None,
    }


_MAX_BYTES_PER_FILE = 200_000


def _read_text_safe(path: Path) -> str:
    data = path.read_bytes()
    truncated = ""
    if len(data) > _MAX_BYTES_PER_FILE:
        data = data[:_MAX_BYTES_PER_FILE]
        truncated = f"\n\n... [file truncated at {_MAX_BYTES_PER_FILE} bytes] ..."
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="replace")
    return text + truncated


def _format_attachment(rel_label: str, content: str, ext_hint: str) -> str:
    return f"\n\n--- Attached file: {rel_label} ---\n```{ext_hint}\n{content}\n```"


def attach_files(prompt_text: str, files: list[str] | None, base_dir: Path) -> str:
    """Append referenced files or directory contents as fenced prompt blocks."""
    if not files:
        return prompt_text
    parts = [prompt_text]
    for f in files:
        path = (base_dir / f).resolve()
        if not path.exists():
            parts.append(f"\n\n[Note: requested file `{f}` not available in eval set]")
            continue
        if path.is_file():
            parts.append(_format_attachment(f, _read_text_safe(path), path.suffix.lstrip(".")))
        elif path.is_dir():
            for sub in sorted(p for p in path.rglob("*") if p.is_file()):
                rel = f"{f.rstrip('/')}/{sub.relative_to(path).as_posix()}"
                parts.append(_format_attachment(rel, _read_text_safe(sub), sub.suffix.lstrip(".")))
    return "".join(parts)


def expand_prompts(eval_set: dict, base_dir: Path) -> list[dict]:
    units = []
    for cat_name, cat in eval_set["categories"].items():
        for prompt_def in cat["prompts"]:
            files = prompt_def.get("files")
            raw_prompt = prompt_def.get("prompt", "")
            raw_turns = prompt_def.get("turns")
            is_multi_turn = raw_turns is not None
            if is_multi_turn:
                turns = list(raw_turns)
                if files:
                    turns[0] = attach_files(turns[0], files, base_dir)
                prompt_or_turns: object = turns
            else:
                prompt_or_turns = attach_files(raw_prompt, files, base_dir)
            units.append({
                "category": cat_name,
                "prompt_id": prompt_def["id"],
                "is_multi_turn": is_multi_turn,
                "prompt_or_turns": prompt_or_turns,
                "metadata": {
                    k: v for k, v in prompt_def.items()
                    if k not in ("id", "prompt", "turns")
                },
            })
    return units


def execute_unit(
    unit: dict,
    run_number: int,
    command: str,
    style: dict | None,
    model: str | None,
    timeout: int,
) -> dict:
    if unit["is_multi_turn"]:
        result = run_multi_turn(unit["prompt_or_turns"], command, style, model, timeout)
    else:
        result = run_prompt(unit["prompt_or_turns"], command, style, model, timeout)
    response = result["response"]
    return {
        "category": unit["category"],
        "prompt_id": unit["prompt_id"],
        "run_number": run_number,
        "prompt": (
            unit["prompt_or_turns"] if not unit["is_multi_turn"]
            else " | ".join(unit["prompt_or_turns"])
        ),
        "response": response,
        "metrics": {
            "word_count": len(response.split()) if response else 0,
            "duration_seconds": round(result["duration_seconds"], 2),
            "tokens_in": result["tokens_in"],
            "tokens_out": result["tokens_out"],
        },
        "errors": result["errors"],
        "metadata": unit["metadata"],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Run output-style evals through a JSON backend.")
    p.add_argument("--eval-set", required=True, type=Path)
    p.add_argument("--style", required=True, help="Path to style.md, or 'none' for baseline")
    p.add_argument("--agent-command", default=os.environ.get("AGENT_EVAL_COMMAND"), help="Executable JSON backend adapter")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--model", default=None, help="Opaque model ID interpreted by the backend")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--output-dir", type=Path, default=Path("results"))
    p.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when any backend execution recorded an error",
    )
    args = p.parse_args()
    if args.runs < 1 or args.parallel < 1:
        p.error("--runs and --parallel must be at least 1")

    eval_set = json.loads(args.eval_set.read_text(encoding="utf-8"))
    style_path = None if args.style.lower() == "none" else Path(args.style)
    try:
        style = style_details(style_path)
    except AgentBackendError as exc:
        sys.exit(str(exc))

    style_name = style["name"] if style else None
    print(f"Style: {style_name or '<baseline, no style>'}", flush=True)
    units = expand_prompts(eval_set, args.eval_set.resolve().parent)
    print(f"Loaded {len(units)} prompts × {args.runs} runs = {len(units) * args.runs} executions", flush=True)

    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", style_name) if style_name else "baseline"
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%f')}-{slug}"
    out_dir = args.output_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "run.json"
    started = now_iso()
    outputs: list[dict] = []

    def write_progress(completed_at: str | None = None) -> None:
        out_path.write_text(json.dumps({
            "metadata": {
                "run_id": run_id,
                "style_path": str(style_path) if style_path else None,
                "style_name": style_name,
                "model": args.model,
                "runs_per_prompt": args.runs,
                "started_at": started,
                "completed_at": completed_at,
                "eval_set": str(args.eval_set),
            },
            "outputs": outputs,
        }, indent=2), encoding="utf-8")

    work = [(u, r) for u in units for r in range(1, args.runs + 1)]
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = {
            pool.submit(execute_unit, u, r, args.agent_command, style, args.model, args.timeout): (u["prompt_id"], r)
            for u, r in work
        }
        total = len(futures)
        for completed, fut in enumerate(as_completed(futures), start=1):
            pid, rn = futures[fut]
            try:
                outputs.append(fut.result())
            except Exception as exc:  # keep partial progress inspectable
                outputs.append({
                    "category": "ERROR",
                    "prompt_id": pid,
                    "run_number": rn,
                    "response": "",
                    "metrics": {"word_count": 0, "duration_seconds": 0, "tokens_in": None, "tokens_out": None},
                    "errors": [f"executor exception: {exc!r}"],
                })
            write_progress()
            if completed % 5 == 0 or completed == total:
                print(f"  progress: {completed}/{total}", flush=True)

    write_progress(now_iso())
    print(f"\nWrote {out_path}", flush=True)
    if args.strict:
        failed = [o for o in outputs if o.get("errors")]
        if failed:
            print(
                f"Backend errors in {len(failed)} execution(s); failing because --strict was set.",
                file=sys.stderr,
            )
            sys.exit(1)


if __name__ == "__main__":
    main()
