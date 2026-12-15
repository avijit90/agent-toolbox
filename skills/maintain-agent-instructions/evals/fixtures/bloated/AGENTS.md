# AGENTS.md

Welcome! This document is a comprehensive guide to help AI agents work effectively and efficiently in this repository. Please read it carefully before making any changes.

## Overview

This is the orders API. It is a Python project. It uses Python. The code is in `src/`.

## Project Structure

```
.
├── Makefile
├── pyproject.toml
├── schema/
│   └── api.yaml
├── src/
│   └── app/
│       ├── __init__.py
│       ├── generated/
│       │   └── models.py
│       └── main.py
└── tests/
    └── test_main.py
```

## Commands

- `make install` installs dependencies.
- `make test` runs the tests.
- `make lint` runs the linter.
- `make format` formats the code.
- `make codegen` runs code generation.

## Best Practices

- Write clean, readable, maintainable code.
- Always handle errors properly.
- Write tests for your changes.
- Follow PEP 8.
- Use meaningful variable names.
- Keep functions small.

## Available Make Targets

- `make install` installs dependencies.
- `make test` runs the tests.
- `make lint` runs the linter.
- `make format` formats the code.
- `make codegen` runs code generation.

## Generated Code

Files in `src/app/generated/` are generated from `schema/api.yaml`. Never edit them by hand: change the schema, run `make codegen`, and commit the schema and the regenerated files together.

## Releases

Bump the version only in `src/app/__init__.py`. CI reads it to tag the release, and `pyproject.toml` is synced from it by the release job, so editing `pyproject.toml` alone produces an untagged release.

## Additional Tips

- Write clean, readable, maintainable code.
- Always handle errors properly.
- Remember to run the tests.

## Conclusion

Following these guidelines will help ensure high-quality contributions. Happy coding!
