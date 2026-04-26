from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from enum import StrEnum
from functools import cache
from typing import Any
from urllib.parse import quote_plus


class DatabaseAlias(StrEnum):
    MIDAS = "MIDAS"
    POSTGRES = "POSTGRES"
    JDE = "JDE"
    SISCORT = "SISCORT"


class CreateEngineError(RuntimeError):
    pass


class QueryError(RuntimeError):
    pass


def _require_env(keys: list[str]) -> dict[str, str]:
    missing = [key for key in keys if not os.getenv(key)]
    if missing:
        raise CreateEngineError(f"Missing environment variables: {', '.join(missing)}")
    return {key: os.getenv(key, "") for key in keys}


@cache
def create_db_engine(database: DatabaseAlias):
    from sqlalchemy import create_engine

    try:
        if database is DatabaseAlias.MIDAS:
            env = _require_env(
                ["MIDAS_DRIVER", "MIDAS_SERVER", "MIDAS_USER", "MIDAS_PASSWORD"]
            )
            conn_str = (
                f"DRIVER={{{env['MIDAS_DRIVER']}}};"
                f"SERVER={env['MIDAS_SERVER']};"
                "DATABASE=master;"
                f"UID={env['MIDAS_USER']};"
                f"PWD={env['MIDAS_PASSWORD']};"
                "Encrypt=no;"
            )
            return create_engine(
                f"mssql+pyodbc:///?odbc_connect={quote_plus(conn_str)}"
            )

        if database is DatabaseAlias.POSTGRES:
            env = _require_env(
                [
                    "POSTGRE_TA_HOST",
                    "POSTGRE_TA_DATABASE",
                    "POSTGRE_TA_PORT",
                    "POSTGRE_TA_USER",
                    "POSTGRE_TA_PASSWORD",
                ]
            )
            user = quote_plus(env["POSTGRE_TA_USER"])
            password = quote_plus(env["POSTGRE_TA_PASSWORD"])
            host = env["POSTGRE_TA_HOST"]
            port = int(env["POSTGRE_TA_PORT"])
            database_name = env["POSTGRE_TA_DATABASE"]
            url = (
                f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database_name}"
                "?connect_timeout=10&application_name=etl"
            )
            return create_engine(
                url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                future=True,
            )

        if database is DatabaseAlias.JDE:
            env = _require_env(["ORACLE_DSN", "ORACLE_USER", "ORACLE_PASSWORD"])
            url = (
                f"oracle+oracledb://{env['ORACLE_USER']}:{env['ORACLE_PASSWORD']}"
                f"@/?dsn={env['ORACLE_DSN']}"
            )
            return create_engine(
                url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                future=True,
            )

        if database is DatabaseAlias.SISCORT:
            env = _require_env(
                [
                    "SISCORT_DRIVER",
                    "SISCORT_SERVER",
                    "SISCORT_DATABASE",
                    "SISCORT_USER",
                    "SISCORT_PASSWORD",
                ]
            )
            conn_str = (
                f"DRIVER={{{env['SISCORT_DRIVER']}}};"
                f"SERVER={env['SISCORT_SERVER']};"
                f"DATABASE={env['SISCORT_DATABASE']};"
                f"UID={env['SISCORT_USER']};"
                f"PWD={env['SISCORT_PASSWORD']};"
                "Encrypt=no;"
                "TrustServerCertificate=yes;"
                "Timeout=10;"
            )
            return create_engine(
                f"mssql+pyodbc:///?odbc_connect={quote_plus(conn_str)}",
                pool_pre_ping=True,
            )

        raise CreateEngineError(f"Unsupported database: {database}")

    except Exception as exc:
        raise CreateEngineError(
            f"Could not create engine for {database}: {exc}"
        ) from exc


def _build_stmt(query: str, params: Mapping[str, Any] | None = None):
    from sqlalchemy import bindparam, text

    stmt = text(query)

    for key, value in (params or {}).items():
        if isinstance(value, (list, tuple, set)):
            stmt = stmt.bindparams(bindparam(key, expanding=True))

    return stmt


def fetch_dataframe_stream(
    *,
    engine,
    query: str,
    params: Mapping[str, Any] | None = None,
    chunksize: int = 5_000,
    parse_dates: list[str] | None = None,
) -> Iterable:
    import pandas as pd

    stmt = _build_stmt(query, params)

    try:
        with engine.connect().execution_options(stream_results=True) as conn:
            result = conn.execute(stmt, params or {})
            cursor = getattr(result, "cursor", None)
            if cursor:
                cursor.arraysize = chunksize

            columns = list(result.keys())

            while True:
                rows = result.fetchmany(chunksize)
                if not rows:
                    break

                df = pd.DataFrame.from_records(rows, columns=columns)

                if parse_dates:
                    df[parse_dates] = df[parse_dates].apply(
                        pd.to_datetime,
                        errors="coerce",
                    )

                yield df

    except Exception as exc:
        raise QueryError("Could not execute streaming query") from exc


def fetch_dataframe_batch(
    *,
    engine,
    query: str,
    params: Mapping[str, Any] | None = None,
    parse_dates: list[str] | None = None,
):
    import pandas as pd

    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            return pd.read_sql(
                _build_stmt(query, params),
                conn,
                params=params,
                parse_dates=parse_dates,
            )

    except Exception as exc:
        raise QueryError("Could not execute query") from exc
