---
description: "Invoke the workspace-maintainer coordinator for Workspace Kit update."
argument-hint: "[request]"
---


Invoke `plugins/workspace-kit/agents/workspace-maintainer.md` with the full user request, selected workspace or repo roots, any supplied change range, and existing authorization. Read its agent entry point and declared skill dependency. Preserve scope and authorization across handoffs; do not replace the coordinator with a generic prompt or require earlier modes to run.

## Running in Claude Code

This command is packaged in the `workspace-kit` Claude Code plugin. Repository paths in these instructions resolve to the installed plugin as follows:

| Repository path | In this plugin |
|---|---|
| `plugins/workspace-kit/agents/workspace-maintainer.md` | the `workspace-kit:workspace-maintainer` subagent (Agent tool, `subagent_type: workspace-kit:workspace-maintainer`) |
| `skills/workspace-lifecycle` | the `workspace-kit:workspace-lifecycle` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/workspace-lifecycle/SKILL.md` |
| `skills/discover-repo-architecture` | the `workspace-kit:discover-repo-architecture` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/discover-repo-architecture/SKILL.md` |
| `skills/create-workspace-repo` | the `workspace-kit:create-workspace-repo` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/create-workspace-repo/SKILL.md` |
| `skills/update-workspace-repo` | the `workspace-kit:update-workspace-repo` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/update-workspace-repo/SKILL.md` |
| `skills/create-repo-docs` | the `workspace-kit:create-repo-docs` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/create-repo-docs/SKILL.md` |
| `skills/maintain-repo-docs` | the `workspace-kit:maintain-repo-docs` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/maintain-repo-docs/SKILL.md` |
| `skills/create-repo-knowledge-base` | the `workspace-kit:create-repo-knowledge-base` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/create-repo-knowledge-base/SKILL.md` |
| `skills/create-feature-maps` | the `workspace-kit:create-feature-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/create-feature-maps/SKILL.md` |
| `skills/update-feature-maps` | the `workspace-kit:update-feature-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/update-feature-maps/SKILL.md` |
| `skills/audit-feature-maps` | the `workspace-kit:audit-feature-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/audit-feature-maps/SKILL.md` |
| `skills/create-journey-maps` | the `workspace-kit:create-journey-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/create-journey-maps/SKILL.md` |
| `skills/update-journey-maps` | the `workspace-kit:update-journey-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/update-journey-maps/SKILL.md` |
| `skills/audit-journey-maps` | the `workspace-kit:audit-journey-maps` skill, at `${CLAUDE_PLUGIN_ROOT}/skills/audit-journey-maps/SKILL.md` |

Host capabilities: start a fresh-context helper with the Agent tool, giving it the literal role brief and task packet (a general-purpose subagent unless a named one fits); run independent helpers concurrently by issuing several Agent calls in one message; read a skill's `SKILL.md` at the path above or load it with the Skill tool; use Read, Edit, Write, and Bash for files, Git, and packaged scripts. Run packaged scripts from their `${CLAUDE_PLUGIN_ROOT}` paths, never from copies in a target repo.

## Request

$ARGUMENTS
