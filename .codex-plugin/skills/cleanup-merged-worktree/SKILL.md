---
name: cleanup-merged-worktree
description: After a pull request is merged, remove the selected linked Git worktree, delete its local branch, and fast-forward the local default branch to the latest remote commit. Use for requests like "clean up this worktree/branch now that the PR merged" on GitHub (gh) or Bitbucket (the user's installed Bitbucket CLI). Stops and escalates on any doubt instead of forcing.
---

# cleanup-merged-worktree (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/cleanup-merged-worktree/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/cleanup-merged-worktree/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/cleanup-merged-worktree/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
