from __future__ import annotations

import importlib
import logging

logger = logging.getLogger(__name__)

_LAZY_ATTRS = {
    "DatabaseAlias": "etlkit.infra.database_alias",
    "PostgresWriter": "etlkit.infra.postgres_writer",
    "create_db_engine": "etlkit.infra.create_db_engine",
    "fetch_dataframe_batch": "etlkit.infra.fetch_dataframe",
    "fetch_dataframe_stream": "etlkit.infra.fetch_dataframe",
}

__all__ = [
    "DatabaseAlias",
    "PostgresWriter",
    "create_db_engine",
    "fetch_dataframe_batch",
    "fetch_dataframe_stream",
]


def __getattr__(name: str):
    if name in _LAZY_ATTRS:
        module = importlib.import_module(_LAZY_ATTRS[name])
        value = getattr(module, name)
        globals()[name] = value
        return value

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
