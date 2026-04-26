import os
from functools import cache
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from .database_alias import DatabaseAlias
from .exceptions import CreateEngineError


def _require_env(keys: list[str]) -> dict[str, str]:
    missing = [k for k in keys if not os.getenv(k)]
    if missing:
        raise CreateEngineError(f"Variáveis de ambiente ausentes: {', '.join(missing)}")
    return {k: os.getenv(k, "") for k in keys}


# ----------------------------
# str → sqlalchemy Engine
# ----------------------------
@cache
def create_db_engine(database: DatabaseAlias) -> Engine:
    try:
        if database is DatabaseAlias.MIDAS:
            return _create_midas_engine()

        if database is DatabaseAlias.POSTGRES:
            return _create_postgres_engine()

        if database is DatabaseAlias.JDE:
            return _create_oracle_engine()

        if database is DatabaseAlias.SISCORT:
            return _create_siscort_engine()

        raise CreateEngineError(f"Database não suportado: {database}")

    except Exception as ex:
        raise CreateEngineError(f"Erro ao criar engine para {database}: {ex}") from ex


def _create_midas_engine() -> Engine:

    env = _require_env(
        [
            "MIDAS_DRIVER",  # ex: ODBC Driver 17 for SQL Server  (ou 18/Current)
            "MIDAS_SERVER",  # ex: myserver,1433  ou  myserver\\instancia
            "MIDAS_USER",
            "MIDAS_PASSWORD",
        ]
    )

    conn_str = (
        f"DRIVER={{{env['MIDAS_DRIVER']}}};"
        f"SERVER={env['MIDAS_SERVER']};"
        "DATABASE=master;"
        f"UID={env['MIDAS_USER']};"
        f"PWD={env['MIDAS_PASSWORD']};"
        "Encrypt=no;"
    )

    params = quote_plus(conn_str)

    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}")


def _create_postgres_engine() -> Engine:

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
    pwd = quote_plus(env["POSTGRE_TA_PASSWORD"])
    host = env["POSTGRE_TA_HOST"]
    port = int(env["POSTGRE_TA_PORT"])
    db = env["POSTGRE_TA_DATABASE"]

    url = (
        f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}"
        "?connect_timeout=10&application_name=etl"
    )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        future=True,
    )


def _create_oracle_engine() -> Engine:

    env = _require_env(
        [
            "ORACLE_DSN",
            "ORACLE_USER",
            "ORACLE_PASSWORD",
        ]
    )

    user = env["ORACLE_USER"]
    pwd = env["ORACLE_PASSWORD"]
    dsn = env["ORACLE_DSN"]

    url = f"oracle+oracledb://{user}:{pwd}@/?dsn={dsn}"

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        future=True,
    )


def _create_siscort_engine() -> Engine:
    env = _require_env(
        [
            "SISCORT_DRIVER",  # ex: ODBC Driver 17 for SQL Server  (ou 18/Current)
            "SISCORT_SERVER",  # ex: myserver,1433  ou  myserver\\instancia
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

    params = quote_plus(conn_str)

    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", pool_pre_ping=True)
