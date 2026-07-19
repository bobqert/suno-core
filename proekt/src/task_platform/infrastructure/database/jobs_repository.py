"""SQLite persistence for jobs."""

from __future__ import annotations

import json
import sqlite3

from task_platform.domain.entities.job import Job, JobStatus
from task_platform.domain.errors import ResourceNotFoundError
from task_platform.infrastructure.database.connection import Database

_SELECT = """
    SELECT j.*, w.name AS workspace_name, p.name AS package_name
    FROM jobs j
    JOIN workspaces w ON w.id = j.workspace_id
    JOIN json_packages p ON p.id = j.package_id
"""


class JobsRepository:
    """Persists jobs while keeping SQL out of the scheduler and view models."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def list_jobs(self) -> list[Job]:
        rows = self._database.fetch_all(f"{_SELECT} ORDER BY j.created_at DESC")
        return [self._from_row(row) for row in rows]

    def list_pending(self) -> list[Job]:
        """Jobs waiting for a free Provider execution slot, oldest first."""
        rows = self._database.fetch_all(
            f"{_SELECT} WHERE j.status = 'pending' ORDER BY j.created_at ASC"
        )
        return [self._from_row(row) for row in rows]

    def list_active(self) -> list[Job]:
        """Jobs currently occupying a Provider execution slot (queued or running)."""
        rows = self._database.fetch_all(
            f"{_SELECT} WHERE j.status IN ('queued', 'running') ORDER BY j.created_at ASC"
        )
        return [self._from_row(row) for row in rows]

    def get(self, job_id: str) -> Job:
        row = self._database.fetch_one(f"{_SELECT} WHERE j.id = ?", (job_id,))
        if row is None:
            raise ResourceNotFoundError("Job was not found.")
        return self._from_row(row)

    def add(self, job: Job) -> None:
        self._database.execute(
            """INSERT INTO jobs(id, workspace_id, package_id, status, parameters_json, provider_job_id,
                                 progress_stage, progress_percent, error_message, result_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                job.id,
                job.workspace_id,
                job.package_id,
                job.status,
                self._json(job.parameters),
                job.provider_job_id,
                job.progress_stage,
                job.progress_percent,
                job.error_message,
                job.result_path,
            ),
        )

    def mark_dispatched(self, job_id: str, provider_job_id: str) -> None:
        """Move a pending job into the queued state once the Provider has accepted it."""
        cursor = self._database.execute(
            """UPDATE jobs SET status = ?, provider_job_id = ?, started_at = datetime('now'),
                                updated_at = datetime('now')
               WHERE id = ?""",
            (JobStatus.QUEUED, provider_job_id, job_id),
        )
        self._require_updated(cursor)

    def update_progress(self, job_id: str, *, status: JobStatus, stage: str, percent: float | None) -> None:
        cursor = self._database.execute(
            """UPDATE jobs SET status = ?, progress_stage = ?, progress_percent = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (status, stage, percent, job_id),
        )
        self._require_updated(cursor)

    def mark_completed(self, job_id: str, *, result_path: str | None) -> None:
        cursor = self._database.execute(
            """UPDATE jobs SET status = ?, result_path = ?, progress_stage = 'Completed', progress_percent = 100.0,
                                completed_at = datetime('now'), updated_at = datetime('now')
               WHERE id = ?""",
            (JobStatus.COMPLETED, result_path, job_id),
        )
        self._require_updated(cursor)

    def mark_failed(self, job_id: str, *, error_message: str) -> None:
        cursor = self._database.execute(
            """UPDATE jobs SET status = ?, error_message = ?, completed_at = datetime('now'), updated_at = datetime('now')
               WHERE id = ?""",
            (JobStatus.FAILED, error_message, job_id),
        )
        self._require_updated(cursor)

    def mark_cancelled(self, job_id: str) -> None:
        cursor = self._database.execute(
            """UPDATE jobs SET status = ?, progress_stage = 'Cancelled', completed_at = datetime('now'),
                                updated_at = datetime('now')
               WHERE id = ?""",
            (JobStatus.CANCELLED, job_id),
        )
        self._require_updated(cursor)

    def set_result_path(self, job_id: str, result_path: str) -> None:
        cursor = self._database.execute(
            "UPDATE jobs SET result_path = ?, updated_at = datetime('now') WHERE id = ?",
            (result_path, job_id),
        )
        self._require_updated(cursor)

    def delete(self, job_id: str) -> None:
        cursor = self._database.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        self._require_updated(cursor)

    @staticmethod
    def _require_updated(cursor: sqlite3.Cursor) -> None:
        if cursor.rowcount != 1:
            raise ResourceNotFoundError("Job was not found.")

    @staticmethod
    def _json(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Job:
        return Job(
            id=row["id"],
            workspace_id=row["workspace_id"],
            package_id=row["package_id"],
            status=JobStatus(row["status"]),
            parameters=json.loads(row["parameters_json"]),
            provider_job_id=row["provider_job_id"],
            progress_stage=row["progress_stage"],
            progress_percent=row["progress_percent"],
            error_message=row["error_message"],
            result_path=row["result_path"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            workspace_name=row["workspace_name"],
            package_name=row["package_name"],
        )

