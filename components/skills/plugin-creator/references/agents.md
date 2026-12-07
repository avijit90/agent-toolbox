# Authoring agents

An agent is a specialist role: `agent.md` with `name` and `description` frontmatter, and a body that becomes the role's instructions. Use one when isolation matters: a fresh context, a stricter stance, or a judgment that shouldn't be biased by the conversation that produced the work.

## Frontmatter

```markdown
---
name: release-notes-reviewer
description: Read-only reviewer for drafted release notes. Use after release notes are drafted, or when the user asks to check them, to verify every entry against the merged changes and flag missing or invented items.
---
```

- `name`: kebab-case, matches the directory.
- `description`: when to delegate to this agent, in the same trigger-focused style as a skill description. Concrete scenarios beat abstract capability claims.
- Tool restrictions, model choice, color, and similar settings are target concerns. If the role must be read-only, say so in the body as a constraint; distribution translates it into each harness's permission syntax.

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
- **Bounded size.** Keep the body under about 10,000 characters; move rubrics and long references into the agent's `references/` folder.
- **Calibration examples.** For judges, a few scored examples (good, borderline, bad) anchor the scale better than adjectives.

## Testing

- Write a few scenarios that should lead to delegation and a few near-misses that should not.
- For agents with a fixed output format, add a contract check (a script that validates the shape) and run it on real outputs.
- For judges, keep a small labeled set and check agreement whenever the instructions change.
