from etlkit.domain import BatchProcessingError


class CreateEngineError(RuntimeError):
    """Raised when a SQLAlchemy engine cannot be created."""


class QueryError(RuntimeError):
    """Raised when a query cannot be executed."""


class ValidationError(RuntimeError):
    """Raised when validation cannot be completed."""


class LoadError(RuntimeError):
    """Raised when data cannot be loaded into a sink."""


__all__ = [
    "BatchProcessingError",
    "CreateEngineError",
    "LoadError",
    "QueryError",
    "ValidationError",
]
