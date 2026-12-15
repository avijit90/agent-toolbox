---
description: "List saved coding-agent sessions available to resume."
argument-hint: "[request]"
---


Invoke the **List saved sessions** operation in `skills/remote-session-dispatch/SKILL.md`. Apply the optional search term to the resolved display name and return at most 10 results.

## Running in Claude Code

This command is packaged in the `telegram-tower` Claude Code plugin. Repository paths in these instructions resolve to the installed plugin as follows:

| Repository path | In this plugin |
|---|---|
| `skills/remote-session-dispatch` | the `telegram-tower:remote-session-dispatch` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/remote-session-dispatch/SKILL.md` |

Host capabilities: start a fresh-context helper with the Agent tool, giving it the literal role brief and task packet (a general-purpose subagent unless a named one fits); run independent helpers concurrently by issuing several Agent calls in one message; read a skill's `SKILL.md` at the path above or load it with the Skill tool; use Read, Edit, Write, and Bash for files, Git, and packaged scripts. Run packaged scripts from their `${CLAUDE_PLUGIN_ROOT}` paths, never from copies in a target repo.

## Request

$ARGUMENTS
