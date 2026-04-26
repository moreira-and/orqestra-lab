# Operational Guide

## Diagnosis

The previous operational layer was not production-ready:

- `pyproject.toml` mixed PEP 621 metadata with Poetry-specific configuration.
- `package-mode = false` was in the wrong section for the selected backend.
- Poetry, Poe, Black and isort created more tool surface than needed.
- `pytest` was not installed in the active environment.
- `poetry run pytest` was blocked by local `pyenv` configuration.
- Azure CI used `flake8 ... || true`, which made lint non-blocking.
- CI generated `.env` and `.env.secrets` files inside the pipeline.
- There was no package build gate.
- There was no vulnerability audit.
- There was no modern lockfile for `uv`.

## Decisions

The repository now uses:

- `uv` for dependency resolution, sync, virtualenv and lockfile.
- `uv.lock` as the reproducibility anchor.
- `hatchling` as the build backend.
- `ruff` for linting and formatting.
- `pytest` plus `coverage` for tests.
- `mypy` for basic typing checks.
- `bandit` and `pip-audit` for minimum security gates.
- `Makefile` as the developer-facing command surface.

Poetry is intentionally removed from the operational path.

## Required Files

- `pyproject.toml`
- `uv.lock`
- `Makefile`
- `.env.example`
- `.gitignore`
- `.editorconfig`
- `.pre-commit-config.yaml`
- `.github/workflows/ci.yml`
- `.github/workflows/release.yml`
- `azure-pipelines.yml`
- `scripts/`
- `tests/`
- `examples/`

## Local Workflow

```bash
make install
make test
make check
make security
```

## Production Gate

The project is production-ready only when all commands pass:

```bash
make sync
make lint
make format-check
make typecheck
make coverage
make build
make security
make run-example
make local-ci
```

## Release Gate

Before tagging:

```bash
make release-check
```

Then create a tag:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The release workflow builds and validates the package. Publishing only happens
when `TWINE_REPOSITORY_URL`, `TWINE_USERNAME` and `TWINE_PASSWORD` are configured
as CI secrets.

## Security Notes

- Secrets must stay out of Git.
- `.env.example` is the only env file that should be committed.
- CI must use repository or organization secrets.
- `pip-audit` must pass or have an explicitly approved exception.
- `bandit` must pass for `etlkit`.

## Maintainer Rules

- Do not reintroduce Poetry or Poe.
- Do not add a second formatter.
- Do not add a second lockfile.
- Do not make CI non-blocking with `|| true`.
- Do not publish from a dirty tree.
- Do not store credentials in scripts, YAML or docs.
