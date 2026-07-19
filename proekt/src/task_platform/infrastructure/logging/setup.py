"""Structured rotating file and console logging."""

from __future__ import annotations

import logging
import json
from datetime import UTC, datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


class JsonFormatter(logging.Formatter):
    """Emit newline-delimited JSON records suitable for diagnostics and ingestion."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(log_directory: Path, *, debug: bool) -> logging.Logger:
    """Configure Task Platform logging without mutating host-process log handlers."""
    log_directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("task_platform")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    logger.propagate = False
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    console_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    file_handler = TimedRotatingFileHandler(
        log_directory / "task-platform.log",
        when="midnight",
        interval=1,
        encoding="utf-8",
        backupCount=14,
        utc=True,
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JsonFormatter())
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if debug else logging.WARNING)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    return logger
