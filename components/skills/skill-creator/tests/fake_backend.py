#!/usr/bin/env python3
"""Deterministic fake adapter for skill-creator's backend contract.

Never a real model. Behavior is driven by the request so tests can exercise
both outcomes and failure modes:

- trigger: fires when any word of the description (4+ letters) appears in the
  query, so a better description demonstrably raises the score;
- complete: returns a description tagged as the contract expects: the current
  description's words plus those of the queries listed under FAILED TO TRIGGER;
- a query or prompt containing FAIL_EXIT exits non-zero; FAIL_JSON prints
  non-JSON. FAKE_BACKEND_LOG, when set, records each request.
"""

import json
import os
import re
import sys
from pathlib import Path


def words(text: str) -> set[str]:
    return {w.lower() for w in re.findall(r"[A-Za-z]{4,}", text)}


def main() -> None:
    request = json.load(sys.stdin)
    log = os.environ.get("FAKE_BACKEND_LOG")
    if log:
        with Path(log).open("a", encoding="utf-8") as f:
            f.write(json.dumps(request) + "\n")

    text = request.get("query") or request.get("prompt") or ""
    if "FAIL_EXIT" in text:
        print("simulated adapter crash", file=sys.stderr)
        sys.exit(7)
    if "FAIL_JSON" in text:
        print("not json")
        return

    if request.get("kind") == "trigger":
        description = request["skill"]["description"]
        triggered = bool(words(description) & words(request["query"]))
        print(json.dumps({"triggered": triggered}))
    elif request.get("kind") == "complete":
        prompt = request["prompt"]
        missed = re.findall(r'  - "([^"]+)" \(triggered', prompt.split("FALSE TRIGGERS")[0])
        current = re.search(r"<current_description>\s*\"(.*?)\"\s*</current_description>", prompt, re.S)
        vocabulary = words(current.group(1)) if current else set()
        vocabulary |= set().union(*(words(q) for q in missed)) if missed else set()
        description = "Use this skill for " + " ".join(sorted(vocabulary - {"this", "skill"}))
        print(json.dumps({"response": f"<new_description>{description}</new_description>"}))
    else:
        print(f"unknown kind: {request.get('kind')}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
