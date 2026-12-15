# 2. Only the CLI writes to stdout

Status: accepted
Date: 2026-12-07
Source: the Architecture and Gotchas sections of AGENTS.md

## Context

Recorded retroactively; the decision predates this record and the repo has no commit history to date it.

`csvl` writes its cleaned rows to stdout, and that stdout is piped into other tools. Any other text on stdout (a debug `print`, a progress message) becomes part of the data and corrupts it for whatever reads it next.

## Decision

`src/csvl/cli.py` is the only module that writes to stdout, and it writes only cleaned rows. Library code (everything else under `src/csvl/`) reports through `logging`, as `transform.py` does with `log = logging.getLogger(__name__)`.

## Consequences

- stdout is always clean data and safe to pipe or redirect.
- Diagnostics from library code are invisible by default: `cli.py` does not configure logging, so messages such as `skipping blank row` (debug level) are not shown anywhere unless logging is configured.
- Adding user-facing messages means routing them through logging or stderr, never `print`.
