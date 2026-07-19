"""SQLite repositories for Module 2 core data."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence

from task_platform.domain.entities.core_data import JsonPackage, LocalProfile, PackageState, ProfileState, Workspace, WorkspaceStatus
from task_platform.domain.errors import ResourceNotFoundError
from task_platform.infrastructure.database.connection import Database


class CoreDataRepository:
    """Persists core entities while keeping SQL out of application services."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def list_profiles(self) -> list[LocalProfile]:
        rows = self._database.fetch_all("SELECT * FROM local_profiles ORDER BY internal_name COLLATE NOCASE")
        return [self._profile_from_row(row) for row in rows]

    def get_profile(self, profile_id: str) -> LocalProfile:
        row = self._database.fetch_one("SELECT * FROM local_profiles WHERE id = ?", (profile_id,))
        if row is None:
            raise ResourceNotFoundError("Profile was not found.")
        return self._profile_from_row(row)

    def find_profile_by_source(self, source_path: str) -> LocalProfile | None:
        row = self._database.fetch_one("SELECT * FROM local_profiles WHERE source_path = ?", (source_path,))
        return None if row is None else self._profile_from_row(row)

    def find_profile_by_fingerprint(self, fingerprint: str) -> LocalProfile | None:
        row = self._database.fetch_one("SELECT * FROM local_profiles WHERE fingerprint = ?", (fingerprint,))
        return None if row is None else self._profile_from_row(row)

    def add_profile(self, profile: LocalProfile) -> None:
        self._database.execute(
            """INSERT INTO local_profiles(id, internal_name, source_path, managed_path, fingerprint, state, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (profile.id, profile.internal_name, profile.source_path, profile.managed_path, profile.fingerprint, profile.state, self._json(profile.metadata)),
        )

    def delete_profile(self, profile_id: str) -> None:
        cursor = self._database.execute("DELETE FROM local_profiles WHERE id = ?", (profile_id,))
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Profile was not found.")

    def list_workspaces(self) -> list[Workspace]:
        rows = self._database.fetch_all(
            """SELECT w.*, p.internal_name AS profile_name FROM workspaces w
               LEFT JOIN local_profiles p ON p.id = w.profile_id ORDER BY w.name COLLATE NOCASE"""
        )
        return [self._workspace_from_row(row) for row in rows]

    def get_workspace(self, workspace_id: str) -> Workspace:
        row = self._database.fetch_one(
            """SELECT w.*, p.internal_name AS profile_name FROM workspaces w
               LEFT JOIN local_profiles p ON p.id = w.profile_id WHERE w.id = ?""",
            (workspace_id,),
        )
        if row is None:
            raise ResourceNotFoundError("Workspace was not found.")
        return self._workspace_from_row(row)

    def add_workspace(self, workspace: Workspace) -> None:
        self._database.execute(
            """INSERT INTO workspaces(id, name, profile_id, status, metadata_json) VALUES (?, ?, ?, ?, ?)""",
            (workspace.id, workspace.name, workspace.profile_id, workspace.status, self._json(workspace.metadata)),
        )

    def update_workspace(self, workspace: Workspace) -> None:
        cursor = self._database.execute(
            """UPDATE workspaces SET name = ?, profile_id = ?, status = ?, metadata_json = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (workspace.name, workspace.profile_id, workspace.status, self._json(workspace.metadata), workspace.id),
        )
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Workspace was not found.")

    def delete_workspace(self, workspace_id: str) -> None:
        cursor = self._database.execute("DELETE FROM workspaces WHERE id = ?", (workspace_id,))
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Workspace was not found.")

    def list_packages(self) -> list[JsonPackage]:
        rows = self._database.fetch_all("SELECT * FROM json_packages ORDER BY name COLLATE NOCASE")
        return [self._package_from_row(row) for row in rows]

    def get_package(self, package_id: str) -> JsonPackage:
        row = self._database.fetch_one("SELECT * FROM json_packages WHERE id = ?", (package_id,))
        if row is None:
            raise ResourceNotFoundError("Package was not found.")
        return self._package_from_row(row)

    def find_package_by_source(self, source_path: str) -> JsonPackage | None:
        row = self._database.fetch_one("SELECT * FROM json_packages WHERE source_path = ?", (source_path,))
        return None if row is None else self._package_from_row(row)

    def find_package_by_checksum(self, checksum: str) -> JsonPackage | None:
        row = self._database.fetch_one("SELECT * FROM json_packages WHERE checksum = ?", (checksum,))
        return None if row is None else self._package_from_row(row)

    def add_package(self, package: JsonPackage) -> None:
        self._database.execute(
            """INSERT INTO json_packages(id, package_id, name, schema_version, source_path, managed_path, checksum, state, metadata_json, definition_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (package.id, package.package_id, package.name, package.schema_version, package.source_path, package.managed_path, package.checksum, package.state, self._json(package.metadata), self._json(package.definition)),
        )

    def update_package_state(self, package_id: str, state: PackageState) -> None:
        cursor = self._database.execute("UPDATE json_packages SET state = ?, updated_at = datetime('now') WHERE id = ?", (state, package_id))
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Package was not found.")

    def delete_package(self, package_id: str) -> None:
        cursor = self._database.execute("DELETE FROM json_packages WHERE id = ?", (package_id,))
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Package was not found.")

    @staticmethod
    def _json(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    @staticmethod
    def _profile_from_row(row: sqlite3.Row) -> LocalProfile:
        return LocalProfile(row["id"], row["internal_name"], row["source_path"], row["managed_path"], row["fingerprint"], ProfileState(row["state"]), json.loads(row["metadata_json"]), row["created_at"], row["updated_at"])

    @staticmethod
    def _workspace_from_row(row: sqlite3.Row) -> Workspace:
        return Workspace(row["id"], row["name"], row["profile_id"], WorkspaceStatus(row["status"]), json.loads(row["metadata_json"]), row["created_at"], row["updated_at"], row["profile_name"] if "profile_name" in row.keys() else None)

    @staticmethod
    def _package_from_row(row: sqlite3.Row) -> JsonPackage:
        return JsonPackage(row["id"], row["package_id"], row["name"], row["schema_version"], row["source_path"], row["managed_path"], row["checksum"], PackageState(row["state"]), json.loads(row["metadata_json"]), json.loads(row["definition_json"]), row["created_at"], row["updated_at"])
