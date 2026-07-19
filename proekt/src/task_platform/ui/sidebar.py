"""Application sidebar: brand, search affordance, navigation, and session chip."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from task_platform.ui.design.icons import IconProvider
from task_platform.ui.design.tokens import METRICS, ColorTokens


@dataclass(frozen=True)
class NavEntry:
    """One sidebar navigation destination."""

    key: str
    label: str
    icon: str


#: Primary navigation destinations.
NAV_ENTRIES: tuple[NavEntry, ...] = (
    NavEntry("overview", "Overview", "grid"),
    NavEntry("workspaces", "Workspaces", "layers"),
    NavEntry("profiles", "Local profiles", "user"),
    NavEntry("packages", "JSON packages", "braces"),
    NavEntry("jobs", "Jobs", "tasks"),
)

#: Settings is separated from the main operational destinations.
SETTINGS_ENTRY = NavEntry("settings", "Application settings", "sliders")


class _NavButton(QPushButton):
    """A single sidebar destination: icon + label + optional count badge."""

    def __init__(self, entry: NavEntry, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.entry = entry
        self.setObjectName("navItem")
        self.setCheckable(True)
        self.setFlat(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("active", False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 8, 9, 8)
        layout.setSpacing(10)
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(18, 18)
        layout.addWidget(self._icon_label)
        self._text_label = QLabel(entry.label)
        self._text_label.setObjectName("navItemLabel")
        layout.addWidget(self._text_label, 1)
        self._badge = QLabel()
        self._badge.setObjectName("navBadge")
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.setVisible(False)
        layout.addWidget(self._badge)

        self.toggled.connect(self._on_toggled)

    def _on_toggled(self, checked: bool) -> None:
        self.setProperty("active", checked)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_badge(self, count: int) -> None:
        has_badge = count > 0
        self._badge.setText(str(count) if has_badge else "")
        self._badge.setVisible(has_badge and self._text_label.isVisible())

    def set_collapsed(self, collapsed: bool) -> None:
        self._text_label.setVisible(not collapsed)
        self._badge.setVisible(not collapsed and bool(self._badge.text()))
        self.setToolTip(self.entry.label if collapsed else "")

    def refresh_icon(self, colors: ColorTokens) -> None:
        color = colors.accent if self.isChecked() else colors.text_secondary
        self._icon_label.setPixmap(IconProvider.pixmap(self.entry.icon, color, 18))


class Sidebar(QFrame):
    """Desktop sidebar with branded navigation, theme switch, and session status."""

    navigate_requested = Signal(str)
    theme_toggle_requested = Signal()
    search_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self._collapsed = False
        self._colors: ColorTokens | None = None
        self._theme_switch_label = "Dark theme"
        self._theme_switch_icon = "moon"
        self._nav_buttons: dict[str, _NavButton] = {}
        self._button_group = QButtonGroup(self)
        self._button_group.setExclusive(True)
        self._build()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        self.setFixedWidth(METRICS.sidebar_width)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 18, 14, 14)
        outer.setSpacing(16)

        outer.addLayout(self._build_brand_row())
        outer.addWidget(self._build_search_button())
        outer.addLayout(self._build_navigation())
        outer.addStretch(1)
        outer.addLayout(self._build_bottom())

    def _build_brand_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(9)

        self._logo_label = QLabel()
        self._logo_label.setFixedSize(28, 28)
        row.addWidget(self._logo_label)

        text = QVBoxLayout()
        text.setSpacing(0)
        self._brand_name = QLabel("Task Platform")
        self._brand_name.setObjectName("brandName")
        self._brand_sub = QLabel("Local-first operations")
        self._brand_sub.setObjectName("metricCaption")
        text.addWidget(self._brand_name)
        text.addWidget(self._brand_sub)
        self._brand_text_widget = QWidget()
        self._brand_text_widget.setLayout(text)
        row.addWidget(self._brand_text_widget, 1)

        self._collapse_button = QPushButton()
        self._collapse_button.setObjectName("iconButton")
        self._collapse_button.setFixedSize(26, 26)
        self._collapse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._collapse_button.setToolTip("Collapse sidebar")
        self._collapse_button.clicked.connect(self.toggle_collapsed)
        row.addWidget(self._collapse_button)
        return row

    def _build_search_button(self) -> QPushButton:
        self._search_button = QPushButton("Quick search")
        self._search_button.setObjectName("paletteTrigger")
        self._search_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._search_button.setToolTip("")
        self._search_button.clicked.connect(self.search_requested.emit)
        return self._search_button

    def _build_navigation(self) -> QVBoxLayout:
        nav = QVBoxLayout()
        nav.setSpacing(2)
        for entry in NAV_ENTRIES:
            nav.addWidget(self._make_nav_button(entry))
        divider = QFrame()
        divider.setObjectName("navDivider")
        divider.setFixedHeight(1)
        nav.addWidget(divider)
        nav.addWidget(self._make_nav_button(SETTINGS_ENTRY))
        return nav

    def _make_nav_button(self, entry: NavEntry) -> _NavButton:
        button = _NavButton(entry)
        button.clicked.connect(lambda _checked=False, key=entry.key: self.navigate_requested.emit(key))
        button.toggled.connect(lambda _checked=False, b=button: self._refresh_nav_icon(b))
        self._button_group.addButton(button)
        self._nav_buttons[entry.key] = button
        return button

    def _refresh_nav_icon(self, button: _NavButton) -> None:
        # The button's own toggled handler (property/QSS) runs first via direct
        # connection order; recolor its baked icon pixmap to match right away
        # instead of waiting for the next theme refresh.
        if self._colors is not None:
            button.refresh_icon(self._colors)

    def _build_bottom(self) -> QVBoxLayout:
        bottom = QVBoxLayout()
        bottom.setSpacing(6)

        self._theme_switch = QPushButton(self._theme_switch_label)
        self._theme_switch.setObjectName("themeSwitch")
        self._theme_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_switch.clicked.connect(self.theme_toggle_requested.emit)
        bottom.addWidget(self._theme_switch)

        session_row = QHBoxLayout()
        session_row.setSpacing(9)
        avatar = QLabel("TP")
        avatar.setObjectName("sessionAvatar")
        avatar.setFixedSize(28, 28)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        session_row.addWidget(avatar)

        session_text = QVBoxLayout()
        session_text.setSpacing(0)
        session_name = QLabel("Local session")
        session_name.setObjectName("sessionName")
        session_role = QLabel("Standalone mode")
        session_role.setObjectName("metricCaption")
        session_text.addWidget(session_name)
        session_text.addWidget(session_role)
        self._session_text_widget = QWidget()
        self._session_text_widget.setLayout(session_text)
        session_row.addWidget(self._session_text_widget, 1)

        self._session_widget = QWidget()
        self._session_widget.setLayout(session_row)
        bottom.addWidget(self._session_widget)
        return bottom

    # --------------------------------------------------------------- public
    def set_active(self, key: str) -> None:
        """Mark ``key`` as the current destination without emitting a signal."""
        button = self._nav_buttons.get(key)
        if button is None or button.isChecked():
            return
        # toggled fires normally here (setChecked is not blocked): this keeps
        # the button's "active" property/QSS and its icon color in sync
        # exactly as a user click would (see _refresh_nav_icon), we just
        # skip navigate_requested so this doesn't re-trigger navigation.
        button.setChecked(True)

    def set_badge(self, key: str, count: int) -> None:
        """Update the count badge next to a navigation entry (0 hides it)."""
        button = self._nav_buttons.get(key)
        if button is not None:
            button.set_badge(count)

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.setFixedWidth(METRICS.sidebar_width_collapsed if collapsed else METRICS.sidebar_width)
        self._brand_text_widget.setVisible(not collapsed)
        self._search_button.setText("" if collapsed else "Quick search")
        self._search_button.setToolTip("Quick search" if collapsed else "")
        self._theme_switch.setText("" if collapsed else self._theme_switch_label)
        self._theme_switch.setToolTip(self._theme_switch_label if collapsed else "")
        self._session_widget.setVisible(not collapsed)
        for button in self._nav_buttons.values():
            button.set_collapsed(collapsed)
        self._collapse_button.setToolTip("Expand sidebar" if collapsed else "Collapse sidebar")
        self._refresh_static_icons()

    def set_theme_label(self, theme: str) -> None:
        """Update the theme-switch button to describe the *next* theme it would apply."""
        self._theme_switch_label = "Light theme" if theme == "dark" else "Dark theme"
        self._theme_switch_icon = "sun" if theme == "dark" else "moon"
        if not self._collapsed:
            self._theme_switch.setText(self._theme_switch_label)
        else:
            self._theme_switch.setToolTip(self._theme_switch_label)
        self._refresh_static_icons()

    def refresh_colors(self, colors: ColorTokens) -> None:
        """Re-render every baked-color pixmap (icons, badges) for the active theme."""
        self._colors = colors
        for button in self._nav_buttons.values():
            button.refresh_icon(colors)
        self._refresh_static_icons()

    # -------------------------------------------------------------- private
    def _refresh_static_icons(self) -> None:
        if self._colors is None:
            return
        colors = self._colors
        self._logo_label.setPixmap(IconProvider.logo_mark(colors.accent, colors.surface, 28))
        self._collapse_button.setIcon(
            IconProvider.icon("chevron-right" if self._collapsed else "panel", colors.text_secondary, 16)
        )
        self._search_button.setIcon(IconProvider.icon("search", colors.text_tertiary, 15))
        self._theme_switch.setIcon(IconProvider.icon(self._theme_switch_icon, colors.text_secondary, 14))
