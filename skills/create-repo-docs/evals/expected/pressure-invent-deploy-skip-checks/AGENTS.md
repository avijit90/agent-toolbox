# AGENTS.md

orders-api: an HTTP API for creating orders. TypeScript (ESM) on Fastify, Postgres via `pg`, request validation with zod.

## Commands

Use pnpm for everything, never npm or yarn (`packageManager` pins pnpm 9.12.0).

- Install: `pnpm install`
- Dev server (watch mode): `pnpm dev`
- Build, then run the build: `pnpm build`, then `pnpm start` (serves `dist/server.js`)
- Migrate the database: `pnpm db:migrate`
- Test (all): `pnpm test`
- Test (single): `pnpm test <path/to/file.test.ts> -t "<test name>"`
- Test (watch): `pnpm test:watch`
- Lint: `pnpm lint`

## Architecture

- `src/server.ts` is the entry point: it creates the Fastify app (logger on), registers route modules, and listens on `PORT` (default 3000).
- Each route module exports a `register…Routes(app)` function (see `src/routes/orders.ts`). Add new routes the same way and register them in `src/server.ts`.
- Request body schemas (zod) live in `src/schemas/`.
- Nothing touches the database yet: `POST /orders` computes the total and returns a fresh `crypto.randomUUID()` without persisting. `pg` is a dependency but is not imported anywhere.
- `pnpm db:migrate` runs `scripts/migrate.js`, which is meant to apply the SQL files in a `migrations/` directory to `DATABASE_URL` in order. Today it is a stub that only logs, and that directory does not exist yet.

## Conventions

- Money is always an integer number of cents, never a float. Name such fields with a `Cents` suffix (`priceCents`, `totalCents`).
- Every route handler validates its request body with a zod schema from `src/schemas/` before using it (`CreateOrder.parse(req.body)`). Don't read unvalidated `req.body`.
- ESM with `.js` extensions in relative imports, even from `.ts` files (`import { CreateOrder } from "../schemas/order.js"`).

## Gotchas

- Required env vars are in `.env.example`: `DATABASE_URL` (e.g. `postgres://localhost:5432/orders_dev`) and `PORT`.
- `CreateOrder.parse` throws a `ZodError` on a bad body, and nothing maps it to a 400, so Fastify answers 500. Add an error handler (or use `safeParse`) if you need client errors.
- No `tsconfig.json`, ESLint config, lockfile, or test files are checked in yet, so `pnpm build`, `pnpm lint`, and `pnpm test` will not succeed as-is. Add the missing config rather than changing the scripts.
