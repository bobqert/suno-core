"""SQLite repository for user-visible application events."""

from __future__ import annotations

import json
from collections.abc import Mapping

from task_platform.infrastructure.database.connection import Database


class EventsRepository:
    """Writes structured operational events for the future Logs page."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def append(self, *, level: str, category: str, message: str, context: Mapping[str, object]) -> None:
        """Persist one event with JSON context in the same local database."""
        self._database.execute(
            "INSERT INTO events(level, category, message, context_json) VALUES (?, ?, ?, ?)",
            (
                level.upper(),
                category,
                message,
                json.dumps(dict(context), ensure_ascii=False, default=str, separators=(",", ":")),
            ),
        )

    def prune_older_than(self, retention_days: int) -> int:
        """Delete events older than ``retention_days`` and return the number removed.

        Relies on the existing ``idx_events_timestamp`` index, so this stays cheap
        even as the table grows.
        """
        cursor = self._database.execute(
            "DELETE FROM events WHERE timestamp < datetime('now', ?)",
            (f"-{int(retention_days)} days",),
        )
        return cursor.rowcount
