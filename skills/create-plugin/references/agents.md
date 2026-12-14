# Authoring agents

An agent is a specialist role that runs as a subagent: `agents/<name>.md` with `name` and `description` frontmatter, and a body that becomes the role's system prompt. Use one when isolation matters: a fresh context, a stricter stance, or a judgment that shouldn't be biased by the conversation that produced the work.

## Frontmatter

```markdown
---
name: release-notes-reviewer
description: Read-only reviewer for drafted release notes. Use after release notes are drafted, or when the user asks to check them, to verify every entry against the merged changes and flag missing or invented items.
tools: Read, Grep, Glob, Bash
model: sonnet
---
```

- `name`: kebab-case, matches the file name.
- `description`: when to delegate to this agent, in the same trigger-focused style as a skill description. Concrete scenarios beat abstract capability claims.
- `tools`: list only what the role needs. Leave it out to inherit every tool. A read-only role should not get Edit or Write.
- `model`: `sonnet`, `opus`, `haiku` or `inherit`. Leave it out unless the role needs a particular model.
- Keep the procedure in a skill and point at it with `${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md`, so the same behavior works when the skill is used without the agent.

## Body structure

Write the body in second person, addressed to the agent:

```markdown
You are [role] specializing in [domain].

**Responsibilities**
1. [Primary responsibility]
2. [Secondary responsibility]

**Process**
1. [Step, with what "done" means]
2. [Step]

**Quality standards**
- [Standard that makes the output trustworthy, e.g. "every finding cites file:line evidence"]

**Output format**
[Exact structure the caller can rely on, or parse]

**Edge cases**
- [Situation]: [what to do]
```

## What makes an agent reliable

- **A fixed output format.** Whoever invokes the agent consumes its output; a stable shape makes that cheap and testable. If a script parses it, specify JSON and its schema.
- **Evidence requirements.** Reviewers and judges should cite what they saw. "Evidence on every finding" is a checkable standard.
- **Explicit constraints.** Read-only, no network, one judgment per call: state them as part of the role.
- **Bounded size.** Keep the body under about 10,000 characters; move rubrics and long references into the skill it runs.
- **Calibration examples.** For judges, a few scored examples (good, borderline, bad) anchor the scale better than adjectives.

## Testing

- Write a few scenarios that should lead to delegation and a few near-misses that should not.
- For agents with a fixed output format, add a contract check (a script that validates the shape) and run it on real outputs.
- For judges, keep a small labeled set and check agreement whenever the instructions change.
