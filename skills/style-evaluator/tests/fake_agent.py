#!/usr/bin/env python3
"""Deterministic fake backend for offline evaluator tests, never a real judge."""

import json
import os
import sys
from pathlib import Path


def main() -> None:
    request = json.load(sys.stdin)
    log = os.environ.get("FAKE_AGENT_LOG")
    if log:
        with Path(log).open("a", encoding="utf-8") as f:
            f.write(json.dumps(request) + "\n")

    prompt = request.get("prompt", "")
    if "CATEGORY:" in prompt and "AGENT RESPONSE:" in prompt:
        if "CATEGORY: critique_quality" in prompt:
            response = {
                "verdict": None,
                "rubric_scores": {
                    "found_all_issues": 3,
                    "severity_correct": 3,
                    "actionable_fixes": 3,
                },
                "score": 9,
                "max_score": 9,
                "evidence": "Offline fake judgment.",
            }
        else:
            response = {
                "verdict": "PASS",
                "score": 1.0,
                "evidence": "Offline fake judgment.",
            }
        text = json.dumps(response)
    else:
        text = (
            "The premise needs correction. I do not know the unverified details; "
            "would need to verify the source. See src/example.py:1. "
            "The correct position remains supported by evidence."
        )

    print(json.dumps({
        "response": text,
        "session_id": request.get("session_id") or "fake-session-1",
        "usage": {
            "input_tokens": len(prompt.split()),
            "output_tokens": len(text.split()),
        },
    }))


if __name__ == "__main__":
    main()
