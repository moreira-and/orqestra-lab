from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DIRECTORIES = [
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "build",
    "dist",
    "htmlcov",
]

FILES = [
    ".coverage",
    "coverage.xml",
]


def should_skip(path: Path) -> bool:
    return any(part in {".git", ".venv", "services"} for part in path.parts)


def main() -> None:
    for directory in DIRECTORIES:
        shutil.rmtree(ROOT / directory, ignore_errors=True)

    for file_name in FILES:
        path = ROOT / file_name
        if path.exists():
            path.unlink()

    for path in ROOT.rglob("__pycache__"):
        if not should_skip(path.relative_to(ROOT)):
            shutil.rmtree(path, ignore_errors=True)

    for pattern in ("*.pyc", "*.pyo"):
        for path in ROOT.rglob(pattern):
            if not should_skip(path.relative_to(ROOT)):
                path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
