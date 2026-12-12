@AGENTS.md

## Extra notes

- Redis must be running for the label queue: `docker compose up -d redis`.
- Label printing is slow, so routes enqueue a job and return immediately; the worker (`pnpm worker`) does the printing.
