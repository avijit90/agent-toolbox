# Update guidelines

The core principle: only add what will help a future session, and remove what doesn't. Agent docs are part of every prompt, so every line must earn its place.

## What to add

- **Commands discovered or corrected**: the exact form, with the package manager the repo uses. *Saves rediscovery.*
- **Gotchas and non-obvious patterns**, with the reason: "Tests must run serially (`--runInBand`): they share one database." *Prevents repeat debugging.*
- **Relationships between modules** that the code doesn't make obvious: "`auth` must be initialized before `crypto`; order matters in `src/bootstrap.ts`."
- **Testing approaches that work**: "API tests use the helper in `tests/setup.ts`; factories in `tests/factories/`, not inline mocks."
- **Configuration quirks**: "`NEXT_PUBLIC_*` vars are baked in at build time."

## What not to add

- Information the code already makes obvious.
- Generic best practices.
- One-off fixes unlikely to recur.
- Long explanations where one line will do.
- Personal or machine-specific notes (they go in the user's untracked local file).

## Where things go

| Content | Home |
|---|---|
| Needed on most tasks | `AGENTS.md` |
| Needed only for some tasks | A file in `docs/`, with a one-line pointer in AGENTS.md saying when to read it |
| Domain vocabulary | `docs/GLOSSARY.md` |
| Why a hard-to-reverse decision was made | An ADR in `docs/adr/` |
| How one feature is wired | A feature map in `docs/features/` |
| For people installing or using the project | `README.md` |
| For one harness that doesn't read AGENTS.md | A pointer file containing only `@AGENTS.md` |

## Proposing a change

For each change give the file, the findings it fixes, a one-line reason, and a diff:

````markdown
### `AGENTS.md`

**Why:** finding 2: the single-test command was missing, so agents ran the whole suite.

```diff
  - Test (all): `pnpm test`
+ - Test (single): `pnpm test src/orders.test.ts -t "<name>"`
```
````

## Before applying

- [ ] Each addition is project-specific.
- [ ] Each command was traced to a script, target, or binary.
- [ ] Each path exists.
- [ ] Nothing still true was removed without moving it somewhere else.
- [ ] It's the shortest way to say it.
