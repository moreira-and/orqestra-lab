.PHONY: help install sync lock test coverage lint format format-check typecheck security check build clean run-example trino-up trino-down trino-test etl-smoke etl-example release-check local-ci init update-submodules status-submodules

UV := uv

help:
	@echo "Targets:"
	@echo "  make install          Bootstrap local development environment"
	@echo "  make sync             Sync dependencies from uv.lock"
	@echo "  make lock             Refresh uv.lock"
	@echo "  make test             Run tests"
	@echo "  make coverage         Run tests with coverage"
	@echo "  make lint             Run ruff lint"
	@echo "  make format           Format and auto-fix lint"
	@echo "  make format-check     Check formatting"
	@echo "  make typecheck        Run mypy"
	@echo "  make security         Run dependency and code security checks"
	@echo "  make check            Run production quality gate"
	@echo "  make build            Build wheel and sdist"
	@echo "  make clean            Remove local generated artifacts"
	@echo "  make run-example      Run the basic etlkit example"
	@echo "  make trino-up         Start services/trino-lab"
	@echo "  make trino-down       Stop services/trino-lab"
	@echo "  make trino-test       Run Trino integration tests"
	@echo "  make etl-smoke        Run etlkit smoke test against local Trino"
	@echo "  make etl-example      Run Trino ETL example"
	@echo "  make release-check    Validate release readiness"

install:
	$(UV) sync --all-extras --group dev
	$(UV) run pre-commit install
	$(UV) run pre-commit install --hook-type commit-msg
	git submodule sync --recursive
	git submodule update --init --recursive

sync:
	$(UV) sync --all-extras --group dev --frozen

lock:
	$(UV) lock

test:
	$(UV) run pytest

coverage:
	$(UV) run pytest --cov=etlkit --cov-report=term-missing --cov-report=xml

lint:
	$(UV) run ruff check .

format:
	$(UV) run ruff check . --fix
	$(UV) run ruff format .

format-check:
	$(UV) run ruff format --check .

typecheck:
	$(UV) run mypy

security:
	$(UV) run bandit -q -r etlkit
	$(UV) run pip-audit --cache-dir .pip-audit-cache

check: lint format-check typecheck coverage build

build:
	$(UV) build --no-build-isolation

clean:
	$(UV) run python scripts/clean.py

run-example:
	$(UV) run python examples/basic_pipeline.py

trino-up:
	$(UV) run python scripts/trino_lab.py up --wait

trino-down:
	$(UV) run python scripts/trino_lab.py down

trino-test:
	$(UV) run python scripts/trino_lab.py up --wait
	$(UV) run python scripts/run_trino_integration_tests.py

etl-smoke: trino-up
	$(UV) run python scripts/etl_trino_smoke.py

etl-example: trino-up
	$(UV) run python examples/trino_pipeline.py

release-check:
	$(UV) run python scripts/release_check.py
	$(MAKE) local-ci
	$(MAKE) security

local-ci:
	$(MAKE) sync
	$(MAKE) lint
	$(MAKE) format-check
	$(MAKE) typecheck
	$(MAKE) coverage
	$(MAKE) build
	$(UV) run twine check dist/*

init:
	git submodule sync --recursive
	git submodule update --init --recursive
	git submodule status --recursive

update-submodules:
	git submodule sync --recursive
	git submodule update --remote --recursive
	git submodule status --recursive
	@echo "Review changes with: git status && git diff --submodule"

status-submodules:
	git submodule status --recursive
