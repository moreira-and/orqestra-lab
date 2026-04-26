from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from etlkit.pipeline import ValidationResult

T = TypeVar("T")


@dataclass(slots=True)
class InMemoryFetcher(Generic[T]):
    batches: Iterable[T]

    def fetch(self) -> Iterable[T]:
        yield from self.batches


@dataclass(frozen=True, slots=True)
class PassthroughTransformer(Generic[T]):
    def transform(self, data: T) -> T:
        return data


@dataclass(frozen=True, slots=True)
class AcceptAllValidator(Generic[T]):
    def validate(self, data: T) -> ValidationResult[T, object]:
        return ValidationResult(valid=data)


@dataclass(slots=True)
class CollectingRepository(Generic[T]):
    items: list[T] = field(default_factory=list)

    def save(self, data: T) -> None:
        self.items.append(data)


@dataclass(slots=True)
class CollectingQuarantine(Generic[T]):
    items: list[T] = field(default_factory=list)

    def save(self, data: T) -> None:
        self.items.append(data)


InMemoryBatchSource = InMemoryFetcher
CollectingSink = CollectingRepository
CollectingQuarantineSink = CollectingQuarantine
