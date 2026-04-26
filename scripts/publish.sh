#!/usr/bin/env bash
set -euo pipefail

repository_url="${TWINE_REPOSITORY_URL:-}"

if [[ -z "${repository_url}" ]]; then
  cat >&2 <<'EOF'
TWINE_REPOSITORY_URL is required.
Configure repository URL and token through environment/CI secrets.
EOF
  exit 2
fi

uv build --no-build-isolation
uv run twine check dist/*
uv run twine upload --repository-url "${repository_url}" dist/*
