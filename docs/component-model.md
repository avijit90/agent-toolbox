# Agent Toolbox component model

Agent Toolbox is the **authoring source** for coding-agent behavior. A consumer can select an individual component or a plugin that composes several components. Repository-relative paths identify components and dependencies.

Native packages are generated from that source, never written by hand. The Claude Code plugins under `adapters/claude/plugins/` and the root `.claude-plugin/marketplace.json` come from `create-plugin`'s builder (`components/skills/create-plugin/adapters/claude/build.py`), and the catalog checks fail when a package drifts from its source. The standard-docs Codex adapter materialises its skill for the local Codex marketplace. The distribution builder exports the same source for both hosts and for portable use. See the [offline package guide](standard-docs.md). Adding a harness should not require changing portable component source.

## Component types

Directories are created when there is content for them; this is not a list of mandatory empty folders.

| Type | Source entry point | Owns |
|---|---|---|
| `components/rules/<name>/` | `rules.md` | Persistent project conventions and agent instructions. |
| `components/skills/<name>/` | `SKILL.md` | A reusable task or procedure, following the Agent Skills shape, with its references and scripts. A skill may coordinate several steps, roles, or sessions; it then states inputs, outputs, required host capabilities and per-step completion criteria, and declares the skills it relies on with `depends_on`. |
| `components/agents/<name>/` | `agent.md` | A specialist role, its instructions, and success criteria. Delegation and tool settings are target concerns. |
| `components/commands/<name>/` | `command.md` | An explicitly invoked entry point into a skill or agent. Commands should stay thin and declare `depends_on`. |
| `components/hooks/<name>/` | `hook.yaml` | Event semantics, required capabilities, and the portable decision/action implementation. Native event envelopes belong to distribution. |
| `components/mcp/<name>/` | `mcp.yaml` | MCP server implementation and tool schemas. Client connection and authentication configuration belong to distribution. |
| `components/output-styles/<name>/` | `style.md` | Portable response-behavior instructions. Activation is target-specific. |
| `components/policies/<name>/` | `policy.yaml` | Intended permission or policy behavior. Enforcement support must be declared per target. |
| `components/plugins/<name>/` | `plugin.yaml` | A named composition of other component directories; never a copy of their content. |

## Multi-step coordination is a skill

"Workflow" describes what a skill does; it is not a component type, an entry file, or a distribution unit. A coordination procedure is a `SKILL.md` that agent hosts can discover like any other skill. Keep its roles, references, scripts, and evals inside the skill directory, declare the skills it relies on under `depends_on` in its frontmatter, and state the host capabilities it requires (subagents, background processes, session control) without claiming that every host provides them. `workspace-lifecycle`, `remote-session-dispatch`, and `standard-docs` follow this shape.

`depends_on` is toolbox metadata. A host does not have to read it for the skill to load; the generated adapters and the catalog checks resolve it so a plugin includes the whole dependency closure. Whether a given host can execute the coordination (for example, start fresh-context helpers) is a runtime capability, not something the skill format guarantees.

## Bundled resources

Scripts, references, templates, fixtures, and examples are not separate component types by default. Keep them with the component that needs them so that component remains usable on its own.

A component may declare a repository-relative dependency on another component when sharing is more important than standalone use. Distribution resolves that dependency. A command, for example, depends on the agent or skill it invokes. A coordinator agent may declare `depends_on` for a shared coordination skill; that skill declares its own skill dependencies in its `SKILL.md` frontmatter. The source plugin includes this dependency closure. Standalone invocation does not imply a dependency-free file or host-native installation. Agent role names and documentation navigation naming follow the repository's AGENTS.md.

Plugin-wide evaluation fixtures can live under `components/plugins/<name>/evals/` when they exercise the composition rather than one component.

## Deliberately outside the component tree

- **Memory, transcripts, checkpoints, and compaction state** are runtime-owned. Curated knowledge should become a rule, skill reference, or other explicit source artifact before sharing.
- **Marketplaces, registries, lockfiles, and installers** belong to distribution, including the generated Claude Code and Codex marketplaces above.
- **Native hook wrappers, plugin manifests, output-style activation, and session backends** are adapters. A component that builds them keeps the target-specific code under its own `adapters/<target>/` folder, the only place native tokens may appear in `components/`.
- **Schedulers and event sources** trigger skills but are not skills themselves. Their credentials and execution environments remain host concerns.
- **Formatters, diagnostics, code intelligence, and native tools** are shared scripts or MCP implementations where possible, with native registration handled by distribution.

## Portability rule

Author the behavior once and state its required capabilities explicitly. Do not imply that every harness supports every component. For example, a hook that must block a tool call requires a target with a blocking before-tool event; a warning-only target does not satisfy that contract.
