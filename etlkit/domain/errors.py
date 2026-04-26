from etlkit.exceptions import EtlKitError, PipelineError

__all__ = ["BatchProcessingError", "EtlKitError", "PipelineExecutionError"]


class PipelineExecutionError(PipelineError):
    pass


class BatchProcessingError(PipelineExecutionError):
    def __init__(self, batch_id: int | str, message: str) -> None:
        super().__init__(
            pipeline_name="legacy",
            stage="batch",
            batch_number=int(batch_id) if isinstance(batch_id, int) else None,
            message=message,
        )
        self.batch_id = batch_id
