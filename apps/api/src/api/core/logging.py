"""Logging configuration.

A single ``configure_logging`` call, set up at app construction, emits one JSON
object per log line so lines are shippable to Grafana Loki via Promtail. Every
record is stamped with the current request id (pulled from a contextvar) so a
log line can be correlated with the HTTP response that carries the same id.
"""

import json
import logging
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from api.core.config import settings
from api.core.middleware.request_id import get_request_id

_LOG_DIR = Path("logs")
_LOG_FILE = _LOG_DIR / "api.log"
_MAX_BYTES = 10_000_000
_BACKUP_COUNT = 3


_STANDARD_LOG_RECORD_ATTRS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {
    "message",
    "asctime",
}


class JSONFormatter(logging.Formatter):
    """Render each log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": settings.project_name,
            "environment": settings.environment,
        }

        for key, value in record.__dict__.items():
            if key not in _STANDARD_LOG_RECORD_ATTRS:
                payload[key] = value

        if "request_id" not in payload:
            request_id = get_request_id()
            if request_id is not None:
                payload["request_id"] = request_id

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging() -> None:
    _LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = JSONFormatter()

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        _LOG_FILE, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT
    )
    file_handler.setFormatter(formatter)

    level = "DEBUG" if settings.debug else settings.log_level.upper()

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [stream_handler, file_handler]
