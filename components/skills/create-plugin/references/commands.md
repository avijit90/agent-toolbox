# Authoring commands

A command is an explicit entry point a person invokes by name. It stays thin: it names the skill or workflow it runs, passes arguments, and adds nothing the dependency doesn't already own.

```markdown
---
name: release-notes
description: Draft release notes for the current release branch.
depends_on: components/skills/release-notes
---

Run the skill at `components/skills/release-notes` for the release named in the arguments. If no release is named, use the current branch.

Arguments: an optional release name, e.g. `v2.4.0`.
```

## Rules

- `name` matches the directory.
- `depends_on` is a repository-relative path to a skill or workflow directory that exists and has its entry-point file.
- The body mentions the `depends_on` path, so the link is visible to a reader and checkable by a script.
- Arguments are described in prose: what is accepted, what the default is, and how ambiguous input is resolved. Placeholder syntax (how arguments are substituted) is a target concern.

## When a command earns its place

- People need to start the procedure deliberately, by name, often with an argument.
- There are several entry points into one workflow (spawn, list, resume, stop) and each deserves its own name.

If neither holds, the skill alone is enough: most harnesses let users invoke skills by name already.

## Common mistakes

| Mistake | Fix |
|---|---|
| The procedure is written in the command | Move it into a skill; the command points at it |
| No `depends_on`, or it points at a missing directory | Declare a resolvable dependency |
| Harness-specific substitution syntax in the body | Describe arguments in prose |
| A plugin includes the command but not its dependency | Add the dependency to the same plugin |
