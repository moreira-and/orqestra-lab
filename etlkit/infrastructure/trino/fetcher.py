from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .client import TrinoClient
from .config import TrinoConfig


class TrinoFetcher:
    def __init__(
        self,
        *,
        query: str,
        config: TrinoConfig | None = None,
        client: TrinoClient | None = None,
        params: Sequence[Any] | Mapping[str, Any] | None = None,
        batch_size: int = 10_000,
        as_dataframe: bool = True,
        retry_attempts: int = 2,
    ) -> None:
        self.query = query
        self.params = params
        self.batch_size = batch_size
        self.as_dataframe = as_dataframe
        self.client = client or TrinoClient(
            config=config,
            retry_attempts=retry_attempts,
        )

    def fetch(self):
        yield from self.client.fetch_batches(
            self.query,
            params=self.params,
            batch_size=self.batch_size,
            as_dataframe=self.as_dataframe,
        )
