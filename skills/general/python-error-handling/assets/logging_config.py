"""Logging configuration for application entry points.

Call `configure_logging` once at startup and wrap each request or job in
`log_context`. Standard library only.
"""

import json
import logging
import logging.config
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Final, Literal, override

__all__ = ["SENSITIVE_KEYS", "JsonFormatter", "configure_logging", "log_context"]

REDACTED: Final = "[REDACTED]"
SENSITIVE_KEYS: Final = frozenset(
    {
        "api_key",
        "authorization",
        "cookie",
        "password",
        "refresh_token",
        "secret",
        "access_token",
        "token",
    }
)

_STANDARD_ATTRS: Final = frozenset(logging.makeLogRecord({}).__dict__) | {
    "asctime",
    "message",
    "request_id",
}
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


@contextmanager
def log_context(request_id: str) -> Generator[None]:
    """Bind a request or job id to every log emitted inside the block."""
    token = _request_id.set(request_id)
    try:
        yield
    finally:
        _request_id.reset(token)


def _redact(key: str, value: object) -> object:
    """Return the value with sensitive entries masked, including nested ones."""
    if key.lower() in SENSITIVE_KEYS:
        return REDACTED
    if isinstance(value, Mapping):
        return {str(k): _redact(str(k), v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_redact("", item) for item in value]
    return value


class ContextFilter(logging.Filter):
    """Add the current request id to each record."""

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        """Set `request_id` on the record and keep it."""
        record.request_id = _request_id.get() or "-"
        return True


class JsonFormatter(logging.Formatter):
    """Format records as one JSON object per line."""

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Return the record, its `extra` fields and traceback as JSON."""
        extra = {
            key: _redact(key, value)
            for key, value in record.__dict__.items()
            if key not in _STANDARD_ATTRS
        }
        # Core fields go last so `extra` cannot overwrite them.
        payload: dict[str, object] = extra | {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(
    level: str = "INFO",
    *,
    json_output: bool = True,
    stream: Literal["stdout", "stderr"] = "stdout",
) -> None:
    """Configure the root logger, replacing its existing handlers.

    Args:
        level: Minimum level name for all loggers.
        json_output: Emit JSON lines; otherwise human-readable text.
        stream: Standard stream to write to. Use `stderr` for CLIs.

    Raises:
        ValueError: If the level name is unknown.
    """
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "filters": {"context": {"()": ContextFilter}},
            "formatters": {
                "json": {"()": JsonFormatter},
                "text": {
                    "format": "%(asctime)s %(levelname)s %(name)s "
                    "[%(request_id)s] %(message)s"
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "stream": f"ext://sys.{stream}",
                    "formatter": "json" if json_output else "text",
                    "filters": ["context"],
                }
            },
            "root": {"level": level.upper(), "handlers": ["console"]},
        }
    )
