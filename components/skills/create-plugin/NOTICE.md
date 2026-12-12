# Provenance and changes

This component is a harness-neutral adaptation of Anthropic's `plugin-dev` plugin.

- **Source:** https://github.com/anthropics/claude-plugins-official, path `plugins/plugin-dev/`
- **Commit:** `669039194fe272fe458c3c112cb6441b6dcc25a2`
- **Copyright:** Anthropic, PBC
- **License:** Apache License 2.0, see [`LICENSE.txt`](./LICENSE.txt) (copied unchanged from the source)

## What was changed (2026-12-07)

The upstream plugin documents one harness's native plugin format: its manifest, hook configuration schema, path variables, command syntax, and settings files. Nearly all of that belongs to distribution in this catalog, so this is a substantial rewrite rather than a line-level port. What carries over is the authoring craft.

| Upstream | Here |
|---|---|
| `commands/create-plugin.md` (8-phase workflow) | `SKILL.md`: the same discovery → planning → design → scaffold → implement → validate → test → document phases, retargeted at `plugin.yaml` compositions and the source component model; testing now means offline evals and contracts rather than loading into one harness |
| `skills/plugin-structure` | `references/component-types.md`, `references/plugins.md` |
| `skills/skill-development`, `agents/skill-reviewer.md` | `references/skills.md` (description writing, progressive disclosure, style, common mistakes) |
| `skills/agent-development`, `agents/agent-creator.md` | `references/agents.md` (role prompt structure, output formats, calibration) |
| `skills/command-development` | `references/commands.md` (thin entry points with `depends_on`) |
| `skills/hook-development` | `references/hooks.md` (normalized allow/deny/defer contract, required capabilities, the upstream security and performance guidance) |
| `skills/mcp-integration` | `references/mcp.md` (tool design and the upstream security guidance; client configuration left to distribution) |
| `skills/plugin-settings` | `references/other-types.md` § Configuration |
| `agents/plugin-validator.md` | `references/validation.md` plus the repository's automated checks |
| (new) | `references/contracts.md`: adapter contracts for components that reach a live agent |

Not carried over: native manifest and hook-schema references, shell validation scripts for native formats, marketplace guidance, and harness-specific examples. They remain available upstream and belong in a distribution repository.

## Updating from upstream

Review upstream changes at a newer commit for new authoring guidance (security, design patterns, review criteria) and fold it into the matching reference above. Native-format changes need no action here.
