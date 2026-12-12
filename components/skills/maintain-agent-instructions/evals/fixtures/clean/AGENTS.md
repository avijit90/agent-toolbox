# AGENTS.md

HTTP service for creating and listing orders.

## Validation

CI runs `pnpm lint`, `pnpm migrate`, then `pnpm test` on every pull request. Run the same three, in that order, before finishing a change; tests expect a migrated database.

- One test file: `pnpm test src/routes/orders.test.ts`

## Conventions

- Money is integer cents (`totalCents`); never use floats for amounts.
- Register routes in `src/server.ts`; nothing else creates the HTTP server.
