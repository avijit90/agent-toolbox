.PHONY: install test lint format codegen

install:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .

# Regenerates src/app/generated/ from schema/api.yaml. Commit both.
codegen:
	uv run datamodel-codegen --input schema/api.yaml --output src/app/generated/models.py
