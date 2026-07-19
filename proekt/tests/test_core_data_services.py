import json
from pathlib import Path

import pytest

from task_platform.application.services.package_service import PackageService
from task_platform.application.services.profile_service import ProfileService
from task_platform.application.services.workspace_service import WorkspaceService
from task_platform.domain.entities.core_data import PackageState, WorkspaceStatus
from task_platform.domain.errors import DuplicateResourceError, OperationCancelledError, ValidationError
from task_platform.infrastructure.database.connection import Database
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.files.storage import FileStorageManager


class _CancelAfterCalls:
    """Test double for ProgressReporter that cancels after N calls to is_cancelled()."""

    def __init__(self, cancel_after: int) -> None:
        self._remaining = cancel_after
        self.stages: list[str] = []

    def report(self, stage: str, current: int | None = None, total: int | None = None) -> None:
        self.stages.append(stage)

    def is_cancelled(self) -> bool:
        if self._remaining <= 0:
            return True
        self._remaining -= 1
        return False


@pytest.fixture
def services(tmp_path: Path):  # type: ignore[no-untyped-def]
    database = Database(tmp_path / "platform.db")
    database.initialize()
    repository = CoreDataRepository(database)
    return (
        database,
        WorkspaceService(repository),
        ProfileService(repository, FileStorageManager(tmp_path / "managed_profiles")),
        PackageService(repository, FileStorageManager(tmp_path / "managed_packages")),
    )


def test_profile_import_workspace_lifecycle_and_duplicate_detection(services, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    database, workspaces, profiles, _ = services
    source = tmp_path / "source_profile"
    source.mkdir()
    (source / "Preferences").write_text("profile-data", encoding="utf-8")

    profile = profiles.import_profile(source)
    assert Path(profile.managed_path).is_dir()
    assert profile.metadata["file_count"] == 1

    workspace = workspaces.create(
        name="Primary",
        profile_id=profile.id,
        status=WorkspaceStatus.AVAILABLE,
        metadata={"region": "local"},
    )
    assert workspace.profile_name == "profile-" + profile.id.replace("-", "")[:12]

    with pytest.raises(DuplicateResourceError):
        profiles.import_profile(source)

    profiles.delete(profile.id)
    workspace_after_deletion = workspaces.list_workspaces()[0]
    assert workspace_after_deletion.profile_id is None
    assert not Path(profile.managed_path).exists()
    database.close()


def test_package_import_preview_state_and_schema_validation(services, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    database, _, _, packages = services
    package_path = tmp_path / "collect.json"
    definition = {"schema_version": 1, "id": "collect", "name": "Collect", "steps": [{"type": "open"}]}
    package_path.write_text(json.dumps(definition), encoding="utf-8")

    assert packages.preview(package_path) == definition
    package = packages.import_package(package_path)
    assert Path(package.managed_path).read_text(encoding="utf-8") == package_path.read_text(encoding="utf-8")
    packages.set_state(package.id, PackageState.DISABLED)
    assert packages.list_packages()[0].state == PackageState.DISABLED

    with pytest.raises(DuplicateResourceError):
        packages.import_package(package_path)

    invalid_path = tmp_path / "invalid.json"
    invalid_path.write_text('{"schema_version": 1}', encoding="utf-8")
    with pytest.raises(ValidationError):
        packages.preview(invalid_path)
    database.close()


def test_profile_import_cancellation_leaves_no_managed_copy(services, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    database, _, profiles, _ = services
    source = tmp_path / "source_profile"
    source.mkdir()
    (source / "Preferences").write_text("profile-data", encoding="utf-8")

    with pytest.raises(OperationCancelledError):
        profiles.import_profile(source, progress=_CancelAfterCalls(cancel_after=1))

    assert profiles.list_profiles() == []
    assert list((tmp_path / "managed_profiles").iterdir()) == []
    database.close()
