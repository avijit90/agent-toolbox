# AGENTS.md

Fastify service for warehouse shipments; label printing runs on a BullMQ queue backed by Redis.

## Commands

- Install: `pnpm install`
- Dev server: `pnpm dev` (port 3000)
- Worker: `pnpm worker` (prints queued labels)
- Test: `pnpm test` (vitest)
- Test (single): `pnpm test <file> -t "<name>"`
- Lint: `pnpm lint`

## Architecture

- `src/server.ts` creates the Fastify app, registers routes, and listens on port 3000.
- HTTP handlers live in `src/routes/`. `POST /shipments/:id/label` adds a `print` job to the `labels` queue (`src/jobs/queue.ts`).
- `src/jobs/worker.ts` consumes the `labels` queue and does the printing.
- Decisions: see [ADR 1](docs/adr/0001-use-fastify.md) (Fastify over Express) and the rest of `docs/adr/`.

## Where to look

- Domain terms: `docs/GLOSSARY.md`. Read before naming new types or when a term (label, print job, shipment) is unclear.
- Why things are built this way: `docs/adr/`. Read the relevant ADR before changing what it covers (Fastify, BullMQ, async label printing).
- How each feature is wired: `docs/features/`. Read the feature's map before changing or debugging it.

## Gotchas

- Redis must be running on `localhost:6379` before `pnpm dev` or `pnpm worker`: `docker compose up -d redis`. Host and port are hardcoded in `src/jobs/queue.ts` and `src/jobs/worker.ts`.
- Label printing is slow, so routes enqueue a job and return immediately; never print inline in a route. The worker does the printing.
