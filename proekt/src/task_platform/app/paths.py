"""Application data-directory management."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ApplicationPaths:
    """All filesystem locations owned by one application installation."""

    root: Path
    database: Path
    logs: Path
    exports: Path
    plugins: Path
    profiles: Path
    packages: Path

    @classmethod
    def from_root(cls, root: Path) -> "ApplicationPaths":
        resolved_root = root.expanduser().resolve()
        return cls(
            root=resolved_root,
            database=resolved_root / "task_platform.db",
            logs=resolved_root / "logs",
            exports=resolved_root / "exports",
            plugins=resolved_root / "plugins",
            profiles=resolved_root / "profiles",
            packages=resolved_root / "packages",
        )

    @classmethod
    def default(cls) -> "ApplicationPaths":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        return cls.from_root(base / "TaskPlatform")

    def ensure_exists(self) -> None:
        """Create owned directories before they are used by infrastructure services."""
        for directory in (self.root, self.logs, self.exports, self.plugins, self.profiles, self.packages):
            directory.mkdir(parents=True, exist_ok=True)
