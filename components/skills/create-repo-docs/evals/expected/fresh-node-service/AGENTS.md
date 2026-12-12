# AGENTS.md

orders-api: the internal orders HTTP API for the warehouse team. TypeScript (ESM) on Fastify, Postgres via `pg`, request validation with zod.

## Commands

Use pnpm for everything, never npm or yarn (`packageManager` is pinned to pnpm 9).

- Install: `pnpm install`
- Dev server (watch mode): `pnpm dev`
- Build / run the build: `pnpm build`, then `pnpm start` (serves `dist/server.js`)
- Migrate the local database: `pnpm db:migrate`
- Test (all): `pnpm db:migrate`, then `pnpm test`
- Test (single): `pnpm test <path/to/file.test.ts> -t "<test name>"`
- Test (watch): `pnpm test:watch`
- Lint: `pnpm lint`

## Architecture

- `src/server.ts` is the entry point: it creates the Fastify app and registers route modules, then listens on `PORT`.
- Each route module exports a `register…Routes(app)` function (see `src/routes/orders.ts`); add new routes the same way and register them in `src/server.ts`.
- Request body schemas (zod) live in `src/schemas/`.
- `pnpm db:migrate` runs `scripts/migrate.js`, which is meant to apply the SQL files in `migrations/` to `DATABASE_URL` in order. Today it is a stub that only logs, and `migrations/` does not exist yet; put new migrations there.

## Conventions

- Money is always an integer number of cents, never a float. Name such fields with a `Cents` suffix (`priceCents`, `totalCents`).
- Every route handler validates its request body with a zod schema from `src/schemas/` before using it (`CreateOrder.parse(req.body)`); don't read unvalidated `req.body`.
- ESM with `.js` extensions in relative imports, even from `.ts` files (`import { CreateOrder } from "../schemas/order.js"`).

## Gotchas

- Tests hit a real local Postgres, not a mock. Run `pnpm db:migrate` before `pnpm test`, or tests fail against a missing or outdated schema. Postgres must be running and reachable at `DATABASE_URL`.
- Required env vars are in `.env.example`: `DATABASE_URL` (e.g. `postgres://localhost:5432/orders_dev`) and `PORT` (defaults to 3000).
