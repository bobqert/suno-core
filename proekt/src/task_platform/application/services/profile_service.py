"""Local browser profile import and lifecycle use cases."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from uuid import uuid4

from task_platform.application.services.progress import NULL_PROGRESS, ProgressReporter
from task_platform.domain.entities.core_data import LocalProfile, ProfileState
from task_platform.domain.errors import DuplicateResourceError, OperationCancelledError, ValidationError
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.files.storage import FileStorageManager


class ProfileService:
    """Imports validated local profiles into private application storage."""

    def __init__(self, repository: CoreDataRepository, storage: FileStorageManager) -> None:
        self._repository = repository
        self._storage = storage

    def list_profiles(self) -> list[LocalProfile]:
        return self._repository.list_profiles()

    def import_profile(self, source_path: Path, *, progress: ProgressReporter = NULL_PROGRESS) -> LocalProfile:
        source = source_path.expanduser().resolve(strict=True)
        progress.report("Scanning profile folder")
        metadata = self._validate(source, progress)
        self._raise_if_cancelled(progress)

        source_text = str(source)
        if self._repository.find_profile_by_source(source_text) is not None:
            raise DuplicateResourceError("This profile folder has already been imported.")

        progress.report("Checking for duplicate profiles")
        fingerprint = self._storage.directory_sha256(source, progress=progress)
        self._raise_if_cancelled(progress)
        duplicate = self._repository.find_profile_by_fingerprint(fingerprint)
        if duplicate is not None:
            raise DuplicateResourceError(f"This profile duplicates '{duplicate.internal_name}'.")

        profile_id = str(uuid4())
        internal_name = f"profile-{profile_id.replace('-', '')[:12]}"
        destination_relative = internal_name
        managed_path = self._storage.copy_directory(source, destination_relative, progress=progress)
        profile = LocalProfile(profile_id, internal_name, source_text, str(managed_path), fingerprint, ProfileState.READY, metadata, "", "")
        try:
            self._repository.add_profile(profile)
        except sqlite3.IntegrityError as exc:
            self._storage.delete_directory(destination_relative)
            raise DuplicateResourceError("This profile has already been imported.") from exc
        progress.report("Finishing")
        return self._repository.get_profile(profile_id)

    def delete(self, profile_id: str) -> None:
        profile = self._repository.get_profile(profile_id)
        self._repository.delete_profile(profile_id)
        managed_path = Path(profile.managed_path)
        self._storage.delete_directory(self._storage.relative_path(managed_path))

    @staticmethod
    def _validate(path: Path, progress: ProgressReporter = NULL_PROGRESS) -> dict[str, object]:
        if not path.is_dir():
            raise ValidationError("Profile must be an existing directory.")
        try:
            entries = list(path.iterdir())
        except OSError as exc:
            raise ValidationError(f"Profile folder cannot be read: {exc}") from exc
        if not entries:
            raise ValidationError("Profile folder is empty.")
        file_count = 0
        total_bytes = 0
        newest_modified_ns = 0
        for child in path.rglob("*"):
            if progress.is_cancelled():
                raise OperationCancelledError("Profile import was cancelled.")
            if child.is_symlink():
                raise ValidationError("Profile folder must not contain symbolic links.")
            if child.is_file():
                try:
                    stat = child.stat()
                except OSError as exc:
                    raise ValidationError(f"Profile file cannot be read: {child.name}") from exc
                file_count += 1
                total_bytes += stat.st_size
                newest_modified_ns = max(newest_modified_ns, stat.st_mtime_ns)
        if file_count == 0:
            raise ValidationError("Profile folder contains no files.")
        return {"file_count": file_count, "total_bytes": total_bytes, "newest_modified_ns": newest_modified_ns}

    @staticmethod
    def _raise_if_cancelled(progress: ProgressReporter) -> None:
        if progress.is_cancelled():
            raise OperationCancelledError("Profile import was cancelled.")
