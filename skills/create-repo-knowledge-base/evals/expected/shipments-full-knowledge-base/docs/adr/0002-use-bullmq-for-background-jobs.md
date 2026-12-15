# 2. Use BullMQ for background jobs

Status: accepted
Date: 2026-12-07
Source: the user, 2026-12-07 ("we picked BullMQ because we needed retries and delayed jobs and didn't want to run RabbitMQ")

## Context

Label printing is slow and runs outside the HTTP request (see [ADR 3](0003-print-labels-in-a-background-worker.md)), so the service needs a job queue. The team needed retries and delayed jobs, and did not want to operate RabbitMQ. Recorded retroactively: BullMQ was already in use (`package.json`, `src/jobs/queue.ts`, `src/jobs/worker.ts`) when this ADR was written.

## Decision

We use BullMQ for background jobs. The label queue (`labels`) is a BullMQ `Queue` in `src/jobs/queue.ts`, consumed by a BullMQ `Worker` in `src/jobs/worker.ts`.

## Consequences

- Retries and delayed jobs are available from the queue library rather than built by hand.
- No RabbitMQ broker to run.
- The service depends on Redis, which BullMQ uses as its store: `docker compose up -d redis` locally (`docker-compose.yml`). Nothing is queued or printed when Redis is down.
- Retries are not configured yet: `labelQueue.add` in `src/routes/shipments.ts` passes no `attempts` or `backoff` options, and BullMQ's default is a single attempt. Delayed jobs are not used yet either.
- Replacing BullMQ means rewriting `src/jobs/queue.ts`, `src/jobs/worker.ts`, and every producer that calls `labelQueue.add`.
