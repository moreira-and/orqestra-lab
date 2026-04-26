from __future__ import annotations

import os
import subprocess
import sys

from _env import load_local_trino_env


def main() -> None:
    load_local_trino_env()
    os.environ["TRINO_INTEGRATION"] = "1"

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/integration/test_trino_integration.py"],
        check=False,
    )
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
