from typing import cast

import pytest

from etlkit.infrastructure.trino import TrinoClient, TrinoRepository, TrinoWritePlan


class FakeTrinoClient:
    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, sql: str) -> None:
        self.statements.append(sql)


def test_repository_builds_insert_select_statement():
    fake = FakeTrinoClient()
    repository = TrinoRepository(
        target_table="memory.etlkit.target",
        client=cast(TrinoClient, fake),
    )

    repository.save("SELECT id, status FROM memory.etlkit.source")

    assert fake.statements == [
        'INSERT INTO "memory"."etlkit"."target" '
        "SELECT id, status FROM memory.etlkit.source"
    ]


def test_repository_builds_ctas_statement():
    fake = FakeTrinoClient()
    repository = TrinoRepository(client=cast(TrinoClient, fake))

    repository.save(
        TrinoWritePlan(
            target_table="iceberg.analytics.orders",
            source_sql="SELECT * FROM staging.orders",
            mode="create_table_as",
            table_properties={"format": "PARQUET"},
        )
    )

    assert fake.statements == [
        'CREATE TABLE "iceberg"."analytics"."orders" '
        "WITH (\"format\" = 'PARQUET') AS SELECT * FROM staging.orders"
    ]


def test_repository_builds_drop_and_ctas_for_replace():
    fake = FakeTrinoClient()
    repository = TrinoRepository(client=cast(TrinoClient, fake))

    repository.save(
        TrinoWritePlan(
            target_table="memory.etlkit.target",
            source_sql="SELECT 1 AS id",
            mode="create_or_replace_table_as",
        )
    )

    assert fake.statements == [
        'DROP TABLE IF EXISTS "memory"."etlkit"."target"',
        'CREATE TABLE "memory"."etlkit"."target" AS SELECT 1 AS id',
    ]


def test_repository_requires_merge_sql_for_merge_mode():
    fake = FakeTrinoClient()
    repository = TrinoRepository(client=cast(TrinoClient, fake))

    with pytest.raises(ValueError):
        repository.save(TrinoWritePlan(mode="merge"))
