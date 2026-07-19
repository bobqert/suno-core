"""Qt view-model coordinating the JobScheduler with the Jobs page.

The scheduler itself is plain Python and pull-based (see
``application.services.job_scheduler``); this view-model is the one place
that drives it on a timer and turns its results into Qt signals/table-model
updates for the UI thread. Keeping the polling loop here, rather than inside
the scheduler, keeps the scheduler reusable outside a Qt application.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QTimer, Signal

from task_platform.application.services.job_scheduler import JobScheduler
from task_platform.domain.entities.core_data import JsonValue
from task_platform.domain.errors import DomainError
from task_platform.ui.models.job_models import JobTableModel

LOGGER = logging.getLogger(__name__)

_POLL_INTERVAL_MS = 750


class JobViewModel(QObject):
    """Single UI-facing coordinator for submitting, polling, and managing jobs."""

    changed = Signal(str)

    def __init__(self, scheduler: JobScheduler, *, poll_interval_ms: int = _POLL_INTERVAL_MS) -> None:
        super().__init__()
        self._scheduler = scheduler
        self.jobs = JobTableModel()
        self.refresh()
        self._timer = QTimer(self)
        self._timer.setInterval(poll_interval_ms)
        self._timer.timeout.connect(self._poll)
        self._timer.start()

    def refresh(self) -> None:
        self.jobs.set_items(self._scheduler.list_jobs())

    def submit_job(self, workspace_id: str, package_id: str, parameters: dict[str, JsonValue]) -> None:
        self._scheduler.submit_job(workspace_id=workspace_id, package_id=package_id, parameters=parameters)
        self.refresh()
        self.changed.emit("Job queued")

    def cancel_job(self, job_id: str) -> None:
        self._scheduler.cancel_job(job_id)
        self.refresh()
        self.changed.emit("Job cancellation requested")

    def download_results(self, job_id: str) -> str:
        path = self._scheduler.download_results(job_id)
        self.refresh()
        self.changed.emit("Results downloaded")
        return str(path)

    def _poll(self) -> None:
        try:
            items = self._scheduler.poll()
        except DomainError as exc:
            LOGGER.warning("Job polling failed: %s", exc)
            return
        self.jobs.set_items(items)
