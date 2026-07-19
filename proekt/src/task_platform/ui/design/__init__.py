"""Design system foundation ported from the approved HTML/CSS prototype.

This package is the single source of truth for colors, typography, radii,
and icons used across the PySide6 UI. Nothing in here depends on any
specific page or widget tree — pages consume it, never the other way
around — so later migration phases (main window, dashboard, per-entity
pages, dialogs) all draw from the same tokens instead of hardcoding values.

Modules:
    tokens  -- color, radius, spacing, and motion constants (light + dark)
    fonts   -- font family resolution and optional bundled-font registration
    icons   -- renders the prototype's SVG icon set as themed QIcon/QPixmap
    qss     -- builds the global Qt stylesheet from tokens + typography
"""

from task_platform.ui.design.tokens import (
    DARK,
    LIGHT,
    METRICS,
    MOTION,
    RADII,
    ColorTokens,
    Metrics,
    Motion,
    Radii,
    Typography,
)

__all__ = [
    "DARK",
    "LIGHT",
    "METRICS",
    "MOTION",
    "RADII",
    "ColorTokens",
    "Metrics",
    "Motion",
    "Radii",
    "Typography",
]
