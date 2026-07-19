"""Generic Qt background-worker plumbing for long-running MVVM operations.

Keeps the application/domain layers Qt-free: services accept a plain
``ProgressReporter`` (see ``application.services.progress``), and this module
supplies the Qt-signal-backed implementation plus a small runner that moves
one callable onto a ``QThread`` and reports its outcome back on the UI thread.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal

from task_platform.domain.errors import DomainError, OperationCancelledError

LOGGER = logging.getLogger(__name__)


class TaskProgressReporter(QObject):
    """``ProgressReporter`` implementation that emits Qt signals from a worker thread.

    Qt marshals signal emissions to the receiving object's thread automatically
    (queued connections), so slots connected to ``progress`` are safe to update
    widgets directly even though ``report`` is called from the worker thread.
    """

    progress = Signal(str, object, object)  # stage, current, total

    def __init__(self) -> None:
        super().__init__()
        self._cancelled = False

    def report(self, stage: str, current: int | None = None, total: int | None = None) -> None:
        self.progress.emit(stage, current, total)

    def is_cancelled(self) -> bool:
        return self._cancelled

    def cancel(self) -> None:
        """Request cancellation; the running operation observes this cooperatively."""
        self._cancelled = True


class _BackgroundJob(QObject):
    """Runs one callable on the worker thread and reports its outcome via signals."""

    succeeded = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, job: Callable[[TaskProgressReporter], object], reporter: TaskProgressReporter) -> None:
        super().__init__()
        self._job = job
        self._reporter = reporter

    def run(self) -> None:
        try:
            result = self._job(self._reporter)
        except OperationCancelledError:
            self.cancelled.emit()
        except DomainError as exc:
            self.failed.emit(str(exc))
        except OSError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # a bug in a background job must not crash the app
            LOGGER.exception("Background operation failed")
            self.failed.emit(f"Unexpected error: {exc}")
        else:
            self.succeeded.emit(result)


class BackgroundTaskRunner(QObject):
    """Owns the QThread/worker pair for one in-flight background operation at a time."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: QThread | None = None
        self._job: _BackgroundJob | None = None
        self._reporter: TaskProgressReporter | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start(
        self,
        job: Callable[[TaskProgressReporter], object],
        *,
        on_progress: Callable[[str, object, object], None] | None = None,
        on_succeeded: Callable[[object], None] | None = None,
        on_failed: Callable[[str], None] | None = None,
        on_cancelled: Callable[[], None] | None = None,
    ) -> TaskProgressReporter:
        """Start ``job`` on a new worker thread and return its progress reporter."""
        if self.is_running:
            raise RuntimeError("A background operation is already running.")

        reporter = TaskProgressReporter()
        thread = QThread()
        worker = _BackgroundJob(job, reporter)
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        if on_progress is not None:
            reporter.progress.connect(on_progress)
        if on_succeeded is not None:
            worker.succeeded.connect(on_succeeded)
        if on_failed is not None:
            worker.failed.connect(on_failed)
        if on_cancelled is not None:
            worker.cancelled.connect(on_cancelled)
        for signal in (worker.succeeded, worker.failed, worker.cancelled):
            signal.connect(thread.quit)
        thread.finished.connect(self._cleanup)

        self._thread = thread
        self._job = worker
        self._reporter = reporter
        thread.start()
        return reporter

    def cancel(self) -> None:
        """Cooperatively request cancellation of the running operation, if any."""
        if self._reporter is not None:
            self._reporter.cancel()

    def _cleanup(self) -> None:
        if self._job is not None:
            self._job.deleteLater()
        if self._thread is not None:
            self._thread.deleteLater()
        self._thread = None
        self._job = None
        self._reporter = None
