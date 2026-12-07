"""Harness-neutral backend contract for output-style evaluation.

A distribution adapter exposes an executable command. This module invokes it
with a JSON request on stdin and expects one JSON response on stdout. The
adapter owns native session, model, style-activation, and resume behavior.
"""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path


class AgentBackendError(RuntimeError):
    """A backend invocation or response violated the adapter contract."""


def style_details(style_path: Path | None) -> dict | None:
    """Return the complete style payload; no host-specific installation occurs."""
    if style_path is None:
        return None
    path = style_path.expanduser().resolve()
    if not path.is_file():
        raise AgentBackendError(f"style file not found: {path}")
    text = path.read_text(encoding="utf-8")
    name = path.stem
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            for line in text[3:end].splitlines():
                if line.strip().startswith("name:"):
                    name = line.split(":", 1)[1].strip()
                    break
    return {"path": str(path), "name": name, "content": text}


def call_agent(
    command: str,
    prompt: str,
    *,
    style: dict | None = None,
    model: str | None = None,
    session_id: str | None = None,
    timeout: int = 120,
) -> dict:
    """Invoke an adapter and normalize its response.

    Request fields:
      prompt: text for this turn, including any attached code
      style: null for baseline, otherwise {path, name, content}
      model: optional model identifier interpreted by the adapter
      session_id: null for a new session; prior ID when continuing a turn

    Response fields:
      response (or result): response text
      session_id: optional ID used to continue a multi-turn evaluation
      usage: optional {input_tokens, output_tokens}
    """
    if not command or not command.strip():
        raise AgentBackendError(
            "no agent backend configured; pass --agent-command/--judge-command "
            "or set AGENT_EVAL_COMMAND/AGENT_EVAL_JUDGE_COMMAND"
        )

    request = {
        "prompt": prompt,
        "style": style,
        "model": model,
        "session_id": session_id,
    }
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
        raise AgentBackendError(f"backend timeout after {timeout}s") from exc
    except UnicodeDecodeError as exc:
        raise AgentBackendError("backend returned non-UTF-8 output") from exc
    except OSError as exc:
        raise AgentBackendError(f"could not execute backend: {exc}") from exc

    if result.returncode != 0:
        raise AgentBackendError(
            f"backend exited {result.returncode}: {result.stderr[:500]}"
        )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise AgentBackendError(
            f"backend returned non-JSON output: {result.stdout[:200]}"
        ) from exc
    if not isinstance(payload, dict):
        raise AgentBackendError("backend response must be a JSON object")

    response = payload.get("response", payload.get("result"))
    if not isinstance(response, str):
        raise AgentBackendError("backend response is missing string field 'response'")
    usage = payload.get("usage")
    if usage is None:
        usage = {}
    if not isinstance(usage, dict):
        raise AgentBackendError("backend response field 'usage' must be an object")
    tokens = {}
    for key in ("input_tokens", "output_tokens"):
        value = usage.get(key)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool)):
            raise AgentBackendError(
                f"backend response usage.{key} must be an integer when present"
            )
        tokens[key] = value
    return {
        "response": response,
        "session_id": payload.get("session_id"),
        "tokens_in": tokens["input_tokens"],
        "tokens_out": tokens["output_tokens"],
    }
