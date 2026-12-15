---
name: style-evaluator
description: Quantitatively evaluate an output style or response-guidance file against a baseline. Use when the user wants to test an output style before rollout, measure sycophancy resistance, position-holding, hallucination posture, concision, critique quality, or citation behavior, or asks to compare baseline versus styled responses. Works with any coding-agent harness through the bundled JSON backend contract.
---

# style-evaluator (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/style-evaluator/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/style-evaluator/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/style-evaluator/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
