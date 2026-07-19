"""Workspace management use cases."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from uuid import uuid4

from task_platform.domain.entities.core_data import JsonValue, Workspace, WorkspaceStatus
from task_platform.domain.errors import DuplicateResourceError, ValidationError
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository


class WorkspaceService:
    """Creates, edits, lists, and deletes task workspaces."""

    def __init__(self, repository: CoreDataRepository) -> None:
        self._repository = repository

    def list_workspaces(self) -> list[Workspace]:
        return self._repository.list_workspaces()

    def create(self, *, name: str, profile_id: str | None, status: WorkspaceStatus, metadata: dict[str, JsonValue]) -> Workspace:
        normalized_name = self._name(name)
        if profile_id is not None:
            self._repository.get_profile(profile_id)
        workspace = Workspace(str(uuid4()), normalized_name, profile_id, status, self._metadata(metadata), "", "")
        try:
            self._repository.add_workspace(workspace)
        except sqlite3.IntegrityError as exc:
            raise DuplicateResourceError(f"A workspace named '{normalized_name}' already exists.") from exc
        return self._repository.get_workspace(workspace.id)

    def update(self, workspace_id: str, *, name: str, profile_id: str | None, status: WorkspaceStatus, metadata: dict[str, JsonValue]) -> Workspace:
        existing = self._repository.get_workspace(workspace_id)
        if profile_id is not None:
            self._repository.get_profile(profile_id)
        updated = replace(existing, name=self._name(name), profile_id=profile_id, status=status, metadata=self._metadata(metadata))
        try:
            self._repository.update_workspace(updated)
        except sqlite3.IntegrityError as exc:
            raise DuplicateResourceError(f"A workspace named '{updated.name}' already exists.") from exc
        return self._repository.get_workspace(workspace_id)

    def delete(self, workspace_id: str) -> None:
        self._repository.delete_workspace(workspace_id)

    @staticmethod
    def _name(name: str) -> str:
        normalized = name.strip()
        if not 1 <= len(normalized) <= 100:
            raise ValidationError("Workspace name must contain 1 to 100 characters.")
        return normalized

    @staticmethod
    def _metadata(metadata: dict[str, JsonValue]) -> dict[str, JsonValue]:
        if not isinstance(metadata, dict):
            raise ValidationError("Workspace metadata must be a JSON object.")
        try:
            serialized = json.dumps(metadata, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ValidationError("Workspace metadata must contain valid JSON values.") from exc
        if len(serialized.encode("utf-8")) > 64 * 1024:
            raise ValidationError("Workspace metadata exceeds the 64 KiB limit.")
        return metadata
