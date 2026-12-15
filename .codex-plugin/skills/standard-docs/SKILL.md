---
name: standard-docs
description: Use when generating, standardising or refreshing a repository's README, AGENTS.md, glossary, decisions, conventions, feature maps and Mermaid architecture views from local evidence. Coordinates bundled upstream documentation specialists across checkouts, reconciles overlapping output, and hands back independently reviewable documentation and a verification report.
---

# standard-docs (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/standard-docs/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/standard-docs/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/standard-docs/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
