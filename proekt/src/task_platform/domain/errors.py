"""Errors raised when domain invariants cannot be satisfied."""


class DomainError(Exception):
    """Base class for recoverable user-facing domain failures."""


class DuplicateResourceError(DomainError):
    """Raised when importing or creating an already-managed resource."""


class ResourceNotFoundError(DomainError):
    """Raised when an operation targets a resource that no longer exists."""


class ValidationError(DomainError):
    """Raised when a user-supplied profile or package is invalid."""


class OperationCancelledError(DomainError):
    """Raised when a user cancels a long-running operation before it completes."""
