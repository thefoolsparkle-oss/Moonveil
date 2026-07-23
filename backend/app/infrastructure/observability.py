"""Small structured logging helper for the phase-2 local runtime."""

from __future__ import annotations

import json
import logging
from typing import Any


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")


def log_event(event: str, **fields: Any) -> None:
    logging.getLogger("moonveil").info(
        json.dumps({"event": event, **fields}, ensure_ascii=False, default=str)
    )
