from __future__ import annotations

import io
import logging
import re
import time
from typing import Any

from .database import DatabaseAlias, create_db_engine

logger = logging.getLogger(__name__)

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_identifier(value: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(f"Invalid SQL identifier: {value!r}")
    return f'"{value}"'


def _table_ref(table: str, schema: str | None = None) -> str:
    quoted_table = _quote_identifier(table)
    if schema is None:
        return quoted_table
    return f"{_quote_identifier(schema)}.{quoted_table}"


class PostgresWriter:
    def __init__(self, engine) -> None:
        self.engine = engine
        self.conn: Any = None
        self.cur: Any = None

    def __enter__(self):
        self.conn = self.engine.raw_connection()
        self.cur = self.conn.cursor()
        self.cur.execute("SELECT 1")
        self.cur.execute("SET LOCAL lock_timeout = 5000")
        self.cur.execute("SET LOCAL idle_in_transaction_session_timeout = 60000")
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc:
            self.conn.rollback()
        else:
            self.conn.commit()

        self.cur.close()
        self.conn.close()

    def execute(self, sql: str, timeout_ms: int | None = None) -> None:
        if timeout_ms:
            self.cur.execute(f"SET LOCAL statement_timeout = {timeout_ms}")
        else:
            self.cur.execute("SET LOCAL statement_timeout = DEFAULT")

        self.cur.execute(sql)

    def copy_dataframe(
        self,
        df,
        table: str,
        columns: list[str] | None = None,
        chunk_size: int = 100_000,
    ) -> None:
        if df.empty:
            logger.info("table=%s status=skipped reason=empty_dataframe", table)
            return

        if df.columns.duplicated().any():
            raise ValueError("DataFrame has duplicate column names")

        columns = columns or df.columns.tolist()
        missing = sorted(set(columns) - set(df.columns))
        if missing:
            raise ValueError(f"Missing columns in DataFrame: {missing}")

        for start in range(0, len(df), chunk_size):
            chunk = df.iloc[start : start + chunk_size]
            started_at = time.perf_counter()
            self._copy_chunk(chunk, table, columns)
            logger.info(
                "table=%s rows=%s duration_seconds=%.6f",
                table,
                len(chunk),
                time.perf_counter() - started_at,
            )

    def create_temp_like(self, staging: str, target: str) -> None:
        self.execute(f"DROP TABLE IF EXISTS {staging}", timeout_ms=5000)
        self.execute(
            f"""
            CREATE TEMP TABLE {staging}
            (LIKE {target} INCLUDING DEFAULTS)
            """,
            timeout_ms=5000,
        )

    def create_index(self, table: str, index_name: str, columns: list[str]) -> None:
        cols = ", ".join(f'"{column}"' for column in columns)
        self.execute(
            f"""
            CREATE INDEX {index_name}
            ON {table} ({cols})
            """,
            timeout_ms=60000,
        )

    def _copy_chunk(self, df_chunk, table: str, columns: list[str]) -> None:
        buffer = io.StringIO()
        df_chunk.to_csv(buffer, index=False, header=False, sep="\t", na_rep="\\N")
        buffer.seek(0)

        cols = ", ".join(f'"{column}"' for column in columns)
        self.cur.execute("SET LOCAL statement_timeout = 60000")
        self.cur.copy_expert(
            f"""
            COPY {table} ({cols})
            FROM STDIN WITH (FORMAT CSV, DELIMITER E'\t', NULL '\\N')
            """,
            buffer,
        )


class PostgresFullRefreshRepository:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        table: str,
        schema: str | None = None,
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.schema = schema
        self.table = table

    def save(self, df) -> None:
        if df.empty:
            return

        table_ref = self._table_ref()

        with PostgresWriter(self.engine) as db:
            db.execute(f"TRUNCATE TABLE {table_ref}")
            db.copy_dataframe(df, table_ref)

    def _table_ref(self) -> str:
        return _table_ref(self.table, self.schema)


class PostgresReplaceByParentRepository:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        schema: str,
        table: str,
        parent_columns: list[str],
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.schema = schema
        self.table = table
        self.parent_columns = parent_columns

    def save(self, df) -> None:
        if df.empty:
            return

        table_ref = _table_ref(self.table, self.schema)
        staging = f"{self.table}_staging"
        staging_ref = _quote_identifier(staging)
        columns = df.columns.tolist()
        join_cond = " AND ".join(
            f"t.{_quote_identifier(col)} = s.{_quote_identifier(col)}"
            for col in self.parent_columns
        )
        cols = ", ".join(_quote_identifier(col) for col in columns)

        with PostgresWriter(self.engine) as db:
            db.create_temp_like(staging_ref, table_ref)
            db.copy_dataframe(df.sort_values(self.parent_columns), staging_ref, columns)
            db.create_index(staging_ref, f"idx_{staging}_parent", self.parent_columns)
            delete_sql = " ".join(
                [
                    "DELETE",
                    "FROM",
                    table_ref,
                    "t",
                    "USING",
                    staging_ref,
                    "s",
                    "WHERE",
                    join_cond,
                ]
            )
            insert_sql = " ".join(
                [
                    "INSERT",
                    "INTO",
                    table_ref,
                    f"({cols})",
                    "SELECT",
                    cols,
                    "FROM",
                    staging_ref,
                ]
            )
            db.execute(delete_sql)
            db.execute(insert_sql)


class PostgresSchemaManager:
    def __init__(
        self,
        *,
        database_alias: DatabaseAlias,
        pa_schema,
        schema: str,
        table: str,
        ddl_builder=None,
    ) -> None:
        self.engine = create_db_engine(database_alias)
        self.pa_schema = (
            pa_schema.to_schema() if hasattr(pa_schema, "to_schema") else pa_schema
        )
        self.schema = schema
        self.table = table
        self.ddl_builder = ddl_builder or PostgresDDLBuilder()

    def prepare(self) -> None:
        statements = self.ddl_builder.build(self.pa_schema, self.schema, self.table)

        with PostgresWriter(self.engine) as writer:
            for statement in statements:
                writer.execute(statement)


class PostgresDDLBuilder:
    def build(self, schema, db_schema: str, table: str) -> list[str]:
        metadata = schema.metadata or {}
        indexes = metadata.get("indexes", [])
        return [
            self._create_table(schema, db_schema, table),
            *[self._create_index(db_schema, table, index) for index in indexes],
        ]

    def _create_table(self, schema, db_schema: str, table: str) -> str:
        columns_sql = []

        for name, column in schema.columns.items():
            sql_type = (column.metadata or {}).get("pg_type") or self._map_dtype(
                column.dtype
            )
            nullable = "" if column.nullable else "NOT NULL"
            columns_sql.append(f'"{name}" {sql_type} {nullable}'.strip())

        columns_block = ",\n".join(columns_sql)
        return f"""
        CREATE TABLE IF NOT EXISTS {db_schema}.{table} (
        {columns_block}
        )
        """

    def _create_index(self, db_schema: str, table: str, index: dict) -> str:
        cols = ", ".join(index["columns"])
        unique = "UNIQUE " if index.get("unique", False) else ""
        name = index.get("name", f"idx_{table}_{'_'.join(index['columns'])}")
        return f"""
        CREATE {unique}INDEX IF NOT EXISTS {name}
        ON {db_schema}.{table} ({cols})
        """

    def _map_dtype(self, dtype) -> str:
        from datetime import datetime

        import pandas.api.types as pandas_types

        type_map = {
            "int64": "BIGINT",
            "int32": "INTEGER",
            "float64": "DOUBLE PRECISION",
            "bool": "BOOLEAN",
            "string": "TEXT",
        }

        dtype_str = str(dtype)

        if pandas_types.is_datetime64tz_dtype(dtype):
            return "TIMESTAMPTZ"
        if pandas_types.is_datetime64_any_dtype(dtype):
            return "TIMESTAMP"
        if dtype is datetime:
            return "TIMESTAMP"
        if "datetime" in dtype_str or "timestamp" in dtype_str:
            return "TIMESTAMP"

        return type_map.get(dtype_str, "TEXT")


PostgresFullRefreshLoader = PostgresFullRefreshRepository
PostgresReplaceByParent = PostgresReplaceByParentRepository
PostgresSchemaEnsurer = PostgresSchemaManager
