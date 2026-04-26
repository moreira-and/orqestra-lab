import os

import pytest

from etlkit.infrastructure.trino import (
    TrinoClient,
    TrinoConfig,
    TrinoFetcher,
    TrinoRepository,
    TrinoWritePlan,
)

pytestmark = pytest.mark.skipif(
    os.getenv("TRINO_INTEGRATION") != "1",
    reason="Set TRINO_INTEGRATION=1 to run local Trino integration tests.",
)


def test_trino_fetch_and_persist_roundtrip():
    client = TrinoClient(config=TrinoConfig.from_env(), retry_attempts=3)

    assert client.fetch_all("SELECT 1 AS ok") == [{"ok": 1}]

    client.execute("CREATE SCHEMA IF NOT EXISTS memory.etlkit")

    TrinoRepository(client=client).save(
        TrinoWritePlan(
            target_table="memory.etlkit.integration_result",
            source_sql="SELECT 10 AS id, 'ready' AS status",
            mode="create_or_replace_table_as",
        )
    )

    fetcher = TrinoFetcher(
        query="SELECT id, status FROM memory.etlkit.integration_result",
        client=client,
        batch_size=10,
        as_dataframe=False,
    )
    batches = list(fetcher.fetch())

    assert batches == [[{"id": 10, "status": "ready"}]]
