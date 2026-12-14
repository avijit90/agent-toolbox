# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- Run tests: `python -m pytest`
- Lint: `make lint`

## Architecture

- `cli.py` parses arguments; `core.py` does the row transforms.

## Gotchas

- CSV dialect sniffing is disabled on purpose: the bank exports use `;` and the sniffer guesses `,`.
- Never print to stdout from library code (anything outside `cli.py`); the CLI's stdout is piped into other tools. Use `logging`.
- Files arrive with a UTF-8 BOM; always open them with `encoding="utf-8-sig"`.
