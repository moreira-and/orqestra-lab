from __future__ import annotations

import logging
import time
from collections.abc import Iterable, Mapping
from typing import Any

from .database import (
    DatabaseAlias,
    create_db_engine,
    fetch_dataframe_batch,
    fetch_dataframe_stream,
)

logger = logging.getLogger(__name__)


class SqlBatchFetcher:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        query: str,
        params: Mapping[str, Any] | None = None,
        parse_dates: list[str] | None = None,
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.query = query
        self.params = params
        self.parse_dates = parse_dates

    def fetch(self):
        yield fetch_dataframe_batch(
            engine=self.engine,
            query=self.query,
            params=self.params,
            parse_dates=self.parse_dates,
        )


class SqlStreamingFetcher:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        query: str,
        params: Mapping[str, Any] | None = None,
        chunksize: int = 10_000,
        parse_dates: list[str] | None = None,
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.query = query
        self.params = params
        self.chunksize = chunksize
        self.parse_dates = parse_dates

    def fetch(self):
        yield from fetch_dataframe_stream(
            engine=self.engine,
            query=self.query,
            params=self.params,
            chunksize=self.chunksize,
            parse_dates=self.parse_dates,
        )


class SqlPartitionedFetcher:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        query: str,
        partition_column: str,
        partition_values: Iterable[Any],
        params: Mapping[str, Any] | None = None,
        chunksize: int = 5_000,
        parse_dates: list[str] | None = None,
        sleep_seconds: float = 0.1,
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.query = query
        self.partition_column = partition_column
        self.partition_values = partition_values
        self.params = params
        self.chunksize = chunksize
        self.parse_dates = parse_dates
        self.sleep_seconds = sleep_seconds

    def fetch(self):
        query = self._inject_partition_filter(
            base_query=self.query,
            partition_column=self.partition_column,
            param_name="partition_value",
        )

        for partition in self.partition_values:
            params = {**(self.params or {}), "partition_value": partition}
            started_at = time.perf_counter()

            yield from fetch_dataframe_stream(
                engine=self.engine,
                query=query,
                params=params,
                chunksize=self.chunksize,
                parse_dates=self.parse_dates,
            )

            elapsed = time.perf_counter() - started_at
            logger.info(
                "partition=%s status=done duration_seconds=%.6f", partition, elapsed
            )

            if self.sleep_seconds > 0 and elapsed < 1:
                time.sleep(self.sleep_seconds)

    def _inject_partition_filter(
        self,
        *,
        base_query: str,
        partition_column: str,
        param_name: str,
    ) -> str:
        query = base_query.strip().rstrip(";")

        if " where " in query.lower():
            return f"{query}\nAND {partition_column} = :{param_name}"

        return f"{query}\nWHERE {partition_column} = :{param_name}"
