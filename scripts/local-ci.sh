#!/usr/bin/env bash
set -euo pipefail

uv sync --all-extras --group dev --frozen
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov=etlkit --cov-report=term-missing --cov-report=xml
uv build --no-build-isolation
uv run twine check dist/*
