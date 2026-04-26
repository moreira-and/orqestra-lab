# etlkit Examples

`etlkit` has one core idea:

```text
fetch -> transform -> validate -> save
```

The public API should stay small and predictable. Adapters handle external
systems.

## In-Memory Example

```bash
make run-example
```

Source file:

```text
examples/basic_pipeline.py
```

## Trino Example

Start the local Trino lab and run the example:

```bash
make etl-example
```

Source file:

```text
examples/trino_pipeline.py
```

The example:

1. Creates a small table in the Trino `memory` catalog.
2. Uses `TrinoFetcher` to read batches.
3. Runs the standard `Pipeline`.
4. Saves each fetched batch through a simple Python repository.

## Trino as Write Engine

Use `TrinoRepository` for set-based writes:

```python
from etlkit.infrastructure.trino import TrinoRepository, TrinoWritePlan

TrinoRepository().save(
    TrinoWritePlan(
        target_table="iceberg.analytics.daily_sales",
        source_sql="""
            SELECT sale_date, sku, sum(amount) AS amount
            FROM staging.sales
            GROUP BY sale_date, sku
        """,
        mode="create_or_replace_table_as",
        table_properties={"format": "PARQUET"},
    )
)
```

This is the preferred Trino pattern. Keep Python out of the row-by-row write
path.

## Pandera Validation

Use Pandera in a validator when the pipeline moves pandas DataFrames:

```python
import pandera.pandas as pa

from etlkit import ValidationResult


class PanderaValidator:
    def __init__(self, schema: pa.DataFrameSchema) -> None:
        self.schema = schema

    def validate(self, data):
        validated = self.schema.validate(data)
        return ValidationResult(valid=validated)
```

Keep catalog-specific SQL, Pandera schemas, and destination repositories outside
the core pipeline. The core should stay boring.
