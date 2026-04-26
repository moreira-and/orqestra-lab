#!/usr/bin/env bash
set -euo pipefail

rm -rf \
  .mypy_cache \
  .pytest_cache \
  .ruff_cache \
  build \
  dist \
  htmlcov \
  coverage.xml

find . \
  -path "./.git" -prune -o \
  -path "./.venv" -prune -o \
  -path "./services" -prune -o \
  -type d -name "__pycache__" -exec rm -rf {} +

find . \
  -path "./.git" -prune -o \
  -path "./.venv" -prune -o \
  -path "./services" -prune -o \
  -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete
