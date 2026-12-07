#!/usr/bin/env python3
"""Specification invariants for the telegram-tower remote-session workflow.

These are static checks on the portable contract. The workflow has no native
runtime adapter in this source repository, so runtime behavior (launch, resume,
process discovery, stop) is UNSUPPORTED here and must not be reported as
tested. A distribution adapter must bring its own fake-adapter and pinned-host
integration tests. See docs/validation-matrix.md.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = None
for candidate in [Path(__file__).resolve().parent, *Path(__file__).resolve().parents]:
    if (candidate / "components").is_dir() and (candidate / "README.md").is_file():
        ROOT = candidate
        break
if ROOT is None:
    raise SystemExit("could not locate repository root")

WORKFLOW = ROOT / "components" / "workflows" / "remote-session-dispatch" / "workflow.md"
COMMANDS = ["spawn-rc", "list-sessions", "resume-rc", "list-rc", "kill-rc"]

passes = 0
failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passes, failures
    if ok:
        passes += 1
    else:
        failures += 1
        print(f"[FAIL] {label}" + (f" — {detail}" if detail else ""))


def main() -> None:
    check("workflow exists", WORKFLOW.is_file(), str(WORKFLOW))
    text = WORKFLOW.read_text(encoding="utf-8") if WORKFLOW.is_file() else ""

    for capability in (
        "Named sessions",
        "Session discovery",
        "Interactive launch",
        "Resume",
        "Remote control",
        "Process control",
        "Non-interactive working directory",
    ):
        check(f"declares capability: {capability}", capability in text)

    check("control-name grammar is restricted", "[A-Za-z0-9-]+" in text)
    for reserved in ("dispatcher", "channels", "telegram", "tower"):
        check(f"reserved controller term documented: {reserved}", reserved in text.lower())
    check("stop matches the complete control name", "complete control name" in text and "substring" in text)
    check("ambiguity never auto-resumes", "Do not resume one arbitrarily" in text)
    check("kill refuses the controller", "Never kill the controller" in text)
    check("adapter must report unsupported capabilities", "report unsupported capabilities" in text)
    check("no native CLI is prescribed", not re.search(r"`(claude|codex|opencode)\b", text, re.I))
    check(
        "workflow states that runtime integration belongs to a distribution adapter",
        "distribution adapter" in text and "portable contract" in text,
    )

    plugin = ROOT / "components" / "plugins" / "telegram-tower" / "plugin.yaml"
    check("plugin definition exists", plugin.is_file())
    plugin_text = plugin.read_text(encoding="utf-8") if plugin.is_file() else ""
    for command in COMMANDS:
        command_file = ROOT / "components" / "commands" / command / "command.md"
        check(f"command exists: {command}", command_file.is_file())
        if command_file.is_file():
            content = command_file.read_text(encoding="utf-8")
            check(
                f"command invokes the portable workflow: {command}",
                "components/workflows/remote-session-dispatch" in content,
            )
        check(f"plugin composes command: {command}", f"components/commands/{command}" in plugin_text)

    check(
        "runtime behavior is explicitly unsupported in this repository",
        (ROOT / "docs" / "validation-matrix.md").is_file(),
        "docs/validation-matrix.md is the capability record",
    )

    print(f"telegram spec invariants: {passes} passed, {failures} failed")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
