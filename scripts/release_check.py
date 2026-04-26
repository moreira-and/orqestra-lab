from __future__ import annotations

import subprocess
import sys


def main() -> None:
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    )
    if result.stdout.strip():
        print("Working tree is not clean. Commit or stash changes before release.")
        print(result.stdout)
        sys.exit(1)

    print("Working tree is clean.")


if __name__ == "__main__":
    main()
