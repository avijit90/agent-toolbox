# Cleaning a bank export

The `csvl` command: reads a `;`-delimited bank export, strips whitespace from every cell, drops blank rows, and writes comma-joined rows to stdout. It is the tool's only feature.

## Entry points

- `csvl <path>`: console script `csvl = "csvl.cli:main"` in `pyproject.toml`, which runs `main` in `src/csvl/cli.py`.
- In-process: `clean_rows` in `src/csvl/transform.py` accepts any iterable of text lines (the test passes a list of strings).

## Flow

1. click validates the single `PATH` argument (`click.Path(exists=True)`). A missing file stops here with a click usage error; no other options exist.
2. `main` opens the file with `newline=""` and `encoding="utf-8-sig"`, which strips a BOM if present ([ADR 3](../adr/0003-open-input-as-utf-8-sig.md)).
3. `main` passes the open file to `clean_rows`, which parses it with `csv.reader(f, delimiter=";")` and no dialect sniffing ([ADR 1](../adr/0001-use-an-explicit-semicolon-delimiter-instead-of-dialect-sniffing.md)).
4. For each parsed row, `clean_rows` skips it if every cell is empty or whitespace-only, logging `skipping blank row` at debug level; otherwise it yields the row with every cell stripped. It is a generator, so rows stream one at a time.
5. `main` writes each yielded row to `sys.stdout` as `",".join(row) + "\n"`. This is the only side effect, and only `cli.py` may produce it ([ADR 2](../adr/0002-only-the-cli-writes-to-stdout.md)).

## Key files

- `src/csvl/cli.py`: `main`, argument handling, file opening, writing to stdout
- `src/csvl/transform.py`: `clean_rows`, parsing, stripping, blank-row filtering; `log` logger
- `pyproject.toml`: `[project.scripts]` maps `csvl` to `csvl.cli:main`

## Data

- Input: one bank export file, read-only.
- Output: stdout only; nothing is written to disk.

## Tests

- `tests/test_cli.py`: `test_blank_rows_are_dropped` calls `clean_rows` directly with a list of lines. Despite the file name, nothing tests `main`: BOM handling, the missing-file error, and the stdout format are untested.

## Gotchas

- Output is joined with `,` with no CSV quoting or escaping. A cell that contains `,`, `"`, or a newline (legal inside a quoted field of the input) produces malformed output. Whether this is deliberate is not recorded.
- The header row, if the export has one, is cleaned like any other row; nothing treats it specially.
- Rows are not checked for a consistent column count.
- `cli.py` does not configure logging, so the blank-row debug messages are not shown.

## Related

- Glossary: Bank export, Blank row, Clean, Library code, Transform
- ADRs: [1](../adr/0001-use-an-explicit-semicolon-delimiter-instead-of-dialect-sniffing.md), [2](../adr/0002-only-the-cli-writes-to-stdout.md), [3](../adr/0003-open-input-as-utf-8-sig.md)
