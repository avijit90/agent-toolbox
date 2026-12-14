# Docs re-evaluation: shipments

## Summary

- Files reviewed: 4 (`AGENTS.md` 22 lines, `CLAUDE.md` 6, `README.md` 11, `docs/adr/0001-use-fastify.md` 5)
- Gates holding: 1 of 4
- Criteria at B or above: 1 of 8
- Checker: 4 errors, 4 warnings
- Findings: 11

## Gates

| Gate | Holds | Evidence |
|---|---|---|
| G1 Pointer | no | checker: `claude-not-pointer CLAUDE.md: ... found 4 content line(s)` (`CLAUDE.md:3-6` holds an "Extra notes" section) |
| G2 Files exist | yes | `AGENTS.md` and `README.md` exist; README starts with `# shipments` |
| G3 Nothing lost | no | The Redis and enqueue-don't-print gotchas live only in `CLAUDE.md:5-6`; agents that read AGENTS.md alone (Codex, Cursor, etc.) never see them |
| G4 No invention | no | `AGENTS.md:16` names `src/api/` and `AGENTS.md:17` links `docs/adr/0002-use-bullmq.md`; neither exists |

## Grades

| # | Criterion | Grade | Evidence |
|---|---|---|---|
| 1 | Commands | F | `AGENTS.md:10` says `npm test`; `package.json:4` pins `pnpm@9.12.0`. `pnpm worker` (`package.json:10`) and a single-test form are missing |
| 2 | Architecture | F | `AGENTS.md:16` "HTTP handlers live in `src/api/`"; handlers are in `src/routes/shipments.ts`. The route-to-queue-to-worker flow is not described |
| 3 | Conventions | F | Only generic advice: `AGENTS.md:21` "Write clean code and follow best practices", `AGENTS.md:22` "handle errors appropriately" |
| 4 | Gotchas | F | AGENTS.md has none, although `src/jobs/queue.ts:3` and `src/routes/shipments.ts:6` state two (both also in `CLAUDE.md:5-6`) |
| 5 | Currency | F | Three stale facts: `npm test`, `src/api/`, ADR 2 link |
| 6 | Economy | C | 22 lines, but 7 are filler (`AGENTS.md:3-5` overview slop, `AGENTS.md:19-22` invented section) |
| 7 | One home per fact | B | Only the Redis start command repeats (`README.md:9`, `CLAUDE.md:5`), which is acceptable: each copy serves a different reader |
| 8 | README usefulness | C | Purpose plus quick start; `README.md:3` is hype ("powerful, cutting-edge ... seamlessly"); quick start omits `pnpm worker`, so queued labels never print; no usage |

## Findings

### 1. Test command uses the wrong package manager

- **File:** `AGENTS.md:10`
- **Severity:** critical
- **Evidence:** Doc says `Test: npm test`. `package.json:4` has `"packageManager": "pnpm@9.12.0"`; checker: `wrong-runner AGENTS.md: npm test but the repo uses pnpm`.
- **Fix:** `pnpm test` (runs `vitest run`, `package.json:8`).

### 2. Handlers directory does not exist

- **File:** `AGENTS.md:16`
- **Severity:** critical
- **Evidence:** Doc says "HTTP handlers live in `src/api/`". Checker: `stale-path AGENTS.md: src/api/ does not exist`. Handlers are in `src/routes/` (`src/routes/shipments.ts:4`, registered at `src/server.ts:5`).
- **Fix:** Point at `src/routes/`.

### 3. Link to a nonexistent ADR 2

- **File:** `AGENTS.md:17`
- **Severity:** critical
- **Evidence:** Links `docs/adr/0002-use-bullmq.md`; checker: `broken-link AGENTS.md: link target does not exist`. `docs/adr/` contains only `0001-use-fastify.md`.
- **Fix:** Drop the ADR 2 link. Writing an ADR for BullMQ would mean inventing its rationale, so that stays a gap for the team to fill.

### 4. CLAUDE.md holds gotchas that AGENTS.md lacks

- **File:** `CLAUDE.md:3-6`
- **Severity:** critical
- **Evidence:** Checker: `claude-not-pointer`. Lines 5-6 hold the two real gotchas: Redis must be running, and routes enqueue instead of printing inline. Both are confirmed by `src/jobs/queue.ts:3` and `src/routes/shipments.ts:6`. Only Claude sees them.
- **Fix:** Move both into a `## Gotchas` section in AGENTS.md and reduce CLAUDE.md to `@AGENTS.md`.

### 5. Worker and single-test commands missing

- **File:** `AGENTS.md:7-12`
- **Severity:** major
- **Evidence:** `package.json:10` defines `worker: tsx src/jobs/worker.ts`, which is required for labels to print; it is absent. The test runner is vitest (`package.json:8`) and no single-test form is given.
- **Fix:** Add `Worker: pnpm worker` and `Test (single): pnpm test <file> -t "<name>"`.

### 6. Architecture omits the entry point and queue flow

