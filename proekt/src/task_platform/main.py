"""Command-line entry point."""

from __future__ import annotations

import sys

from task_platform.app.bootstrap import ApplicationBootstrap


def main(argv: list[str] | None = None) -> int:
    """Start the desktop application and return its Qt exit code."""
    bootstrap = ApplicationBootstrap(argv if argv is not None else sys.argv[1:])
    return bootstrap.run()
