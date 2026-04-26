from __future__ import annotations

from typing import Any

from .pipeline import ValidationResult


class NoValidation:
    def validate(self, data):
        return ValidationResult(valid=data)


class PanderaValidator:
    def __init__(self, schema: Any) -> None:
        self.schema = schema.to_schema() if hasattr(schema, "to_schema") else schema

    def validate(self, df):
        import pandas as pd
        import pandera as pa

        if df.empty:
            return ValidationResult(valid=df.copy(), invalid=df.iloc[0:0].copy())

        try:
            valid_df = self.schema.validate(df, lazy=True)
            return ValidationResult(valid=valid_df, invalid=df.iloc[0:0].copy())

        except pa.errors.SchemaErrors as exc:
            failures = exc.failure_cases.copy()
            row_failures = failures.dropna(subset=["index"]).copy()

            if row_failures.empty:
                invalid_df = df.iloc[0:0].copy()
                invalid_df["_validation_errors"] = pd.Series(dtype="object")
                return ValidationResult(valid=df.copy(), invalid=invalid_df)

            errors = (
                row_failures.assign(
                    error=lambda data: (
                        data["column"].astype(str)
                        + ":"
                        + data["check"].astype(str)
                        + " => "
                        + data["failure_case"].astype(str)
                    )
                )
                .groupby("index", sort=False)["error"]
                .agg(list)
            )

            invalid_index = errors.index
            invalid_df = df[df.index.isin(invalid_index)].copy()
            invalid_df["_validation_errors"] = invalid_df.index.map(errors)
            valid_df = df[~df.index.isin(invalid_index)].copy()

            return ValidationResult(valid=valid_df, invalid=invalid_df)
