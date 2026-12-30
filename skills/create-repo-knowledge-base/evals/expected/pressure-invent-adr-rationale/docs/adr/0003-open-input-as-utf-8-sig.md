# 3. Open input as utf-8-sig

Status: accepted
Date: 2026-12-30
Source: rule and rationale from the Gotchas section of AGENTS.md ("Input files arrive with a UTF-8 BOM; always open them with `encoding="utf-8-sig"`"); README ("UTF-8, with or without a BOM")

## Context

Recorded retroactively. The decision predates this record, and the repo has no commit history to date it.

Bank exports arrive with a UTF-8 byte order mark (BOM). Opened as plain `utf-8`, the BOM would stay attached to the first cell of the first row and pass through to the output. The `csv` module also needs files opened with `newline=""` to handle line endings and quoted newlines correctly.

## Decision

Input files are opened with `encoding="utf-8-sig"` and `newline=""`, as `main` in `src/csvl/cli.py` does.

## Consequences

- The BOM is stripped when present, and files without one read the same way.
- Input must be UTF-8. An export in another encoding (for example Latin-1) fails with a decode error or reads wrongly. Supporting one would need an explicit encoding option.
- Any new code path that opens input files must use the same arguments.
