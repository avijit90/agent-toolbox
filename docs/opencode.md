# OpenCode distribution

Agent Toolbox ships to OpenCode as one plugin that registers the canonical `skills/` tree, three workspace coordinator agents, the style grader, two output-style agents and four slash commands. Nothing is copied, linked or built: the plugin reads files already in the repository.

Tested with **OpenCode 2.4.1**. OpenCode 2.x is required (the plugin uses its `skill`, `agent` and `command` plugin domains). OpenCode 1.x hosts load the plugin but register nothing.

| File | Role |
|---|---|
| `package.json` | Package identity and `main`. `private: true`, so it cannot be published to npm by accident. |
| `index.js` | Directory-form entrypoint for a local path in config; re-exports the plugin. |
| `.opencode/plugins/agent-toolbox.js` | The plugin: registers skills, agents and commands in `setup`. |
| `.opencode/lib/components.js` | Pure file discovery and frontmatter parsing used by the plugin and its tests. |
| `.opencode/agents/` | `workspace-creator`, `workspace-maintainer`, `workspace-explorer`. |
| `.opencode/commands/` | `/workspace-creator`, `/workspace-maintainer`, `/workspace-explorer`, `/eval-style`. |

## Install

After the first release, install a reviewed tag from Git (OpenCode clones the repository and loads the package entry point):

```bash
opencode plugin add git+https://github.com/avijit90/agent-toolbox.git#v1.0.0
```

From a local checkout, in `opencode.json` (use an absolute path; `~` is not expanded):

```json
{ "plugin": ["/path/to/agent-toolbox"] }
```

Restart OpenCode afterwards. Verified here: the local-path form and a Git install from a local repository clone. The GitHub tag form is untested until `v1.0.0` is published after merge; use the local-path form for this PR. Use a reviewed full commit SHA instead of a tag when an immutable source is required.

## What registers

- **Skills.** Every top-level `skills/<name>/SKILL.md` (19 today), by directory name, with the file path pointing at the repository so relative `references/` and `scripts/` resolve. Skills nested deeper, such as the vendored copies under `skills/standard-docs/upstream/`, are not advertised.
- **Agents.** `workspace-creator`, `workspace-maintainer`, `workspace-explorer` (mode `all`: pick them as a primary agent or call them as subagents), and `style-grader` (subagent).
- **Commands.** `/workspace-creator`, `/workspace-maintainer`, `/workspace-explorer` run their agent in the matching `workspace-lifecycle` mode; `/eval-style` loads `style-evaluator`.
- **Output styles.** `radical-candor-v1` and `radical-candor-v2` are registered as primary agents whose system prompt is the existing style file.

The plugin does not inject text into sessions, read credentials or environment variables, or use the network.

The package's explicit `files` list includes the skills, host bindings, reused grader/styles and docs. Local worktrees, Git metadata, caches and validation artifacts are excluded from npm's package archive; a dry-run archive test verifies the runtime resources and exclusions. Git clones still contain the source repository.

## Host bindings

| Capability the skills need | OpenCode binding |
|---|---|
| Load a skill | the `skill` tool (`id: "<name>"`) |
| Fresh-context helper | the `subagent` tool (`agent: "general"`, `prompt`; `sessionID` to continue) |
| Files, Git, scripts | `read`, `edit`, `write`, `patch`, `grep`, `glob`, `shell` |
| Parallel helpers | several `subagent` calls; bounded by what the user allows |

Without a usable `subagent` tool the coordinators run the phases sequentially, label the review **self-review**, and return a partial result, as `workspace-lifecycle` requires. Whether a given run delegates depends on the model calling the tool; the package registers the agents and states the binding but cannot force it, and no live model run is part of the tests.

## Not equivalent to Claude Code

- **Output styles** are an approximation. A Claude output style modifies the main session prompt; here it is an agent you switch to. It is not guaranteed to behave identically.
- **Claude commands and agents** do not translate automatically. The four commands and three coordinators above are OpenCode-native rewrites; the `telegram-tower` commands are not provided.
- **`remote-session-dispatch`** is registered as a skill, but it needs a host adapter for session storage, process control, terminal launch and remote takeover. None ships for OpenCode, so it will report those capabilities as unsupported.
- **`style-evaluator`** needs a backend adapter that can run OpenCode with a style applied. None ships here; `/eval-style` tells the user so.

## Verify

```bash
python3 -m unittest tests.test_runtime_packages -v
node --test tests/runtime/opencode_plugin.test.mjs
```

The Node tests exercise the plugin against a fake of the OpenCode plugin context that enforces the payload shapes observed from 2.4.1. The Python tests start a real `opencode serve` in a throwaway home with a scrubbed environment and compare its skill, agent and command lists with the repository. They call no model.
