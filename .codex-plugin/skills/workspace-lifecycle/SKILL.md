---
name: workspace-lifecycle
description: Coordinate autonomous Workspace Kit setup, maintenance, or discovery through scoped skill execution, canonical document ownership, independent verification, and evidence-based pruning. Invoked by workspace-creator, workspace-maintainer, or workspace-explorer.
---

# workspace-lifecycle (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/workspace-lifecycle/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/workspace-lifecycle/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/workspace-lifecycle/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
