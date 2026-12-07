# Component types

A component is one directory under `components/<type>/<name>/` with one entry-point file. Create a type's directory only when there is content for it. If the repository has `docs/component-model.md`, that file is authoritative; this is a portable summary.

| Type | Entry point | Required fields | Owns |
|---|---|---|---|
| `rules` | `rules.md` | `name` (frontmatter) | Persistent project conventions and agent instructions. |
| `skills` | `SKILL.md` | `name`, `description` (frontmatter) | A reusable task or procedure, with its references, scripts, and evals. |
| `agents` | `agent.md` | `name`, `description` (frontmatter) | A specialist role, its instructions, and success criteria. |
| `commands` | `command.md` | `name`, `description`, `depends_on` (frontmatter) | A named entry point into one skill or workflow. |
| `hooks` | `hook.yaml` | `name`, `event`, `entrypoint` | Event semantics, required capabilities, and the portable decision/action code. |
| `mcp` | `mcp.yaml` | `name`, `entrypoint` | An MCP server implementation and its tool schemas. |
| `workflows` | `workflow.md` | `name` (frontmatter) | Multi-step or multi-session orchestration, inputs, outputs, host capabilities. |
| `output-styles` | `style.md` | `name` (frontmatter) | Portable response-behavior instructions. |
| `policies` | `policy.yaml` | `name` | Intended permission or policy behavior. |
| `plugins` | `plugin.yaml` | `name`, `description`, `components` | A named composition of other component directories. |

## Rules that apply to every type

- **The directory name is the component name**, kebab-case, and matches the entry file's `name`.
- **Bundled resources stay inside the component.** `scripts/`, `references/`, `assets/`, `tests/`, `evals/`, and fixtures live with the component that needs them, so it works when selected alone.
- **Dependencies are explicit.** When sharing matters more than standalone use, declare a repository-relative dependency (a command's `depends_on`, for example). Distribution resolves it.
- **Target concerns stay out.** Tool allowlists, model pins, colors, activation, and install locations are decided per target by distribution. A component may *recommend* them in prose; it does not encode one harness's syntax.

## Deliberately outside the component tree

- Memory, transcripts, checkpoints, and compaction state (runtime-owned)
- Marketplaces, registries, lockfiles, installers (distribution)
- Native hook wrappers, plugin manifests, output-style activation, session backends (distribution adapters)
- Schedulers and event sources (they trigger workflows but are not workflows)

## Choosing between similar types

- **Skill or agent?** A skill is instructions the current agent follows. An agent is a separate role, usually run in isolation, whose value is a fresh context or a different stance (a strict reviewer, a judge). If isolation doesn't matter, prefer a skill.
- **Skill or command?** Both can be invoked by name. Write the procedure as a skill; add a command only when people need an explicit entry point with arguments, and keep it thin.
- **Skill or rule?** A rule is always loaded and costs context on every turn. A skill loads on demand. Put only what applies to nearly every task in a rule.
- **Hook or skill?** If it must happen every time and the agent must not be able to skip it, it is a hook. If judgment is involved, it is a skill.
