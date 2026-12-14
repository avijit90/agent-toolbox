# AGENTS.md

Bookings monorepo: `packages/api` (HTTP API) and `packages/web` (browser client), managed with pnpm workspaces.

## Commands

- Install: `pnpm install` from the repository root.
- Test everything: `pnpm test` (runs each package's unit tests).
- Lint: `pnpm lint` from the root.

## API package

- Start the API: `pnpm --filter api dev`.
- Unit tests: `pnpm --filter api test`.
- Integration tests: `pnpm --filter api test:integration`. This starts Redis with Docker Compose from `packages/api/docker-compose.yml`, so Docker must be running.
- Handlers return times as UTC ISO-8601 strings. Never localize in the API.

## Web package

- Start the client: `pnpm --filter web dev`.
- Unit tests: `pnpm --filter web test`.
- End-to-end tests run against the production build: run `pnpm --filter web build` before `pnpm --filter web e2e`, or Playwright serves a stale bundle.
- All date display goes through the localization helpers; API times arrive in UTC.

## Cross-package rules

- `web` talks to `api` only over HTTP. Never import from `packages/api` inside `packages/web`.
