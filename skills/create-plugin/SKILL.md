---
name: create-plugin
description: Plan, build, validate and release a plugin that installs on Claude Code, Codex, OpenCode and Pi, or one of its parts (skill, agent, command, hook, MCP server, output style), as a standalone plugin repo or as an entry in a shared-skills marketplace repo like Agent Toolbox. Use for creating, scaffolding, packaging, reviewing or releasing plugins, adding a skill or agent to an existing plugin, setting up a plugin marketplace, or making existing skills installable on those hosts.
---

# Create a plugin

Guide the user from an idea to a validated, released plugin that installs on **Claude Code, Codex, OpenCode and Pi**. A **plugin** is what someone installs to get one job done; its **components** are the skills, agents, commands, hooks, MCP servers and output styles it ships.

Each skill is written once, in `skills/<name>/SKILL.md`, and all four hosts load that same file. Around it sit two layers per host:

- **Packaging**: the manifests each host reads to find the skills. `scripts/host_packaging.py` writes it and checks it, so it never drifts from `skills/`.
- **Entry points**: agents, commands and prompt templates. Each host defines these in its own format, so you write one per host by hand; `host_packaging.py check` fails while one is missing.

`references/hosts.md` covers both for every host.

## The ground rules

Hold these through every phase, because each one is cheap to keep and expensive to retrofit:

- **Skills carry the behavior.** Procedures, references, scripts and fixtures live inside the skill that needs them, so the skill works on every host and when installed alone (APM, `npx skills`). Agents, commands and prompt templates are thin entry points that name a skill.
- **One home per file.** A skill lives in exactly one place and every host loads it from there. Never keep a second copy that can drift.
- **Ship to all four hosts.** Every agent and command gets its OpenCode and Pi counterpart in the same change. Anything a host cannot run (see the support table in `references/hosts.md`) is stated as Claude Code only in the README, never silently dropped.
- **Write skills in terms of capabilities.** Say "ask the user", "search the files", "start a fresh-context helper", not one host's tool names. Host tool names belong in that host's entry point.
- **Use plugin-relative paths in Claude entry points.** Anything a Claude agent, command, hook or MCP config opens goes through `${CLAUDE_PLUGIN_ROOT}`, because the plugin is installed into a cache directory. Other hosts' entry points load the skill by name instead.
- **Version every release, everywhere.** Installed users are pinned to the manifest version; `host_packaging.py sync --version` sets one version in every host's manifest.
- **Validate before you ship.** `host_packaging.py check` and `claude plugin validate` catch errors that otherwise fail silently on install.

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

Prefer skills: they are the only component every host loads. Present the plan as a table with what each host gets, and get confirmation:

```
| Type    | Name             | Purpose                                 | Codex    | OpenCode        | Pi              |
|---------|------------------|-----------------------------------------|----------|-----------------|-----------------|
| skill   | release-notes    | Draft release notes from merged changes | skill    | skill           | skill           |
| command | release-notes    | /release-notes entry point → the skill  | (skill)  | command         | prompt template |
| hook    | block-force-push | PreToolUse: deny force-pushes           | none     | none            | none            |
```

**Done when** the user approves the table, including every "none".

## Phase 3: Detailed design

For each planned component, list what is still underspecified and ask about it:

- **Skill:** which requests should trigger it, and which near-misses should not? What output? What goes in `references/` versus `SKILL.md`? Any scripts worth bundling? Does it need a capability some host lacks (Pi has no subagents)? Say what it does then.
- **Agent:** which tools does it need (read-only?), which model, what output format, which edge cases? How does the OpenCode agent bind those tools?
- **Command:** which arguments, and what is the default when none are given?
- **Hook:** which event and matcher, what decision (allow, deny, ask), what happens on malformed input, what timeout?
- **MCP server:** which tools, which auth, which failure behavior?

If the user says "whatever you think is best", give a specific recommendation for each open point and get an explicit yes.

**Done when** every component has a specification with no open questions.

## Phase 4: Scaffold

Pick the Claude Code layout from `references/plugins.md`:

- **Standalone plugin repo:** `skills/`, `agents/`, `commands/`, `hooks/hooks.json` and `.mcp.json` at the root as needed; the script writes `.claude-plugin/plugin.json` and `marketplace.json`.
- **Marketplace repo with several plugins sharing one `skills/` folder** (the Agent Toolbox layout): skills under `skills/<name>/`, each plugin's agents, commands and output styles under `plugins/<plugin>/`, and one entry per plugin in `.claude-plugin/marketplace.json` with `"source": "./"`, `"strict": false` and explicit `skills`, `agents`, `commands` and `outputStyles` lists. Keep `agents/`, `commands/` and `output-styles/` out of the repository root there, because Claude Code loads those default folders into every plugin whose source is the root. You maintain these entries; the script keeps their versions in step.

Write each skill's `SKILL.md` with its `name` and `description` frontmatter, then generate the packaging for every host:

