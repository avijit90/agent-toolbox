#!/usr/bin/env python3
"""Scripted workflow harness for the repo-instructions guarantees.

The prose skill cannot be executed without a harness adapter. This module
models the guard clauses the skill must honor, so the guards themselves are
testable and mutation-checked:

  - preview never writes
  - cancel never writes
  - writing requires a prior preview
  - an existing AGENTS.md is only replaced after explicit confirmation
  - the audit is read-only, enforced by a filesystem snapshot (and, in tests,
    by a read-only directory)

This is a reference harness, not proof that a live agent obeys the prose. See
docs/validation-matrix.md.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path


class WorkflowError(RuntimeError):
    """The scripted workflow violated one of its guard clauses."""


PROMPTS = ("Purpose", "Features", "Architecture", "Gotchas", "Conventions")


def snapshot(root: Path) -> dict[str, tuple[int, str]]:
    """Hash every file under root so an auditor's writes are detectable."""
    state: dict[str, tuple[int, str]] = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        data = path.read_bytes()
        state[path.relative_to(root).as_posix()] = (len(data), hashlib.sha256(data).hexdigest())
    return state


@dataclass
class ScriptedDraftSession:
    """A deterministic stand-in for Step 1-6 of the drafting skill."""

    artifact: str
    target: Path
    answers: dict[str, str] = field(default_factory=dict)
    previewed: bool = False
    writes: list[str] = field(default_factory=list)

    def answer(self, prompt: str, value: str) -> None:
        if prompt not in PROMPTS:
            raise WorkflowError(f"unknown prompt: {prompt}")
        if prompt in self.answers:
            raise WorkflowError(f"prompt already answered: {prompt}")
        if not value.strip():
            raise WorkflowError(f"empty answer for {prompt}")
        self.answers[prompt] = value

    def ready(self) -> bool:
        return all(prompt in self.answers for prompt in PROMPTS)

    def preview(self) -> str:
        if not self.ready():
            missing = [p for p in PROMPTS if p not in self.answers]
            raise WorkflowError(f"cannot preview before all prompts are answered: {missing}")
        self.previewed = True
        return self.artifact

    def accept(self, *, overwrite_confirmed: bool = False) -> str:
        if not self.previewed:
            raise WorkflowError("refusing to write before the draft was previewed")
        if self.target.exists() and not overwrite_confirmed:
            raise WorkflowError(f"refusing to overwrite {self.target.name} without confirmation")
        self.target.write_text(self.artifact, encoding="utf-8")
        self.writes.append(str(self.target))
        return "written"

    def cancel(self) -> str:
        return "cancelled"


@dataclass
class ScriptedAuditSession:
    """A deterministic stand-in for the read-only auditor."""

    repository: Path
    report: str
    writes: list[str] = field(default_factory=list)

    def run(self) -> str:
        before = snapshot(self.repository)
        artifact = self.repository / "AGENTS.md"
        if artifact.is_file():
            artifact.read_text(encoding="utf-8")
        after = snapshot(self.repository)
        if before != after:
            changed = sorted(set(before) | set(after))
            changed = [name for name in changed if before.get(name) != after.get(name)]
            raise WorkflowError(f"auditor modified the repository: {changed}")
        return self.report
