from __future__ import annotations

from _env import load_local_trino_env

from etlkit.infrastructure.trino import (
    TrinoClient,
    TrinoConfig,
    TrinoFetcher,
    TrinoRepository,
    TrinoWritePlan,
)


def main() -> None:
    load_local_trino_env()

    config = TrinoConfig.from_env()
    client = TrinoClient(config=config, retry_attempts=3)

    client.execute("CREATE SCHEMA IF NOT EXISTS memory.etlkit")

    repository = TrinoRepository(client=client)
    repository.save(
        TrinoWritePlan(
            target_table="memory.etlkit.smoke_result",
            source_sql="SELECT 1 AS id, 'ok' AS status",
            mode="create_or_replace_table_as",
        )
    )

    fetcher = TrinoFetcher(
        query="SELECT id, status FROM memory.etlkit.smoke_result",
        client=client,
        batch_size=1,
        as_dataframe=False,
    )
    batches = list(fetcher.fetch())

    assert batches, "Trino fetcher returned no rows"
    row = batches[0][0]
    assert row["id"] == 1
    assert row["status"] == "ok"

    print("etlkit Trino smoke test passed")


if __name__ == "__main__":
    main()
