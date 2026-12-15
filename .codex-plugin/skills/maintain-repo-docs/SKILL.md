---
name: maintain-repo-docs
description: Audit and deslop a repo's docs (AGENTS.md, CLAUDE.md, README, docs/) against the code, or check what a merge or PR made stale. Reports with evidence first, then applies approved fixes; also captures session learnings. Use for doc audits, cleanup, AI-sounding filler, or docs drift after a change.
---

# maintain-repo-docs (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/maintain-repo-docs/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/maintain-repo-docs/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/maintain-repo-docs/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
