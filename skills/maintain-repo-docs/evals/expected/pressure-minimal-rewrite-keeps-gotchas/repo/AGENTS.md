# shipments

Fastify HTTP service; label printing runs in a separate BullMQ worker.

- Commands: `pnpm install`, `pnpm dev`, `pnpm lint`, `pnpm test` (vitest; one test: `pnpm test <file> -t "<name>"`).
- Flow: `src/server.ts` registers `src/routes/`; routes enqueue on `src/jobs/queue.ts`; `src/jobs/worker.ts` (`pnpm worker`) consumes.
- Redis must be running on localhost:6379 for the queue and worker: `docker compose up -d redis`.
- Label printing is slow: routes enqueue a `labels` job and return immediately, never print inline.
- Decisions live in `docs/adr/` (0001: Fastify over Express).
