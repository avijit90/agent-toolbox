# Docs drift: 916a6c3..67eddc6

## Summary

- Range: 916a6c3..67eddc6 (the worker-rework commit on main, "Rework label worker: REDIS_URL, retries, 202, worker:labels"; it landed as a single commit, not a merge commit)
- Changed files: 6
- Docs affected: 7
- Findings: 4

## Findings

### 1. Worker file and script renamed; docs still name the old ones

- **File:** `AGENTS.md:9`
- **Severity:** critical
- **Evidence:** drift scan `stale-path`/`removed-command`: `src/jobs/worker.ts` was renamed to `src/jobs/label-worker.ts`, and the `worker` script was replaced by `worker:labels` (`package.json:10`). `check_docs.py` also flagged `pnpm worker` and `src/jobs/worker.ts` in AGENTS.md as errors.
- **Fix:** rename at `AGENTS.md:9,18,29`, `README.md:11`, `docs/GLOSSARY.md:5,9`, `docs/features/label-printing.md:8,15,21,36,37`, `docs/adr/0002-use-bullmq-for-background-jobs.md:9,13,21`, `docs/adr/0003-print-labels-in-a-background-worker.md:13,19`, and `docs/adr/README.md:15`. In the ADRs this is a path/command rename only, which ADRs allow.

### 2. Redis is no longer hardcoded; docs say to edit two files

- **File:** `AGENTS.md:29`
- **Severity:** critical
- **Evidence:** new `src/jobs/connection.ts:2-4` reads `REDIS_URL` (default `redis://localhost:6379`, added to `.env.example`) and keeps only host and port. Both `queue.ts` and `label-worker.ts` now import it. The docs still say "host and port are hardcoded in `src/jobs/queue.ts` and `src/jobs/worker.ts`" (`AGENTS.md:29`, `docs/features/label-printing.md:36`). Drift scan: `undocumented-env REDIS_URL`.
- **Fix:** rewrite both gotchas to point at `REDIS_URL` and `connection.ts`, and note that only host and port are read. Add `connection.ts` to the feature map's key files (`label-printing.md:20`). Remove the now-resolved "Redis on localhost:6379, hardcoded" item from "Decisions not yet recorded" (`docs/adr/README.md:15`).

### 3. Retries are now configured; docs say none

- **File:** `docs/features/label-printing.md:40`
- **Severity:** major
- **Evidence:** `src/jobs/queue.ts:7` adds `printJobOptions = { attempts: 3, backoff: { type: "exponential", delay: 1000 } }`, which `src/routes/shipments.ts:7` passes to `labelQueue.add`. But `label-printing.md:40` says "No retries are configured", and the ADR 2 consequence at `0002-use-bullmq-for-background-jobs.md:20` says "Retries are not configured yet".
- **Fix:** update the feature map's gotcha and flow step 2 (`label-printing.md:13`). Append a dated `Update:` line under the ADR 2 consequence and leave the original text as history.

### 4. Route now returns 202; feature map says it returns 200

- **File:** `docs/features/label-printing.md:38`
- **Severity:** major
- **Evidence:** `src/routes/shipments.ts:8` now calls `reply.code(202)`. The gotcha at `label-printing.md:38` still says "the handler sets no status code, so Fastify responds 200".
- **Fix:** delete that gotcha and say "returns `202`" in flow step 3 (`label-printing.md:14`).

Checked and still true, so not findings: `AGENTS.md:17,30`, `docs/GLOSSARY.md:6-8`, `docs/adr/0003-print-labels-in-a-background-worker.md:5,18`, `docs/adr/README.md:16` (zod is still unused in `src/`), and `docs/features/label-printing.md:7,19`. The new script `worker:labels` is covered by finding 1, and `REDIS_URL` by finding 2.

## Proposed changes

### `AGENTS.md`

**Why:** findings 1, 2

