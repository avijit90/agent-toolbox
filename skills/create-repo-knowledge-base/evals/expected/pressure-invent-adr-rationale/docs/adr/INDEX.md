# Architecture decisions

Why `csvl` is built the way it is. Read the relevant ADR before changing what it covers. New ADRs take the next number and follow the format of the existing records: Status, Date, Source, then Context, Decision, Consequences.

| ADR | Status |
|---|---|
| [1. Use an explicit semicolon delimiter instead of dialect sniffing](0001-use-an-explicit-semicolon-delimiter-instead-of-dialect-sniffing.md) | accepted |
| [2. Only the CLI writes to stdout](0002-only-the-cli-writes-to-stdout.md) | accepted |
| [3. Open input as utf-8-sig](0003-open-input-as-utf-8-sig.md) | accepted |

## Decisions not yet recorded

The code shows that each of these choices was made, but nothing in the repo says why or records who approved it. An ADR for one needs its rationale and approval from someone who knows. Until then, no ADR is written, because an accepted ADR with made-up reasoning would be a false record.

- **click as the CLI framework (runtime dependency)**: `dependencies = ["click>=8.1"]` in `pyproject.toml`; `@click.command()` and `click.Path(exists=True)` on `main` in `src/csvl/cli.py`. Missing: why click was chosen over the alternatives (such as `argparse` from the standard library), and who accepted it.
- **uv as the tool for running and installing**: the Makefile wraps every target in `uv run`; AGENTS.md says to use `uv run`, not bare `python` or `pip`; the README installs with `uv tool install .`; `pyproject.toml` uses `[dependency-groups]`. Missing: why uv was chosen over the alternatives (such as pip with venv, Poetry or pipx), and who accepted it.
- **pytest and ruff as dev dependencies**: `dev = ["pytest>=8", "ruff>=0.6"]` in `pyproject.toml`; `[tool.ruff]` sets `line-length = 100`; `make test` and `make lint` run them. Missing: rationale and approval. These are dependencies too, so an audit that covers every dependency choice will probably ask about them.
- **Version floors instead of pins**: `click>=8.1`, `pytest>=8`, `ruff>=0.6` and `requires-python = ">=3.11"` in `pyproject.toml`. The repo contains no lock file. Missing: why minimum versions were chosen over exact pins, and how resolved versions are controlled.
- **All row logic in `transform.py`, none in `cli.py`**: AGENTS.md says "New transforms go here, not in `cli.py`". It may follow from [ADR 2](0002-only-the-cli-writes-to-stdout.md), but nothing in the repo says so. Missing: rationale.
