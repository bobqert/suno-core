"""Job dispatch, polling, and lifecycle orchestration.

``JobScheduler`` is the only piece of application logic that talks to a
:class:`~task_platform.domain.providers.JobProvider`. It knows nothing about
*which* Provider is configured — it is handed one at construction time — so
replacing ``MockProvider`` with a real implementation later never requires
changing this file, the UI, or the database layer.

The scheduler is deliberately pull-based rather than thread-driven: callers
(normally a UI timer) invoke :meth:`poll` on whatever cadence they like, and
each call both dispatches newly-pending jobs (respecting the configured
concurrency limit) and refreshes the status of jobs already running on the
Provider. This keeps the scheduler itself framework-agnostic and easy to test
synchronously.
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from task_platform.domain.entities.core_data import JsonValue
from task_platform.domain.entities.job import Job, JobStatus
from task_platform.domain.errors import ValidationError
from task_platform.domain.providers import (
    JobProvider,
    ProviderError,
    ProviderJobRequest,
    ProviderJobState,
    ProviderWorkspace,
)
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.database.jobs_repository import JobsRepository
from task_platform.infrastructure.settings.service import SettingsService


class JobScheduler:
    """Queues jobs locally and hands them to the configured Provider within the concurrency limit."""

    def __init__(
        self,
        jobs_repository: JobsRepository,
        core_data_repository: CoreDataRepository,
        provider: JobProvider,
        settings: SettingsService,
        exports_root: Path,
    ) -> None:
        self._jobs = jobs_repository
        self._core_data = core_data_repository
        self._provider = provider
        self._settings = settings
        self._exports_root = exports_root
        self._provider_initialized = False
        self._connected_workspace_id: str | None = None

    def list_jobs(self) -> list[Job]:
        return self._jobs.list_jobs()

    def submit_job(self, *, workspace_id: str, package_id: str, parameters: dict[str, JsonValue]) -> Job:
        """Queue a new job locally. It is handed to the Provider on a later ``poll()``."""
        self._core_data.get_workspace(workspace_id)
        self._core_data.get_package(package_id)
        job = Job(
            id=str(uuid4()),
            workspace_id=workspace_id,
            package_id=package_id,
            status=JobStatus.PENDING,
            parameters=parameters,
            provider_job_id=None,
            progress_stage="Waiting for an execution slot",
            progress_percent=None,
            error_message=None,
            result_path=None,
            created_at="",
            updated_at="",
            started_at=None,
            completed_at=None,
        )
        self._jobs.add(job)
        return self._jobs.get(job.id)

    def poll(self) -> list[Job]:
        """Dispatch pending jobs and refresh active ones. Safe to call on any cadence."""
        self._dispatch_pending()
        self._poll_active()
        return self._jobs.list_jobs()

    def cancel_job(self, job_id: str) -> None:
        job = self._jobs.get(job_id)
        if job.status == JobStatus.PENDING:
            self._jobs.mark_cancelled(job_id)
            return
        if job.status.is_terminal:
            return
        if job.provider_job_id is not None:
            self._provider.cancel_job(job.provider_job_id)
        # The transition to CANCELLED is observed and persisted on the next poll(),
        # once the Provider confirms it actually stopped.

    def download_results(self, job_id: str) -> Path:
        job = self._jobs.get(job_id)
        if job.status != JobStatus.COMPLETED:
            raise ValidationError("Results can only be downloaded once a job has completed.")
        if job.provider_job_id is None:
            raise ValidationError("Job has no Provider execution record to download from.")
        destination = self._exports_root / job.id / "result.txt"
        path = self._provider.download_results(job.provider_job_id, destination)
        self._jobs.set_result_path(job.id, str(path))
        return path

    def _dispatch_pending(self) -> None:
        limit = int(self._settings.get("scheduler.max_concurrent_tasks"))
        active_count = len(self._jobs.list_active())
        if active_count >= limit:
            return
        for job in self._jobs.list_pending():
            if active_count >= limit:
                break
            try:
                self._dispatch(job)
            except ProviderError as exc:
                self._jobs.mark_failed(job.id, error_message=str(exc))
            else:
                active_count += 1

    def _dispatch(self, job: Job) -> None:
        self._ensure_connected(job.workspace_id)
        package = self._core_data.get_package(job.package_id)
        request = ProviderJobRequest(job_id=job.id, package_definition=package.definition, parameters=job.parameters)
        provider_job_id = self._provider.start_job(request)
        self._jobs.mark_dispatched(job.id, provider_job_id)

    def _ensure_connected(self, workspace_id: str) -> None:
        if not self._provider_initialized:
            self._provider.initialize()
            self._provider_initialized = True
        if self._connected_workspace_id == workspace_id:
            return
        workspace = self._core_data.get_workspace(workspace_id)
        self._provider.connect(ProviderWorkspace(id=workspace.id, name=workspace.name, metadata=workspace.metadata))
        self._connected_workspace_id = workspace_id

    def _poll_active(self) -> None:
        for job in self._jobs.list_active():
            if job.provider_job_id is None:
                continue
            try:
                status = self._provider.get_job_status(job.provider_job_id)
            except ProviderError as exc:
                self._jobs.mark_failed(job.id, error_message=str(exc))
                continue
            if status.state == ProviderJobState.QUEUED:
                continue
            if status.state == ProviderJobState.RUNNING:
                progress = self._provider.get_progress(job.provider_job_id)
                self._jobs.update_progress(job.id, status=JobStatus.RUNNING, stage=progress.stage, percent=progress.percent)
            elif status.state == ProviderJobState.COMPLETED:
                self._jobs.mark_completed(job.id, result_path=None)
            elif status.state == ProviderJobState.FAILED:
                self._jobs.mark_failed(job.id, error_message="The provider reported that this job failed.")
            elif status.state == ProviderJobState.CANCELLED:
                self._jobs.mark_cancelled(job.id)
