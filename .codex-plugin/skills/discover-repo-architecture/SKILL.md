---
name: discover-repo-architecture
description: Understand architecture, conventions, recorded decisions, and anomalies in an existing repo or related repos before deciding what to document. Use for codebase orientation, architecture discovery, unexpected inconsistencies, or asking how a system fits together and why it was built that way. Read-only report in chat by default; use the documentation or mapping skills when asked to save or change docs.
---

# discover-repo-architecture (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/discover-repo-architecture/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/discover-repo-architecture/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/discover-repo-architecture/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
