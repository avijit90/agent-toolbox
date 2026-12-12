# Writing AGENTS.md

AGENTS.md is read by coding agents at the start of every session, and imported into CLAUDE.md-reading harnesses through `@AGENTS.md`. Its cost is paid on every turn, so it should be complete about what an agent would get wrong and say nothing else.

## The line test

For every line ask: **would an agent make a mistake without this?** Keep it if yes. Cut it if the agent would do the right thing anyway, could discover it in seconds, or the tooling enforces it.

## Skeleton

Use the sections that have real content, in this order. Rename freely; omit empty ones.

```markdown
# AGENTS.md

<One or two sentences: what this repo is and who uses it.>

## Commands

- Install: `<exact command>`
- Dev server: `<exact command>`
- Test (all): `<exact command>`
- Test (single): `<exact command with placeholder for the test name or file>`
- Lint / format: `<exact command>`
- <Anything non-obvious: migrations, codegen, seed data>

## Architecture

<The big picture that takes several files to understand: entry points, how a
request or job flows, which module owns what, boundaries that must hold.
A few bullets or a short paragraph. Not a file listing.>

## Conventions

- <Rules that differ from language defaults or that tooling doesn't enforce,
  each specific enough to act on.>

## Gotchas

- <Things that break in surprising ways: required services, ordering, env vars,
  encodings, deliberate oddities and why they're there.>

## Where to look

- <Pointer with a condition, e.g. "Domain terms: docs/GLOSSARY.md, read before
  naming new types.">
- <"Why X is done this way: docs/adr/.">
```

## Include

- Commands the agent can't guess: non-standard scripts, flags, the package manager, the single-test form, required ordering (migrate before test).
- Architecture that needs several files to understand, and the boundaries that must not be crossed.
- Conventions that differ from defaults, stated specifically ("money is integer cents; never floats", not "be careful with money").
- Gotchas with their reason, so the agent can generalize ("sniffing is off because the bank uses `;`").
- Important parts of other agents' rule files and of any previous CLAUDE.md, if still true.
- Pointers to deeper docs, each with *when* to read it.

## Leave out

- File-by-file trees or component lists. The agent can list files itself.
- Standard language conventions and generic advice ("write clean code", "handle errors", "write tests").
- Facts that change often (versions, team rosters, URLs of the week). Point at the source instead.
- Long references, tutorials, API docs. Move them to `docs/` and point.
- Commands that are obvious from the manifest and standard (`cargo test` in a plain Rust crate), unless listing them alongside non-obvious ones keeps the Commands section scannable.
- Invented sections ("Common Development Tasks", "Tips for Development", "Support and Documentation") that no source supports.
- Anything personal or machine-specific (sandbox URLs, local paths). That goes in the user's untracked local file.

## Point, don't paste

A pointer costs one line until it's followed; pasted content costs every turn. Prefer:

- a plain path with a condition (`Before changing the billing flow, read docs/features/billing.md`), which loads only when relevant;
- over an `@path` import, which inlines the whole file every session. Use imports only for short files every task needs.

## Length

Aim for 150 lines or fewer. 200 is the ceiling. When over, move the longest reference-like section into `docs/` behind a pointer before cutting facts.

## Monorepos

Keep the root AGENTS.md about the whole repo (workspace commands, cross-package boundaries). Put package-specific commands and gotchas in that package's own AGENTS.md; most agents read the nearest one when working inside a directory.
