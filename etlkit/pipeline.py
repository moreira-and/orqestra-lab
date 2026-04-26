from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from time import perf_counter
from typing import Any, Generic, Protocol, TypeVar, cast
from uuid import uuid4

from .exceptions import PipelineError

RawT = TypeVar("RawT")
TransformedT = TypeVar("TransformedT")
ValidT = TypeVar("ValidT")
InvalidT = TypeVar("InvalidT")
RawT_co = TypeVar("RawT_co", covariant=True)
RawT_contra = TypeVar("RawT_contra", contravariant=True)
TransformedT_co = TypeVar("TransformedT_co", covariant=True)
TransformedT_contra = TypeVar("TransformedT_contra", contravariant=True)
ValidT_co = TypeVar("ValidT_co", covariant=True)
ValidT_contra = TypeVar("ValidT_contra", contravariant=True)
InvalidT_co = TypeVar("InvalidT_co", covariant=True)
InvalidT_contra = TypeVar("InvalidT_contra", contravariant=True)


class ErrorPolicy(StrEnum):
    FAIL_FAST = "fail_fast"
    CONTINUE = "continue"


@dataclass(frozen=True, slots=True)
class ValidationResult(Generic[ValidT_co, InvalidT_co]):
    valid: ValidT_co | None
    invalid: InvalidT_co | None = None


@dataclass(frozen=True, slots=True)
class PipelineSummary:
    pipeline_name: str
    run_id: str
    batches_fetched: int
    batches_succeeded: int
    batches_skipped: int
    batches_failed: int
    duration_seconds: float


class Fetcher(Protocol[RawT_co]):
    def fetch(self) -> Iterable[RawT_co]: ...


class Transformer(Protocol[RawT_contra, TransformedT_co]):
    def transform(self, data: RawT_contra) -> TransformedT_co: ...


class Validator(Protocol[TransformedT_contra, ValidT_co, InvalidT_co]):
    def validate(
        self,
        data: TransformedT_contra,
    ) -> (
        ValidationResult[ValidT_co, InvalidT_co]
        | tuple[ValidT_co | None, InvalidT_co | None]
    ): ...


class Repository(Protocol[ValidT_contra]):
    def save(self, data: ValidT_contra) -> None: ...


class Quarantine(Protocol[InvalidT_contra]):
    def save(self, data: InvalidT_contra) -> None: ...


class SchemaManager(Protocol):
    def prepare(self) -> None: ...


class IdentityTransformer(Generic[RawT]):
    def transform(self, data: RawT) -> RawT:
        return data


class AcceptAllValidator(Generic[TransformedT]):
    def validate(
        self,
        data: TransformedT,
    ) -> ValidationResult[TransformedT, object]:
        return ValidationResult(valid=data)


