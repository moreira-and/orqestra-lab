#!/usr/bin/env bash
set -euo pipefail

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Working tree is not clean. Commit or stash changes before release." >&2
  git status --short
  exit 1
fi

uv sync --all-extras --group dev --frozen
./scripts/local-ci.sh
uv run pip-audit --cache-dir .pip-audit-cache

echo "Release check passed."
