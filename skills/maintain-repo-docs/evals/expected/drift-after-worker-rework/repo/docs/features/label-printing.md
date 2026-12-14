# Label printing

Prints the shipping label for a shipment asynchronously: the API enqueues a job and returns at once, and a separate worker process does the printing.

## Entry points

- `POST /shipments/:id/label`: `registerShipmentRoutes` in `src/routes/shipments.ts`, registered on the app in `src/server.ts` (port 3000, `pnpm dev`)
- Worker process: `pnpm worker:labels` runs `src/jobs/label-worker.ts`

## Flow

1. The route reads `id` from the path params (cast to `string`; no schema validation).
2. It calls `labelQueue.add("print", { id }, printJobOptions)` on the `labels` queue (`labelQueue` in `src/jobs/queue.ts`), which writes the job to Redis. *Async boundary: from here the work happens in another process.*
3. The route returns `202` with `{ queued: true }` without waiting for the print.
4. The worker (`new Worker("labels", ...)` in `src/jobs/label-worker.ts`) picks up the job from Redis and "prints" the label for `job.data.id`. Today that is `console.log("printing", job.data.id)`; no printer integration exists yet.

## Key files

- `src/routes/shipments.ts`: `registerShipmentRoutes`, the route handler that enqueues
- `src/jobs/queue.ts`: `labelQueue`, the queue definition, and `printJobOptions` (retries)
- `src/jobs/connection.ts`: the Redis connection shared by the queue and the worker, from `REDIS_URL`
- `src/jobs/label-worker.ts`: the BullMQ `Worker` that consumes `labels` and prints
- `src/server.ts`: creates the Fastify app and registers the route
- `docker-compose.yml`: the local Redis service

## Data

- Redis (BullMQ) queue `labels`, job name `print`, payload `{ id: string }` (the shipment id).
- No database: shipments are not looked up or stored.

## Tests

- None yet. `pnpm test` runs vitest, but the repo has no test files.

## Gotchas

- Redis must be running (`docker compose up -d redis`). Its address comes from `REDIS_URL` (default `redis://localhost:6379`) via `src/jobs/connection.ts`; only host and port are read from the URL.
- Nothing prints unless `pnpm worker:labels` is running; jobs wait in Redis until it is.
- The shipment id is not checked: any `:id` is enqueued, including one for a shipment that doesn't exist.
- A failed print job is retried up to 3 attempts in total, with exponential backoff from 1s (`printJobOptions` in `src/jobs/queue.ts`).

## Related

- Glossary: Label, Label queue, Print job, Shipment, Worker
- ADRs: [2. Use BullMQ for background jobs](../adr/0002-use-bullmq-for-background-jobs.md), [3. Print labels in a background worker](../adr/0003-print-labels-in-a-background-worker.md)
