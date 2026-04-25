#!/usr/bin/env bash
set -euo pipefail

echo "Initializing git submodules..."
git submodule sync --recursive
git submodule update --init --recursive

echo "Submodules initialized."
git submodule status --recursive
