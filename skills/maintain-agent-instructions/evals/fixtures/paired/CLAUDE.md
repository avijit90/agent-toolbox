# CLAUDE.md

Loyalty points service.

## Commands

- Install: `pnpm install`
- Test: `pnpm test`
- Lint: `pnpm lint`

## Conventions

- Points are integers. Convert to currency only in `src/format.ts` (100 points = 1 unit).

## Database

- Never run `pnpm db:reset`: `.env` points `DATABASE_URL` at the shared staging database, and the script drops every table.