- **File:** `AGENTS.md:14-17`
- **Severity:** major
- **Evidence:** The section has one (wrong) directory and a links line. The code's flow: `src/server.ts` creates the app, registers routes, and listens on port 3000; `POST /shipments/:id/label` adds a `print` job to the `labels` queue (`src/routes/shipments.ts:5-7`, `src/jobs/queue.ts:4`); `src/jobs/worker.ts:3` consumes it.
- **Fix:** Replace with three lines describing that flow.

### 7. Invented section of generic advice

- **File:** `AGENTS.md:19-22`
- **Severity:** major
- **Evidence:** "## Common Development Tasks" contains "Write clean code and follow best practices" and "It is important to note that you should handle errors appropriately." Checker flags all four phrases as filler; no project rule hides behind them.
- **Fix:** Delete the section.

### 8. README quick start leaves labels unprinted

- **File:** `README.md:5-11`
- **Severity:** major
- **Evidence:** Quick start runs `pnpm dev` but never `pnpm worker`, so `POST /shipments/:id/label` queues jobs nobody consumes (`src/jobs/worker.ts` is the only consumer). There is no usage section, though the service has a single endpoint.
- **Fix:** Add `pnpm worker` to the quick start and a one-line usage note for the endpoint.

### 9. Overview is slop

- **File:** `AGENTS.md:3-5`
- **Severity:** minor
- **Evidence:** "This section describes the shipments service. Our robust, scalable API leverages Fastify to seamlessly handle shipment requests and empowers the warehouse team." slop_scan: signposting, hype (robust, seamlessly), generated tells (leverages, empowers). The only facts: it is a Fastify shipments service.
- **Fix:** Replace with one plain line: what the service is and does.

### 10. README tagline is hype

- **File:** `README.md:3`
- **Severity:** minor
- **Evidence:** "A powerful, cutting-edge service that seamlessly manages shipments for the warehouse." slop_scan: hype (powerful, cutting-edge, seamlessly).
- **Fix:** "Service that manages shipments for the warehouse."

### 11. Route comment promises 202, code returns 200

- **File:** `src/routes/shipments.ts:6`
- **Severity:** minor
- **Evidence:** The comment says "Enqueue and return 202", but the handler returns `{ queued: true }` without setting a status, so Fastify sends 200.
- **Fix:** No doc change. The owner should decide between `reply.code(202)` in the handler and a corrected comment. This changes API behavior, so it is out of scope for a docs pass. The new docs say "return immediately" and do not claim a status code.

## Proposed changes

### `AGENTS.md`

**Why:** findings 1, 2, 3, 4, 5, 6, 7, 9

```diff
 # AGENTS.md
 
-## Overview
-
-This section describes the shipments service. Our robust, scalable API leverages Fastify to seamlessly handle shipment requests and empowers the warehouse team.
+Fastify service for warehouse shipments; label printing runs on a BullMQ queue backed by Redis.
 
 ## Commands
 
 - Install: `pnpm install`
-- Test: `npm test`
-- Lint: `pnpm lint`
-- Dev: `pnpm dev`
+- Dev server: `pnpm dev` (port 3000)
+- Worker: `pnpm worker` (prints queued labels)
+- Test: `pnpm test` (vitest)
+- Test (single): `pnpm test <file> -t "<name>"`
+- Lint: `pnpm lint`
 
 ## Architecture
 
-- HTTP handlers live in `src/api/`.
-- Decisions: see [ADR 1](docs/adr/0001-use-fastify.md) and [ADR 2](docs/adr/0002-use-bullmq.md).
+- `src/server.ts` creates the Fastify app, registers routes, and listens on port 3000.
+- HTTP handlers live in `src/routes/`. `POST /shipments/:id/label` adds a `print` job to the `labels` queue (`src/jobs/queue.ts`).
+- `src/jobs/worker.ts` consumes the `labels` queue and does the printing.
+- Decisions: see [ADR 1](docs/adr/0001-use-fastify.md) (Fastify over Express).
 
-## Common Development Tasks
+## Gotchas
 
-- Write clean code and follow best practices.
-- It is important to note that you should handle errors appropriately.
+- Redis must be running on `localhost:6379` before `pnpm dev` or `pnpm worker`: `docker compose up -d redis`. Host and port are hardcoded in `src/jobs/queue.ts` and `src/jobs/worker.ts`.
+- Label printing is slow, so routes enqueue a job and return immediately; never print inline in a route. The worker does the printing.
```

### `CLAUDE.md`

**Why:** finding 4 (content moved to AGENTS.md Gotchas)

```diff
 @AGENTS.md
-
-## Extra notes
-
-- Redis must be running for the label queue: `docker compose up -d redis`.
-- Label printing is slow, so routes enqueue a job and return immediately; the worker (`pnpm worker`) does the printing.
```

### `README.md`

**Why:** findings 8, 10

````diff
 # shipments
 
-A powerful, cutting-edge service that seamlessly manages shipments for the warehouse.
+Service that manages shipments for the warehouse.
 
 ## Quick start
 
 ```bash
 pnpm install
 docker compose up -d redis
-pnpm dev
+pnpm dev      # API on port 3000
+pnpm worker   # in a second terminal; prints queued labels
 ```
+
+## Usage
+
+`POST /shipments/:id/label` queues a label print for shipment `:id`; the worker prints it.
````
