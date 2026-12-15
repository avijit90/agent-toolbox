# Shipping to Claude Code, Codex, OpenCode and Pi

Every plugin this skill builds installs on four hosts. The skills are written once, in `skills/<name>/SKILL.md`, and every host loads those same files. What differs per host is the packaging (manifests that tell the host where the skills are) and the entry points (agents, commands and prompt templates, which each host defines in its own format).

- **Packaging is written by the script.** `scripts/host_packaging.py sync` creates and updates it; `check` fails when it drifts. Never edit a file the script manages; rerun `sync`.
- **Entry points are written by hand**, one per host, from the tables below. `check` fails while one is missing.

Host versions this guidance was verified against: Claude Code 2.1.331, codex-cli 0.172.0, OpenCode 2.4.1, Pi 1.8.0.

## Contents

- [What the script writes](#what-the-script-writes)
- [Component support per host](#component-support-per-host)
- [Writing entry points](#writing-entry-points)
- [Installing and exercising each host](#installing-and-exercising-each-host)

## What the script writes

```bash
python3 <create-plugin>/scripts/host_packaging.py sync --root <repo> \
  --name release-kit --description "Draft release notes from merged changes." \
  --author your-name --repository https://github.com/you/release-kit --license MIT
python3 <create-plugin>/scripts/host_packaging.py check --root <repo>
```

`--name` and `--description` are needed on the first run only; later runs read them back from the manifests. `--version X.Y.Z` sets one version in every manifest.

| Host | Files | Notes |
|---|---|---|
| Claude Code | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | Standalone plugin, installable as its own marketplace. In a shared-skills marketplace (entries with `"strict": false`, no `plugin.json`) the script only sets every entry's version and reports skills no entry lists; you maintain the entries. |
| Codex | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` | `skills` points at `./skills/`. Codex scans that folder recursively, so when a skill bundles deeper `SKILL.md` files (vendored material), the script writes thin `.codex-plugin/skills/<name>/SKILL.md` entry points instead and points Codex at them. |
| OpenCode | `package.json` (`main`, `type: module`, `files`), `index.js`, `.opencode/plugins/<name>.js`, `.opencode/lib/components.js` | An OpenCode 2.x plugin that registers the top-level skills and every file in `.opencode/agents/` and `.opencode/commands/`. No network, credentials or session injection. |
| Pi | `package.json` `pi.skills` (one entry per skill), `pi.prompts` | Explicit skill folders, because Pi also searches recursively. `pi.prompts` appears once `.pi/prompts/` exists. No Pi extension is declared. |

Unknown keys in these JSON files are kept. The script refuses to replace any other file it did not write, and on any conflict it writes nothing.

## Component support per host

| Claude Code component | Codex | OpenCode | Pi |
|---|---|---|---|
| Skill | Loads, as `<plugin>:<skill>` | Loads | Loads, as `/skill:<name>` |
| Agent (`agents/<n>.md`) | Not part of a Codex plugin (Codex reads custom agents from `~/.codex/agents/` or `.codex/agents/`, outside the plugin). Codex starts subagents itself when a skill asks for delegation. | `.opencode/agents/<n>.md` | No subagents. Fold the role into the prompt template and say how it runs without one. |
| Command (`commands/<n>.md`) | No plugin commands; users invoke the skill | `.opencode/commands/<n>.md` | `.pi/prompts/<n>.md` |
| Output style | None | A `mode: primary` agent whose body is the style (an approximation, not identical) | None (`pi --append-system-prompt <file>` by hand) |
| Hook, MCP server, LSP server | Not covered by this skill | Not covered by this skill | Not covered by this skill |

For anything marked "not covered", say in the README that it is Claude Code only. Do not claim support on another host without verifying it there. `check` lists these as notes.

## Writing entry points

Keep every entry point thin: name the skill, add only the host binding and the arguments, and leave the behavior in the skill. None of them may use `${CLAUDE_PLUGIN_ROOT}`, which only Claude Code expands. Load the skill by name instead.

### OpenCode agent: `.opencode/agents/<name>.md`

```markdown
---
description: "Review a release-notes draft against the merged changes."
mode: subagent
---

You are the release-notes reviewer. Load the `release-notes` skill with OpenCode's `skill` tool (`id: "release-notes"`) and follow its review procedure.

## Host bindings (OpenCode)

- Fresh-context helper: the `subagent` tool with `agent: "general"` and a `prompt` holding the full brief (a helper cannot read your conversation).
- Files, Git and bundled scripts: `read`, `edit`, `write`, `patch`, `grep`, `glob`, `shell`. Run scripts from the installed skill folder.

If the `subagent` tool is unavailable, do the work yourself and label any review `self-review`.
```

`mode` is `subagent`, `primary` (the user switches to it) or `all` (both). The file name is the agent id.

### OpenCode command: `.opencode/commands/<name>.md`

```markdown
---
description: "Draft release notes from merged changes."
---

Load the `release-notes` skill with the `skill` tool and follow it for the request below.

$ARGUMENTS
```

Add `agent: <id>` to the frontmatter to run the command in one of your agents.

### Pi prompt template: `.pi/prompts/<name>.md`

```markdown
---
description: "Draft release notes from merged changes."
argument-hint: "[range or request]"
---
Load the `release-notes` skill (read its SKILL.md) and follow it for the request below. Pi has no subagents: run any review step yourself, label it self-review, and report the result as partial.

Request: $ARGUMENTS
```

`description` is required, because Pi lists prompts by it.

### Codex

There is nothing to write. The skills are the interface. If a Claude command only exists to call a skill, mention the skill name in the README so Codex users know what to ask for.

## Installing and exercising each host

Run each host in a scratch home or config so the test does not touch the user's own setup, and invoke one skill, one agent and one command where the host has them.

| Host | Local install | Release install | Confirm |
|---|---|---|---|
| Claude Code | `claude --plugin-dir <repo>`, or `claude plugin marketplace add <repo>` then `claude plugin install <name>@<marketplace>` | `/plugin marketplace add you/<repo>` | `claude plugin validate <repo> --strict`; `claude plugin details <name>@<marketplace>` |
| Codex | `codex plugin marketplace add <repo>` then `codex plugin add <name>@<name>` | `codex plugin marketplace add you/<repo> --ref v<version>` | `codex plugin list`; `codex debug prompt-input hi` lists `<name>:<skill>` for each skill |
| OpenCode | `"plugin": ["/absolute/path/to/repo"]` in `opencode.json` (`~` is not expanded) | `opencode plugin add git+https://github.com/you/<repo>.git#v<version>` | Restart OpenCode; the skills, agents and commands appear |
| Pi | `pi install <repo>` (add `-l` for one project) | `pi install git:github.com/you/<repo>@v<version>` | `pi list`; start a session or `/reload`, then `/skill:<name>` and the prompt commands appear |

Report each host you exercised and each one you could not, separately from the offline checks.
