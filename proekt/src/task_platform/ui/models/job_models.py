"""Table model for jobs."""

from __future__ import annotations

from task_platform.domain.entities.job import Job
from task_platform.ui.models.core_data_models import EntityTableModel


class JobTableModel(EntityTableModel[Job]):
    def __init__(self) -> None:
        super().__init__(
            ("Workspace", "Package", "Status", "Progress", "Stage", "Created", "Error"),
            (
                lambda item: item.workspace_name or item.workspace_id,
                lambda item: item.package_name or item.package_id,
                lambda item: item.status.value.title(),
                lambda item: _format_percent(item.progress_percent),
                lambda item: item.progress_stage or "—",
                lambda item: item.created_at,
                lambda item: item.error_message or "—",
            ),
        )


def _format_percent(percent: float | None) -> str:
    return "—" if percent is None else f"{percent:.0f}%"