class Pipeline(Generic[RawT, TransformedT, ValidT, InvalidT]):
    """Simple batch pipeline: fetch -> transform -> validate -> save."""

    def __init__(
        self,
        *,
        name: str,
        fetcher: Fetcher[RawT],
        repository: Repository[ValidT],
        transformer: Transformer[RawT, TransformedT] | None = None,
        validator: Validator[TransformedT, ValidT, InvalidT] | None = None,
        quarantine: Quarantine[InvalidT] | None = None,
        schema_manager: SchemaManager | None = None,
        logger: logging.Logger | None = None,
        error_policy: ErrorPolicy = ErrorPolicy.FAIL_FAST,
    ) -> None:
        self.name = name
        self.fetcher = fetcher
        self.transformer: Transformer[RawT, TransformedT] = transformer or cast(
            Transformer[RawT, TransformedT],
            IdentityTransformer(),
        )
        self.validator: Validator[TransformedT, ValidT, InvalidT] = validator or cast(
            Validator[TransformedT, ValidT, InvalidT],
            AcceptAllValidator(),
        )
        self.repository = repository
        self.quarantine = quarantine
        self.schema_manager = schema_manager
        self.logger = logger or logging.getLogger(f"etlkit.{name}")
        self.error_policy = error_policy

    def run(self) -> PipelineSummary:
        run_id = str(uuid4())
        started_at = perf_counter()
        fetched = succeeded = skipped = failed = 0

        self._log("pipeline", "started", run_id=run_id)

        if self.schema_manager is not None:
            self._run_once("prepare", self.schema_manager.prepare, run_id=run_id)

        iterator = iter(self.fetcher.fetch())

        while True:
            try:
                batch = next(iterator)
            except StopIteration:
                break
            except Exception as exc:
                failed += 1
                self._handle_error(
                    exc,
                    stage="fetch",
                    batch_number=None,
                    run_id=run_id,
                )
                if self.error_policy == ErrorPolicy.FAIL_FAST:
                    raise
                continue

            fetched += 1
            batch_number = fetched

            if self._is_empty(batch):
                skipped += 1
                self._log(
                    "batch",
                    "skipped",
                    run_id=run_id,
                    batch=batch_number,
                    reason="empty",
                )
                continue

            try:
                transformed = self._run_stage(
                    "transform",
                    self.transformer.transform,
                    batch,
                    run_id=run_id,
                    batch_number=batch_number,
                )
                validation = self._run_stage(
                    "validate",
                    self.validator.validate,
                    transformed,
                    run_id=run_id,
                    batch_number=batch_number,
                )
                result = self._as_validation_result(validation)

                if self.quarantine is not None and not self._is_empty(result.invalid):
                    self._run_stage(
                        "quarantine",
                        self.quarantine.save,
                        result.invalid,
                        run_id=run_id,
                        batch_number=batch_number,
                    )

                if not self._is_empty(result.valid):
                    self._run_stage(
                        "save",
                        self.repository.save,
                        result.valid,
                        run_id=run_id,
                        batch_number=batch_number,
                    )

                succeeded += 1
                self._log(
                    "batch",
                    "success",
                    run_id=run_id,
                    batch=batch_number,
                )

            except Exception:
                failed += 1
                if self.error_policy == ErrorPolicy.FAIL_FAST:
                    raise

        summary = PipelineSummary(
            pipeline_name=self.name,
            run_id=run_id,
            batches_fetched=fetched,
            batches_succeeded=succeeded,
            batches_skipped=skipped,
            batches_failed=failed,
            duration_seconds=round(perf_counter() - started_at, 6),
        )
        self._log(
            "pipeline",
            "finished",
            run_id=run_id,
            fetched=fetched,
            succeeded=succeeded,
            skipped=skipped,
            failed=failed,
            duration_seconds=summary.duration_seconds,
        )
        return summary

    def _run_once(self, stage: str, func, *, run_id: str) -> None:
        started_at = perf_counter()
        self._log(stage, "started", run_id=run_id)
        try:
            func()
        except Exception as exc:
            self._handle_error(exc, stage=stage, batch_number=None, run_id=run_id)
            raise
        self._log(
            stage,
            "success",
            run_id=run_id,
            duration_seconds=round(perf_counter() - started_at, 6),
        )

    def _run_stage(
        self,
        stage: str,
        func,
        data: Any,
        *,
        run_id: str,
        batch_number: int,
    ) -> Any:
        started_at = perf_counter()
        self._log(stage, "started", run_id=run_id, batch=batch_number)
        try:
            result = func(data)
        except Exception as exc:
            self._handle_error(
                exc,
                stage=stage,
                batch_number=batch_number,
                run_id=run_id,
            )
            raise
        self._log(
            stage,
            "success",
            run_id=run_id,
            batch=batch_number,
            duration_seconds=round(perf_counter() - started_at, 6),
        )
        return result

    def _handle_error(
        self,
        exc: Exception,
        *,
        stage: str,
        batch_number: int | None,
        run_id: str,
    ) -> None:
        self._log(
            stage,
            "error",
            run_id=run_id,
            batch=batch_number,
            error_type=exc.__class__.__name__,
            error=str(exc),
            level=logging.ERROR,
        )
        if self.error_policy == ErrorPolicy.FAIL_FAST:
            raise PipelineError(
                pipeline_name=self.name,
                stage=stage,
                batch_number=batch_number,
                message="failed",
            ) from exc

    def _as_validation_result(
        self,
        result: ValidationResult[ValidT, InvalidT]
        | tuple[ValidT | None, InvalidT | None],
    ) -> ValidationResult[ValidT, InvalidT]:
        if isinstance(result, ValidationResult):
            return result
        if isinstance(result, tuple) and len(result) == 2:
            valid, invalid = result
            return ValidationResult(valid=valid, invalid=invalid)
        raise TypeError("validator.validate() must return ValidationResult or tuple.")

    def _is_empty(self, value: object) -> bool:
        if value is None:
            return True
        try:
            return hasattr(value, "__len__") and len(value) == 0
        except TypeError:
            return False

    def _log(
        self,
        stage: str,
        status: str,
        *,
        level: int = logging.INFO,
        **attrs: object,
    ) -> None:
        parts = [f"pipeline={self.name}", f"stage={stage}", f"status={status}"]
        for key, value in attrs.items():
            if value is not None:
                parts.append(f"{key}={value}")
        self.logger.log(level, " ".join(parts))
