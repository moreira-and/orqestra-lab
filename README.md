# orqestra-lab

Repositorio de laboratorio/orquestracao com o pacote Python `etlkit`.

## Quickstart

Prerequisite: install `uv`.

```bash
git clone --recurse-submodules <repo-url>
cd orqestra-lab
make install
make test
make check
```

If the repository was cloned without submodules:

```bash
make init
```

## Development Commands

```bash
make sync           # sync dependencies from uv.lock
make test           # run pytest
make coverage       # run tests with coverage
make lint           # ruff lint
make format         # ruff format + auto-fix
make typecheck      # mypy
make security       # bandit + pip-audit
make check          # full production gate
make build          # wheel + sdist
make run-example    # run examples/basic_pipeline.py
make trino-up       # start services/trino-lab
make trino-test     # run Trino integration tests
make etl-smoke      # run etlkit smoke test against Trino
make etl-example    # run examples/trino_pipeline.py
make release-check  # local release validation
```

## Package Management

This repository uses:

- `uv` for dependency resolution, sync, virtualenv and lockfile management.
- `hatchling` as the build backend.
- `ruff` for linting and formatting.
- `pytest` and `coverage` for tests.
- `mypy` for basic typing checks.
- `pip-audit` and `bandit` for minimum security checks.

`poetry` is intentionally not used. Do not add new Poetry/Poe commands.

## etlkit

`etlkit` documentation:

- [Framework guide](docs/etlkit-framework-guide.md)
- [Operational guide](docs/operations.md)
- [Local development](docs/local-development.md)
- [Trino integration](docs/trino-integration.md)
- [ETL examples](docs/etl-examples.md)
- [Package README](etlkit/README.md)

## Submodules

This repository uses Git submodules under `services/`.

| Submodule | Path | Repository |
|---|---|---|
| Airflow Lab | `services/airflow-lab` | https://github.com/moreira-and/airflow-lab |
| Trino Lab | `services/trino-lab` | https://github.com/moreira-and/trino-lab |
| PromptOps | `services/promptops` | https://github.com/moreira-and/promptops |

Submodules are pinned to commits. Updating them is explicit:

```bash
make update-submodules
git status
git diff --submodule
```

Then commit the updated submodule pointers.

## Production Gate

The project is releasable only when:

- `make sync` passes from `uv.lock`.
- `make lint` passes.
- `make format-check` passes.
- `make typecheck` passes.
- `make coverage` passes.
- `make security` passes or has approved exceptions.
- `make build` creates wheel and sdist.
- `uv run twine check dist/*` passes.
- CI is green on `main`.
