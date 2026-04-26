from __future__ import annotations

import importlib

_LAZY_ATTRS = {
    "DatabaseAlias": "etlkit.infrastructure.database",
    "PostgresDDLBuilder": "etlkit.infrastructure.postgres",
    "PostgresFullRefreshRepository": "etlkit.infrastructure.postgres",
    "PostgresReplaceByParentRepository": "etlkit.infrastructure.postgres",
    "PostgresSchemaManager": "etlkit.infrastructure.postgres",
    "PostgresWriter": "etlkit.infrastructure.postgres",
    "SqlBatchFetcher": "etlkit.infrastructure.sql",
    "SqlPartitionedFetcher": "etlkit.infrastructure.sql",
    "SqlStreamingFetcher": "etlkit.infrastructure.sql",
    "TrinoClient": "etlkit.infrastructure.trino",
    "TrinoConfig": "etlkit.infrastructure.trino",
    "TrinoFetcher": "etlkit.infrastructure.trino",
    "TrinoRepository": "etlkit.infrastructure.trino",
    "TrinoWritePlan": "etlkit.infrastructure.trino",
    "create_db_engine": "etlkit.infrastructure.database",
    "fetch_dataframe_batch": "etlkit.infrastructure.database",
    "fetch_dataframe_stream": "etlkit.infrastructure.database",
}

__all__ = sorted(_LAZY_ATTRS)


def __getattr__(name: str):
    if name in _LAZY_ATTRS:
        module = importlib.import_module(_LAZY_ATTRS[name])
        value = getattr(module, name)
        globals()[name] = value
        return value

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
