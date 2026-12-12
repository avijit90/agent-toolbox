# 1. Use an explicit semicolon delimiter instead of dialect sniffing

Status: accepted
Date: 2026-12-07
Source: comment in `src/csvl/transform.py` (`clean_rows`) and the Gotchas section of AGENTS.md

## Context

Recorded retroactively; the decision predates this record and the repo has no commit history to date it.

Bank exports use `;` as the field delimiter. Python's `csv.Sniffer` can detect a file's dialect automatically, but on these exports it guesses `,`, so rows would be split on the wrong character.

## Decision

`clean_rows` reads input with `csv.reader(f, delimiter=";")` and does not use `csv.Sniffer`.

## Consequences

- Bank exports parse correctly every time, with no dependence on heuristics.
- `csvl` only handles `;`-delimited input. A `,`- or tab-delimited file is read as one field per line (or split wrongly), with no error.
- Supporting another delimiter means adding it explicitly (for example as an option), not turning sniffing back on.
