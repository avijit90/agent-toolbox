---
name: update-workspace-repo
description: Update an existing multi-repo workspace repo (not a package-manager workspace or monorepo) without overwriting edits, local overrides, or checkouts. Use when asked to update, reconcile, or refresh a workspace, hub, or meta repo, add or remove one of its repos, or bring a hand-written one under the scaffold. To create a new workspace, use create-workspace-repo.
---

# update-workspace-repo (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/update-workspace-repo/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/update-workspace-repo/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/update-workspace-repo/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
