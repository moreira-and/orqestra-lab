from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Generic, TypeVar
from warnings import warn

from etlkit.pipeline import Pipeline, PipelineSummary

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")
D = TypeVar("D")


class FetcherContract(ABC, Generic[A]):
    def fetch(self) -> Iterable[A]:
        yield from self._fetch()

    @abstractmethod
    def _fetch(self) -> Iterable[A]: ...


class BaseExtractor(ABC, Generic[A]):
    def fetch(self) -> Iterable[A]:
        yield self.extract()

    def extract(self) -> A:
        return self._extract()

    @abstractmethod
    def _extract(self) -> A: ...


class TransformerContract(ABC, Generic[A, B]):
    def transform(self, data: A) -> B:
        return self._transform(data)

    @abstractmethod
    def _transform(self, data: A) -> B: ...


class ValidatorContract(ABC, Generic[B, C, D]):
    def validate(self, data: B) -> tuple[C | None, D | None]:
        return self._validate(data)

    @abstractmethod
    def _validate(self, data: B) -> tuple[C | None, D | None]: ...


class RepositoryContract(ABC, Generic[C]):
    def save(self, data: C) -> None:
        self.load(data)

    def load(self, data: C) -> None:
        self._load(data)

    @abstractmethod
    def _load(self, data: C) -> None: ...


class QuarantineContract(ABC, Generic[D]):
    def save(self, data: D) -> None:
        self.write(data)

    def write(self, data: D) -> None:
        self._write(data)

    @abstractmethod
    def _write(self, data: D) -> None: ...


class ProvisionerContract(ABC):
    def prepare(self) -> None:
        self.ensure_once()

    def ensure_once(self) -> None:
        self._ensure_once()

    @abstractmethod
    def _ensure_once(self) -> None: ...


PersistorContract = RepositoryContract
BaseFetcher = FetcherContract
BaseTransformer = TransformerContract
BaseValidator = ValidatorContract
BaseLoader = RepositoryContract
BaseQuarantine = QuarantineContract


class EtlContract(Generic[A, B, C, D]):
    """Legacy wrapper. New code should use etlkit.Pipeline."""

    def __init__(
        self,
        *,
        name: str,
        fetcher: FetcherContract[A] | BaseExtractor[A],
        transformer: TransformerContract[A, B],
        validator: ValidatorContract[B, C, D],
        persistor: RepositoryContract[C],
        provisioner: ProvisionerContract | None = None,
        quarantine: QuarantineContract[D] | None = None,
    ) -> None:
        warn(
            "EtlContract is deprecated; use etlkit.Pipeline.",
            DeprecationWarning,
            stacklevel=2,
        )
        self._pipeline = Pipeline(
            name=name,
            fetcher=fetcher,
            transformer=transformer,
            validator=validator,
            repository=persistor,
            schema_manager=provisioner,
            quarantine=quarantine,
        )

    def run(self) -> PipelineSummary:
        return self._pipeline.run()


class BaseEtlPipeline(EtlContract[A, B, C, D]):
    def __init__(
        self,
        *,
        name: str,
        extractor: FetcherContract[A] | BaseExtractor[A],
        transformer: TransformerContract[A, B],
        validator: ValidatorContract[B, C, D],
        loader: RepositoryContract[C],
        provisioner: ProvisionerContract | None = None,
        quarantine: QuarantineContract[D] | None = None,
    ) -> None:
        super().__init__(
            name=name,
            fetcher=extractor,
            transformer=transformer,
            validator=validator,
            persistor=loader,
            provisioner=provisioner,
            quarantine=quarantine,
        )
