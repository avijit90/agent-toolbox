# csvl

Clean bank CSV exports from the command line.

`csvl` reads a `;`-delimited bank export (UTF-8, with or without a BOM), trims whitespace from every cell, drops blank rows, and writes comma-separated rows to stdout.

## Install

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv tool install .
```

## Usage

```bash
csvl export.csv > clean.csv
```

## Development

Commands, architecture, and conventions for contributors (and coding agents) are in [AGENTS.md](AGENTS.md). In short: `make test` and `make lint`.
