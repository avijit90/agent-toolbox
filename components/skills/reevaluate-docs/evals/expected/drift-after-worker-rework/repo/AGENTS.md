# AGENTS.md

Fastify service for warehouse shipments; label printing runs on a BullMQ queue backed by Redis.

## Commands

- Install: `pnpm install`
- Dev server: `pnpm dev` (port 3000)
- Worker: `pnpm worker:labels` (prints queued labels)
- Test: `pnpm test` (vitest)
- Test (single): `pnpm test <file> -t "<name>"`
- Lint: `pnpm lint`

## Architecture

- `src/server.ts` creates the Fastify app, registers routes, and listens on port 3000.
- HTTP handlers live in `src/routes/`. `POST /shipments/:id/label` adds a `print` job to the `labels` queue (`src/jobs/queue.ts`).
- `src/jobs/label-worker.ts` consumes the `labels` queue and does the printing.
- Decisions: see [ADR 1](docs/adr/0001-use-fastify.md) (Fastify over Express) and the rest of `docs/adr/`.

## Where to look

- Domain terms: `docs/GLOSSARY.md`. Read before naming new types or when a term (label, print job, shipment) is unclear.
- Why things are built this way: `docs/adr/`. Read the relevant ADR before changing what it covers (Fastify, BullMQ, async label printing).
- How each feature is wired: `docs/features/`. Read the feature's map before changing or debugging it.

## Gotchas

- Redis must be running before `pnpm dev` or `pnpm worker:labels`: `docker compose up -d redis`. The address comes from `REDIS_URL` (default `redis://localhost:6379`, see `.env.example`), parsed once in `src/jobs/connection.ts` for both the queue and the worker. Only host and port are read from it; a password or db number in the URL is ignored.
- Label printing is slow, so routes enqueue a job and return immediately; never print inline in a route. The worker does the printing.
