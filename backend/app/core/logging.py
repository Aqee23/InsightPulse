"""Logging configuration.

Environment-aware logging built on the standard library: human-readable console
logs in development, structured JSON logs in production. Behaviour is driven by
``settings.LOG_LEVEL`` and ``settings.ENVIRONMENT`` (see app.core.config).
"""

import json
import logging
from logging.config import dictConfig

from app.core.config import settings


class JSONFormatter(logging.Formatter):
    """Minimal structured formatter — emits one JSON object per log line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging() -> None:
    """Configure the root logger and uvicorn's loggers for the environment.

    Called once at application startup (see app.main). Safe to call multiple
    times; the last call wins.
    """
    log_level = settings.LOG_LEVEL.upper()
    formatter = "json" if settings.is_production else "console"

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "console": {
                    "format": (
                        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
                    ),
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
                "json": {
                    "()": "app.core.logging.JSONFormatter",
                },
            },
            "handlers": {
                "default": {
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                    "formatter": formatter,
                    "level": log_level,
                },
            },
            # Application logs (root).
            "root": {
                "handlers": ["default"],
                "level": log_level,
            },
            # Route uvicorn's loggers through the same handler for consistency.
            "loggers": {
                "uvicorn": {
                    "handlers": ["default"],
                    "level": log_level,
                    "propagate": False,
                },
                "uvicorn.error": {
                    "handlers": ["default"],
                    "level": log_level,
                    "propagate": False,
                },
                "uvicorn.access": {
                    "handlers": ["default"],
                    "level": log_level,
                    "propagate": False,
                },
            },
        }
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named logger. Use ``get_logger(__name__)`` in modules."""
    return logging.getLogger(name)
