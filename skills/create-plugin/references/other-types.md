# Output styles, settings and coordination skills

## Output styles (`output-styles/<name>.md`)

Instructions that shape how Claude responds (voice, structure, rigor) rather than what it does. Frontmatter needs `name` and `description`; the user switches to one with `/output-style`. Keep them testable: a style worth shipping is worth measuring against a baseline with an evaluator.

## Coordination skills

There is no separate workflow type. Orchestration across steps, roles or sessions (spawn, monitor, resume, stop) is a skill. Write a `SKILL.md` with a routing description, keep its roles, references and scripts inside the skill folder, and state:

- **Inputs and outputs**, precisely enough to test.
- **What it needs from the host** (subagents, background processes, a chat channel).
- **Each step's completion criterion** and what happens on failure or cancellation.
- **Safety clauses**, such as confirming before stopping a session the user didn't start.

Commands are the usual entry points into such a skill, one per operation.

## Plugin settings

Some plugins need user settings (a protected-branch list, a team name):

- **Declare the inputs** in the skill or README: name, type, default, and whether it is required.
- **Read them from one documented place**, such as an environment variable or a file under the user's project (for example `.claude/<plugin>.local.md`), and fail with a clear message when a required one is missing.
- **Never store secrets in settings files** that could be committed.
