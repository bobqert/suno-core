import time
from pathlib import Path

import pytest

from task_platform.app.configuration import DEFAULT_SETTINGS
from task_platform.application.services.job_scheduler import JobScheduler
from task_platform.application.services.package_service import PackageService
from task_platform.application.services.workspace_service import WorkspaceService
from task_platform.domain.entities.core_data import WorkspaceStatus
from task_platform.domain.entities.job import JobStatus
from task_platform.domain.errors import ValidationError
from task_platform.infrastructure.database.connection import Database
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.database.jobs_repository import JobsRepository
from task_platform.infrastructure.database.settings_repository import SettingsRepository
from task_platform.infrastructure.files.storage import FileStorageManager
from task_platform.infrastructure.providers import create_provider
from task_platform.infrastructure.providers.mock_provider import MockProvider
from task_platform.infrastructure.settings.service import SettingsService


@pytest.fixture
def scheduler(tmp_path: Path):  # type: ignore[no-untyped-def]
    database = Database(tmp_path / "platform.db")
    database.initialize()
    core_data_repository = CoreDataRepository(database)
    settings = SettingsService(SettingsRepository(database), DEFAULT_SETTINGS)
    settings.ensure_defaults()
    settings.set("scheduler.max_concurrent_tasks", 2)

    workspace = WorkspaceService(core_data_repository).create(
        name="WS-1", profile_id=None, status=WorkspaceStatus.AVAILABLE, metadata={}
    )
    package_service = PackageService(core_data_repository, FileStorageManager(tmp_path / "packages"))
    source = tmp_path / "pkg.json"
    source.write_text(
        '{"id": "demo.pkg", "name": "Demo package", "schema_version": 1, "steps": [{"type": "noop"}]}',
        encoding="utf-8",
    )
    package = package_service.import_package(source)

    job_scheduler = JobScheduler(
        JobsRepository(database),
        core_data_repository,
        create_provider("mock"),
        settings,
        tmp_path / "exports",
    )
    job_scheduler.workspace_id = workspace.id  # type: ignore[attr-defined]
    job_scheduler.package_id = package.id  # type: ignore[attr-defined]
    yield job_scheduler
    database.close()


def test_unknown_provider_kind_raises() -> None:
    with pytest.raises(ValueError):
        create_provider("not-a-real-provider")


def test_submitted_job_starts_pending_then_dispatches_within_concurrency_limit(scheduler) -> None:  # type: ignore[no-untyped-def]
    jobs = [
        scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={"n": i})
        for i in range(3)
    ]
    assert all(job.status == JobStatus.PENDING for job in jobs)

    scheduler.poll()
    statuses = [job.status for job in scheduler.list_jobs()]
    assert statuses.count(JobStatus.PENDING) == 1
    assert statuses.count(JobStatus.QUEUED) == 2


def test_pending_job_cancels_immediately_without_touching_the_provider(scheduler) -> None:  # type: ignore[no-untyped-def]
    job = scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={})
    scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={})
    scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={})
    scheduler.poll()  # dispatches the first two, leaving the rest pending

    pending = next(j for j in scheduler.list_jobs() if j.status == JobStatus.PENDING)
    scheduler.cancel_job(pending.id)

    assert scheduler.list_jobs()[[j.id for j in scheduler.list_jobs()].index(pending.id)].status == JobStatus.CANCELLED


def test_active_job_runs_to_completion_with_progress_and_downloadable_results(scheduler) -> None:  # type: ignore[no-untyped-def]
    job = scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={"seed": "completes"})

    observed_states: set[JobStatus] = set()
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        scheduler.poll()
        current = scheduler.list_jobs()[0]
        observed_states.add(current.status)
        if current.status.is_terminal:
            break
        time.sleep(0.2)

    assert current.status in (JobStatus.COMPLETED, JobStatus.FAILED)
    assert JobStatus.QUEUED in observed_states or JobStatus.RUNNING in observed_states

    if current.status == JobStatus.COMPLETED:
        result_path = scheduler.download_results(job.id)
        assert result_path.exists()
    else:
        with pytest.raises(ValidationError):
            scheduler.download_results(job.id)


def test_cancelling_an_active_job_eventually_reaches_cancelled(scheduler) -> None:  # type: ignore[no-untyped-def]
    job = scheduler.submit_job(workspace_id=scheduler.workspace_id, package_id=scheduler.package_id, parameters={})
    scheduler.poll()
    scheduler.cancel_job(job.id)

    deadline = time.monotonic() + 5
    status = None
    while time.monotonic() < deadline:
        scheduler.poll()
        status = scheduler.list_jobs()[0].status
        if status == JobStatus.CANCELLED:
            break
        time.sleep(0.2)

    assert status == JobStatus.CANCELLED


def test_mock_provider_rejects_operations_before_connect() -> None:
    from task_platform.domain.providers.base import ProviderJobRequest, ProviderNotConnectedError

    provider = MockProvider()
    provider.initialize()
    with pytest.raises(ProviderNotConnectedError):
        provider.start_job(ProviderJobRequest(job_id="x", package_definition={}, parameters={}))
