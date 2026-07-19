"""Versioned SQLite schema migrations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    statements: tuple[str, ...]


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        version=1,
        statements=(
            """
            CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,
            """
            CREATE TABLE app_state (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,
            """
            CREATE TABLE events (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL DEFAULT (datetime('now')),
            level TEXT NOT NULL CHECK(level IN ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')),
            category TEXT NOT NULL,
            message TEXT NOT NULL,
            context_json TEXT NOT NULL DEFAULT '{}'
            )
            """,
            "CREATE INDEX idx_events_timestamp ON events(timestamp DESC)",
        ),
    ),
    Migration(
        version=2,
        statements=(
            """
            CREATE TABLE local_profiles (
                id TEXT PRIMARY KEY,
                internal_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                source_path TEXT NOT NULL UNIQUE,
                managed_path TEXT NOT NULL UNIQUE,
                fingerprint TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('ready', 'invalid')),
                metadata_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,
            """
            CREATE TABLE workspaces (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                profile_id TEXT REFERENCES local_profiles(id) ON DELETE SET NULL,
                status TEXT NOT NULL CHECK(status IN ('available', 'busy', 'unavailable', 'disabled')),
                metadata_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,
            """
            CREATE TABLE json_packages (
                id TEXT PRIMARY KEY,
                package_id TEXT NOT NULL,
                name TEXT NOT NULL,
                schema_version INTEGER NOT NULL CHECK(schema_version >= 1),
                source_path TEXT NOT NULL UNIQUE,
                managed_path TEXT NOT NULL UNIQUE,
                checksum TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('ready', 'disabled')),
                metadata_json TEXT NOT NULL,
                definition_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,
            "CREATE INDEX idx_workspaces_status ON workspaces(status)",
            "CREATE INDEX idx_workspaces_profile_id ON workspaces(profile_id)",
            "CREATE INDEX idx_json_packages_state ON json_packages(state)",
        ),
    ),
    Migration(
        version=3,
        statements=(
            """
            CREATE TABLE jobs (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
                package_id TEXT NOT NULL REFERENCES json_packages(id) ON DELETE CASCADE,
                status TEXT NOT NULL CHECK(status IN ('pending', 'queued', 'running', 'completed', 'failed', 'cancelled')),
                parameters_json TEXT NOT NULL,
                provider_job_id TEXT,
                progress_stage TEXT NOT NULL DEFAULT '',
                progress_percent REAL,
                error_message TEXT,
                result_path TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                started_at TEXT,
                completed_at TEXT
            )
            """,
            "CREATE INDEX idx_jobs_status ON jobs(status)",
            "CREATE INDEX idx_jobs_workspace_id ON jobs(workspace_id)",
            "CREATE INDEX idx_jobs_created_at ON jobs(created_at DESC)",
        ),
    ),
)
