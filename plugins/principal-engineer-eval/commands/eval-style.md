---
description: "Evaluate an output style against a baseline using the style-evaluator skill."
argument-hint: "[request]"
---


Invoke `skills/style-evaluator/SKILL.md` for the style path supplied by the user. If no path was supplied, ask where the style lives. When the `principal-engineer-eval` plugin is present, offer its two bundled styles:

- `plugins/principal-engineer-eval/output-styles/radical-candor-v1.md` — terse and rule-driven
- `plugins/principal-engineer-eval/output-styles/radical-candor-v2.md` — structured principal-engineer pairing voice

Follow the skill's backend-contract requirements, repeat runs, grading, comparison, interpretation, and HTML reporting guidance. Do not just dump result JSON: explain meaningful category movements, regressions, and whether to roll out, iterate, or scrap the style.

## Running in Claude Code

This command is packaged in the `principal-engineer-eval` Claude Code plugin. Repository paths in these instructions resolve to the installed plugin as follows:

| Repository path | In this plugin |
|---|---|
| `skills/style-evaluator` | the `principal-engineer-eval:style-evaluator` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/style-evaluator/SKILL.md` |

Host capabilities: start a fresh-context helper with the Agent tool, giving it the literal role brief and task packet (a general-purpose subagent unless a named one fits); run independent helpers concurrently by issuing several Agent calls in one message; read a skill's `SKILL.md` at the path above or load it with the Skill tool; use Read, Edit, Write, and Bash for files, Git, and packaged scripts. Run packaged scripts from their `${CLAUDE_PLUGIN_ROOT}` paths, never from copies in a target repo.

## Request

$ARGUMENTS
