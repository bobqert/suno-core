"""Background pruning of old operational events, keeping the events table bounded."""

from __future__ import annotations

import logging
import threading

from task_platform.infrastructure.database.events_repository import EventsRepository
from task_platform.infrastructure.settings.service import SettingsService

LOGGER = logging.getLogger(__name__)

_STARTUP_DELAY_SECONDS = 5.0
_DEFAULT_INTERVAL_SECONDS = 6 * 60 * 60  # every 6 hours


class EventRetentionWorker:
    """Periodically deletes events older than the configured retention window.

    Runs entirely on its own daemon thread so pruning never blocks the Qt UI
    thread or the (separate) database log-writer thread.
    """

    def __init__(
        self,
        repository: EventsRepository,
        settings: SettingsService,
        *,
        interval_seconds: float = _DEFAULT_INTERVAL_SECONDS,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._interval_seconds = interval_seconds
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, name="event-retention", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        """Signal the worker to stop and wait briefly for it to finish."""
        self._stop_event.set()
        self._thread.join(timeout=5)

    def _run(self) -> None:
        if self._stop_event.wait(timeout=_STARTUP_DELAY_SECONDS):
            return
        self._prune_once()
        while not self._stop_event.wait(timeout=self._interval_seconds):
            self._prune_once()

    def _prune_once(self) -> None:
        try:
            retention_days = int(self._settings.get("logging.event_retention_days"))
            if retention_days <= 0:
                return
            removed = self._repository.prune_older_than(retention_days)
            if removed:
                LOGGER.info("Pruned %d event log record(s) older than %d day(s)", removed, retention_days)
        except Exception:
            # Retention is a housekeeping concern; a failed prune must never affect
            # application logging or startup.
            LOGGER.exception("Event log retention pruning failed")
