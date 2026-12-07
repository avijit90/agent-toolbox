---
name: eval-style
description: Evaluate an output style against a baseline using the style-evaluator workflow.
argument-hint: <path-to-style.md>
depends_on: components/skills/style-evaluator
---

Invoke `components/skills/style-evaluator/SKILL.md` for the style path supplied by the user. If no path was supplied, ask where the style lives. When the `principal-engineer-eval` plugin is present, offer its two bundled styles:

- `components/output-styles/radical-candor-v1/style.md` — terse and rule-driven
- `components/output-styles/radical-candor-v2/style.md` — structured principal-engineer pairing voice

Follow the skill's backend-contract requirements, repeat runs, grading, comparison, interpretation, and HTML reporting guidance. Do not just dump result JSON: explain meaningful category movements, regressions, and whether to roll out, iterate, or scrap the style.
