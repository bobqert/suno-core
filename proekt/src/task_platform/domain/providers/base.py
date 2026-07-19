"""Abstract Provider interface.

Task Platform (UI, scheduler, database, application services) depends only on
``JobProvider`` and the plain data types declared here. It does not know, and
must never need to know, how a concrete Provider performs work: whether that
is a local subprocess, browser automation, a remote HTTP API, or a mock used
for development. Swapping the concrete implementation must never require a
change anywhere outside ``infrastructure/providers``.

The method set intentionally matches the operations named in the platform
specification: initialize, connect, start_job, get_job_status, get_progress,
cancel_job, download_results, disconnect.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from task_platform.domain.entities.core_data import JsonValue
from task_platform.domain.errors import DomainError


class ProviderJobState(StrEnum):
    """The execution states a Provider can report for a job it is running.

    Deliberately a *separate* enum from ``task_platform.domain.entities.job.JobStatus``:
    the Provider's vocabulary belongs to the Provider boundary, while
    ``JobStatus`` is the platform's own, stable lifecycle model. The scheduler
    is the single place that translates between the two.
    """

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class ProviderWorkspace:
    """The minimal, opaque description of a workspace a Provider connects to.

    Providers should treat ``metadata`` as an opaque bag; Task Platform does
    not assume any particular Provider requires particular keys.
    """

    id: str
    name: str
    metadata: dict[str, JsonValue]


@dataclass(frozen=True, slots=True)
class ProviderJobRequest:
    """Everything a Provider needs to start one unit of work.

    ``definition`` carries the JSON package definition describing the work,
    and ``parameters`` carries the caller-supplied inputs for this run. Both
    are opaque, provider-agnostic JSON values.
    """

    job_id: str
    package_definition: dict[str, JsonValue]
    parameters: dict[str, JsonValue]


@dataclass(frozen=True, slots=True)
class ProviderJobStatus:
    state: ProviderJobState
    detail: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderProgress:
    """A point-in-time progress reading. ``percent`` may be omitted (indeterminate work)."""

    stage: str
    percent: float | None = None


class ProviderError(DomainError):
    """Raised when a Provider operation fails for a reason outside Task Platform's control."""


class ProviderNotConnectedError(ProviderError):
    """Raised when a Provider operation is attempted before connect() has succeeded."""


class ProviderUnknownJobError(ProviderError):
    """Raised when a Provider is asked about a job id it has no record of."""


class JobProvider(ABC):
    """Abstract execution backend. Task Platform depends only on this interface."""

    @abstractmethod
    def initialize(self) -> None:
        """One-time setup before any workspace connection is made (e.g. load credentials)."""

    @abstractmethod
    def connect(self, workspace: ProviderWorkspace) -> None:
        """Establish whatever session/handle is needed to run jobs against ``workspace``."""

    @abstractmethod
    def start_job(self, job: ProviderJobRequest) -> str:
        """Submit work to the Provider and return its provider-assigned job id."""

    @abstractmethod
    def get_job_status(self, job_id: str) -> ProviderJobStatus:
        """Return the Provider's current state for a previously started job."""

    @abstractmethod
    def get_progress(self, job_id: str) -> ProviderProgress:
        """Return the Provider's current progress reading for a job."""

    @abstractmethod
    def cancel_job(self, job_id: str) -> None:
        """Request cancellation of a running or queued job. Idempotent."""

    @abstractmethod
    def download_results(self, job_id: str, destination: Path) -> Path:
        """Materialize a completed job's output under ``destination`` and return its path."""

    @abstractmethod
    def disconnect(self) -> None:
        """Release whatever ``connect`` acquired. Safe to call even if never connected."""
