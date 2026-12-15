---
name: create-plugin
description: Plan, build, validate and release a plugin that installs on Claude Code, Codex, OpenCode and Pi, or one of its parts (skill, agent, command, hook, MCP server, output style), as a standalone plugin repo or as an entry in a shared-skills marketplace repo like Agent Toolbox. Use for creating, scaffolding, packaging, reviewing or releasing plugins, adding a skill or agent to an existing plugin, setting up a plugin marketplace, or making existing skills installable on those hosts.
---

# create-plugin (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/create-plugin/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/create-plugin/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/create-plugin/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
