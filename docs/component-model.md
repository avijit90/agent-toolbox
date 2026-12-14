# Agent Toolbox component model

Agent Toolbox is the **authoring source** for coding-agent behavior. A consumer can select an individual component or a plugin that composes several components. Repository-relative paths identify components and dependencies.

Native packages are generated from that source, never written by hand. The Claude Code plugins under `adapters/claude/plugins/` and the root `.claude-plugin/marketplace.json` come from `create-plugin`'s builder (`components/skills/create-plugin/adapters/claude/build.py`), and the catalog checks fail when a package drifts from its source. The standard-docs Codex adapter materialises its skill and workflow for the local Codex marketplace. The distribution builder exports the same source for both hosts and for portable use. See the [offline package guide](standard-docs.md). Adding a harness should not require changing portable component source.

## Component types

Directories are created when there is content for them; this is not a list of mandatory empty folders.

| Type | Source entry point | Owns |
|---|---|---|
| `components/rules/<name>/` | `rules.md` | Persistent project conventions and agent instructions. |
| `components/skills/<name>/` | `SKILL.md` | A reusable task or procedure, following the Agent Skills shape, with its references and scripts. |
| `components/agents/<name>/` | `agent.md` | A specialist role, its instructions, and success criteria. Delegation and tool settings are target concerns. |
| `components/commands/<name>/` | `command.md` | An explicitly invoked entry point into a skill or workflow. Commands should stay thin and declare `depends_on`. |
| `components/hooks/<name>/` | `hook.yaml` | Event semantics, required capabilities, and the portable decision/action implementation. Native event envelopes belong to distribution. |
| `components/mcp/<name>/` | `mcp.yaml` | MCP server implementation and tool schemas. Client connection and authentication configuration belong to distribution. |
| `components/workflows/<name>/` | `workflow.md` | Multi-step or multi-session orchestration, inputs, outputs, and host capability requirements. |
| `components/output-styles/<name>/` | `style.md` | Portable response-behavior instructions. Activation is target-specific. |
| `components/policies/<name>/` | `policy.yaml` | Intended permission or policy behavior. Enforcement support must be declared per target. |
| `components/plugins/<name>/` | `plugin.yaml` | A named composition of other component directories; never a copy of their content. |

## Bundled resources

Scripts, references, templates, fixtures, and examples are not separate component types by default. Keep them with the component that needs them so that component remains usable on its own.

A component may declare a repository-relative dependency on another component when sharing is more important than standalone use. Distribution resolves that dependency. A command, for example, depends on the agent, skill, or workflow it invokes. A coordinator agent may declare `depends_on` for a shared workflow; that workflow declares its skill dependencies. The source plugin includes this dependency closure. Standalone invocation does not imply a dependency-free file or host-native installation. Agent role names and documentation navigation naming follow the repository's AGENTS.md.

Plugin-wide evaluation fixtures can live under `components/plugins/<name>/evals/` when they exercise the composition rather than one component.

## Deliberately outside the component tree

- **Memory, transcripts, checkpoints, and compaction state** are runtime-owned. Curated knowledge should become a rule, skill reference, or other explicit source artifact before sharing.
- **Marketplaces, registries, lockfiles, and installers** belong to distribution, including the generated Claude Code and Codex marketplaces above.
- **Native hook wrappers, plugin manifests, output-style activation, and session backends** are adapters. A component that builds them keeps the target-specific code under its own `adapters/<target>/` folder, the only place native tokens may appear in `components/`.
- **Schedulers and event sources** trigger workflows but are not workflows themselves. Their credentials and execution environments remain host concerns.
- **Formatters, diagnostics, code intelligence, and native tools** are shared scripts or MCP implementations where possible, with native registration handled by distribution.

## Portability rule

Author the behavior once and state its required capabilities explicitly. Do not imply that every harness supports every component. For example, a hook that must block a tool call requires a target with a blocking before-tool event; a warning-only target does not satisfy that contract.