```bash
python3 <this-skill>/scripts/host_packaging.py sync --root <repo> \
  --name <plugin-name> --description "<one sentence>" --author <name> \
  --repository <https-url> --license <SPDX-id>
```

It prints what it wrote and a `todo:` line for each entry point still to write. If it reports a conflict, it found a file it did not write (for example a hand-written OpenCode plugin) and wrote nothing. Ask the user whether to remove that file or keep packaging that repository by hand under its own `AGENTS.md`. Agent Toolbox itself is packaged by hand.

Names are kebab-case and match the folder or file name. See `references/component-types.md` for each component's file and required frontmatter.

**Done when** `sync` exits 0 and its `todo:` lines are the entry points you planned.

## Phase 5: Implement

Read the reference for each type as you write it:

- Skills → `references/skills.md`
- Agents → `references/agents.md`
- Commands → `references/commands.md`
- Hooks → `references/hooks.md`
- MCP servers → `references/mcp.md`
- Output styles, plugin settings, coordination skills → `references/other-types.md`
- OpenCode agents and commands, Pi prompt templates, and what Codex gets → `references/hosts.md`
- Anything that must call a live agent from a script → `references/contracts.md`

Write every Claude agent and command together with its OpenCode and Pi counterparts, so no host lags behind.

For a skill whose quality matters, hand off to the `create-skill` skill for the draft → test → review → improve loop, then come back for Phase 6.

**Done when** every component in the plan exists for every host the plan names.

## Phase 6: Validate

From the repository root, run:

```bash
python3 <this-skill>/scripts/host_packaging.py check --root .
claude plugin validate . --strict
```

`check` must print `ok`. If it reports out-of-date files, rerun `sync`. If it reports missing entry points or a `${CLAUDE_PLUGIN_ROOT}` outside Claude files, fix the entry point. Fix every validator error and warning at its source; the plugin needs a README of at least 40 words. Then run the repository's own checks if it has them (for Agent Toolbox: `python3 scripts/validate.py`). Walk `references/validation.md` for everything a script cannot judge. Fix critical findings before moving on; report the rest.

**Done when** `check`, the validator and the repository's checks pass, and the checklist has no critical findings.

## Phase 7: Exercise it on every host

Install the plugin from the local checkout on each host, in a scratch home or config, using the commands in `references/hosts.md` § Installing and exercising each host. On each host confirm the skills are listed, then invoke one skill, one agent and one command where that host has them, and check they reach the files they link to.

For a Claude Code marketplace repo, also check `claude plugin details <plugin>@<marketplace>` lists only that plugin's components.

**Done when** each host was exercised once, or its absence (the CLI is not installed) is reported.

## Phase 8: Evaluate

Static checks prove shape, not behavior. Give the plugin evidence that it works:

- **Skills:** evals in `evals/evals.json` (see `create-skill`), run with and without the skill.
- **Hooks and scripts:** deterministic unit tests, including malformed input.
- **Anything with an artifact:** an artifact contract (an executable check of the output's shape) plus planted-defect fixtures that the contract must reject.
- **Plugin-level fixtures** that exercise the composition go under the plugin's own folder, for example `plugins/<plugin>/evals/`.

Report live-model results separately from offline checks, per host, and say plainly what was not tested.

## Phase 9: Release

Releases follow semantic versioning and are cut from a tag, because every host installs from git refs:

1. Set the new version in every manifest with `host_packaging.py sync --version <X.Y.Z>`, plus `apm.yml` if the repository has one. Rerun `check`.
2. Add a section for the version to `CHANGELOG.md` saying what changed for someone who installed the previous version.
3. Merge, then tag the merge commit `v<version>` and push the tag.

Users then update with `/plugin marketplace update` (Claude Code), `codex plugin marketplace upgrade <marketplace>` (Codex), or by installing the new tag on OpenCode and Pi.

**Done when** `check` passes at the new version, the changelog has the entry, and the user knows the tag is theirs to push.

## Phase 10: Document and hand off

Write the README: what the plugin does, its components, the install command for each host (from `references/hosts.md`), and which components are Claude Code only. Summarize for the user: what was created, which hosts were exercised, what is tested offline, what needs a live run, and how to install it.

## Reference files

- `references/hosts.md`: what the script writes per host, component support per host, entry-point templates, and install commands
- `references/component-types.md`: every component's file, frontmatter and what it owns
- `references/plugins.md`: `plugin.json`, `marketplace.json`, the two layouts and composition rules
- `references/skills.md`, `references/agents.md`, `references/commands.md`, `references/hooks.md`, `references/mcp.md`, `references/other-types.md`: authoring guidance per type
- `references/contracts.md`: how a script reaches a live agent behind a testable contract
- `references/validation.md`: the review checklist for Phase 6
- `scripts/host_packaging.py`: `sync` writes the packaging for every host, `check` reports drift and missing entry points
