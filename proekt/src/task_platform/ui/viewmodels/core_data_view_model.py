"""Qt view-model coordinating core-data services and table models."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from task_platform.application.services.package_service import PackageService
from task_platform.application.services.profile_service import ProfileService
from task_platform.application.services.workspace_service import WorkspaceService
from task_platform.domain.entities.core_data import JsonValue, LocalProfile, PackageState, WorkspaceStatus, JsonPackage
from task_platform.ui.models.core_data_models import PackageTableModel, ProfileTableModel, WorkspaceTableModel
from task_platform.ui.workers import BackgroundTaskRunner, TaskProgressReporter


class CoreDataViewModel(QObject):
    """Single UI-facing coordinator for core data management operations."""

    changed = Signal(str)

    def __init__(self, workspace_service: WorkspaceService, profile_service: ProfileService, package_service: PackageService) -> None:
        super().__init__()
        self._workspace_service = workspace_service
        self._profile_service = profile_service
        self._package_service = package_service
        self.workspaces = WorkspaceTableModel()
        self.profiles = ProfileTableModel()
        self.packages = PackageTableModel()
        self._profile_import_runner = BackgroundTaskRunner(self)
        self._package_import_runner = BackgroundTaskRunner(self)
        self.refresh_all()

    def refresh_all(self) -> None:
        self.refresh_workspaces()
        self.refresh_profiles()
        self.refresh_packages()

    def refresh_workspaces(self) -> None:
        self.workspaces.set_items(self._workspace_service.list_workspaces())

    def refresh_profiles(self) -> None:
        self.profiles.set_items(self._profile_service.list_profiles())

    def refresh_packages(self) -> None:
        self.packages.set_items(self._package_service.list_packages())

    def create_workspace(self, name: str, profile_id: str | None, status: WorkspaceStatus, metadata: dict[str, JsonValue]) -> None:
        self._workspace_service.create(name=name, profile_id=profile_id, status=status, metadata=metadata)
        self.refresh_workspaces()
        self.changed.emit("Workspace created")

    def update_workspace(self, workspace_id: str, name: str, profile_id: str | None, status: WorkspaceStatus, metadata: dict[str, JsonValue]) -> None:
        self._workspace_service.update(workspace_id, name=name, profile_id=profile_id, status=status, metadata=metadata)
        self.refresh_workspaces()
        self.changed.emit("Workspace updated")

    def delete_workspace(self, workspace_id: str) -> None:
        self._workspace_service.delete(workspace_id)
        self.refresh_workspaces()
        self.changed.emit("Workspace deleted")

    @property
    def profile_import_running(self) -> bool:
        return self._profile_import_runner.is_running

    def import_profile_async(
        self,
        path: Path,
        *,
        on_progress: Callable[[str, object, object], None] | None = None,
        on_succeeded: Callable[[LocalProfile], None] | None = None,
        on_failed: Callable[[str], None] | None = None,
        on_cancelled: Callable[[], None] | None = None,
    ) -> TaskProgressReporter:
        """Import a profile folder on a background thread, keeping the UI responsive."""

        def job(reporter: TaskProgressReporter) -> LocalProfile:
            return self._profile_service.import_profile(path, progress=reporter)

        def succeeded(profile: LocalProfile) -> None:
            self.refresh_profiles()
            self.refresh_workspaces()
            self.changed.emit("Profile imported")
            if on_succeeded is not None:
                on_succeeded(profile)

        return self._profile_import_runner.start(
            job,
            on_progress=on_progress,
            on_succeeded=succeeded,
            on_failed=on_failed,
            on_cancelled=on_cancelled,
        )

    def cancel_profile_import(self) -> None:
        self._profile_import_runner.cancel()

    def delete_profile(self, profile_id: str) -> None:
        self._profile_service.delete(profile_id)
        self.refresh_profiles()
        self.refresh_workspaces()
        self.changed.emit("Profile deleted")

    def preview_package(self, path: Path) -> dict[str, JsonValue]:
        return self._package_service.preview(path)

    @property
    def package_import_running(self) -> bool:
        return self._package_import_runner.is_running

    def import_package_async(
        self,
        path: Path,
        *,
        on_progress: Callable[[str, object, object], None] | None = None,
        on_succeeded: Callable[[JsonPackage], None] | None = None,
        on_failed: Callable[[str], None] | None = None,
        on_cancelled: Callable[[], None] | None = None,
    ) -> TaskProgressReporter:
        """Import a JSON package on a background thread, keeping the UI responsive."""

        def job(reporter: TaskProgressReporter) -> JsonPackage:
            return self._package_service.import_package(path, progress=reporter)

        def succeeded(package: JsonPackage) -> None:
            self.refresh_packages()
            self.changed.emit("JSON package imported")
            if on_succeeded is not None:
                on_succeeded(package)

        return self._package_import_runner.start(
            job,
            on_progress=on_progress,
            on_succeeded=succeeded,
            on_failed=on_failed,
            on_cancelled=on_cancelled,
        )

    def cancel_package_import(self) -> None:
        self._package_import_runner.cancel()

    def set_package_state(self, package_id: str, state: PackageState) -> None:
        self._package_service.set_state(package_id, state)
        self.refresh_packages()
        self.changed.emit("Package state updated")

    def delete_package(self, package_id: str) -> None:
        self._package_service.delete(package_id)
        self.refresh_packages()
        self.changed.emit("JSON package deleted")
