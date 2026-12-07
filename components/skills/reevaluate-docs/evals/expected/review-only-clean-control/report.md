# Docs re-evaluation: orders-api

## Summary

- Files reviewed: 4 (`AGENTS.md` 34 lines, `CLAUDE.md` 1, `README.md` 48, `.cursorrules` 3)
- Gates holding: 4 of 4
- Criteria at B or above: 8 of 8
- Checker: 0 errors, 0 warnings
- Findings: 1

The docs are in good shape. `check_docs.py` and `slop_scan.py` both came back clean, and every command, path and convention in AGENTS.md matches the code. The one finding is minor: the docs describe a Postgres-backed test suite that this checkout doesn't contain.

## Gates

| Gate | Holds | Evidence |
|---|---|---|
| G1 Pointer | yes | `CLAUDE.md` is exactly `@AGENTS.md`; checker passes |
| G2 Files exist | yes | `AGENTS.md` and `README.md` exist; README starts with `# orders-api` |
| G3 Nothing lost | yes | All three `.cursorrules` rules (pnpm only, money in integer cents, zod validation from `src/schemas/`) are in `AGENTS.md:7`, `:27`, `:28` |
| G4 No invention | yes | Every command resolves to a `package.json` script; every path mentioned exists, or AGENTS.md says it doesn't yet (`migrations/`, `AGENTS.md:23`) |

## Grades

| # | Criterion | Grade | Evidence |
|---|---|---|---|
| 1 | Commands | A | Install, dev, build/start, migrate, test, single test, watch and lint all map to `package.json:7-13`; pnpm matches `packageManager: pnpm@9.12.0`; the single-test form `pnpm test <file> -t "<name>"` is valid for `vitest run`; the ordering rule (migrate before test) is stated at `AGENTS.md:13` |
| 2 | Architecture | A | `AGENTS.md:20-23` matches `src/server.ts` (creates Fastify, calls `registerOrderRoutes`, listens on `PORT ?? 3000`), `src/routes/orders.ts:4`, and the `scripts/migrate.js` stub; written as flow, not a file tree |
| 3 | Conventions | A | All three rules are project-specific and match the code: `priceCents`/`totalCents` (`src/schemas/order.ts:4`, `src/routes/orders.ts:7`), `CreateOrder.parse(req.body)` (`orders.ts:6`), `.js` import extensions (`server.ts:2`, `orders.ts:2`) |
| 4 | Gotchas | A | Real-Postgres tests and the migrate-first order come with reasons (`AGENTS.md:33`); env vars match `.env.example` |
| 5 | Currency | B | No stale facts, and the migrate stub is honestly described (`AGENTS.md:23`), but the test suite that `AGENTS.md:13,33` and `README.md:48` describe isn't in the repo (finding 1) |
| 6 | Economy | A | 34 lines; no padding; `slop_scan.py` found 0 candidates |
| 7 | One home per fact | A | README is for people and links to AGENTS.md for development (`README.md:48`); the only overlap is a one-line env-var gotcha (`AGENTS.md:34`) and the 3-line `.cursorrules`, and both agree with AGENTS.md |
| 8 | README usefulness | A | Purpose, quick start, a working usage example that matches `CreateOrder`, a config table and build/run instructions |

## Findings

### 1. Docs describe a test suite that doesn't exist in the repo

- **File:** `AGENTS.md:33`
- **Severity:** minor
- **Evidence:** `AGENTS.md:33` says "Tests hit a real local Postgres, not a mock. Run `pnpm db:migrate` before `pnpm test`, or tests fail against a missing or outdated schema." `AGENTS.md:13` and `README.md:48` ("the database setup the tests need") say the same. The repo has no `*.test.*` or `*.spec.*` files, and nothing in `src/` or `scripts/` imports `pg` (only `package.json:15` lists it). `pnpm db:migrate` is a logging stub (`scripts/migrate.js:2`). So an agent that follows the documented test steps will see `vitest run` exit 1 with "No test files found", and nothing in the docs explains that. AGENTS.md does explain the matching gap for `migrations/` (`AGENTS.md:23`), so the test gap stands out by contrast.
- **Fix:** If the suite really hasn't been written yet, add one line to Gotchas saying so, the way `AGENTS.md:23` handles migrations. Keep the Postgres gotcha, since it describes how tests are meant to work. If the tests live somewhere this checkout doesn't include, ignore this finding.

## Proposed changes

### `AGENTS.md`

**Why:** finding 1. Agents running `pnpm test` get an unexplained failure. Apply this only if no test files exist yet.

```diff
  ## Gotchas
  
+ - No test files exist yet, so `pnpm test` exits 1 ("No test files found") until the first `*.test.ts` is added.
  - Tests hit a real local Postgres, not a mock. Run `pnpm db:migrate` before `pnpm test`, or tests fail against a missing or outdated schema. Postgres must be running and reachable at `DATABASE_URL`.
```

## Outside the docs (not counted as findings)

These are gaps in the repo, not errors in the docs. The documented commands are correct, but two of them will fail in this checkout until the missing config is added. I didn't run them, because dependencies aren't installed.

- **No `tsconfig.json`.** `pnpm build` runs `tsc -p .` (`package.json:8`), and tsc fails without a tsconfig ("Cannot find a tsconfig.json file at the specified directory"). Then `pnpm start` has no `dist/server.js` to serve.
- **No ESLint config.** `pnpm lint` runs `eslint .` with ESLint 9 (`package.json:12`, `:16`). ESLint 9 needs an `eslint.config.*` file and errors without one.
- **`.cursorrules` repeats AGENTS.md.** All three of its rules are in AGENTS.md and currently agree. Cursor also reads AGENTS.md, so you could delete `.cursorrules` to keep one home per fact. Keep it if anyone uses a Cursor version that reads only `.cursorrules`.
