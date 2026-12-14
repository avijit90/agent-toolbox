---
name: create-plugin
description: Plan and build a plugin or component (skill, agent, command, hook, MCP server, rule, style, policy) in an Agent Toolbox-style catalog, write its plugin.yaml, and generate its Claude Code plugin alongside the harness-neutral source. Use for creating, scaffolding, packaging, or reviewing plugins or components, even when a specific harness is named.
---

# Create a plugin

Guide the user from an idea to a validated, evaluated plugin in a source catalog where behavior is authored once and native packages are generated from it. By default every plugin ships in both formats: the harness-neutral source and a Claude Code plugin built by this skill's `adapters/claude/build.py`. A **plugin** here is a `plugin.yaml` that names component directories; it never contains copies of them. A **component** is one directory with one entry-point file.

## The ground rules

These come from the catalog's portability rule. Hold them through every phase, because each one is cheap to keep and expensive to retrofit:

- **Author the behavior once.** Instructions, scripts, references, and fixtures live with the component that needs them. Event envelopes, manifests, install paths, activation, and tool-permission syntax belong to distribution.
- **State required capabilities explicitly.** A hook that must block a tool call needs a target with a blocking before-tool event. Say so, rather than implying every harness supports every component.
- **Keep commands thin.** A command is an entry point that declares `depends_on` and invokes a skill or agent; the procedure lives in that skill or agent.
- **Never copy component content into a plugin.** Reference it by repository-relative path.
- **No harness-native tokens in component behavior.** No vendor CLI invocations, harness config directories, plugin-root variables, native hook output fields, or proprietary question tools. Put those behind a contract an adapter fulfills (see `references/contracts.md`).
- **Generate native packages; never hand-write them.** The Claude Code plugin is rebuilt from source, so a fix goes into the component and the package is rebuilt. Builder code is the one place native tokens belong, under this skill's `adapters/<target>/`.

If the repository has `docs/component-model.md`, read it first: it is the authority for this repo and wins over the summary in `references/component-types.md`.

## Phase 1: Discovery

Understand what problem the plugin solves, who uses it, and when. If the request already says this, summarize it back in two or three sentences. Otherwise ask:

- What problem does this solve, and for whom?
- What should happen, step by step, in a good run?
- Does it need a target beyond the default pair (portable source plus Claude Code), or should Claude be left out? Only ask when the request hints at it; the default needs no question.
- Is there an existing component that already does part of it?

Search the catalog for overlapping components before designing new ones. Extending or composing an existing component usually beats a near-duplicate.

**Done when** the user confirms a one-paragraph statement of purpose and target users.

## Phase 2: Component planning

Read `references/component-types.md`. Map each part of the requirement to the smallest component type that fits:

- Knowledge or a procedure the agent applies, including multi-step or multi-session coordination → **skill** (there is no separate workflow type)
- A specialist role with its own instructions and success criteria → **agent**
- An explicit, named entry point a person invokes → **command** (thin, `depends_on` a skill or agent)
- Behavior that must run on an event, deterministically → **hook**
- A tool surface backed by a server → **mcp**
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
- **Coordination skill:** inputs, outputs, sessions, and the host capabilities it needs.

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
- Coordination skills, rules, output styles, policies, configuration → `references/other-types.md`
- Anything that must call a live agent or harness → `references/contracts.md`

For a skill whose quality matters, hand off to the `create-skill` skill for the draft → test → review → improve loop, then come back for Phase 6.

## Phase 6: Build the Claude Code plugin

Do this by default; skip it only when the user asked for source alone. Read `adapters/claude/mapping.md`, then from the catalog root run:

```bash
python3 SKILL_DIR/adapters/claude/build.py --plugin <plugin-name>
python3 SKILL_DIR/adapters/claude/build.py --check
```

`SKILL_DIR` is this skill's directory. The first command writes `adapters/claude/plugins/<plugin-name>/` and the plugin's entry in `.claude-plugin/marketplace.json`; the second must then report everything up to date. When the builder refuses (exit 2), fix the source it names: list the missing dependency, move a bundled file into a skill or workflow, or tell the user which component type Claude cannot carry yet and leave that plugin out of the marketplace. Never patch the generated files to get past a refusal.

If the `claude` CLI is installed, also run `claude plugin validate adapters/claude/plugins/<plugin-name>` and fix every error at its source. Then exercise the package live: `claude --plugin-dir adapters/claude/plugins/<plugin-name>` loads it for one session without installing. Invoke one agent and one command and confirm they reach the files they depend on.

Rebuild after every source change to a packaged component; the catalog's checks fail on a stale package.

**Done when** the build reports up to date, Claude's validator passes (or is unavailable, which you report), and one agent or command was exercised or its absence reported.

## Phase 7: Validate

Run the repository's own checks if it has them (for Agent Toolbox: `python3 tools/validate.py`, which also fails on a Claude package that no longer matches its source). Then walk `references/validation.md` for everything a script cannot judge. Fix critical findings before moving on; report the rest to the user.

**Done when** automated checks pass and the checklist has no critical findings.

## Phase 8: Evaluate

Static checks prove shape, not behavior. Give the plugin evidence that it works:

- **Skills:** evals in `evals/evals.json` (see `create-skill`), run with and without the skill.
- **Hooks and scripts:** deterministic unit tests, including malformed input.
- **Anything with an artifact:** an artifact contract (an executable check of the output's shape) plus planted-defect fixtures that the contract must reject.
- **Plugin-level fixtures** go under `components/plugins/<name>/evals/` when they exercise the composition.

Report live-model results separately from offline checks, and say plainly what was not tested.

## Phase 9: Document and hand off

Add the components and plugin to the catalog's README tables. Summarize for the user: what was created, the required capabilities per component, what is tested offline, what needs a live run, how to install the Claude Code plugin, and which targets or component types still need packaging by someone else.

## Reference files

- `references/component-types.md`: every type's entry point, required fields, and what it owns
- `references/plugins.md`: the `plugin.yaml` manifest and composition rules
- `references/skills.md`, `references/agents.md`, `references/commands.md`, `references/hooks.md`, `references/mcp.md`, `references/other-types.md`: authoring guidance per type
- `references/contracts.md`: how to put harness-specific behavior behind an adapter contract
- `references/validation.md`: the review checklist for Phase 7
- `adapters/claude/mapping.md`: how each component becomes part of a Claude Code plugin, the builder's refusals, and the Claude Code behavior it relies on
- `adapters/claude/build.py`: the Claude Code plugin builder (Python 3 standard library)
