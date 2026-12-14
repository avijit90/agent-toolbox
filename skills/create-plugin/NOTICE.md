# Provenance and changes

This skill is an adaptation of Anthropic's `plugin-dev` plugin, condensed into one skill.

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

## What was changed (2026-12-14)

The skill was retargeted from a harness-neutral source model with a generated Claude Code package back to authoring Claude Code plugins directly, since Agent Toolbox now ships as a Claude Code marketplace and an APM package with no build step.

- `SKILL.md`: phases now scaffold a standalone plugin or a shared-skills marketplace entry, validate with `claude plugin validate`, exercise the plugin with `--plugin-dir` or a local marketplace install, and add a release phase (version bump, changelog, tag). The builder phase is gone.
- `references/component-types.md`, `references/plugins.md`: rewritten for Claude Code's file layout, `plugin.json` and `marketplace.json`.
- `references/agents.md`, `references/commands.md`, `references/hooks.md`, `references/mcp.md`: native frontmatter, `$ARGUMENTS`, `hooks/hooks.json` events and decisions, and `.mcp.json`, brought back in line with upstream.
- `references/other-types.md`: rules and policies removed; output styles and plugin settings kept.
- `references/validation.md`: structure checks now name the validator and the shared-skills layout rules.
- Removed: `adapters/` (the Claude Code builder, its mapping and tests, and the Codex adapter).

## Updating from upstream

Review upstream changes at a newer commit for new authoring guidance (security, design patterns, review criteria) and fold it into the matching reference above. Fold native-format changes (new events, manifest fields, component types) into the matching reference too.
