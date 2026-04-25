#!/usr/bin/env bash
set -euo pipefail

echo "Updating submodules to latest configured remote branches..."
git submodule sync --recursive
git submodule update --remote --recursive

echo
echo "Updated submodule status:"
git submodule status --recursive

echo
echo "Review changes with:"
echo "  git status"
echo "  git diff --submodule"
echo
echo "If everything is valid, commit the updated submodule pointers:"
echo "  git add .gitmodules services scripts Makefile README.md"
echo "  git commit -m \"chore: update submodules\""
