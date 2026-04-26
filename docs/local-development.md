# Local Development

This repository uses `uv` and a small Makefile as the supported local workflow.

## First Setup

```bash
git clone --recurse-submodules <repo-url>
cd orqestra-lab
make install
make check
```

If the repository was cloned without submodules:

```bash
make init
```

## Daily Commands

```bash
make sync           # install from uv.lock
make test           # run pytest
make coverage       # run pytest with coverage
make lint           # ruff lint
make format         # ruff format and auto-fix
make typecheck      # mypy
make security       # bandit and pip-audit
make check          # production quality gate
make build          # build wheel and sdist
```

## Local Environment

Copy `.env.example` to `.env` only when an adapter needs local credentials.
Never commit `.env`.

For Trino local development:

```bash
make trino-up
make etl-smoke
make trino-down
```

`make trino-up` manages `services/trino-lab` without adding service imports to
`etlkit`.

## Submodules

Submodules are pinned to exact commits. Updating them is deliberate:

```bash
make update-submodules
git status
git diff --submodule
```

Commit submodule pointer changes with the code that depends on them.

## Production Gate

Before opening or merging a production change:

```bash
make check
make security
```

For Trino adapter changes, also run:

```bash
make trino-test
```

The Trino integration test requires Docker and may download service images on
the first run.
