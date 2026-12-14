---
name: create-plugin
description: Plan, build, validate and release a Claude Code plugin or one of its parts (skill, agent, command, hook, MCP server, output style), either as a standalone plugin repo or as an entry in a marketplace repo like Agent Toolbox. Use for creating, scaffolding, packaging, reviewing or releasing plugins, adding a skill or agent to an existing plugin, or setting up a plugin marketplace.
---

# Create a plugin

Guide the user from an idea to a validated, released Claude Code plugin. A **plugin** is what someone installs to get one job done; its **components** are the skills, agents, commands, hooks, MCP servers and output styles it ships. Claude Code loads a plugin from a directory and a manifest, so there is nothing to generate: the files you write are the files people install.

## The ground rules

Hold these through every phase, because each one is cheap to keep and expensive to retrofit:

- **Skills carry the behavior.** Procedures, references, scripts and fixtures live inside the skill that needs them, so the skill works when installed alone, including through APM into other agents. Agents and commands are thin entry points that point at a skill.
- **One home per file.** A skill lives in exactly one place and plugins reference it by path. Never keep a second copy that can drift.
- **Use plugin-relative paths.** Anything an agent, command, hook or MCP config opens goes through `${CLAUDE_PLUGIN_ROOT}`, because the plugin is installed into a cache directory, not the user's repo.
- **Version every release.** Installed users are pinned to the `version` in the manifest; a change without a version bump never reaches them.
- **Validate before you ship.** `claude plugin validate` catches manifest and frontmatter errors that otherwise fail silently on install.

If the repository has its own authoring notes (an `AGENTS.md`, `CLAUDE.md` or `CONTRIBUTING.md`), read them first: they win over this summary.

## Phase 1: Discovery

Understand what problem the plugin solves, who uses it, and when. If the request already says this, summarize it back in two or three sentences. Otherwise ask:

- What problem does this solve, and for whom?
- What should happen, step by step, in a good run?
- Is it a new plugin, or a component added to an existing one?
- Does an existing skill or plugin already do part of it?

Search the repository and the marketplace for overlap before designing anything. Extending an existing skill usually beats a near-duplicate.

**Done when** the user confirms a one-paragraph statement of purpose and target users.

## Phase 2: Component planning

Read `references/component-types.md`. Map each part of the requirement to the smallest component that fits:

- Knowledge or a procedure the agent applies, including multi-step or multi-session coordination → **skill**
- A specialist role that should run in a fresh context, with its own instructions → **agent** (subagent)
- An explicit, named slash command a person types, often with arguments → **command**
- Behavior that must run on an event, deterministically → **hook**
- A tool surface backed by a server → **MCP server**
- A response voice → **output style**

Present the plan as a table and get confirmation:

```
| Type    | Name               | Purpose                                  |
|---------|--------------------|------------------------------------------|
| skill   | release-notes      | Draft release notes from merged changes  |
| command | release-notes      | /release-notes entry point → the skill   |
| hook    | block-force-push   | PreToolUse: deny force-pushes            |
```

**Done when** the user approves the table.

## Phase 3: Detailed design

For each planned component, list what is still underspecified and ask about it:

- **Skill:** which requests should trigger it, and which near-misses should not? What output? What goes in `references/` versus `SKILL.md`? Any scripts worth bundling?
- **Agent:** which tools does it need (read-only?), which model, what output format, which edge cases?
- **Command:** which arguments, and what is the default when none are given?
- **Hook:** which event and matcher, what decision (allow, deny, ask), what happens on malformed input, what timeout?
- **MCP server:** which tools, which auth, which failure behavior?

If the user says "whatever you think is best", give a specific recommendation for each open point and get an explicit yes.

**Done when** every component has a specification with no open questions.

## Phase 4: Scaffold

Pick the layout from `references/plugins.md`:

