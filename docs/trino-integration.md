# etlkit Trino Integration

This document explains how `etlkit` integrates with the local
`services/trino-lab` service.

## Repository Layout

```text
root/
  etlkit/
    infrastructure/
      trino/
        client.py
        config.py
        fetcher.py
        repository.py
        sql.py
  services/
    trino-lab/
    airflow-lab/
```

`etlkit` does not import from `services/`. The Python package must remain
portable. Local service orchestration belongs to `Makefile` and `scripts/`.

## Integration Strategy

The default integration uses the official Python `trino` client through a thin
adapter:

- `TrinoConfig`: reads connection settings from environment variables.
- `TrinoClient`: executes SQL, fetches rows, and fetches batches.
- `TrinoFetcher`: implements the `etlkit` fetcher protocol.
- `TrinoRepository`: persists Trino-to-Trino workloads through SQL plans.

SQLAlchemy is not the default for this adapter. It is useful when a project
already standardizes on SQLAlchemy engines, but Trino ETL usually needs explicit
SQL control for CTAS, Iceberg writes, MERGE behavior, and catalog-specific
properties.

## Configuration

Root `.env` variables:

```env
TRINO_HOST=localhost
TRINO_PORT=8080
TRINO_USER=etlkit
TRINO_CATALOG=memory
TRINO_SCHEMA=default
TRINO_HTTP_SCHEME=http
TRINO_SOURCE=etlkit
TRINO_TIMEOUT_SECONDS=30
```

`services/trino-lab/.env` controls Docker ports and service internals. The root
adapter uses `TRINO_PORT`; the lab defaults `TRINO_SINGLE_PORT` to `8080`.

## Local Commands

```bash
make trino-up
make trino-test
make etl-smoke
make etl-example
make trino-down
```

`make trino-up` creates `services/trino-lab/.env` from the service template when
missing, renders service configuration, starts Docker Compose, and waits for
`/v1/info`.

## Fetch Example

```python
from etlkit.infrastructure.trino import TrinoConfig, TrinoFetcher

fetcher = TrinoFetcher(
    query="SELECT * FROM tpch.tiny.nation LIMIT 100",
    config=TrinoConfig.from_env(),
    batch_size=10_000,
    as_dataframe=True,
)

for dataframe in fetcher.fetch():
    print(dataframe)
```

Use `as_dataframe=False` to receive `list[dict[str, object]]` batches instead of
pandas DataFrames.

## Persist Example

```python
from etlkit.infrastructure.trino import TrinoRepository, TrinoWritePlan

repository = TrinoRepository()
repository.save(
    TrinoWritePlan(
        target_table="iceberg.analytics.orders",
        source_sql="SELECT * FROM staging.orders",
        mode="create_table_as",
        table_properties={"format": "PARQUET"},
    )
)
```

Supported modes:

- `insert_select`: `INSERT INTO target SELECT ...`
- `create_table_as`: `CREATE TABLE target AS SELECT ...`
- `create_or_replace_table_as`: `DROP TABLE IF EXISTS`, then CTAS
- `merge`: executes an explicit MERGE SQL statement supplied by the caller

## Trino Write Limits

Do not treat Trino like a row-oriented OLTP database. Trino is a query engine.
For writes, prefer set-based SQL:

- CTAS for full refreshes and materialized outputs.
- `INSERT INTO ... SELECT ...` for append loads.
- `MERGE` only when the catalog supports it, commonly Iceberg.

Avoid row-by-row inserts from Python. If Python DataFrames must be written,
stage them through object storage, a database table, or a connector-native bulk
path, then use Trino for the final set-based operation.

## Tests

Unit tests cover config parsing and SQL generation. Integration tests are
explicitly opt-in:

```bash
make trino-test
```

The target starts `services/trino-lab`, sets `TRINO_INTEGRATION=1`, and runs
`tests/integration/test_trino_integration.py`.

## Airflow Compatibility

`services/airflow-lab` is intentionally not imported by `etlkit`. Future Airflow
support should live in a separate adapter package or module that depends on
`etlkit`, not the other way around.

Recommended future boundary:

```text
etlkit-airflow/
  operators/
  dags/
  hooks/
```

That keeps the core usable in scripts, tests, notebooks, CI, and Airflow without
making Airflow a transitive runtime dependency for every user.
