"""MVVM page and dialog for submitting and managing jobs."""

from __future__ import annotations

import json
import logging

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from task_platform.domain.entities.core_data import JsonValue
from task_platform.domain.entities.job import JobStatus
from task_platform.domain.errors import DomainError, ValidationError
from task_platform.ui.pages.core_data_pages import CoreTablePage
from task_platform.ui.viewmodels.core_data_view_model import CoreDataViewModel
from task_platform.ui.viewmodels.job_view_model import JobViewModel

LOGGER = logging.getLogger(__name__)


class NewJobDialog(QDialog):
    """Pick a workspace, a JSON package, and optional parameters for a new job."""

    def __init__(self, core_data_view_model: CoreDataViewModel, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New job")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(16)
        form = QFormLayout()

        self._workspace = QComboBox()
        for row in range(core_data_view_model.workspaces.rowCount()):
            workspace = core_data_view_model.workspaces.item_at(row)
            self._workspace.addItem(workspace.name, workspace.id)

        self._package = QComboBox()
        for row in range(core_data_view_model.packages.rowCount()):
            package = core_data_view_model.packages.item_at(row)
            self._package.addItem(package.name, package.id)

        self._parameters = QTextEdit("{}")
        self._parameters.setMinimumHeight(120)

        form.addRow("Workspace", self._workspace)
        form.addRow("JSON package", self._package)
        form.addRow("Parameters (JSON object)", self._parameters)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Start job")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setProperty("primary", True)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if self._workspace.count() == 0 or self._package.count() == 0:
            QMessageBox.information(self, "Nothing to run", "Create a workspace and import a JSON package first.")
            return
        self.accept()

    def values(self) -> tuple[str, str, dict[str, JsonValue]]:
        try:
            parameters = json.loads(self._parameters.toPlainText() or "{}")
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Parameters JSON is invalid: {exc.msg}") from exc
        if not isinstance(parameters, dict):
            raise ValidationError("Parameters must be a JSON object.")
        return self._workspace.currentData(), self._package.currentData(), parameters


class JobsPage(CoreTablePage):
    """Submit jobs to the configured Provider and track them to completion."""

    def __init__(
        self,
        job_view_model: JobViewModel,
        core_data_view_model: CoreDataViewModel,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__("Jobs", job_view_model.jobs, parent)
        self._job_view_model = job_view_model
        self._core_data_view_model = core_data_view_model
        self.add_action("New job", self._new_job, primary=True)
        self.add_action("Cancel", self._cancel)
        self.add_action("Download results", self._download)

    def _new_job(self) -> None:
        dialog = NewJobDialog(self._core_data_view_model, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            workspace_id, package_id, parameters = dialog.values()
            self._job_view_model.submit_job(workspace_id, package_id, parameters)
        except DomainError as exc:
            _show_error(self, str(exc))

    def _cancel(self) -> None:
        job = self.selected_item()
        if job is None:
            return self._select_message()
        if job.status.is_terminal:
            QMessageBox.information(self, "Job already finished", "This job has already reached a final state.")
            return
        if _confirm(self, "Cancel job", "Cancel this job?"):
            try:
                self._job_view_model.cancel_job(job.id)
            except DomainError as exc:
                _show_error(self, str(exc))

    def _download(self) -> None:
        job = self.selected_item()
        if job is None:
            return self._select_message()
        if job.status != JobStatus.COMPLETED:
            QMessageBox.information(self, "Not ready", "Results can only be downloaded once a job has completed.")
            return
        try:
            path = self._job_view_model.download_results(job.id)
        except DomainError as exc:
            return _show_error(self, str(exc))
        QMessageBox.information(self, "Results downloaded", f"Saved to:\n{path}")

    def _select_message(self) -> None:
        QMessageBox.information(self, "Selection required", "Select a job first.")


def _confirm(parent: QWidget, title: str, message: str) -> bool:
    return QMessageBox.question(parent, title, message, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes


def _show_error(parent: QWidget, message: str) -> None:
    LOGGER.warning("Job operation failed: %s", message)
    QMessageBox.warning(parent, "Operation failed", message)
