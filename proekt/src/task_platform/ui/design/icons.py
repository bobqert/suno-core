"""Renders the prototype's icon set as themed ``QIcon``/``QPixmap`` instances.

The prototype uses a single inline ``<svg>`` sprite with ``currentColor``
strokes, recolored per-context via CSS. Qt widgets have no equivalent of
"inherit color from context", so :class:`IconProvider` renders each icon on
demand for a specific color and pixel size, then caches the result — call
sites simply ask for ``IconProvider.icon("trash", tokens.danger)`` the same
way the prototype markup asks for ``<use href="#i-trash">`` inside a
``.danger`` colored button.
"""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from task_platform.ui.design.icon_data import ICON_PATHS

_SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
    'fill="none" stroke="{color}" color="{color}" stroke-width="1.9" '
    'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
)

_LOGO_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<rect x="3" y="3" width="18" height="18" rx="6" fill="{badge_color}"/>'
    '<path d="M8 12h8M12 8v8" stroke="{surface_color}" stroke-width="2.2" '
    'stroke-linecap="round" fill="none"/></svg>'
)


class IconProvider:
    """Renders and caches the prototype's icon set as colored pixmaps/icons."""

    _pixmap_cache: dict[tuple[str, str, int], QPixmap] = {}

    @classmethod
    def names(cls) -> tuple[str, ...]:
        """The available icon names (excludes the special two-tone ``logo`` mark)."""
        return tuple(ICON_PATHS)

    @classmethod
    def pixmap(cls, name: str, color: str, size: int = 20) -> QPixmap:
        """Return a cached, colored pixmap for icon ``name`` at ``size`` device pixels."""
        cache_key = (name, color, size)
        cached = cls._pixmap_cache.get(cache_key)
        if cached is not None:
            return cached
        if name not in ICON_PATHS:
            raise KeyError(f"Unknown icon: {name}")
        svg = _SVG_TEMPLATE.format(color=color, body=ICON_PATHS[name])
        pixmap = cls._render(svg, size)
        cls._pixmap_cache[cache_key] = pixmap
        return pixmap

    @classmethod
    def icon(cls, name: str, color: str, size: int = 20) -> QIcon:
        """Return a ``QIcon`` wrapping :meth:`pixmap`."""
        return QIcon(cls.pixmap(name, color, size))

    @classmethod
    def logo_mark(cls, badge_color: str, surface_color: str, size: int = 28) -> QPixmap:
        """Render the two-tone brand mark: a solid badge with a cut-out cross.

        Unlike every other icon, the prototype's logo is not a single-color
        ``currentColor`` stroke — it is a filled rounded square in
        ``badge_color`` with a plus-sign carved through it in
        ``surface_color``, matching ``.brand-mark`` + ``#i-logo`` in the
        prototype.
        """
        cache_key = (f"__logo__{badge_color}", surface_color, size)
        cached = cls._pixmap_cache.get(cache_key)
        if cached is not None:
            return cached
        svg = _LOGO_TEMPLATE.format(badge_color=badge_color, surface_color=surface_color)
        pixmap = cls._render(svg, size)
        cls._pixmap_cache[cache_key] = pixmap
        return pixmap

    @classmethod
    def clear_cache(cls) -> None:
        """Drop all cached pixmaps (call after a theme switch to release stale colors)."""
        cls._pixmap_cache.clear()

    @staticmethod
    def _render(svg: str, size: int) -> QPixmap:
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        renderer.render(painter, QRectF(0, 0, size, size))
        painter.end()
        return pixmap
