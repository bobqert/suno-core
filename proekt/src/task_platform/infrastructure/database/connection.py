"""SQLite connection lifecycle and migration runner."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from task_platform.infrastructure.database.migrations import MIGRATIONS


class Database:
    """Thread-safe owner of the application's SQLite connection."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._connection: sqlite3.Connection | None = None
        self._lock = threading.RLock()
        self._transaction_state = threading.local()

    def initialize(self) -> None:
        """Open the database and apply all pending migrations atomically."""
        with self._lock:
            if self._connection is not None:
                return
            connection = sqlite3.connect(self._path, check_same_thread=False, isolation_level=None)
            try:
                connection.row_factory = sqlite3.Row
                connection.execute("PRAGMA foreign_keys = ON")
                connection.execute("PRAGMA journal_mode = WAL")
                connection.execute("PRAGMA synchronous = NORMAL")
                connection.execute("PRAGMA busy_timeout = 5000")
                self._connection = connection
                self._apply_migrations()
            except Exception:
                self._connection = None
                connection.close()
                raise

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield an exclusive transaction that commits or rolls back as one unit."""
        with self._lock:
            connection = self._require_connection()
            depth = getattr(self._transaction_state, "depth", 0)
            savepoint = f"task_platform_savepoint_{depth}"
            try:
                if depth == 0:
                    connection.execute("BEGIN IMMEDIATE")
                else:
                    connection.execute(f"SAVEPOINT {savepoint}")
                self._transaction_state.depth = depth + 1
                yield connection
            except Exception:
                if depth == 0:
                    connection.rollback()
                else:
                    connection.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                    connection.execute(f"RELEASE SAVEPOINT {savepoint}")
                raise
            else:
                if depth == 0:
                    connection.commit()
                else:
                    connection.execute(f"RELEASE SAVEPOINT {savepoint}")
            finally:
                self._transaction_state.depth = depth

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> sqlite3.Cursor:
        """Execute one mutating statement in a short transaction."""
        with self.transaction() as connection:
            return connection.execute(statement, parameters)

    def fetch_one(self, statement: str, parameters: tuple[object, ...] = ()) -> sqlite3.Row | None:
        """Return the first row for a read-only query."""
        with self._lock:
            return self._require_connection().execute(statement, parameters).fetchone()

    def fetch_all(self, statement: str, parameters: tuple[object, ...] = ()) -> list[sqlite3.Row]:
        """Return every row for a read-only query without acquiring a write transaction."""
        with self._lock:
            return self._require_connection().execute(statement, parameters).fetchall()

    def close(self) -> None:
        """Close the connection once the Qt event loop has stopped."""
        with self._lock:
            if self._connection is not None:
                self._connection.close()
                self._connection = None

    def _apply_migrations(self) -> None:
        connection = self._require_connection()
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        applied = {row["version"] for row in connection.execute("SELECT version FROM schema_migrations")}
        try:
            for migration in MIGRATIONS:
                if migration.version in applied:
                    continue
                for statement in migration.statements:
                    connection.execute(statement)
                connection.execute(
                    "INSERT INTO schema_migrations(version, applied_at) VALUES (?, datetime('now'))",
                    (migration.version,),
                )
        except Exception:
            connection.rollback()
            raise
        else:
            connection.commit()

    def _require_connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("Database has not been initialized.")
        return self._connection
