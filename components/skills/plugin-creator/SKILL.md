---
name: plugin-creator
description: Create a harness-neutral plugin, or any single component (skill, agent, command, hook, MCP server, workflow, rule, output style, policy), in an Agent Toolbox-style source catalog. Use when the user wants to build, scaffold, or plan a plugin or component, decide which component types a feature needs, write a plugin.yaml, or review one for portability, even if they name a specific harness's plugin format: author the portable source here and leave native packaging to distribution.
---

# Plugin Creator

Guide the user from an idea to a validated, evaluated plugin in a source catalog where behavior is authored once and native packaging is someone else's job. A **plugin** here is a `plugin.yaml` that names component directories; it never contains copies of them. A **component** is one directory with one entry-point file.

## The ground rules

These come from the catalog's portability rule. Hold them through every phase, because each one is cheap to keep and expensive to retrofit:

- **Author the behavior once.** Instructions, scripts, references, and fixtures live with the component that needs them. Event envelopes, manifests, install paths, activation, and tool-permission syntax belong to distribution.
- **State required capabilities explicitly.** A hook that must block a tool call needs a target with a blocking before-tool event. Say so, rather than implying every harness supports every component.
- **Keep commands thin.** A command is an entry point that declares `depends_on` and invokes a skill or workflow; the procedure lives in that skill or workflow.
- **Never copy component content into a plugin.** Reference it by repository-relative path.
- **No harness-native tokens in component behavior.** No vendor CLI invocations, harness config directories, plugin-root variables, native hook output fields, or proprietary question tools. Put those behind a contract an adapter fulfills (see `references/contracts.md`).

If the repository has `docs/component-model.md`, read it first: it is the authority for this repo and wins over the summary in `references/component-types.md`.

## Phase 1: Discovery

Understand what problem the plugin solves, who uses it, and when. If the request already says this, summarize it back in two or three sentences. Otherwise ask:

- What problem does this solve, and for whom?
- What should happen, step by step, in a good run?
- Which harnesses must it work in? (This decides which capabilities you may require.)
- Is there an existing component that already does part of it?

Search the catalog for overlapping components before designing new ones. Extending or composing an existing component usually beats a near-duplicate.

**Done when** the user confirms a one-paragraph statement of purpose and target users.

## Phase 2: Component planning

Read `references/component-types.md`. Map each part of the requirement to the smallest component type that fits:

- Knowledge or a procedure the agent applies → **skill**
- A specialist role with its own instructions and success criteria → **agent**
- An explicit, named entry point a person invokes → **command** (thin, `depends_on` a skill or workflow)
- Behavior that must run on an event, deterministically → **hook**
- A tool surface backed by a server → **mcp**
- Multi-step or multi-session orchestration → **workflow**
- Persistent project conventions → **rule**; response voice → **output style**; intended permissions → **policy**

Present the plan as a table and get confirmation:

```
| Type    | Name               | Purpose                                  | Required capabilities |
|---------|--------------------|------------------------------------------|-----------------------|
| skill   | release-notes      | Draft release notes from merged changes  | file read, shell      |
| command | release-notes      | Entry point → skills/release-notes       | command dispatch      |
| hook    | block-force-push   | Deny force-pushes to protected branches  | blocking before-tool  |
```

**Done when** the user approves the table.

## Phase 3: Detailed design

This phase prevents most rework. For each planned component, list what is still underspecified and ask about it, grouped by component:

- **Skill:** which user requests should trigger it (and which near-misses should not)? What output? What should live in `references/` vs the entry file? Any scripts worth bundling?
- **Agent:** reactive or proactive? What output format? Which edge cases?
- **Command:** what arguments? Interactive or not?
- **Hook:** which event, which decision (allow/deny/defer), what happens on malformed input, what timeout?
- **MCP:** which tools, which auth, which failure behavior?
- **Workflow:** inputs, outputs, sessions, and the host capabilities it needs.

If the user says "whatever you think is best", give a specific recommendation for each open point and get an explicit yes.

**Done when** every component has a specification with no open questions.

## Phase 4: Scaffold

Create one directory per component under `components/<type>/<name>/` with its entry-point file, then `components/plugins/<plugin-name>/plugin.yaml`. Names are kebab-case and match the entry file's `name` field. See `references/component-types.md` for each entry point's required fields and `references/plugins.md` for the manifest.

## Phase 5: Implement

Read the reference for each type as you write it:

- Skills → `references/skills.md`
- Agents → `references/agents.md`
- Commands → `references/commands.md`
- Hooks → `references/hooks.md`
- MCP servers → `references/mcp.md`
- Workflows, rules, output styles, policies, configuration → `references/other-types.md`
- Anything that must call a live agent or harness → `references/contracts.md`

For a skill whose quality matters, hand off to the `skill-creator` skill for the draft → test → review → improve loop, then come back for Phase 6.

## Phase 6: Validate

Run the repository's own checks if it has them (for Agent Toolbox: `python3 tools/validate.py`). Then walk `references/validation.md` for everything a script cannot judge. Fix critical findings before moving on; report the rest to the user.

**Done when** automated checks pass and the checklist has no critical findings.

## Phase 7: Evaluate

Static checks prove shape, not behavior. Give the plugin evidence that it works:

- **Skills:** evals in `evals/evals.json` (see `skill-creator`), run with and without the skill.
- **Hooks and scripts:** deterministic unit tests, including malformed input.
- **Anything with an artifact:** an artifact contract (an executable check of the output's shape) plus planted-defect fixtures that the contract must reject.
- **Plugin-level fixtures** go under `components/plugins/<name>/evals/` when they exercise the composition.

Report live-model results separately from offline checks, and say plainly what was not tested.

## Phase 8: Document and hand off

Add the components and plugin to the catalog's README tables. Summarize for the user: what was created, the required capabilities per component, what is tested offline, what needs a live run, and what distribution must still provide (adapters, native manifests, activation).

## Reference files

- `references/component-types.md`: every type's entry point, required fields, and what it owns
- `references/plugins.md`: the `plugin.yaml` manifest and composition rules
- `references/skills.md`, `references/agents.md`, `references/commands.md`, `references/hooks.md`, `references/mcp.md`, `references/other-types.md`: authoring guidance per type
- `references/contracts.md`: how to put harness-specific behavior behind an adapter contract
- `references/validation.md`: the review checklist for Phase 6
