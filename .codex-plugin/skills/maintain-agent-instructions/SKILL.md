---
name: maintain-agent-instructions
description: Initialize, audit, prune, or update a repository's agent instructions (AGENTS.md, CLAUDE.md, nested agent files), save recurring repo lessons into them, or measure whether they help agents. Use when the request is about those instruction files themselves, not for ordinary coding tasks or general documentation.
---

# maintain-agent-instructions (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/maintain-agent-instructions/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/maintain-agent-instructions/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/maintain-agent-instructions/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
