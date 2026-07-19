"""Job entity: the platform's own record of a unit of work dispatched to a Provider.

A Job is deliberately Provider-agnostic. It tracks *our* view of the work
(what was requested, who owns it, and its current lifecycle state) while the
``provider_job_id`` field is the only place a foreign, provider-specific
identifier is allowed to leak in. Everything else in the application talks in
terms of ``Job`` and ``JobStatus``, never in terms of a particular Provider's
internal representation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from task_platform.domain.entities.core_data import JsonValue


class JobStatus(StrEnum):
    """Lifecycle of a job as tracked by Task Platform (mirrors, but is distinct from,
    whatever states the connected Provider happens to use internally)."""

    PENDING = "pending"        # created locally, not yet handed to a Provider (queue slot not free)
    QUEUED = "queued"          # handed to the Provider; Provider has accepted it but not started work
    RUNNING = "running"        # Provider reports active execution
    COMPLETED = "completed"    # Provider finished successfully; results may be downloaded
    FAILED = "failed"          # Provider reported failure, or dispatch/polling raised a ProviderError
    CANCELLED = "cancelled"    # cancellation was requested and the Provider confirmed it stopped

    @property
    def is_terminal(self) -> bool:
        return self in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED)

    @property
    def is_active(self) -> bool:
        """True while the job occupies a Provider execution slot."""
        return self in (JobStatus.QUEUED, JobStatus.RUNNING)


@dataclass(frozen=True, slots=True)
class Job:
    id: str
    workspace_id: str
    package_id: str
    status: JobStatus
    parameters: dict[str, JsonValue]
    provider_job_id: str | None
    progress_stage: str
    progress_percent: float | None
    error_message: str | None
    result_path: str | None
    created_at: str
    updated_at: str
    started_at: str | None
    completed_at: str | None
    workspace_name: str | None = None
    package_name: str | None = None
