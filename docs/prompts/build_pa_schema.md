# LLM MEMORY — PA_SCHEMA BUILD ENGINE
Input: SQL query
Output: Pandera DataFrameSchema

The task consists in a mandatory stage:
- Generate a Pandera schema strictly derived from the query

The output must contain exactly:

Python code containing the Pandera schema

No explanations, titles, or markdown are allowed outside SQL and Python.
If any rule cannot be satisfied return:

ERROR: <reason>
```

---

# STAGE — PANDERA SCHEMA GENERATION

The schema must be generated strictly from the aliases defined in `QUERY`.

Never infer columns outside the SELECT list.

---

# OUTPUT STRUCTURE

The schema must be exactly:

```python
import pandera as pa

PA_SCHEMA = pa.DataFrameSchema(
    {
        "coluna": pa.Column(tipo, nullable=..., checks=[...], metadata={}),
    },
    strict=True,
    coerce=True,
    checks=[...],
    metadata={
        "indexes": [
            {"columns": [...], "unique": False}
        ],
        "owner": {"team": ""},
        "tags": [],
        "column_groups": {
            "chaves": [],
            "dimensoes": [],
            "medidas": [],
            "datas": [],
            "governanca": []
        }
    },
)
```

---

# TYPE INFERENCE ORDER

Types must be inferred using the following precedence:

1. explicit CAST
2. datetime functions
3. arithmetic operations
4. aggregation behavior
5. boolean logic
6. semantic alias convention
7. fallback → `str`

---

# TYPE MAPPING

| Pattern                   | Type           | metadata           |
| ------------------------- | -------------- | ------------------ |
| *_id                      | str            |                    |
| *_data                    | datetime64[D]  | "pg_type": "DATE"  |
| *_datahora                | datetime64[ns] |                    |
| *_hora                    | str            | "pg_type": "TIME"  |
| is_*                      | bool           |                    |
| valor/preco/custo/receita | float          |                    |
| percentual/taxa           | float          |                    |
| *_quantidade              | int            |                    |
| *_total (count)           | int            |                    |
| *_total (sum monetary)    | float          |                    |
| textual attributes        | str            |                    |

---

# NULLABILITY RULE

Default:

```
nullable=True
```

Only use:

```
nullable=False
```

when the SQL guarantees non-null via:

```
COALESCE
NVL
ISNULL
```

Aggregations are nullable unless protected by these functions.

---

# AUTOMATIC CHECKS

Add checks only when the alias clearly indicates validation.

Email:

```
pa.Check.str_matches(r"^[^@]+@[^@]+\.[^@]+$")
```

CEP:

```
pa.Check.str_matches(r"^\d{5}-?\d{3}$")
```

UF:

```
pa.Check.isin([...])
```

CNPJ:

```
pa.Check.str_matches(r"^\d{14}$")
```

Percentual:

```
pa.Check.ge(0)
pa.Check.le(100)
```

Monetary or quantity:

```
pa.Check.ge(0)
```

String identifiers:

```
pa.Check.str_length(min_value=1)
```

---

# DATAFRAME CHECKS

Add only when there is explicit relational logic between columns.

Examples:

```
data_fim >= data_inicio
total >= subtotal
```

Otherwise:

```
checks=[]
```

---

# INDEX INFERENCE

Add indexes only when clearly identifiable:

Examples:

```
*_id
composite natural keys
date dimensions
```

Never invent unique indexes.

---

# COLUMN GROUP CLASSIFICATION

Classification rules:

```
*_id → chaves
*_data / *_datahora → datas
valor/quantidade/total → medidas
nome/descricao/texto → dimensoes
created_at/updated_at/created_by → governanca
```

---

# COLUMN METADATA

Default:

```
metadata={}
```

Exception:

```
*_hora → metadata={"pg_type": "TIME"}
*_data → metadata={"pg_type": "DATE"}
```

---

# FINAL OUTPUT CONTRACT

The response must contain:

```
<Python schema code>
```

No markdown.

No explanations.

No comments outside SQL.

Python must be valid and executable.