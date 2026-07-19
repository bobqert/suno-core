"""Concrete Provider implementations and the factory that selects one.

This is the *only* place in the codebase allowed to know which concrete
Provider is in use. The MVP ships one implementation, ``MockProvider``, which
simulates realistic execution so the rest of the platform (UI, scheduler,
database) can be built and tested end-to-end without a real backend. A future
real Provider (local process, browser automation, remote API, ...) is added
here and selected by ``create_provider`` without touching anything else.
"""

from __future__ import annotations

from task_platform.domain.providers import JobProvider
from task_platform.infrastructure.providers.mock_provider import MockProvider


def create_provider(kind: str) -> JobProvider:
    """Return the configured Provider implementation.

    ``kind`` comes from the ``provider.kind`` application setting. Adding a
    real Provider later means adding one more branch here — the scheduler,
    UI, and database are constructed against ``JobProvider`` and never see
    which branch was taken.
    """
    if kind == "mock":
        return MockProvider()
    raise ValueError(f"Unknown provider kind: {kind}")


__all__ = ["MockProvider", "create_provider"]
