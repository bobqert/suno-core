"""The Provider abstraction: the only boundary through which Task Platform executes work.

Everything in this package is a pure interface plus plain data. It knows
nothing about SQLite, Qt, or any concrete execution mechanism. A Provider may
be backed by a local process, browser automation, a remote API, or anything
else — Task Platform only ever depends on :class:`JobProvider`.
"""

from task_platform.domain.providers.base import (
    JobProvider,
    ProviderError,
    ProviderJobRequest,
    ProviderJobState,
    ProviderJobStatus,
    ProviderNotConnectedError,
    ProviderProgress,
    ProviderUnknownJobError,
    ProviderWorkspace,
)

__all__ = [
    "JobProvider",
    "ProviderError",
    "ProviderJobRequest",
    "ProviderJobState",
    "ProviderJobStatus",
    "ProviderNotConnectedError",
    "ProviderProgress",
    "ProviderUnknownJobError",
    "ProviderWorkspace",
]
