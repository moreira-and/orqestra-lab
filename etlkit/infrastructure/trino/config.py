from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


def _env(prefix: str, name: str, default: str) -> str:
    return os.getenv(f"{prefix}{name}", default)


@dataclass(frozen=True, slots=True)
class TrinoConfig:
    host: str = "localhost"
    port: int = 8080
    user: str = "etlkit"
    catalog: str = "memory"
    schema: str = "default"
    http_scheme: str = "http"
    source: str = "etlkit"
    request_timeout_seconds: float = 30.0
    session_properties: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_env(cls, prefix: str = "TRINO_") -> TrinoConfig:
        return cls(
            host=_env(prefix, "HOST", "localhost"),
            port=int(_env(prefix, "PORT", "8080")),
            user=_env(prefix, "USER", os.getenv("USERNAME", "etlkit")),
            catalog=_env(prefix, "CATALOG", "memory"),
            schema=_env(prefix, "SCHEMA", "default"),
            http_scheme=_env(prefix, "HTTP_SCHEME", "http"),
            source=_env(prefix, "SOURCE", "etlkit"),
            request_timeout_seconds=float(_env(prefix, "TIMEOUT_SECONDS", "30")),
        )

    def connection_kwargs(self) -> dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "catalog": self.catalog,
            "schema": self.schema,
            "http_scheme": self.http_scheme,
            "source": self.source,
            "request_timeout": self.request_timeout_seconds,
            "session_properties": self.session_properties,
        }
