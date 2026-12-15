# Authoring commands

A command is a `/name` entry point a person types. It stays thin: it names the skill or agent it runs, passes the arguments, and adds nothing the skill doesn't already own.

```markdown
---
description: Draft release notes for the current release branch.
argument-hint: "[release]"
---

Run the skill at `${CLAUDE_PLUGIN_ROOT}/skills/release-notes/SKILL.md` for the release named in the arguments. If no release is named, use the current branch.

$ARGUMENTS
```

## Rules

- The file name is the command name: `commands/release-notes.md` becomes `/release-notes` (shown as `/plugin-name:release-notes` when names clash).
- `description` is what the `/` menu shows; keep it to one line.
- `argument-hint` shows what to type after the name. `$ARGUMENTS` is replaced with everything typed; `$1`, `$2` take positional arguments.
- The body names the skill or agent it runs by its `${CLAUDE_PLUGIN_ROOT}` path, and that skill ships in the same plugin.
- `allowed-tools` pre-approves tools for this command only. Grant the narrowest set.

## When a command earns its place

- People need to start the procedure deliberately, by name, often with an argument.
- There are several entry points into one skill (spawn, list, resume, stop) and each deserves its own name.

If neither holds, the skill alone is enough: Claude Code already lets people invoke skills by name.

## Common mistakes

| Mistake | Fix |
|---|---|
| The procedure is written in the command | Move it into a skill; the command points at it |
| A repository-relative path like `skills/foo` | Use `${CLAUDE_PLUGIN_ROOT}/skills/foo/SKILL.md` |
| The plugin ships the command but not its skill | Add the skill to the same plugin |