- **Standalone plugin repo:** `.claude-plugin/plugin.json` at the root, with `skills/`, `agents/`, `commands/`, `hooks/hooks.json` and `.mcp.json` beside it as needed.
- **Marketplace repo with several plugins sharing one `skills/` folder** (the Agent Toolbox layout): skills under `skills/<name>/`, each plugin's agents, commands and output styles under `plugins/<plugin>/`, and one entry per plugin in `.claude-plugin/marketplace.json` with `"source": "./"`, `"strict": false` and explicit `skills`, `agents`, `commands` and `outputStyles` lists. Keep `agents/`, `commands/` and `output-styles/` out of the repository root there, because Claude Code loads those default folders into every plugin whose source is the root.

Names are kebab-case and match the folder or file name. See `references/component-types.md` for each component's file and required frontmatter.

## Phase 5: Implement

Read the reference for each type as you write it:

- Skills → `references/skills.md`
- Agents → `references/agents.md`
- Commands → `references/commands.md`
- Hooks → `references/hooks.md`
- MCP servers → `references/mcp.md`
- Output styles, plugin settings, coordination skills → `references/other-types.md`
- Anything that must call a live agent from a script → `references/contracts.md`

For a skill whose quality matters, hand off to the `create-skill` skill for the draft → test → review → improve loop, then come back for Phase 6.

## Phase 6: Validate

From the repository root, run:

```bash
claude plugin validate . --strict
```

Fix every error and warning at its source. Then run the repository's own checks if it has them (for Agent Toolbox: `python3 scripts/validate.py`). Walk `references/validation.md` for everything a script cannot judge. Fix critical findings before moving on; report the rest.

**Done when** the validator and the repository's checks pass, and the checklist has no critical findings.

## Phase 7: Exercise it live

Load the plugin for one session without installing it:

```bash
claude --plugin-dir <plugin-directory>
```

For a marketplace repo, add the marketplace from the local checkout in a scratch Claude config instead, install the plugin, and check `claude plugin details <plugin>@<marketplace>` lists only that plugin's components:

```bash
claude plugin marketplace add ./
claude plugin install <plugin>@<marketplace>
```

Invoke one skill, one agent and one command and confirm they reach the files they link to.

**Done when** each component type was exercised once, or its absence is reported.

## Phase 8: Evaluate

Static checks prove shape, not behavior. Give the plugin evidence that it works:

- **Skills:** evals in `evals/evals.json` (see `create-skill`), run with and without the skill.
- **Hooks and scripts:** deterministic unit tests, including malformed input.
- **Anything with an artifact:** an artifact contract (an executable check of the output's shape) plus planted-defect fixtures that the contract must reject.
- **Plugin-level fixtures** that exercise the composition go under the plugin's own folder, for example `plugins/<plugin>/evals/`.

Report live-model results separately from offline checks, and say plainly what was not tested.

## Phase 9: Release

Releases follow semantic versioning and are cut from a tag, because both Claude Code and APM install from git refs:

1. Bump `version` everywhere the repository keeps it (the plugin's `plugin.json` or marketplace entry, and `apm.yml` if there is one). Keep them equal.
2. Add a section for the version to `CHANGELOG.md` saying what changed for someone who installed the previous version.
3. Merge, then tag the merge commit `v<version>` and push the tag.

Users then run `/plugin marketplace update` (Claude Code) or install the new tag (`apm install <repo-url>#v<version>`).

**Done when** the versions agree, the changelog has the entry, and the user knows the tag is theirs to push.

## Phase 10: Document and hand off

Add the plugin and its components to the README's tables, with the install command. Summarize for the user: what was created, what is tested offline, what needs a live run, and how to install it.

## Reference files

- `references/component-types.md`: every component's file, frontmatter and what it owns
- `references/plugins.md`: `plugin.json`, `marketplace.json`, the two layouts and composition rules
- `references/skills.md`, `references/agents.md`, `references/commands.md`, `references/hooks.md`, `references/mcp.md`, `references/other-types.md`: authoring guidance per type
- `references/contracts.md`: how a script reaches a live agent behind a testable contract
- `references/validation.md`: the review checklist for Phase 6
