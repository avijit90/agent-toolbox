# Rules, output styles, policies, and configuration

## Coordination skills (`SKILL.md`)

There is no separate workflow component type or entry file. Orchestration across steps, roles, or sessions (spawn, monitor, resume, stop) is a skill. Write a `SKILL.md` with a routing description, declare the skills it relies on under `depends_on`, and keep its roles, references, and scripts inside the skill directory. It states:

- **Inputs and outputs**, precisely enough to test.
- **Host capabilities** it needs (named sessions, background processes, remote control, a chat channel) without naming a product.
- **Each step's completion criterion** and what happens on failure or cancellation.
- **Safety clauses**, such as confirming before stopping a session the user didn't start.

Commands are the usual entry points into such a skill, one per operation.

## Rules (`rules.md`)

Always-loaded conventions. Every line costs context on every turn, so a rule earns its place only if removing it would cause mistakes on most tasks. Put area-specific guidance in a skill or a path-scoped rule (if the target supports scoping), and link to long references instead of inlining them.

## Output styles (`style.md`)

Instructions that shape how the agent responds (voice, structure, rigor) rather than what it does. Keep them testable: a style worth shipping is worth measuring against a baseline with an evaluator. Activation is target-specific.

## Policies (`policy.yaml`)

The intended permission behavior: which actions are allowed, denied, or need confirmation, and why. State enforcement requirements per target; a policy a target cannot enforce must be reported as unsupported there, not silently weakened.

## Configuration

Some components need user settings (a protected-branch list, a team name). Keep it portable:

- **Declare the inputs** in the entry file: name, type, default, and whether it is required.
- **Read them through one documented location or environment variable**, and fail with a clear message when a required one is missing.
- **Never store secrets in settings files** that could be committed.
- Where settings physically live on each harness is a distribution concern.
