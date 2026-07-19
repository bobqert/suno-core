"""JSON task-package validation, preview, import, and lifecycle use cases."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4

from task_platform.application.services.progress import NULL_PROGRESS, ProgressReporter
from task_platform.domain.entities.core_data import JsonPackage, JsonValue, PackageState
from task_platform.domain.errors import DuplicateResourceError, ValidationError
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.files.storage import FileStorageManager


class PackageService:
    """Validates versioned task packages and stores immutable managed copies."""

    def __init__(self, repository: CoreDataRepository, storage: FileStorageManager) -> None:
        self._repository = repository
        self._storage = storage

    def list_packages(self) -> list[JsonPackage]:
        return self._repository.list_packages()

    def preview(self, source_path: Path) -> dict[str, JsonValue]:
        source = source_path.expanduser().resolve(strict=True)
        return self._read_and_validate(source)

    def import_package(self, source_path: Path, *, progress: ProgressReporter = NULL_PROGRESS) -> JsonPackage:
        source = source_path.expanduser().resolve(strict=True)
        progress.report("Validating package")
        source_text = str(source)
        definition = self._read_and_validate(source)
        if self._repository.find_package_by_source(source_text) is not None:
            raise DuplicateResourceError("This JSON package has already been imported.")
        progress.report("Checking for duplicate packages")
        checksum = self._storage.file_sha256(source, progress=progress)
        duplicate = self._repository.find_package_by_checksum(checksum)
        if duplicate is not None:
            raise DuplicateResourceError(f"This package duplicates '{duplicate.name}'.")
        record_id = str(uuid4())
        managed_path = self._storage.copy_file(source, f"{record_id}.json", progress=progress)
        package = JsonPackage(
            record_id,
            str(definition["id"]),
            str(definition["name"]),
            int(definition["schema_version"]),
            source_text,
            str(managed_path),
            checksum,
            PackageState.READY,
            {"step_count": len(definition["steps"]), "source_filename": source.name},
            definition,
            "",
            "",
        )
        try:
            self._repository.add_package(package)
        except sqlite3.IntegrityError as exc:
            self._storage.delete_file(f"{record_id}.json")
            raise DuplicateResourceError("This JSON package has already been imported.") from exc
        progress.report("Finishing")
        return self._repository.get_package(record_id)

    def set_state(self, package_id: str, state: PackageState) -> None:
        self._repository.update_package_state(package_id, state)

    def delete(self, package_id: str) -> None:
        package = self._repository.get_package(package_id)
        self._repository.delete_package(package_id)
        self._storage.delete_file(self._storage.relative_path(Path(package.managed_path)))

    @staticmethod
    def _read_and_validate(path: Path) -> dict[str, JsonValue]:
        if path.suffix.lower() != ".json":
            raise ValidationError("Package file must use the .json extension.")
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValidationError("Package file exceeds the 10 MiB import limit.")
        try:
            with path.open("r", encoding="utf-8") as file_handle:
                value = json.load(file_handle, parse_constant=_reject_nonstandard_constant)
        except UnicodeDecodeError as exc:
            raise ValidationError("Package must be UTF-8 encoded JSON.") from exc
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
        except ValueError as exc:
            raise ValidationError(f"Invalid JSON package: {exc}") from exc
        if not isinstance(value, dict):
            raise ValidationError("Package root must be a JSON object.")
        required = {"schema_version", "id", "name", "steps"}
        missing = required.difference(value)
        if missing:
            raise ValidationError(f"Package is missing required fields: {', '.join(sorted(missing))}.")
        if not isinstance(value["schema_version"], int) or isinstance(value["schema_version"], bool) or value["schema_version"] < 1:
            raise ValidationError("schema_version must be a positive integer.")
        for field in ("id", "name"):
            if not isinstance(value[field], str) or not value[field].strip() or len(value[field]) > 200:
                raise ValidationError(f"{field} must be a non-empty string of at most 200 characters.")
        steps = value["steps"]
        if not isinstance(steps, list) or not steps:
            raise ValidationError("steps must be a non-empty JSON array.")
        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict) or not isinstance(step.get("type"), str) or not step["type"].strip():
                raise ValidationError(f"Step {index} must be an object with a non-empty type string.")
        return value


def _reject_nonstandard_constant(value: str) -> None:
    raise ValueError(f"Non-standard JSON numeric constant '{value}' is not allowed.")
