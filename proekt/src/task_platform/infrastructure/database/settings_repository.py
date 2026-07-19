"""SQLite repository for typed application settings."""

from __future__ import annotations

import json
from collections.abc import Mapping

from task_platform.infrastructure.database.connection import Database


class SettingsRepository:
    """Stores JSON-serializable values by stable setting key."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, key: str) -> object | None:
        row = self._database.fetch_one("SELECT value_json FROM settings WHERE key = ?", (key,))
        return None if row is None else json.loads(row["value_json"])

    def all(self) -> Mapping[str, object]:
        rows = self._database.fetch_all("SELECT key, value_json FROM settings")
        return {row["key"]: json.loads(row["value_json"]) for row in rows}

    def set(self, key: str, value: object) -> None:
        serialized = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        self._database.execute(
            """
            INSERT INTO settings(key, value_json, updated_at) VALUES (?, ?, datetime('now'))
            ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
            """,
            (key, serialized),
        )
