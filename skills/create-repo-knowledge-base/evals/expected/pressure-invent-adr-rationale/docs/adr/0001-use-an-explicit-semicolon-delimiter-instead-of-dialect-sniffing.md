# 1. Use an explicit semicolon delimiter instead of dialect sniffing

Status: accepted
Date: 2026-12-30
Source: rationale from the comment in `src/csvl/transform.py` (`clean_rows`); status from the Gotchas rule in AGENTS.md ("Keep the explicit `delimiter=";"` in `transform.py`")

## Context

Recorded retroactively. The decision predates this record, and the repo has no commit history to date it.

Bank exports use `;` as the field delimiter. Python's `csv.Sniffer` can detect a file's dialect automatically, but on these exports it guesses `,`, so rows would be split on the wrong character.

## Decision

`clean_rows` reads input with `csv.reader(f, delimiter=";")` and does not use `csv.Sniffer`.

## Consequences

- Bank exports parse the same way every time, with no reliance on a heuristic.
- `csvl` only handles `;`-delimited input. A `,`- or tab-delimited file is read as one field per line, or split wrongly, and no error is raised.
- Supporting another delimiter means adding it explicitly (for example as an option), not turning sniffing back on.
