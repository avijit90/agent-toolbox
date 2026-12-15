# AGENTS.md

`csvl` is a small Python CLI (click) that cleans bank CSV exports and writes the result to stdout.

## Commands

The Makefile wraps everything in `uv run`; use `uv run`, not bare `python` or `pip`.

- Test (all): `make test` (runs `uv run pytest`; `testpaths` is `tests/`)
- Test (single): `uv run pytest tests/test_cli.py::test_blank_rows_are_dropped` or `uv run pytest -k <name>`
- Lint: `make lint` (`uv run ruff check .`)
- Format: `make fmt` (`uv run ruff format .`)

## Architecture

- Entry point: the `csvl` console script maps to `csvl.cli:main` (`src/csvl/cli.py`). It opens the input file, passes it to `clean_rows`, and writes each row to stdout joined with `,`.
- `src/csvl/transform.py` holds all row logic: `clean_rows` reads `;`-delimited input, strips every cell, and drops blank rows. New transforms go here, not in `cli.py`.
- `cli.py` is the only module allowed to write to stdout (see Gotchas).

## Gotchas

- CSV dialect sniffing is disabled on purpose: the bank exports use `;` and `csv.Sniffer` guesses `,`. Keep the explicit `delimiter=";"` in `transform.py`.
- Never print to stdout from library code (anything outside `cli.py`): the CLI's stdout is piped into other tools, so stray output corrupts the data. Use `logging` (`transform.py` uses `log = logging.getLogger(__name__)`).
- Input files arrive with a UTF-8 BOM; always open them with `encoding="utf-8-sig"` (and `newline=""` for the `csv` module), as `cli.py` does.

## Where to look

- Domain terms: `docs/GLOSSARY.md`. Read before naming new types or when a term is unclear.
- Why things are built this way: `docs/adr/`. Read the relevant ADR before changing what it covers.
- How each feature is wired: `docs/features/`. Read the feature's map before changing or debugging it.
