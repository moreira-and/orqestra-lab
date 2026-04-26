from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def quote_identifier(value: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(f"Invalid Trino identifier: {value!r}")
    return f'"{value}"'


def quote_table_name(value: str) -> str:
    parts = value.split(".")
    if not 1 <= len(parts) <= 3:
        raise ValueError(f"Invalid Trino table name: {value!r}")
    return ".".join(quote_identifier(part) for part in parts)


def render_columns(columns: tuple[str, ...] | list[str] | None) -> str:
    if not columns:
        return ""
    return f" ({', '.join(quote_identifier(column) for column in columns)})"


def render_properties(properties: Mapping[str, Any] | None) -> str:
    if not properties:
        return ""

    rendered = []
    for key, value in properties.items():
        if isinstance(value, str):
            rendered.append(f"{quote_identifier(key)} = '{value}'")
        elif isinstance(value, bool):
            rendered.append(f"{quote_identifier(key)} = {str(value).lower()}")
        elif isinstance(value, int | float):
            rendered.append(f"{quote_identifier(key)} = {value}")
        else:
            raise TypeError(f"Unsupported Trino table property value: {key}={value!r}")

    return f" WITH ({', '.join(rendered)})"
