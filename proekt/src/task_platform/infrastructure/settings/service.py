"""Validated settings access."""

from __future__ import annotations

from collections.abc import Mapping

from task_platform.infrastructure.database.settings_repository import SettingsRepository


class SettingsService:
    """Applies defaults and prevents invalid values from reaching persistence."""

    def __init__(self, repository: SettingsRepository, defaults: Mapping[str, object]) -> None:
        self._repository = repository
        self._defaults = dict(defaults)

    def ensure_defaults(self) -> None:
        """Persist each configured default only when it has no existing value."""
        existing = self._repository.all()
        for key, value in self._defaults.items():
            if key not in existing:
                self._repository.set(key, value)
            else:
                self._validate(key, existing[key])

    def get(self, key: str) -> object:
        """Return a persisted setting or its configured default."""
        value = self._repository.get(key)
        if value is not None:
            return value
        if key in self._defaults:
            return self._defaults[key]
        raise KeyError(f"Unknown setting: {key}")

    def set(self, key: str, value: object) -> None:
        """Validate and persist one setting value."""
        self._validate(key, value)
        self._repository.set(key, value)

    def _validate(self, key: str, value: object) -> None:
        if key not in self._defaults:
            raise KeyError(f"Unknown setting: {key}")
        if key == "appearance.theme" and value not in {"system", "light", "dark"}:
            raise ValueError("appearance.theme must be system, light, or dark.")
        if key == "appearance.compact_mode" and not isinstance(value, bool):
            raise ValueError("appearance.compact_mode must be a boolean.")
        if key == "scheduler.max_concurrent_tasks" and (
            not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 64
        ):
            raise ValueError("scheduler.max_concurrent_tasks must be an integer from 1 to 64.")
        if key == "scheduler.recovery_policy" and value not in {"requeue", "fail", "review"}:
            raise ValueError("scheduler.recovery_policy must be requeue, fail, or review.")
        if key == "provider.kind" and value not in {"mock"}:
            raise ValueError("provider.kind must be one of: mock.")
        if key == "downloads.default_directory" and not isinstance(value, str):
            raise ValueError("downloads.default_directory must be a string path.")
        if key == "logging.event_retention_days" and (
            not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 3650
        ):
            raise ValueError("logging.event_retention_days must be an integer from 1 to 3650.")
