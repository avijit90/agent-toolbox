# Architecture decisions

| ADR | Status |
|---|---|
| [1. Use Fastify](0001-use-fastify.md) | accepted |
| [2. Use BullMQ for background jobs](0002-use-bullmq-for-background-jobs.md) | accepted |
| [3. Print labels in a background worker](0003-print-labels-in-a-background-worker.md) | accepted |

New ADRs use the template in [0000-template.md](0000-template.md) and take the next number.

## Decisions not yet recorded

Decisions the code shows were made, but whose rationale nobody has written down. Fill in the reason and turn each into an ADR.

- **Redis on localhost:6379, hardcoded**: the connection `{ host: "localhost", port: 6379 }` is repeated in `src/jobs/queue.ts` and `src/jobs/worker.ts`, with no environment variable or config. Rationale unknown (deliberate for now, or a placeholder?).
- **zod as a dependency**: `zod` is listed in `package.json` but not imported anywhere in `src/`. ADR 1 cites Fastify's schema-based validation, yet the label route declares no schema. Whether zod is the intended validation library, and how it relates to Fastify schemas, is unknown.
