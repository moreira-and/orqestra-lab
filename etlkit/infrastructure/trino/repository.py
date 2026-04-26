from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from .client import TrinoClient
from .config import TrinoConfig
from .sql import quote_table_name, render_columns, render_properties

TrinoWriteMode = Literal[
    "insert_select",
    "create_table_as",
    "create_or_replace_table_as",
    "merge",
]


@dataclass(frozen=True, slots=True)
class TrinoWritePlan:
    target_table: str | None = None
    source_sql: str | None = None
    mode: TrinoWriteMode = "insert_select"
    columns: tuple[str, ...] = ()
    table_properties: Mapping[str, object] = field(default_factory=dict)
    if_not_exists: bool = False
    merge_sql: str | None = None


class TrinoRepository:
    def __init__(
        self,
        *,
        target_table: str | None = None,
        mode: TrinoWriteMode = "insert_select",
        config: TrinoConfig | None = None,
        client: TrinoClient | None = None,
    ) -> None:
        self.target_table = target_table
        self.mode = mode
        self.client = client or TrinoClient(config=config, retry_attempts=1)

    def save(self, data: str | TrinoWritePlan) -> None:
        plan = data if isinstance(data, TrinoWritePlan) else self._plan_from_sql(data)
        statements = self._build_statements(plan)

        for statement in statements:
            self.client.execute(statement)

    def _plan_from_sql(self, source_sql: str) -> TrinoWritePlan:
        if self.target_table is None:
            raise ValueError("target_table is required when saving a SQL string")

        return TrinoWritePlan(
            target_table=self.target_table,
            source_sql=source_sql,
            mode=self.mode,
        )

    def _build_statements(self, plan: TrinoWritePlan) -> list[str]:
        if plan.mode == "merge":
            if not plan.merge_sql:
                raise ValueError("merge_sql is required for mode='merge'")
            return [plan.merge_sql]

        if not plan.target_table:
            raise ValueError("target_table is required")
        if not plan.source_sql:
            raise ValueError("source_sql is required")

        target = quote_table_name(plan.target_table)

        if plan.mode == "insert_select":
            columns = render_columns(plan.columns)
            return [f"INSERT INTO {target}{columns} {plan.source_sql}"]

        properties = render_properties(plan.table_properties)
        if_not_exists = " IF NOT EXISTS" if plan.if_not_exists else ""
        create_sql = (
            f"CREATE TABLE{if_not_exists} {target}{properties} AS {plan.source_sql}"
        )

        if plan.mode == "create_table_as":
            return [create_sql]

        if plan.mode == "create_or_replace_table_as":
            return [f"DROP TABLE IF EXISTS {target}", create_sql]

        raise ValueError(f"Unsupported Trino write mode: {plan.mode}")
