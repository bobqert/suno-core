"""MVVM pages and dialogs for workspaces, profiles, and JSON packages."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QTableView,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from task_platform.domain.entities.core_data import JsonValue, PackageState, Workspace, WorkspaceStatus
from task_platform.domain.errors import DomainError, ValidationError
from task_platform.ui.models.core_data_models import EntityTableModel
from task_platform.ui.viewmodels.core_data_view_model import CoreDataViewModel

LOGGER = logging.getLogger(__name__)


class WorkspaceDialog(QDialog):
    """Create or edit a workspace with validated metadata JSON."""

    def __init__(self, view_model: CoreDataViewModel, workspace: Workspace | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._view_model = view_model
        self._workspace = workspace
        self.setWindowTitle("Edit workspace" if workspace else "Create workspace")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(16)
        form = QFormLayout()
        self._name = QLineEdit(workspace.name if workspace else "")
        self._profile = QComboBox()
        self._profile.addItem("Unassigned", None)
        for row in range(view_model.profiles.rowCount()):
            profile = view_model.profiles.item_at(row)
            self._profile.addItem(profile.internal_name, profile.id)
        if workspace and workspace.profile_id:
            index = self._profile.findData(workspace.profile_id)
            self._profile.setCurrentIndex(max(index, 0))
        self._status = QComboBox()
        for status in WorkspaceStatus:
            self._status.addItem(status.value.title(), status)
        self._status.setCurrentIndex(self._status.findData(workspace.status) if workspace else 0)
        self._metadata = QTextEdit(json.dumps(workspace.metadata if workspace else {}, indent=2, ensure_ascii=False))
        self._metadata.setMinimumHeight(120)
        form.addRow("Name", self._name)
        form.addRow("Profile", self._profile)
        form.addRow("Status", self._status)
        form.addRow("Metadata (JSON object)", self._metadata)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setProperty("primary", True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str | None, WorkspaceStatus, dict[str, JsonValue]]:
        try:
            metadata = json.loads(self._metadata.toPlainText() or "{}")
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Metadata JSON is invalid: {exc.msg}") from exc
        if not isinstance(metadata, dict):
            raise ValidationError("Metadata must be a JSON object.")
        return self._name.text(), self._profile.currentData(), self._status.currentData(), metadata


class PackagePreviewDialog(QDialog):
    """Shows the validated contents of a selected JSON package before importing it."""

    def __init__(self, source: Path, definition: dict[str, JsonValue], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Package preview")
        self.setMinimumSize(640, 460)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(16)
        layout.addWidget(QLabel(f"<b>{definition['name']}</b> — {source.name}"))
        preview = QTextEdit(json.dumps(definition, indent=2, ensure_ascii=False))
        preview.setReadOnly(True)
        layout.addWidget(preview)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Import")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setProperty("primary", True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class CoreTablePage(QWidget):
    """Reusable searchable, sortable table page with selection-aware actions."""

    def __init__(self, title: str, model: EntityTableModel, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(16)
        toolbar_frame = QWidget()
        toolbar = QHBoxLayout(toolbar_frame)
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(8)
        self.search = QLineEdit()
        self.search.setObjectName("tableSearch")
        self.search.setPlaceholderText("Search…")
        toolbar.addWidget(self.search, 1)
        self.actions = QHBoxLayout()
        toolbar.addLayout(self.actions)
        layout.addWidget(toolbar_frame)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(model)
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy.setFilterKeyColumn(-1)
        self.search.textChanged.connect(self.proxy.setFilterFixedString)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)
        self._model = model

    def add_action(self, text: str, callback: Callable[[], None], *, primary: bool = False) -> None:
        button = QPushButton(text)
        button.clicked.connect(callback)
        if primary:
            button.setProperty("primary", True)
        else:
            button.setProperty("variant", "secondary")
        self.actions.addWidget(button)

    def set_actions_enabled(self, enabled: bool) -> None:
        """Disable page actions while a background operation is in flight."""
        for index in range(self.actions.count()):
            widget = self.actions.itemAt(index).widget()
            if widget is not None:
                widget.setEnabled(enabled)

    def selected_item(self):  # type: ignore[no-untyped-def]
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return None
        source_index = self.proxy.mapToSource(indexes[0])
        return self._model.item_at(source_index.row())


class WorkspacePage(CoreTablePage):
    def __init__(self, view_model: CoreDataViewModel, parent: QWidget | None = None) -> None:
        super().__init__("Workspaces", view_model.workspaces, parent)
        self._view_model = view_model
        self.add_action("Create workspace", self._create, primary=True)
        self.add_action("Edit", self._edit)
        self.add_action("Delete", self._delete)

    def _create(self) -> None:
        dialog = WorkspaceDialog(self._view_model, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._perform(lambda: self._view_model.create_workspace(*dialog.values()))

    def _edit(self) -> None:
        workspace = self.selected_item()
        if workspace is None:
            return self._select_message("a workspace")
        dialog = WorkspaceDialog(self._view_model, workspace, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._perform(lambda: self._view_model.update_workspace(workspace.id, *dialog.values()))

    def _delete(self) -> None:
        workspace = self.selected_item()
        if workspace is None:
            return self._select_message("a workspace")
        if _confirm(self, "Delete workspace", f"Delete workspace '{workspace.name}'?"):
            self._perform(lambda: self._view_model.delete_workspace(workspace.id))

    def _perform(self, operation: Callable[[], None]) -> None:
        try:
            operation()
        except DomainError as exc:
            _show_error(self, str(exc))

    def _select_message(self, item: str) -> None:
        QMessageBox.information(self, "Selection required", f"Select {item} first.")


class ProfilePage(CoreTablePage):
    def __init__(self, view_model: CoreDataViewModel, parent: QWidget | None = None) -> None:
        super().__init__("Local profiles", view_model.profiles, parent)
        self._view_model = view_model
        self.add_action("Import folder", self._import, primary=True)
        self.add_action("Information", self._information)
        self.add_action("Delete", self._delete)

    def _import(self) -> None:
        if self._view_model.profile_import_running:
            return
        selected = QFileDialog.getExistingDirectory(self, "Select local profile folder")
        if not selected:
            return
        self.set_actions_enabled(False)
        _run_background_import(
            self,
            "Importing profile",
            lambda **callbacks: self._view_model.import_profile_async(Path(selected), **callbacks),
            on_finished=lambda: self.set_actions_enabled(True),
        )

    def _information(self) -> None:
        profile = self.selected_item()
        if profile is None:
            return self._select_message()
        QMessageBox.information(self, "Profile information", json.dumps({"internal_name": profile.internal_name, "source_path": profile.source_path, "managed_path": profile.managed_path, "fingerprint": profile.fingerprint, "state": profile.state.value, "metadata": profile.metadata}, indent=2, ensure_ascii=False))

    def _delete(self) -> None:
        profile = self.selected_item()
        if profile is None:
            return self._select_message()
        if _confirm(self, "Delete profile", f"Delete managed copy of '{profile.internal_name}'? Workspaces remain but become unassigned."):
            self._perform(lambda: self._view_model.delete_profile(profile.id))

    def _perform(self, operation: Callable[[], None]) -> None:
        try:
            operation()
        except (DomainError, OSError) as exc:
            _show_error(self, str(exc))

    def _select_message(self) -> None:
        QMessageBox.information(self, "Selection required", "Select a profile first.")


class PackagePage(CoreTablePage):
    def __init__(self, view_model: CoreDataViewModel, parent: QWidget | None = None) -> None:
        super().__init__("JSON packages", view_model.packages, parent)
        self._view_model = view_model
        self.add_action("Import JSON", self._import, primary=True)
        self.add_action("Preview", self._preview_selected)
        self.add_action("Enable / disable", self._toggle_state)
        self.add_action("Delete", self._delete)

    def _import(self) -> None:
        if self._view_model.package_import_running:
            return
        selected, _ = QFileDialog.getOpenFileName(self, "Select JSON package", filter="JSON files (*.json)")
        if not selected:
            return
        path = Path(selected)
        try:
            definition = self._view_model.preview_package(path)
        except (DomainError, OSError) as exc:
            return _show_error(self, str(exc))
        if PackagePreviewDialog(path, definition, self).exec() != QDialog.DialogCode.Accepted:
            return
        self.set_actions_enabled(False)
        _run_background_import(
            self,
            "Importing package",
            lambda **callbacks: self._view_model.import_package_async(path, **callbacks),
            on_finished=lambda: self.set_actions_enabled(True),
        )

    def _preview_selected(self) -> None:
        package = self.selected_item()
        if package is None:
            return self._select_message()
        PackagePreviewDialog(Path(package.managed_path), package.definition, self).exec()

    def _toggle_state(self) -> None:
        package = self.selected_item()
        if package is None:
            return self._select_message()
        new_state = PackageState.DISABLED if package.state == PackageState.READY else PackageState.READY
        self._perform(lambda: self._view_model.set_package_state(package.id, new_state))

    def _delete(self) -> None:
        package = self.selected_item()
        if package is None:
            return self._select_message()
        if _confirm(self, "Delete package", f"Delete '{package.name}' and its managed JSON copy?"):
            self._perform(lambda: self._view_model.delete_package(package.id))

    def _perform(self, operation: Callable[[], None]) -> None:
        try:
            operation()
        except (DomainError, OSError) as exc:
            _show_error(self, str(exc))

    def _select_message(self) -> None:
        QMessageBox.information(self, "Selection required", "Select a package first.")


def _run_background_import(
    parent: QWidget,
    title: str,
    starter: Callable[..., object],
    *,
    on_success: Callable[[object], None] | None = None,
    on_finished: Callable[[], None] | None = None,
) -> None:
    """Show a cancellable progress dialog while ``starter`` runs an import in the background.

    ``starter`` is called with on_progress/on_succeeded/on_failed/on_cancelled keyword
    callbacks and must return the operation's TaskProgressReporter (see ui.workers).
    """
    dialog = QProgressDialog("Preparing…", "Cancel", 0, 0, parent)
    dialog.setWindowTitle(title)
    dialog.setWindowModality(Qt.WindowModality.WindowModal)
    dialog.setMinimumDuration(0)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)

    def on_progress(stage: str, current: object, total: object) -> None:
        dialog.setLabelText(stage)
        if isinstance(current, int) and isinstance(total, int) and total > 0:
            dialog.setRange(0, total)
            dialog.setValue(current)
        else:
            dialog.setRange(0, 0)

    def finish() -> None:
        dialog.close()
        if on_finished is not None:
            on_finished()

    def on_succeeded(result: object) -> None:
        if on_success is not None:
            on_success(result)
        finish()

    def on_failed(message: str) -> None:
        _show_error(parent, message)
        finish()

    def on_cancelled() -> None:
        finish()

    reporter = starter(
        on_progress=on_progress,
        on_succeeded=on_succeeded,
        on_failed=on_failed,
        on_cancelled=on_cancelled,
    )
    dialog.canceled.connect(reporter.cancel)
    dialog.show()


def _confirm(parent: QWidget, title: str, message: str) -> bool:
    return QMessageBox.question(parent, title, message, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes


def _show_error(parent: QWidget, message: str) -> None:
    LOGGER.warning("Core-data operation failed: %s", message)
    QMessageBox.warning(parent, "Operation failed", message)
