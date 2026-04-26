#!/usr/bin/env bash
set -euo pipefail

uv run python - <<'PY'
from etlkit import Pipeline
from etlkit.testing import AcceptAllValidator, CollectingRepository, InMemoryFetcher

repository = CollectingRepository[int]()
summary = Pipeline(
    name="smoke",
    fetcher=InMemoryFetcher([1, None, [], 2]),
    validator=AcceptAllValidator(),
    repository=repository,
).run()

assert repository.items == [1, 2]
assert summary.batches_fetched == 4
assert summary.batches_succeeded == 2
assert summary.batches_skipped == 2
assert summary.batches_failed == 0
print("smoke test ok")
PY
