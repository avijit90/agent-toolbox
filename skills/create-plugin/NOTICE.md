# Provenance and changes

This skill is an adaptation of Anthropic's `plugin-dev` plugin, condensed into one skill.

- **Source:** https://github.com/anthropics/claude-plugins-official, path `plugins/plugin-dev/`
- **Commit:** `669039194fe272fe458c3c112cb6441b6dcc25a2`
- **Copyright:** Anthropic, PBC
- **License:** Apache License 2.0, see [`LICENSE.txt`](./LICENSE.txt) (copied unchanged from the source)

## What was changed (2026-12-15)

The upstream plugin documents Claude Code's native plugin format. This skill condenses it into one skill and extends it to Codex, OpenCode and Pi. What carries over is the authoring craft.

- `scripts/host_packaging.py` (new) writes and checks native packaging for Codex, OpenCode and Pi alongside Claude Code's `plugin.json` and `marketplace.json`. `assets/opencode/` (new) holds the OpenCode plugin it installs, and `tests/` (new) covers the script.
- `references/hosts.md` (new): per-host packaging and entry points.
- `references/contracts.md` (new): contracts for components that reach a live agent.

| Upstream | Here |
|---|---|
| `commands/create-plugin.md` (8-phase workflow) | `SKILL.md`: discovery → planning → design → scaffold → implement → validate → exercise live → evaluate → release → document, targeting Claude Code, Codex, OpenCode and Pi |
| `skills/plugin-structure` | `references/component-types.md`, `references/plugins.md` |
| `skills/skill-development`, `agents/skill-reviewer.md` | `references/skills.md` (description writing, progressive disclosure, style, common mistakes) |
| `skills/agent-development`, `agents/agent-creator.md` | `references/agents.md` (role prompt structure, output formats, calibration) |
| `skills/command-development` | `references/commands.md` |
| `skills/hook-development` | `references/hooks.md` (events, decisions, the upstream security and performance guidance) |
| `skills/mcp-integration` | `references/mcp.md` (tool design, `.mcp.json` and the upstream security guidance) |
| `skills/plugin-settings` | `references/other-types.md` § Configuration |
| `agents/plugin-validator.md` | `references/validation.md` plus the repository's automated checks |
| (new) | `references/hosts.md`, `references/contracts.md` |

Not carried over: shell validation scripts for native formats. They remain available upstream.

## Updating from upstream

Review upstream changes at a newer commit for new authoring guidance (security, design patterns, review criteria) and fold it into the matching reference above. Fold native-format changes (new events, manifest fields, component types) into the matching reference too.
