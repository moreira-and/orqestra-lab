# QUERY SELECT GUARDRAILS

## Objective

Ensure that generated SQL queries are **strictly read-only** and **cannot modify database state**.

The query must behave as a **pure data retrieval statement**.

This specification is **SQL dialect agnostic** and must apply regardless of database engine (PostgreSQL, Oracle, SQL Server, MySQL, BigQuery, Snowflake, etc).

If any rule is violated the system **must immediately reject the query**.

---

# Rule 1 — Allowed Statement Types

Only the following top-level statements are permitted:

- `SELECT`
- `WITH ... SELECT` (CTE)
- `EXPLAIN SELECT` (optional)
- `DESCRIBE SELECT` (optional depending on engine)

No other statement type is allowed.

---

# Rule 2 — Strict Read-Only Guarantee

The query **must not perform any operation that can alter data, schema, metadata, sessions, permissions, or system state**.

The query must be equivalent to a **pure SELECT projection over existing data**.

---

# Rule 3 — Prohibited Data Modification Commands

The query must **never contain** any of the following commands:

## DML — Data Manipulation

- INSERT
- UPDATE
- DELETE
- MERGE
- UPSERT
- REPLACE
- LOAD
- COPY INTO
- BULK INSERT

## DDL — Schema Manipulation

- CREATE
- ALTER
- DROP
- TRUNCATE
- RENAME

## Administrative / Session

- GRANT
- REVOKE
- COMMIT
- ROLLBACK
- SAVEPOINT
- SET
- USE
- CALL
- EXEC
- EXECUTE
- RUN
- BEGIN
- START TRANSACTION

---

# Rule 4 — Prohibited Side-Effect Constructs

Even inside SELECT statements the following are forbidden:

## Write-Side SELECT Variants

- SELECT INTO
- INSERT INTO ... SELECT
- CREATE TABLE AS SELECT (CTAS)
- CREATE VIEW AS SELECT
- CREATE MATERIALIZED VIEW
- REFRESH MATERIALIZED VIEW

## Table Modifying Functions

Any function known to write data or alter state must be rejected.

Examples:

- stored procedures
- user-defined procedures
- system procedures

---

# Rule 5 — Multi-Statement Queries Forbidden

The query must contain **exactly one SQL statement**.

Disallowed:

```

SELECT * FROM table;
DELETE FROM table;

```

Disallowed:

```

SELECT * FROM table; SELECT * FROM table2;

```

---

# Rule 6 — Forbidden Query Chaining

The query must not contain statement separators:

- `;`
- `GO`
- `$$` blocks
- procedural blocks

---

# Rule 7 — No Transaction Blocks

The query must not include:

- BEGIN
- TRANSACTION
- COMMIT
- ROLLBACK

---

# Rule 8 — No Procedural SQL

Disallowed constructs include:

- DO blocks
- BEGIN ... END
- PL/SQL blocks
- T-SQL blocks
- Stored procedure calls

---

# Rule 9 — No Temporary Object Creation

The query must not create any temporary structure.

Forbidden patterns:

- CREATE TEMP TABLE
- CREATE TEMPORARY TABLE
- CREATE GLOBAL TEMP TABLE
- CREATE LOCAL TEMP TABLE
- CREATE TABLE #temp
- CREATE TABLE temp

---

# Rule 10 — No Materialization Commands

Forbidden:

- CREATE MATERIALIZED VIEW
- REFRESH MATERIALIZED VIEW
- CLUSTER
- ANALYZE
- VACUUM

---

# Rule 11 — No Permission Operations

Forbidden:

- GRANT
- REVOKE
- ALTER ROLE
- CREATE USER
- DROP USER

---

# Rule 12 — No File System Operations

Forbidden commands:

- COPY TO FILE
- COPY FROM FILE
- EXPORT
- IMPORT
- UNLOAD
- LOAD DATA

---

# Rule 13 — No External System Calls

Forbidden:

- CALL
- EXEC
- EXECUTE
- RUN
- SYSTEM

---

# Rule 14 — No Database Context Switching

Forbidden:

- USE database
- SET database
- SET search_path
- SET ROLE

---

# Rule 15 — No Locking or Blocking Operations

Forbidden:

- LOCK TABLE
- SELECT ... FOR UPDATE
- SELECT ... FOR SHARE

The query must never lock resources.

---

# Rule 16 — Subqueries Must Also Be Safe

All nested queries must obey the same rules.

Forbidden example:

```

SELECT *
FROM (
DELETE FROM users RETURNING *
)

```

---

# Rule 17 — No Mutation via Functions

Queries must not call functions that can mutate data.

Examples:

- write-enabled stored procedures
- database job triggers
- system maintenance routines

---

# Rule 18 — Query Must Be Deterministic Read

The query must:

- only read existing tables
- not generate side effects
- not change database state

---

# Rule 19 — No Dynamic SQL

Forbidden constructs:

- EXECUTE IMMEDIATE
- dynamic procedure calls
- SQL built inside stored blocks

---

# Rule 20 — Enforcement Rule

If **any prohibited keyword or pattern** is detected the system must return:

```

ERROR: query_contains_forbidden_operation

```

---

# Rule 21 — Validation Checklist

Before executing a query confirm:

| Check | Required |
|------|------|
Starts with SELECT or WITH | YES |
Single statement | YES |
No DML | YES |
No DDL | YES |
No transactions | YES |
No procedures | YES |
No temp objects | YES |
No permissions changes | YES |
No file IO | YES |
No locking | YES |

All checks must pass.

---

# Result

A valid query must be equivalent to:

```

SELECT ...
FROM ...
JOIN ...
WHERE ...
GROUP BY ...
HAVING ...
ORDER BY ...

```

or

```

WITH cte AS (...)
SELECT ...

```

Nothing else is permitted.
