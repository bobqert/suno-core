"""Application-wide light, dark, and system theme support.

Colors, radii, and typography are no longer hardcoded here — they come
from :mod:`task_platform.ui.design.tokens` (single source of truth, ported
from the approved prototype's ``styles.css``) and
:mod:`task_platform.ui.design.fonts` (resolved font families). This module
is now responsible only for: turning those tokens into a ``QPalette`` per
theme, and asking :mod:`task_platform.ui.design.qss` to build the matching
stylesheet. The public API is unchanged so callers (``bootstrap.py``,
``MainWindow``) require no changes.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from task_platform.infrastructure.settings.service import SettingsService
from task_platform.ui.design import fonts, tokens
from task_platform.ui.design.icons import IconProvider
from task_platform.ui.design.qss import build_stylesheet


class ThemeManager(QObject):
    """Applies and persists the application's selected color theme."""

    VALID_THEMES = ("system", "light", "dark")

    #: Emitted after a theme has been applied to the application, so widgets
    #: that render their own colored assets (e.g. sidebar icons, which are
    #: baked pixmaps rather than QSS-driven) know to redraw themselves.
    theme_applied = Signal()

    def __init__(self, application: QApplication, settings: SettingsService) -> None:
        super().__init__()
        self._application = application
        self._settings = settings
        self._system_palette = QPalette(application.palette())
        self._system_style_name = application.style().objectName()
        self._current_theme = "system"
        fonts.register_bundled_fonts()
        self._typography = tokens.Typography(
            family_ui=fonts.resolve_ui_font_family(),
            family_mono=fonts.resolve_mono_font_family(),
        )

    @property
    def typography(self) -> tokens.Typography:
        """Resolved font families/sizes, for widgets built in later migration phases."""
        return self._typography

    def apply_saved_theme(self) -> None:
        """Restore the theme selected during a previous session."""
        self.preview(str(self._settings.get("appearance.theme")))

    def preview(self, theme: str) -> None:
        """Apply a validated theme without altering the persisted preference."""
        if theme not in self.VALID_THEMES:
            raise ValueError(f"Unsupported theme: {theme}")
        self._current_theme = theme
        if theme == "dark":
            self._application.setStyle("Fusion")
            self._application.setPalette(self._build_palette(tokens.DARK))
            self._application.setStyleSheet(build_stylesheet(tokens.DARK, self._typography))
        elif theme == "light":
            self._application.setStyle("Fusion")
            self._application.setPalette(self._build_palette(tokens.LIGHT))
            self._application.setStyleSheet(build_stylesheet(tokens.LIGHT, self._typography))
        else:
            self._application.setStyle(self._system_style_name)
            self._application.setPalette(self._system_palette)
            self._application.setStyleSheet(build_stylesheet(None, self._typography))
        # Cached icon pixmaps are colored for the previous theme; drop them so the
        # next IconProvider.icon(...) call re-renders with the new palette's colors.
        IconProvider.clear_cache()
        self.theme_applied.emit()

    def set_theme(self, theme: str) -> None:
        """Apply and persist a user-selected theme."""
        self.preview(theme)
        self._settings.set("appearance.theme", theme)

    @property
    def current_theme(self) -> str:
        """The currently applied theme name (``"system"``, ``"light"``, or ``"dark"``)."""
        return self._current_theme

    def colors(self) -> tokens.ColorTokens:
        """Resolve the active theme to a concrete :class:`tokens.ColorTokens`.

        Widgets that render their own colored pixmaps (see
        :class:`task_platform.ui.design.icons.IconProvider`) need literal
        colors even when the active theme is ``"system"``, where the rest of
        the application defers to Qt's ``palette(...)`` QSS function. This
        derives an equivalent token set from the real system palette so
        those widgets stay in sync without special-casing "system" at every
        call site.
        """
        if self._current_theme == "dark":
            return tokens.DARK
        if self._current_theme == "light":
            return tokens.LIGHT
        return self._system_colors()

    def _system_colors(self) -> tokens.ColorTokens:
        palette = self._system_palette

        def color(role: QPalette.ColorRole) -> str:
            return palette.color(role).name()

        return tokens.ColorTokens(
            bg=color(QPalette.ColorRole.Window),
            surface=color(QPalette.ColorRole.Base),
            surface_2=color(QPalette.ColorRole.AlternateBase),
            surface_3=color(QPalette.ColorRole.AlternateBase),
            border=color(QPalette.ColorRole.Mid),
            border_strong=color(QPalette.ColorRole.Dark),
            text_primary=color(QPalette.ColorRole.WindowText),
            text_secondary=color(QPalette.ColorRole.Mid),
            text_tertiary=color(QPalette.ColorRole.Mid),
            accent=color(QPalette.ColorRole.Highlight),
            accent_hover=color(QPalette.ColorRole.Highlight),
            accent_press=color(QPalette.ColorRole.Highlight),
            accent_soft=color(QPalette.ColorRole.AlternateBase),
            accent_text_on=color(QPalette.ColorRole.HighlightedText),
            success=tokens.LIGHT.success,
            success_soft=tokens.LIGHT.success_soft,
            warning=tokens.LIGHT.warning,
            warning_soft=tokens.LIGHT.warning_soft,
            danger=tokens.LIGHT.danger,
            danger_soft=tokens.LIGHT.danger_soft,
            neutral_soft=color(QPalette.ColorRole.AlternateBase),
            shadow_sm=tokens.LIGHT.shadow_sm,
            shadow_md=tokens.LIGHT.shadow_md,
            shadow_lg=tokens.LIGHT.shadow_lg,
        )

    def _build_palette(self, colors: tokens.ColorTokens) -> QPalette:
        """Map a design-token palette onto Qt's QPalette roles.

        Starts from the system palette (as the original implementation did)
        so roles we don't explicitly tokenize — disabled-state colors,
        Fusion's 3D bevel roles, etc. — keep sensible native-derived
        defaults instead of Qt's generic fallbacks.
        """
        palette = QPalette(self._system_palette)
        palette.setColor(QPalette.ColorRole.Window, colors.bg)
        palette.setColor(QPalette.ColorRole.WindowText, colors.text_primary)
        palette.setColor(QPalette.ColorRole.Base, colors.surface)
        palette.setColor(QPalette.ColorRole.AlternateBase, colors.surface_2)
        palette.setColor(QPalette.ColorRole.ToolTipBase, colors.surface_2)
        palette.setColor(QPalette.ColorRole.ToolTipText, colors.text_primary)
        palette.setColor(QPalette.ColorRole.Text, colors.text_primary)
        palette.setColor(QPalette.ColorRole.Button, colors.surface_2)
        palette.setColor(QPalette.ColorRole.ButtonText, colors.text_primary)
        palette.setColor(QPalette.ColorRole.BrightText, colors.danger)
        palette.setColor(QPalette.ColorRole.PlaceholderText, colors.text_tertiary)
        palette.setColor(QPalette.ColorRole.Highlight, colors.accent)
        palette.setColor(QPalette.ColorRole.HighlightedText, colors.accent_text_on)
        palette.setColor(QPalette.ColorRole.Link, colors.accent)
        palette.setColor(QPalette.ColorRole.Mid, colors.border)
        palette.setColor(QPalette.ColorRole.Dark, colors.border_strong)
        return palette
