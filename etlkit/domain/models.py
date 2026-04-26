from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Generic, TypeVar
from uuid import uuid4

from etlkit.pipeline import PipelineSummary, ValidationResult

T = TypeVar("T")

__all__ = ["Batch", "PipelineContext", "PipelineRunSummary", "ValidationResult"]


@dataclass(frozen=True, slots=True)
class Batch(Generic[T]):
    id: str
    sequence: int
    data: T
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PipelineContext:
    pipeline_name: str
    run_id: str
    started_at: datetime

    @classmethod
    def create(cls, pipeline_name: str) -> PipelineContext:
        return cls(
            pipeline_name=pipeline_name,
            run_id=str(uuid4()),
            started_at=datetime.now(UTC),
        )


PipelineRunSummary = PipelineSummary
