# notifier

## Purpose

Receives notification requests from upstream services and dispatches them to the appropriate channel (email/SMS/push). Owns the dispatch retry policy.

## Features

- POST /notify — accept a notification payload and route to channel
- Subscribes to user-preference-changed events to update routing rules
- Exposes /healthz and /metrics for probes

## Architecture

Express HTTP server, src/server.ts. No DB in v1; routing rules in memory.

## Commands

```bash
npm install
npm test
npm run build
npm start
```

## Gotchas

- Retry policy is exponential; do not stack policies in the routing rule
- Adjacent: user-preferences-service owns the rules; we read-only

## Conventions

- Rule 1: Structured logs only (JSON). No `print`, no `console.log` in committed code.
- Rule 2: Log levels: ERROR for actionable failures, WARN for degraded paths, INFO for state transitions, DEBUG for diagnostic detail. No INFO in hot loops.
- Rule 3: Every log line must carry a correlation ID. Generate at the edge if absent; propagate via headers.
- Rule 4: Never log secrets, tokens, PII. Use the shared redaction helper.
- Rule 5: Throw typed errors at boundaries; convert to wire format at the edge (HTTP/queue).
- Rule 6: Don't catch-and-swallow. If you catch, either re-throw or convert with reason.
- Rule 7: Retries: only at the edge, only with backoff, only when the operation is idempotent.
- Rule 9: Files: kebab-case for everything (`order-service.ts`, not `OrderService.ts`).
- Rule 10: Functions/methods: verb-first (`processOrder`, not `orderProcessor`).
- Rule 13: Tests live next to source: `foo.ts` → `foo.test.ts`.
- Rule 14: No mocking the database — use a real test instance (in-memory or docker).
- Rule 15: Test names are full sentences: `it("rejects a duplicate order with a 409", ...)`.
- Rule 17: REST: nouns in URLs, verbs in methods. `/orders` + POST, not `/createOrder`.
- Rule 18: All responses are JSON. Error responses include `{ "error": { "code", "message" } }`.
- Rule 21: Config from env vars only. No config files committed.
- Rule 22: Required env vars fail-fast at startup with a clear message naming each missing var.

## Reference

See `docs/` for:
- _No `docs/` directory yet; add one when documentation exists._
