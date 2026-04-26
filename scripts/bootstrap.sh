#!/usr/bin/env bash
set -euo pipefail

if ! command -v uv >/dev/null 2>&1; then
  cat >&2 <<'EOF'
uv is required but was not found.

Install uv first:
  macOS/Linux: curl -LsSf https://astral.sh/uv/install.sh | sh
  Windows:     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

Then run:
  make install
EOF
  exit 127
fi

echo "Syncing Python environment..."
uv sync --all-extras --group dev

echo "Installing pre-commit hooks..."
uv run pre-commit install
uv run pre-commit install --hook-type commit-msg

echo "Initializing git submodules..."
git submodule sync --recursive
git submodule update --init --recursive

echo "Environment ready."
