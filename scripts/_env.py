from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv(path: Path, *, override: bool = False) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        values[key] = value

        if override or key not in os.environ:
            os.environ[key] = value

    return values


def load_local_trino_env() -> None:
    load_dotenv(ROOT / ".env")
    trino_lab_env = load_dotenv(ROOT / "services" / "trino-lab" / ".env")

    if "TRINO_PORT" not in os.environ and "TRINO_SINGLE_PORT" in trino_lab_env:
        os.environ["TRINO_PORT"] = trino_lab_env["TRINO_SINGLE_PORT"]
