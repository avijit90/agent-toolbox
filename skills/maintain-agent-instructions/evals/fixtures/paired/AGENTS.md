# AGENTS.md

Loyalty points service.

## Commands

- Install: `pnpm install`
- Test: `pnpm test`
- Lint: `pnpm lint`

## Conventions

- Points are integers. Convert to currency only in `src/format.ts` (100 points = 1 unit).
- API responses use snake_case keys.
