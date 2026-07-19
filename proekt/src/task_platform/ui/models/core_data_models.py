"""Table models for core-data entities."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Generic, TypeVar

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from task_platform.domain.entities.core_data import JsonPackage, LocalProfile, Workspace

ItemT = TypeVar("ItemT")


class EntityTableModel(QAbstractTableModel, Generic[ItemT]):
    """Small reusable read-only model with stable item retrieval by row."""

    def __init__(self, headers: tuple[str, ...], columns: tuple[Callable[[ItemT], str], ...]) -> None:
        super().__init__()
        self._headers = headers
        self._columns = columns
        self._items: list[ItemT] = []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._items)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._headers)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):  # type: ignore[override]
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return None
        return self._columns[index.column()](self._items[index.row()])

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):  # type: ignore[override, no-untyped-def]
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._headers[section]
        return None

    def set_items(self, items: Sequence[ItemT]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()

    def item_at(self, row: int) -> ItemT:
        return self._items[row]


class WorkspaceTableModel(EntityTableModel[Workspace]):
    def __init__(self) -> None:
        super().__init__(("Name", "Profile", "Status", "Metadata", "Updated"), (
            lambda item: item.name,
            lambda item: item.profile_name or "Unassigned",
            lambda item: item.status.value.title(),
            lambda item: ", ".join(sorted(item.metadata)) or "—",
            lambda item: item.updated_at,
        ))


class ProfileTableModel(EntityTableModel[LocalProfile]):
    def __init__(self) -> None:
        super().__init__(("Internal name", "Files", "Size", "State", "Source"), (
            lambda item: item.internal_name,
            lambda item: str(item.metadata.get("file_count", "—")),
            lambda item: _format_size(item.metadata.get("total_bytes")),
            lambda item: item.state.value.title(),
            lambda item: item.source_path,
        ))


class PackageTableModel(EntityTableModel[JsonPackage]):
    def __init__(self) -> None:
        super().__init__(("Name", "Package ID", "Schema", "Steps", "State", "Source"), (
            lambda item: item.name,
            lambda item: item.package_id,
            lambda item: str(item.schema_version),
            lambda item: str(item.metadata.get("step_count", "—")),
            lambda item: item.state.value.title(),
            lambda item: item.source_path,
        ))


def _format_size(value: object) -> str:
    if not isinstance(value, int):
        return "—"
    units = ("B", "KB", "MB", "GB", "TB")
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.1f} {unit}" if unit != "B" else f"{int(amount)} B"
        amount /= 1024
    return "—"
