# Glossary

Domain terms as used in this repository. Code references show where each term lives.

- **Bank export**: The input file `csvl` cleans: a CSV file exported by a bank, delimited with `;` (not `,`) and encoded as UTF-8, usually with a BOM. Opened in `main` (`src/csvl/cli.py`) and parsed by `clean_rows` (`src/csvl/transform.py`). *Also called:* export, input file.
- **Blank row**: A row in which every cell is empty or whitespace-only, including a completely empty line; `clean_rows` drops it and logs `skipping blank row` at debug level (`src/csvl/transform.py`). A row with at least one non-blank cell is kept, even if other cells are empty.
- **Clean**: What `csvl` does to a bank export: strip leading and trailing whitespace from every cell and drop blank rows (`clean_rows` in `src/csvl/transform.py`), then write each row to stdout joined with `,` (`main` in `src/csvl/cli.py`). It does not reorder, rename, validate, or reformat values.
- **Library code**: Any module in `src/csvl/` other than `cli.py`; it must never write to stdout and logs through `logging` instead (see [ADR 2](adr/0002-only-the-cli-writes-to-stdout.md)). *Not to be confused with:* the CLI (`src/csvl/cli.py`), the only module allowed to write to stdout.
- **Transform**: Row-level logic applied to a bank export, such as `clean_rows`; all transforms live in `src/csvl/transform.py`, and new ones go there rather than in `cli.py` (AGENTS.md).
