# Component types

A plugin can ship these components. The files below are Claude Code's; `hosts.md` lists what Codex, OpenCode and Pi get for each type and where their entry points live. Create a folder only when there is content for it.

| Type | File | Required frontmatter or fields | Owns |
|---|---|---|---|
| Skill | `skills/<name>/SKILL.md` | `name`, `description` | A reusable task or procedure, with its references, scripts, tests and evals in the same folder. |
| Agent | `agents/<name>.md` | `name`, `description`; optional `tools`, `model`, `color` | A specialist role that runs as a subagent in a fresh context. |
| Command | `commands/<name>.md` | `description`; optional `argument-hint`, `allowed-tools`, `model` | A `/name` entry point a person types, usually pointing at a skill or agent. |
| Hook | `hooks/hooks.json` | event → matcher → command list | Deterministic behavior on an event such as `PreToolUse` or `SessionStart`. |
| MCP server | `.mcp.json` | `mcpServers` map | A tool surface backed by a server the plugin starts or connects to. |
| Output style | `output-styles/<name>.md` | `name`, `description` | A response voice the user can switch to. |

Where these folders sit depends on the layout (see `plugins.md`). In a standalone plugin they sit at the plugin root. In a marketplace repo with a shared `skills/` folder, each plugin's agents, commands, hooks and output styles sit under `plugins/<plugin>/` and are listed in its marketplace entry.

## Rules that apply to every type

- **The file or folder name is the component name**, kebab-case, and matches `name` where there is one.
- **Bundled resources stay inside the skill.** `scripts/`, `references/`, `assets/`, `tests/` and `evals/` live with the skill that needs them, so it works when installed alone.
- **Agents and commands stay thin.** They name the skill they run and add only what is specific to being an agent or a command.
- **Claude paths go through `${CLAUDE_PLUGIN_ROOT}`.** An installed plugin lives in Claude Code's plugin cache, so a link like `skills/foo/SKILL.md` must be written `${CLAUDE_PLUGIN_ROOT}/skills/foo/SKILL.md` in Claude agents, commands, hooks and MCP configs. Only Claude Code expands it: OpenCode and Pi entry points load the skill by name.
- **Every agent and command has its host counterparts.** An OpenCode agent for each agent; an OpenCode command and a Pi prompt template for each command (`hosts.md`).

## Not part of a plugin

- Memory, transcripts and session state (owned by each host)
- The user's own settings, permissions and instruction files (`CLAUDE.md`, `AGENTS.md`)
- Anything that has to be installed system-wide; document it as a prerequisite instead
