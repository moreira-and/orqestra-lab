from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRINO_LAB = ROOT / "services" / "trino-lab"
ENV_FILE = TRINO_LAB / ".env"
ENV_EXAMPLE = TRINO_LAB / ".env.example"


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage services/trino-lab locally.")
    parser.add_argument("command", choices=["up", "down", "ps"])
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait until Trino is ready.",
    )
    args = parser.parse_args()

    ensure_trino_lab_exists()

    if args.command == "up":
        ensure_docker_ready()
        ensure_env_file()
        render_config()
        docker_compose("up", "-d")
        if args.wait:
            wait_for_trino()
        return

    if args.command == "down":
        ensure_docker_ready()
        docker_compose("down")
        return

    ensure_docker_ready()
    docker_compose("ps")


def ensure_trino_lab_exists() -> None:
    if not TRINO_LAB.exists():
        raise SystemExit(
            "services/trino-lab was not found. "
            "Run `make init` to initialize submodules."
        )


def ensure_env_file() -> None:
    if ENV_FILE.exists():
        return
    if not ENV_EXAMPLE.exists():
        raise SystemExit("services/trino-lab/.env.example was not found.")

    shutil.copyfile(ENV_EXAMPLE, ENV_FILE)
    print("Created services/trino-lab/.env from .env.example")


def ensure_docker_ready() -> None:
    result = subprocess.run(
        ["docker", "info"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return

    message = (result.stderr or result.stdout).strip()
    raise SystemExit(
        "Docker is not available. Start Docker Desktop or the Docker daemon "
        f"before running Trino targets. Details: {message}"
    )


def render_config() -> None:
    script = TRINO_LAB / "scripts" / "render-config.py"
    subprocess.run([sys.executable, str(script)], check=True)


def docker_compose(*args: str) -> None:
    subprocess.run(
        ["docker", "compose", "-f", "compose.yaml", *args],
        cwd=TRINO_LAB,
        check=True,
    )


def wait_for_trino() -> None:
    env = load_env(ENV_FILE)
    port = env.get("TRINO_SINGLE_PORT", "8080")
    url = f"http://localhost:{port}/v1/info"
    deadline = time.monotonic() + 180

    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status < 500:
                    print(f"Trino is ready at {url}")
                    return
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(3)

    raise SystemExit(f"Timed out waiting for Trino at {url}")


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()

    return values


if __name__ == "__main__":
    main()
