from __future__ import annotations

import contextvars
import json
import logging
from collections.abc import MutableMapping
from datetime import UTC, datetime
from typing import Any, cast

from app.core.config import Settings

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


def bind_request_id(request_id: str) -> contextvars.Token[str]:
    """Bind a request ID to the current context and return its reset token."""
    return _request_id.set(request_id)


def reset_request_id(token: contextvars.Token[str]) -> None:
    """Restore the previous request ID in the current context."""
    _request_id.reset(token)


def current_request_id() -> str:
    """Return the request ID for structured logs and error responses."""
    return _request_id.get()


class JsonFormatter(logging.Formatter):
    """Whitelisted JSON formatter; never serialises arbitrary request payloads."""

    _RESERVED = {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "taskName",
        "thread",
        "threadName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id(),
        }
        extra: MutableMapping[str, Any] = cast(MutableMapping[str, Any], record.__dict__)
        for key, value in extra.items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info is not None:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, separators=(",", ":"), default=str)


def configure_logging(settings: Settings) -> None:
    """Configure root JSON logging exactly once for the process."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level)
