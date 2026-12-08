# 3. Print labels in a background worker

Status: accepted
Date: 2026-12-07
Source: comment in `src/routes/shipments.ts` ("Label printing is slow; never do it inline. Enqueue and return 202."); AGENTS.md, Gotchas

## Context

Label printing is slow. Doing it inside the HTTP request would hold the request open for the whole print. Recorded retroactively from the code comment and AGENTS.md; the decision predates this ADR.

## Decision

Routes never print labels inline. `POST /shipments/:id/label` adds a `print` job to the `labels` queue and returns at once; the worker process (`src/jobs/label-worker.ts`) does the printing.

## Consequences

- The label request returns quickly regardless of how long printing takes.
- The response only means "queued", not "printed". The caller gets no print result or failure, and there is no endpoint to check a job's status.
- Printing needs a second process: nothing prints unless `pnpm worker:labels` is running.
- Depends on the job queue chosen in [ADR 2](0002-use-bullmq-for-background-jobs.md).