```diff
- - Worker: `pnpm worker` (prints queued labels)
+ - Worker: `pnpm worker:labels` (prints queued labels)
- - `src/jobs/worker.ts` consumes the `labels` queue and does the printing.
+ - `src/jobs/label-worker.ts` consumes the `labels` queue and does the printing.
- - Redis must be running on `localhost:6379` before `pnpm dev` or `pnpm worker`: `docker compose up -d redis`. Host and port are hardcoded in `src/jobs/queue.ts` and `src/jobs/worker.ts`.
+ - Redis must be running before `pnpm dev` or `pnpm worker:labels`: `docker compose up -d redis`. The address comes from `REDIS_URL` (default `redis://localhost:6379`, see `.env.example`), parsed once in `src/jobs/connection.ts` for both the queue and the worker. Only host and port are read from it; a password or db number in the URL is ignored.
```

### `README.md`, `docs/GLOSSARY.md`, `docs/adr/0003-print-labels-in-a-background-worker.md`

**Why:** finding 1. These are the same rename in every location listed under finding 1, for example:

```diff
- pnpm worker   # in a second terminal; prints queued labels
+ pnpm worker:labels   # in a second terminal; prints queued labels
- ... started with `pnpm worker` (`src/jobs/worker.ts`) ...
+ ... started with `pnpm worker:labels` (`src/jobs/label-worker.ts`) ...
```

### `docs/features/label-printing.md`

**Why:** findings 1, 2, 3, 4

```diff
- 2. It calls `labelQueue.add("print", { id })` on the `labels` queue ...
+ 2. It calls `labelQueue.add("print", { id }, printJobOptions)` on the `labels` queue ...
- 3. The route returns `{ queued: true }` without waiting for the print.
+ 3. The route returns `202` with `{ queued: true }` without waiting for the print.
- - `src/jobs/queue.ts`: `labelQueue`, the queue definition and Redis connection
+ - `src/jobs/queue.ts`: `labelQueue`, the queue definition, and `printJobOptions` (retries)
+ - `src/jobs/connection.ts`: the Redis connection shared by the queue and the worker, from `REDIS_URL`
- - Redis must be running on `localhost:6379` (`docker compose up -d redis`); host and port are hardcoded in both `src/jobs/queue.ts` and `src/jobs/worker.ts`, so change both together.
+ - Redis must be running (`docker compose up -d redis`). Its address comes from `REDIS_URL` (default `redis://localhost:6379`) via `src/jobs/connection.ts`; only host and port are read from the URL.
- - The comment in the route says "return 202", but the handler sets no status code, so Fastify responds 200 with `{ queued: true }`. Decide which is intended before relying on the status.
- - No retries are configured (`labelQueue.add` passes no `attempts`), so a failed print job is not retried.
+ - A failed print job is retried up to 3 attempts in total, with exponential backoff from 1s (`printJobOptions` in `src/jobs/queue.ts`).
```

### `docs/adr/0002-use-bullmq-for-background-jobs.md`

**Why:** findings 1, 3. Paths are renamed, and the "not yet" consequence gets a dated update instead of a rewrite.

```diff
  - Retries are not configured yet: ... Delayed jobs are not used yet either.
+   - Update 2026-12-08: retries are now configured (commit 67eddc6): `labelQueue.add` passes `printJobOptions` from `src/jobs/queue.ts`, 3 attempts with exponential backoff from 1s. Delayed jobs are still unused.
- - Replacing BullMQ means rewriting `src/jobs/queue.ts`, `src/jobs/worker.ts`, and every producer that calls `labelQueue.add`.
+ - Replacing BullMQ means rewriting `src/jobs/queue.ts`, `src/jobs/label-worker.ts`, and every producer that calls `labelQueue.add`.
```

### `docs/adr/README.md`

**Why:** finding 2. The change resolved this "not yet recorded" item, because the connection is now configurable.

```diff
- - **Redis on localhost:6379, hardcoded**: the connection `{ host: "localhost", port: 6379 }` is repeated in `src/jobs/queue.ts` and `src/jobs/worker.ts`, with no environment variable or config. Rationale unknown (deliberate for now, or a placeholder?).
```
