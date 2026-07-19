"""A fully self-contained Provider that simulates execution without any real backend.

``MockProvider`` implements :class:`task_platform.domain.providers.JobProvider`
exactly like a real Provider would: callers only ever see queued -> running ->
(completed | failed | cancelled), with progress updates in between. Timing and
outcomes are generated deterministically per job (seeded from the job id) so
runs are reproducible, but they still *feel* like real, variable-duration work:
different jobs take different amounts of time, progress arrives in irregular
steps, and a small fraction of jobs fail on their own.

Nothing here is polled on a background thread — state is derived from elapsed
wall-clock time each time the caller asks for it. That keeps the mock simple,
thread-safe, and independent of whatever cadence the scheduler polls at,
which is exactly how a real remote Provider would behave too (the truth lives
on the "server side"; callers just ask for a fresh reading).
"""

from __future__ import annotations

import random
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from task_platform.domain.providers.base import (
    JobProvider,
    ProviderJobRequest,
    ProviderJobState,
    ProviderJobStatus,
    ProviderNotConnectedError,
    ProviderProgress,
    ProviderUnknownJobError,
    ProviderWorkspace,
)

# Tunable simulation parameters. Kept small so the MVP is pleasant to exercise
# interactively, while still exhibiting every state the real system must handle.
_QUEUED_SECONDS = (1.0, 3.0)
_RUNNING_SECONDS = (4.0, 12.0)
_CANCEL_LATENCY_SECONDS = (0.3, 1.2)
_FAILURE_PROBABILITY = 0.12
_PROGRESS_STAGES = ("Preparing", "Processing", "Finalizing")


@dataclass
class _SimulatedJob:
    job_id: str
    start_time: float
    queued_duration: float
    running_duration: float
    will_fail: bool
    parameters: dict[str, object]
    cancel_requested_at: float | None = None


class MockProvider(JobProvider):
    """Simulated Provider: realistic timing, progress, and outcomes, no external calls."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._initialized = False
        self._connected_workspace: ProviderWorkspace | None = None
        self._jobs: dict[str, _SimulatedJob] = {}

    def initialize(self) -> None:
        self._initialized = True

    def connect(self, workspace: ProviderWorkspace) -> None:
        self._require_initialized()
        with self._lock:
            self._connected_workspace = workspace

    def start_job(self, job: ProviderJobRequest) -> str:
        self._require_connected()
        rng = random.Random(job.job_id)
        simulated = _SimulatedJob(
            job_id=job.job_id,
            start_time=time.monotonic(),
            queued_duration=rng.uniform(*_QUEUED_SECONDS),
            running_duration=rng.uniform(*_RUNNING_SECONDS),
            will_fail=rng.random() < _FAILURE_PROBABILITY,
            parameters=dict(job.parameters),
        )
        provider_job_id = f"mock-{job.job_id}"
        with self._lock:
            self._jobs[provider_job_id] = simulated
        return provider_job_id

    def get_job_status(self, job_id: str) -> ProviderJobStatus:
        simulated = self._require_job(job_id)
        state, _ = self._resolve(simulated)
        return ProviderJobStatus(state=state)

    def get_progress(self, job_id: str) -> ProviderProgress:
        simulated = self._require_job(job_id)
        state, elapsed_running = self._resolve(simulated)
        if state in (ProviderJobState.QUEUED,):
            return ProviderProgress(stage="Waiting in queue", percent=None)
        if state == ProviderJobState.CANCELLED:
            return ProviderProgress(stage="Cancelled", percent=None)
        if state == ProviderJobState.FAILED:
            return ProviderProgress(stage="Failed", percent=None)
        if state == ProviderJobState.COMPLETED:
            return ProviderProgress(stage="Completed", percent=100.0)
        fraction = min(1.0, max(0.0, elapsed_running / simulated.running_duration))
        stage_index = min(len(_PROGRESS_STAGES) - 1, int(fraction * len(_PROGRESS_STAGES)))
        return ProviderProgress(stage=_PROGRESS_STAGES[stage_index], percent=round(fraction * 100.0, 1))

    def cancel_job(self, job_id: str) -> None:
        simulated = self._require_job(job_id)
        with self._lock:
            if simulated.cancel_requested_at is None:
                simulated.cancel_requested_at = time.monotonic()

    def download_results(self, job_id: str, destination: Path) -> Path:
        simulated = self._require_job(job_id)
        state, _ = self._resolve(simulated)
        if state != ProviderJobState.COMPLETED:
            raise ProviderUnknownJobError("Results are only available for completed jobs.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            f"Mock provider result for job {job_id}\nparameters: {simulated.parameters}\n",
            encoding="utf-8",
        )
        return destination

    def disconnect(self) -> None:
        with self._lock:
            self._connected_workspace = None
            self._jobs.clear()

    def _resolve(self, simulated: _SimulatedJob) -> tuple[ProviderJobState, float]:
        """Derive the job's current state (and running-phase elapsed seconds) from wall time."""
        now = time.monotonic()
        if simulated.cancel_requested_at is not None:
            rng = random.Random(f"{simulated.job_id}-cancel")
            latency = rng.uniform(*_CANCEL_LATENCY_SECONDS)
            if now >= simulated.cancel_requested_at + latency:
                return ProviderJobState.CANCELLED, 0.0
            # Cancellation accepted but not yet in effect: report whatever phase we were in.
        elapsed = now - simulated.start_time
        if elapsed < simulated.queued_duration:
            return ProviderJobState.QUEUED, 0.0
        elapsed_running = elapsed - simulated.queued_duration
        if elapsed_running < simulated.running_duration:
            return ProviderJobState.RUNNING, elapsed_running
        if simulated.cancel_requested_at is not None:
            return ProviderJobState.CANCELLED, simulated.running_duration
        return (
            (ProviderJobState.FAILED if simulated.will_fail else ProviderJobState.COMPLETED),
            simulated.running_duration,
        )

    def _require_initialized(self) -> None:
        if not self._initialized:
            raise ProviderNotConnectedError("Provider has not been initialized.")

    def _require_connected(self) -> None:
        self._require_initialized()
        with self._lock:
            if self._connected_workspace is None:
                raise ProviderNotConnectedError("Provider is not connected to a workspace.")

    def _require_job(self, job_id: str) -> _SimulatedJob:
        with self._lock:
            simulated = self._jobs.get(job_id)
        if simulated is None:
            raise ProviderUnknownJobError(f"Unknown provider job id: {job_id}")
        return simulated
