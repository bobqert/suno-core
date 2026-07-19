"""Progress reporting and cooperative cancellation for long-running use cases.

Application services accept an optional ``ProgressReporter`` so they stay
UI-framework-agnostic: the UI layer supplies a Qt-signal-backed implementation,
while callers that don't care (including all existing tests) can omit it
entirely and get a silent no-op.
"""

from __future__ import annotations

from typing import Protocol


class ProgressReporter(Protocol):
    """Structural interface for reporting stage/progress and checking cancellation."""

    def report(self, stage: str, current: int | None = None, total: int | None = None) -> None:
        """Describe the current stage; current/total may be omitted for indeterminate work."""

    def is_cancelled(self) -> bool:
        """Return True once the caller has asked the running operation to stop."""


class NullProgressReporter:
    """No-op reporter used whenever a caller does not need progress or cancellation."""

    def report(self, stage: str, current: int | None = None, total: int | None = None) -> None:
        return None

    def is_cancelled(self) -> bool:
        return False


NULL_PROGRESS = NullProgressReporter()
