import pytest

from etlkit.infrastructure.trino.sql import (
    quote_identifier,
    quote_table_name,
    render_columns,
    render_properties,
)


def test_quote_table_name_quotes_each_identifier():
    assert quote_table_name("memory.etlkit.target") == '"memory"."etlkit"."target"'


def test_quote_identifier_rejects_unsafe_names():
    with pytest.raises(ValueError):
        quote_identifier("target; drop table x")


def test_render_columns():
    assert render_columns(("id", "status")) == ' ("id", "status")'


def test_render_properties():
    assert (
        render_properties({"format": "PARQUET", "partitioning_enabled": True})
        == ' WITH ("format" = \'PARQUET\', "partitioning_enabled" = true)'
    )
