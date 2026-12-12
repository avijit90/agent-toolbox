# Claude Code packaging

`build.py` in this folder generates a Claude Code plugin from each source plugin, so a catalog ships both formats from one authored source. The portable components stay harness-neutral. Everything Claude-specific is either written by the builder or lives in this folder, the only place in the catalog allowed to hold Claude-specific tokens.

## Commands

From the catalog root, where this skill's directory is `SKILL_DIR`:

```bash
python3 SKILL_DIR/adapters/claude/build.py --plugin NAME   # build one plugin; adds it to the marketplace if new
python3 SKILL_DIR/adapters/claude/build.py                 # rebuild every plugin the marketplace lists
python3 SKILL_DIR/adapters/claude/build.py --check         # write nothing; exit 1 if anything is out of date
claude plugin validate adapters/claude/plugins/NAME        # Claude's own validator, when the CLI is installed
```

Exit 2 means the source cannot be packaged; the message names the component and the reason, and nothing is written. The catalog needs `.claude-plugin/marketplace.json` with a `name` and an `owner` before the first build.

## What each component becomes

| Source | In `adapters/claude/plugins/<plugin>/` | Claude name |
|---|---|---|
| `components/skills/<n>/` | `skills/<n>` → relative symlink to the component | skill `<plugin>:<n>` |
| `components/workflows/<n>/` | `workflows/<n>` → relative symlink to the component | none: agents and commands read `workflow.md` by path |
| `components/agents/<n>/agent.md` | generated `agents/<n>.md` | subagent `<plugin>:<n>` |
| `components/commands/<n>/command.md` | generated `commands/<n>.md` | `/<plugin>:<n>` |
| `components/plugins/<plugin>/plugin.yaml` | generated `.claude-plugin/plugin.json` and the marketplace entry | plugin `<plugin>` |
| hooks, MCP servers, rules, output styles, policies | refused | not packaged yet |

A generated agent keeps the source `name` and `description` and drops `depends_on`. A generated command takes `description` and an `argument-hint` (the source's `argument_hint`, else `[request]`), and ends with `$ARGUMENTS` under `## Request`. Both bodies:

- rewrite every Markdown link to another component in the plugin into a `${CLAUDE_PLUGIN_ROOT}/...` path, keeping anchors and leaving web links alone;
- end with a **Running in Claude Code** table that maps each catalog path in the component's dependency closure to its skill, subagent, command, or file in the plugin, so prose such as `components/agents/x` resolves too;
- bind the portable host capabilities: fresh-context delegation through the Agent tool, concurrency through several Agent calls in one message, skills through the Skill tool or their `SKILL.md` path, files and scripts through Read, Edit, Write, and Bash.

Tool allowlists and model pins are not set: generated agents inherit the session's tools and model. A role that must be read-only says so in its source body.

## Refusals

The builder stops, and writes nothing, rather than produce a plugin that is broken on install:

- a dependency (`depends_on`, followed transitively) that the plugin does not list;
- a component type with no mapping above;
- an agent or command with bundled files beside its entry, which Claude has nowhere to put;
- a link out of the plugin's components;
- an entry whose `name` does not match its directory, or that has no description;
- a file or folder in the adapter that the builder did not generate. Generated files carry a marker comment, and links are always generated. Move a hand-made file into the source, or delete it, then rebuild.

`plugin.json` keeps any field the builder does not own (`author`, `license`, `homepage`, ...). For a new plugin, `author` comes from the marketplace owner and `license` from the catalog's `LICENSE` heading.

## Claude Code behavior this relies on

Observed with Claude Code 2.1.331:

- `${CLAUDE_PLUGIN_ROOT}` is substituted in agent and command bodies, and `$ARGUMENTS` in command bodies. Files those bodies point at are read as-is: no substitution happens inside a workflow or skill file.
- A subagent can start further subagents with the Agent tool, so a coordinator agent can run fresh-context implementers and verifiers itself.
- A subagent's `skills:` frontmatter preloads those skills. The builder does not use it, because the dependency table loads skills on demand instead of up front.
- Installing from a marketplace copies the plugin into Claude's cache and follows symlinks that stay inside the marketplace folder. A catalog-root marketplace therefore installs real copies of `skills/` and `workflows/`. `claude plugin validate` warns that it reads components without following symlinks; that warning is expected for these packages.
- Commands are listed among a plugin's skills by `claude plugin details`.

Re-check these with a probe plugin and `claude --plugin-dir` before relying on them after a major Claude Code release.
