# Architecture decisions

Why `csvl` is built the way it is. Read the relevant ADR before changing what it covers. New ADRs use the next number and the format in the existing records (Status, Date, Source, then Context, Decision, Consequences).

| ADR | Status |
|---|---|
| [1. Use an explicit semicolon delimiter instead of dialect sniffing](0001-use-an-explicit-semicolon-delimiter-instead-of-dialect-sniffing.md) | accepted |
| [2. Only the CLI writes to stdout](0002-only-the-cli-writes-to-stdout.md) | accepted |
| [3. Open input as utf-8-sig](0003-open-input-as-utf-8-sig.md) | accepted |

## Decisions not yet recorded

These decisions clearly exist in the code, but nothing in the repo says why they were made. Each needs its rationale from someone who knows before it becomes an ADR.

- **click as the CLI framework**: `dependencies = ["click>=8.1"]` in `pyproject.toml`; `@click.command()` on `main` in `src/csvl/cli.py`. Rationale unknown.
- **uv for running and installing**: the Makefile wraps every command in `uv run`, AGENTS.md says to use `uv run` and not bare `python` or `pip`, and the README installs with `uv tool install .`. Rationale unknown.
- **All row logic in `transform.py`, none in `cli.py`**: AGENTS.md says "New transforms go here, not in `cli.py`". It may follow from [ADR 2](0002-only-the-cli-writes-to-stdout.md), but no source says so. Rationale unknown.
