from __future__ import annotations

import logging
import time
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .config import TrinoConfig

logger = logging.getLogger(__name__)

QueryParams = Sequence[Any] | Mapping[str, Any] | None


class TrinoClient:
    def __init__(
        self,
        config: TrinoConfig | None = None,
        *,
        retry_attempts: int = 1,
        retry_delay_seconds: float = 0.5,
    ) -> None:
        if retry_attempts < 1:
            raise ValueError("retry_attempts must be greater than zero")

        self.config = config or TrinoConfig.from_env()
        self.retry_attempts = retry_attempts
        self.retry_delay_seconds = retry_delay_seconds

    def execute(self, sql: str, params: QueryParams = None) -> None:
        self._run(lambda cursor: cursor.execute(sql, params))

    def fetch_all(self, sql: str, params: QueryParams = None) -> list[dict[str, Any]]:
        def operation(cursor) -> list[dict[str, Any]]:
            cursor.execute(sql, params)
            columns = self._columns(cursor)
            return [dict(zip(columns, row, strict=False)) for row in cursor.fetchall()]

        return self._run(operation)

    def fetch_batches(
        self,
        sql: str,
        *,
        params: QueryParams = None,
        batch_size: int = 10_000,
        as_dataframe: bool = True,
    ) -> Iterable[Any]:
        if batch_size < 1:
            raise ValueError("batch_size must be greater than zero")

        connection = self._connect()
        cursor = connection.cursor()
        try:
            started_at = time.perf_counter()
            cursor.execute(sql, params)
            columns = self._columns(cursor)

            while True:
                rows = cursor.fetchmany(batch_size)
                if not rows:
                    break

                logger.info(
                    "engine=trino rows=%s duration_seconds=%.6f",
                    len(rows),
                    time.perf_counter() - started_at,
                )
                yield self._to_batch(rows, columns, as_dataframe=as_dataframe)

        finally:
            self._close_cursor(cursor)
            self._close_connection(connection)

    def fetch_dataframe(self, sql: str, params: QueryParams = None):
        batches = list(
            self.fetch_batches(
                sql,
                params=params,
                batch_size=100_000,
                as_dataframe=True,
            )
        )
        if not batches:
            import pandas as pd

            return pd.DataFrame()

        import pandas as pd

        return pd.concat(batches, ignore_index=True)

    def _run(self, operation):
        last_error: Exception | None = None

        for attempt in range(1, self.retry_attempts + 1):
            connection = self._connect()
            cursor = connection.cursor()
            try:
                started_at = time.perf_counter()
                result = operation(cursor)
                logger.info(
                    "engine=trino status=success attempt=%s duration_seconds=%.6f",
                    attempt,
                    time.perf_counter() - started_at,
                )
                return result
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "engine=trino status=error attempt=%s error_type=%s",
                    attempt,
                    exc.__class__.__name__,
                )
                if attempt >= self.retry_attempts:
                    raise
                time.sleep(self.retry_delay_seconds * attempt)
            finally:
                self._close_cursor(cursor)
                self._close_connection(connection)

        raise RuntimeError("Trino operation failed") from last_error

    def _connect(self):
        import trino.dbapi

        return trino.dbapi.connect(**self.config.connection_kwargs())

    def _columns(self, cursor) -> list[str]:
        if not cursor.description:
            return []
        return [column[0] for column in cursor.description]

    def _to_batch(
        self,
        rows: list[tuple],
        columns: list[str],
        *,
        as_dataframe: bool,
    ):
        if as_dataframe:
            import pandas as pd

            return pd.DataFrame.from_records(rows, columns=columns)

        return [dict(zip(columns, row, strict=False)) for row in rows]

    def _close_cursor(self, cursor) -> None:
        close = getattr(cursor, "close", None)
        if callable(close):
            close()

    def _close_connection(self, connection) -> None:
        close = getattr(connection, "close", None)
        if callable(close):
            close()
