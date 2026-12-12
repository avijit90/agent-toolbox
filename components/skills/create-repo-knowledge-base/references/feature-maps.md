# Writing feature maps

A feature map tells an agent where a feature lives and how it works end to end, so it can change or debug the feature without rediscovering the wiring. It is a map, not a tutorial: short, concrete, and checkable.

## Choosing features

A feature is something a user or another system invokes: a group of routes, a CLI command, a background job, a pipeline stage, a scheduled task. Map a feature when it spans several files or has a non-obvious flow. Skip one-file features whose entry point says everything.

Name the file after the feature in the project's language: `docs/features/label-printing.md`, not `docs/features/jobs.md`.

## Tracing

Read the code; don't infer the flow from file names. Start at the entry point (route registration, CLI command, job consumer) and follow the calls to every side effect (database writes, queue messages, files, external calls, stdout). Note where the flow crosses a process or async boundary.

## Format

```markdown
# Label printing

Prints a shipping label for a shipment, asynchronously, so the HTTP request returns at once.

## Entry points

- `POST /shipments/:id/label`: `registerShipmentRoutes` in `src/routes/shipments.ts`
- Worker process: `pnpm worker` runs `src/jobs/worker.ts`

## Flow

1. The route reads `id` from the path and adds a `print` job to the `labels` queue (`labelQueue` in `src/jobs/queue.ts`).
2. It returns `{ queued: true }` without waiting.
3. The worker consumes `labels` jobs and prints the label for `job.data.id`.

## Key files

- `src/routes/shipments.ts`: route handler, enqueues
- `src/jobs/queue.ts`: queue definition and Redis connection
- `src/jobs/worker.ts`: consumer that prints

## Data

- Redis queue `labels`, job name `print`, payload `{ id }`.

## Tests

- None yet.

## Gotchas

- Needs Redis on localhost:6379; nothing prints unless the worker is running.

## Related

- Glossary: Label, Shipment
- ADRs: [2. Use BullMQ for label printing](../adr/0002-use-bullmq-for-label-printing.md)
```

Rules:

- Required sections: **Entry points**, **Flow**, **Key files**, **Tests**. Add **Data**, **Gotchas**, **Related** when they have content.
- Every backticked path exists. Reference symbols by name so a reader can search for them.
- "Tests: None yet." is a valid, useful answer; don't omit the section.
- Keep each map under about 80 lines. If a feature needs more, it is probably two features.
- `docs/features/README.md` lists every map with a one-line summary.
