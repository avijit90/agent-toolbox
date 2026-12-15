---
name: create-workspace-repo
description: Create a new multi-repo workspace repo, the starting checkout for cross-repo agent work that connects independent Git repos without submodules (not a package-manager workspace or monorepo). Discovers the repos, scaffolds the entry points, repo map, and project docs, using a packaged checkout resolver, then verifies resolution. Use when asked to set up a workspace, hub, or meta repo for several repos. To update an existing workspace, use update-workspace-repo.
---

# create-workspace-repo (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/create-workspace-repo/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/create-workspace-repo/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/create-workspace-repo/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
