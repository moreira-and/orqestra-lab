from __future__ import annotations

from etlkit import Pipeline
from etlkit.infrastructure.trino import (
    TrinoClient,
    TrinoConfig,
    TrinoFetcher,
    TrinoRepository,
    TrinoWritePlan,
)


class PrintRepository:
    def save(self, data: list[dict[str, object]]) -> None:
        for row in data:
            print(row)


def main() -> None:
    config = TrinoConfig.from_env()
    client = TrinoClient(config=config, retry_attempts=3)

    client.execute("CREATE SCHEMA IF NOT EXISTS memory.etlkit")

    TrinoRepository(client=client).save(
        TrinoWritePlan(
            target_table="memory.etlkit.example_source",
            source_sql="""
                SELECT *
                FROM (
                    VALUES
                        (1, 'first'),
                        (2, 'second'),
                        (3, 'third')
                ) AS t(id, label)
            """,
            mode="create_or_replace_table_as",
        )
    )

    summary = Pipeline(
        name="trino-example",
        fetcher=TrinoFetcher(
            query="SELECT id, label FROM memory.etlkit.example_source ORDER BY id",
            client=client,
            batch_size=2,
            as_dataframe=False,
        ),
        repository=PrintRepository(),
    ).run()

    print(summary)


if __name__ == "__main__":
    main()
