from __future__ import annotations

from datetime import date


def to_julian_cyyddd(value: date) -> int:
    year = value.year
    day_of_year = int(value.strftime("%j"))
    return (year - 1900) * 1000 + day_of_year
