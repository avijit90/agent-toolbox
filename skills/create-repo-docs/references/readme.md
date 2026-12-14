# Writing README.md

The README is for people: someone deciding whether to use the project, someone installing it, and a contributor's first stop. Agents read AGENTS.md.

## Structure

Use what applies:

```markdown
# <name>

<One or two sentences: what it is and the problem it solves.>

## Quick start

<The shortest path from clone to running: install, configure, run.
Real commands, in order.>

## Usage

<The main ways to use it, with one example each.>

## Configuration

<Env vars and settings people must set. Link to .env.example if it exists.>

## Development

<One line pointing contributors at AGENTS.md for commands and conventions,
plus anything human-only (how to get access, who reviews).>

## License
```

## Rules

- **Keep a substantive README's voice and structure.** Fix what is wrong or missing; don't rewrite for style.
- **Every command is real.** Same evidence standard as AGENTS.md.
- **One home per fact.** Install and run belong here; the single-test command, conventions, and gotchas belong in AGENTS.md. Link instead of repeating paragraphs.
- **No invented content.** No badges, roadmaps, FAQs, or support channels that don't exist.
- **A stub README** (title + TODO) is replaced entirely, using the project's own description from its manifest, code, and the user's answers.
