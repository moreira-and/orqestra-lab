from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class NoTransformation:
    def transform(self, data):
        return data


class TransformationPipeline:
    def __init__(self, steps: list[Any]) -> None:
        self.steps = steps

    def transform(self, data):
        current = data
        for step in self.steps:
            current = step.transform(current)
        return current


@dataclass(frozen=True, slots=True)
class NormalizeStrings:
    pa_schema: Any
    columns: list[str] | None = None

    def transform(self, df):
        import pandas as pd

        result = df.copy()
        string_columns = [
            name
            for name, column in self.pa_schema.columns.items()
            if str(column.dtype) in {"string", "object"}
        ]

        if self.columns is not None:
            allowed = set(self.columns)
            string_columns = [column for column in string_columns if column in allowed]

        for column in [column for column in string_columns if column in result.columns]:
            series = result[column].astype("string")
            result[column] = (
                series.str.strip()
                .str.replace(r"\s+", " ", regex=True)
                .replace("", pd.NA)
            )

        return result


@dataclass(frozen=True, slots=True)
class NormalizeDates:
    pa_schema: Any
    columns: list[str] | None = None
    min_year: int = 1900

    def transform(self, df):
        import pandas as pd

        result = df.copy()
        date_columns = [
            name
            for name, column in self.pa_schema.columns.items()
            if "datetime" in str(column.dtype).lower()
        ]

        if self.columns is not None:
            allowed = set(self.columns)
            date_columns = [column for column in date_columns if column in allowed]

        min_date = pd.Timestamp(f"{self.min_year}-01-01")

        for column in [column for column in date_columns if column in result.columns]:
            series = result[column]
            if pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(
                series
            ):
                series = (
                    series.astype("string")
                    .str.strip()
                    .str.replace(r"\s+", " ", regex=True)
                    .replace("", pd.NA)
                )

            result[column] = pd.to_datetime(series, errors="coerce").where(
                lambda values: values >= min_date
            )

        return result


@dataclass(frozen=True, slots=True)
class DeduplicateBySubset:
    subset: list[str]
    order_by: list[str]

    def transform(self, df):
        result = df.copy()
        result = result.dropna(subset=self.subset)
        result = result.sort_values(self.order_by, ascending=False)
        return result.groupby(self.subset, as_index=False, sort=False).first()


PipelineTransformer = TransformationPipeline
