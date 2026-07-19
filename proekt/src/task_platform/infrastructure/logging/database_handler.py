"""Logging handler that mirrors operational records into SQLite."""

from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Mapping

from task_platform.infrastructure.database.events_repository import EventsRepository


class DatabaseEventHandler(logging.Handler):
    """Persist records on a background thread so logging never blocks the UI thread."""

    _STOP = object()

    def __init__(self, repository: EventsRepository, *, queue_size: int = 10_000) -> None:
        super().__init__(level=logging.INFO)
        self._repository = repository
        self._records: queue.Queue[logging.LogRecord | object] = queue.Queue(maxsize=queue_size)
        self._closed = False
        self._write_failures = 0
        self._worker = threading.Thread(target=self._run, name="database-event-writer", daemon=True)
        self._worker.start()

    def emit(self, record: logging.LogRecord) -> None:
        """Queue a copied record; a full queue drops low-priority diagnostic history."""
        if self._closed:
            return
        try:
            self._records.put_nowait(logging.makeLogRecord(record.__dict__.copy()))
        except queue.Full:
            return

    def close(self) -> None:
        """Drain queued records before application database shutdown."""
        if not self._closed:
            self._closed = True
            self._records.put(self._STOP)
            self._worker.join(timeout=5)
        super().close()

    def _run(self) -> None:
        while True:
            record = self._records.get()
            try:
                if record is self._STOP:
                    return
                self._write(record)
            except Exception:
                # File logging remains available; database event history is intentionally best effort.
                self._write_failures += 1
            finally:
                self._records.task_done()

    def _write(self, record: logging.LogRecord) -> None:
        self._repository.append(
            level=record.levelname,
            category=record.name.removeprefix("task_platform.") or "application",
            message=record.getMessage(),
            context=self._context(record),
        )

    @staticmethod
    def _context(record: logging.LogRecord) -> Mapping[str, object]:
        return {"module": record.module, "function": record.funcName, "line": record.lineno}

    @property
    def write_failures(self) -> int:
        """Return the number of database event records that could not be persisted."""
        return self._write_failures
