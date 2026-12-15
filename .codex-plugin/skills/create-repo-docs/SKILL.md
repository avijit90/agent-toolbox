---
name: create-repo-docs
description: Create or regenerate a repo's README.md, AGENTS.md, and a one-line CLAUDE.md that imports AGENTS.md, from evidence in the code. Use for /init-style setup, writing or redoing these files, or migrating an old CLAUDE.md or Cursor/Copilot rules into AGENTS.md.
---

# create-repo-docs (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/create-repo-docs/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/create-repo-docs/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/create-repo-docs/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
