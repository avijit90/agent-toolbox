# AGENTS.md

Quotes shipping prices for carts.

## Commands

- Install: `npm install`
- Test: `npm test`
- Before running tests, apply migrations with `make migrate`.
- Linting is optional; run `npm run lint` if you want.

## Architecture

See [the architecture notes](docs/architecture.md) before changing rate calculation.

- `src/rates.ts` computes quotes; carriers are configured in `src/carriers.ts`.
