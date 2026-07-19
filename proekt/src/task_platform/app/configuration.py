"""Startup configuration and persistent application-setting definitions."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Final

from task_platform.app.paths import ApplicationPaths

DEFAULT_SETTINGS: Final = MappingProxyType(
    {
        "appearance.theme": "system",
        "appearance.compact_mode": False,
        "scheduler.max_concurrent_tasks": 2,
        "scheduler.recovery_policy": "requeue",
        "provider.kind": "mock",
        "downloads.default_directory": "",
        "logging.event_retention_days": 30,
    }
)


@dataclass(frozen=True, slots=True)
class StartupConfiguration:
    """Command-line configuration required before persistence becomes available."""

    paths: ApplicationPaths
    debug: bool = False

    @classmethod
    def parse(cls, arguments: list[str]) -> "StartupConfiguration":
        parser = argparse.ArgumentParser(prog="task-platform")
        parser.add_argument(
            "--data-dir",
            type=Path,
            help="Directory for the SQLite database, log files, exports, and plugins.",
        )
        parser.add_argument("--debug", action="store_true", help="Enable debug-level file logging.")
        parsed = parser.parse_args(arguments)
        paths = ApplicationPaths.from_root(parsed.data_dir) if parsed.data_dir else ApplicationPaths.default()
        return cls(paths=paths, debug=parsed.debug)
