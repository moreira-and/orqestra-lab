from etlkit.infrastructure.trino import TrinoConfig


def test_trino_config_reads_environment(monkeypatch):
    monkeypatch.setenv("TRINO_HOST", "trino.local")
    monkeypatch.setenv("TRINO_PORT", "8443")
    monkeypatch.setenv("TRINO_USER", "runner")
    monkeypatch.setenv("TRINO_CATALOG", "iceberg")
    monkeypatch.setenv("TRINO_SCHEMA", "analytics")
    monkeypatch.setenv("TRINO_HTTP_SCHEME", "https")
    monkeypatch.setenv("TRINO_SOURCE", "ci")
    monkeypatch.setenv("TRINO_TIMEOUT_SECONDS", "45")

    config = TrinoConfig.from_env()

    assert config.host == "trino.local"
    assert config.port == 8443
    assert config.user == "runner"
    assert config.catalog == "iceberg"
    assert config.schema == "analytics"
    assert config.http_scheme == "https"
    assert config.source == "ci"
    assert config.request_timeout_seconds == 45


def test_trino_config_builds_connection_kwargs():
    config = TrinoConfig(host="localhost", port=8080, user="etlkit")

    assert config.connection_kwargs()["host"] == "localhost"
    assert config.connection_kwargs()["port"] == 8080
    assert config.connection_kwargs()["user"] == "etlkit"
