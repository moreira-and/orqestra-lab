from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class LoggingObserver:
    logger: logging.Logger = field(
        default_factory=lambda: logging.getLogger("etlkit.pipeline")
    )
    level: int = logging.INFO

    def emit(
        self,
        event_name: str,
        attributes: Mapping[str, Any] | None = None,
    ) -> None:
        attrs = " ".join(
            f"{key}={value}" for key, value in sorted((attributes or {}).items())
        )
        message = f"event={event_name}"
        if attrs:
            message = f"{message} {attrs}"

        self.logger.log(self.level, message)
