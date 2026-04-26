from __future__ import annotations

import importlib
import logging

from .exceptions import EtlKitError, PipelineError
from .pipeline import (
    AcceptAllValidator,
    ErrorPolicy,
    Fetcher,
    IdentityTransformer,
    Pipeline,
    PipelineSummary,
    Quarantine,
    Repository,
    SchemaManager,
    Transformer,
    ValidationResult,
    Validator,
)

logger = logging.getLogger(__name__)

_LAZY_MODULES = {
    "contracts": "etlkit.contracts",
    "domain": "etlkit.domain",
    "infra": "etlkit.infra",
    "infrastructure": "etlkit.infrastructure",
    "observability": "etlkit.observability",
    "testing": "etlkit.testing",
    "transforms": "etlkit.transforms",
    "validation": "etlkit.validation",
}

__all__ = [
    "AcceptAllValidator",
    "ErrorPolicy",
    "EtlKitError",
    "Fetcher",
    "IdentityTransformer",
    "Pipeline",
    "PipelineError",
    "PipelineSummary",
    "Quarantine",
    "Repository",
    "SchemaManager",
    "Transformer",
    "ValidationResult",
    "Validator",
    "contracts",
    "domain",
    "infra",
    "infrastructure",
    "observability",
    "testing",
    "transforms",
    "validation",
]


def __getattr__(name: str):
    if name in _LAZY_MODULES:
        module = importlib.import_module(_LAZY_MODULES[name])
        globals()[name] = module
        return module

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
