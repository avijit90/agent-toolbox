"""Harness-neutral backend contract for skill-creator's model calls.

Description optimization needs two things from a live agent: a text completion
(to propose a better description) and a trigger probe (does the agent choose a
skill with this name and description for this query?). Both are harness
specific, so a distribution adapter or the user supplies an executable command.

This module runs that command with one JSON request on stdin and expects one
JSON object on stdout. See references/backend-contract.md for the full
contract. The adapter owns skill registration, invocation detection, model
selection, authentication, and cleanup.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess

ENV_VAR = "SKILL_EVAL_COMMAND"


class SkillBackendError(RuntimeError):
    """A backend invocation or response violated the adapter contract."""


def resolve_command(command: str | None) -> str:
    """Return the configured adapter command, or raise a clear error."""
    resolved = command or os.environ.get(ENV_VAR, "")
    if not resolved.strip():
        raise SkillBackendError(
            f"no agent backend configured; pass --backend-command or set {ENV_VAR}"
        )
    return resolved


def _invoke(command: str, request: dict, timeout: int) -> dict:
    try:
        result = subprocess.run(
            shlex.split(command),
            input=json.dumps(request),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SkillBackendError(f"backend timeout after {timeout}s") from exc
    except UnicodeDecodeError as exc:
        raise SkillBackendError("backend returned non-UTF-8 output") from exc
    except OSError as exc:
        raise SkillBackendError(f"could not execute backend: {exc}") from exc

    if result.returncode != 0:
        raise SkillBackendError(
            f"backend exited {result.returncode}: {result.stderr[:500]}"
        )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SkillBackendError(
            f"backend returned non-JSON output: {result.stdout[:200]}"
        ) from exc
    if not isinstance(payload, dict):
        raise SkillBackendError("backend response must be a JSON object")
    return payload


def complete(command: str, prompt: str, *, model: str | None = None, timeout: int = 300) -> str:
    """Ask the backend model for a text completion."""
    payload = _invoke(
        command,
        {"kind": "complete", "prompt": prompt, "model": model},
        timeout,
    )
    response = payload.get("response")
    if not isinstance(response, str):
        raise SkillBackendError("complete response is missing string field 'response'")
    return response


def probe_trigger(
    command: str,
    query: str,
    skill_name: str,
    description: str,
    *,
    model: str | None = None,
    timeout: int = 30,
) -> bool:
    """Ask the backend whether the agent selects the skill for this query."""
    payload = _invoke(
        command,
        {
            "kind": "trigger",
            "query": query,
            "skill": {"name": skill_name, "description": description},
            "model": model,
        },
        timeout,
    )
    triggered = payload.get("triggered")
    if not isinstance(triggered, bool):
        raise SkillBackendError("trigger response is missing boolean field 'triggered'")
    return triggered
