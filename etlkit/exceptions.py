from __future__ import annotations


class EtlKitError(Exception):
    """Base exception for etlkit errors."""


class PipelineError(EtlKitError):
    """Raised when a pipeline stage fails."""

    def __init__(
        self,
        *,
        pipeline_name: str,
        stage: str,
        batch_number: int | None,
        message: str,
    ) -> None:
        location = f"pipeline={pipeline_name} stage={stage}"
        if batch_number is not None:
            location = f"{location} batch={batch_number}"
        super().__init__(f"{location} {message}")
        self.pipeline_name = pipeline_name
        self.stage = stage
        self.batch_number = batch_number
