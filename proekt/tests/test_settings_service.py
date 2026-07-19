from pathlib import Path

import pytest

from task_platform.app.configuration import DEFAULT_SETTINGS
from task_platform.infrastructure.database.connection import Database
from task_platform.infrastructure.database.settings_repository import SettingsRepository
from task_platform.infrastructure.settings.service import SettingsService


def test_defaults_are_persisted_and_validation_is_enforced(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    database.initialize()
    service = SettingsService(SettingsRepository(database), DEFAULT_SETTINGS)
    service.ensure_defaults()

    assert service.get("appearance.theme") == "system"
    service.set("appearance.theme", "dark")
    assert service.get("appearance.theme") == "dark"

    with pytest.raises(ValueError):
        service.set("scheduler.max_concurrent_tasks", 0)

    with pytest.raises(KeyError):
        service.set("unknown.setting", "value")

    database.close()
