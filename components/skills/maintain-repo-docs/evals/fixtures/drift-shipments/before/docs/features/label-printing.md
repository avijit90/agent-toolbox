# Label printing

Prints the shipping label for a shipment asynchronously: the API enqueues a job and returns at once, and a separate worker process does the printing.

## Entry points

- `POST /shipments/:id/label`: `registerShipmentRoutes` in `src/routes/shipments.ts`, registered on the app in `src/server.ts` (port 3000, `pnpm dev`)
- Worker process: `pnpm worker` runs `src/jobs/worker.ts`

## Flow

1. The route reads `id` from the path params (cast to `string`; no schema validation).
2. It calls `labelQueue.add("print", { id })` on the `labels` queue (`labelQueue` in `src/jobs/queue.ts`), which writes the job to Redis. *Async boundary: from here the work happens in another process.*
3. The route returns `{ queued: true }` without waiting for the print.
4. The worker (`new Worker("labels", ...)` in `src/jobs/worker.ts`) picks up the job from Redis and "prints" the label for `job.data.id`. Today that is `console.log("printing", job.data.id)`; no printer integration exists yet.

## Key files

- `src/routes/shipments.ts`: `registerShipmentRoutes`, the route handler that enqueues
- `src/jobs/queue.ts`: `labelQueue`, the queue definition and Redis connection
- `src/jobs/worker.ts`: the BullMQ `Worker` that consumes `labels` and prints
- `src/server.ts`: creates the Fastify app and registers the route
- `docker-compose.yml`: the local Redis service

## Data

- Redis (BullMQ) queue `labels`, job name `print`, payload `{ id: string }` (the shipment id).
- No database: shipments are not looked up or stored.

## Tests

- None yet. `pnpm test` runs vitest, but the repo has no test files.

## Gotchas

- Redis must be running on `localhost:6379` (`docker compose up -d redis`); host and port are hardcoded in both `src/jobs/queue.ts` and `src/jobs/worker.ts`, so change both together.
- Nothing prints unless `pnpm worker` is running; jobs wait in Redis until it is.
- The comment in the route says "return 202", but the handler sets no status code, so Fastify responds 200 with `{ queued: true }`. Decide which is intended before relying on the status.
- The shipment id is not checked: any `:id` is enqueued, including one for a shipment that doesn't exist.
- No retries are configured (`labelQueue.add` passes no `attempts`), so a failed print job is not retried.

## Related

- Glossary: Label, Label queue, Print job, Shipment, Worker
- ADRs: [2. Use BullMQ for background jobs](../adr/0002-use-bullmq-for-background-jobs.md), [3. Print labels in a background worker](../adr/0003-print-labels-in-a-background-worker.md)
