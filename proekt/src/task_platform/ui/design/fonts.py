"""Font resolution for the UI ("Inter") and monospace/code content ("JetBrains Mono").

The approved prototype loads both families from Google Fonts at runtime.
A packaged desktop app can't do that (no guaranteed internet access, and
Task Platform is local-first), so this module resolves fonts in order:

1. Any font bundled under ``ui/design/resources/fonts/`` is registered with
   Qt on startup via :func:`register_bundled_fonts`. Drop the real
   ``Inter`` / ``JetBrains Mono`` ``.ttf``/``.otf`` files there (see the
   README in that folder) and they take effect automatically — no code
   change needed.
2. If neither is bundled, this module looks for a system-installed copy of
   the same name.
3. Otherwise it falls back to the closest widely-available substitute
   (e.g. "Segoe UI" for UI text, "Consolas" for monospace on Windows,
   which is this app's target platform per the README).

Callers never hardcode a family name — they always go through
:func:`resolve_ui_font_family` / :func:`resolve_mono_font_family`, so
dropping in the real font files later is the only change ever required to
get pixel-accurate typography.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtGui import QFontDatabase

LOGGER = logging.getLogger(__name__)

RESOURCES_DIR = Path(__file__).resolve().parent / "resources" / "fonts"

# Ordered by preference; the last entry in each tuple is always installed
# with the OS the app targets and acts as the final fallback.
_UI_FAMILY_PREFERENCES: tuple[str, ...] = (
    "Inter",
    "Segoe UI Variable",
    "Segoe UI",
    "SF Pro Text",
    "Helvetica Neue",
    "Arial",
)
_MONO_FAMILY_PREFERENCES: tuple[str, ...] = (
    "JetBrains Mono",
    "Cascadia Mono",
    "Consolas",
    "SF Mono",
    "Menlo",
    "Courier New",
)

_bundled_fonts_registered = False


def register_bundled_fonts() -> None:
    """Register any ``.ttf``/``.otf`` files under ``resources/fonts`` with Qt.

    Safe to call multiple times and safe when the folder is empty or
    missing — this is expected until real font files are added.
    """
    global _bundled_fonts_registered
    if _bundled_fonts_registered:
        return
    _bundled_fonts_registered = True
    if not RESOURCES_DIR.is_dir():
        return
    for font_file in sorted((*RESOURCES_DIR.glob("*.ttf"), *RESOURCES_DIR.glob("*.otf"))):
        font_id = QFontDatabase.addApplicationFont(str(font_file))
        if font_id == -1:
            LOGGER.warning("Failed to register bundled font: %s", font_file)
    # Some minimal/offscreen Qt runtimes do not populate the system font
    # database even on Windows. Registering the local Windows UI font keeps
    # the application readable there without shipping or redistributing it.
    if not QFontDatabase.families() and os.name == "nt":
        system_ui_font = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "segoeui.ttf"
        if system_ui_font.is_file():
            QFontDatabase.addApplicationFont(str(system_ui_font))


def _first_available(preferences: tuple[str, ...]) -> str:
    available = set(QFontDatabase.families())
    for family in preferences:
        if family in available:
            return family
    return preferences[-1]


def resolve_ui_font_family() -> str:
    """Return the best available family for interface text."""
    return _first_available(_UI_FAMILY_PREFERENCES)


def resolve_mono_font_family() -> str:
    """Return the best available family for code/JSON/monospace content."""
    return _first_available(_MONO_FAMILY_PREFERENCES)
