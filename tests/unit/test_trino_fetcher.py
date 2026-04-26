from typing import Any, cast

from etlkit.infrastructure.trino import TrinoClient, TrinoFetcher


class FakeTrinoClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def fetch_batches(
        self,
        sql: str,
        *,
        params=None,
        batch_size: int = 10_000,
        as_dataframe: bool = True,
    ):
        self.calls.append(
            {
                "sql": sql,
                "params": params,
                "batch_size": batch_size,
                "as_dataframe": as_dataframe,
            }
        )
        yield [{"id": 1}]


def test_trino_fetcher_delegates_to_client():
    fake = FakeTrinoClient()
    fetcher = TrinoFetcher(
        query="SELECT 1 AS id",
        params={"id": 1},
        batch_size=500,
        as_dataframe=False,
        client=cast(TrinoClient, fake),
    )

    batches = list(fetcher.fetch())

    assert batches == [[{"id": 1}]]
    assert fake.calls == [
        {
            "sql": "SELECT 1 AS id",
            "params": {"id": 1},
            "batch_size": 500,
            "as_dataframe": False,
        }
    ]
