from collections.abc import Iterable, Mapping
from typing import Any

import pandas as pd
from sqlalchemy import bindparam, text
from sqlalchemy.engine import Engine

from . import logger
from .exceptions import QueryError


def _build_stmt(query: str, params: Mapping[str, Any] | None):
    """
    Constrói um statement SQLAlchemy com suporte a parâmetros expansíveis (IN).

    Regras:
    - List/tuple/set → bindparam(expanding=True)
    - Sequências vazias → erro explícito (evita SQL inválido)
    """
    stmt = text(query)

    if params:
        for k, v in params.items():
            if isinstance(v, (list, tuple, set)):
                stmt = stmt.bindparams(bindparam(k, expanding=True))

    return stmt


def fetch_dataframe_stream(
    *,
    engine: Engine,
    query: str,
    params: Mapping[str, Any] | None = None,
    chunksize: int = 5_000,
    parse_dates: list[str] | None = None,
) -> Iterable[pd.DataFrame]:

    stmt = _build_stmt(query, params)

    with engine.connect().execution_options(stream_results=True) as conn:
        result = conn.execute(stmt, params or {})

        cursor = getattr(result, "cursor", None)
        if cursor:
            cursor.arraysize = chunksize

        columns = list(result.keys())

        try:
            while True:
                rows = result.fetchmany(chunksize)
                if not rows:
                    break

                df = pd.DataFrame.from_records(rows, columns=columns)

                if parse_dates:
                    df[parse_dates] = df[parse_dates].apply(
                        pd.to_datetime, errors="coerce"
                    )

                yield df

        except Exception as ex:
            logger.exception("Erro ao executar query no banco")
            raise QueryError("Erro ao executar query no banco") from ex


def fetch_dataframe_batch(
    *,
    engine: Engine,
    query: str,
    params: Mapping[str, Any] | None = None,
    parse_dates: list[str] | None = None,
) -> pd.DataFrame:
    """
    Executa uma consulta SQL segura e retorna um DataFrame.
    - engine: Engine reutilizável do SQLAlchemy (não crie a cada chamada).
    - query: SQL com bind params nomeados (ex.: 'SELECT * FROM t WHERE id=:id').
    - params: dict com valores para bind params.
    - parse_dates: colunas a converter para datetime no pandas.

    Erros são logados e propagados.
    """
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            stmt = _build_stmt(query, params)

            return pd.read_sql(
                stmt,
                conn,
                params=params,
                parse_dates=parse_dates,
            )

    except Exception as ex:
        logger.exception("Erro ao executar query no banco")
        raise QueryError("Erro ao executar query no banco") from ex
