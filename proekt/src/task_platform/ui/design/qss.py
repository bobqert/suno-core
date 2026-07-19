"""A small, component-oriented Qt theme for the desktop application."""

from __future__ import annotations

from string import Template

from task_platform.ui.design.tokens import RADII, ColorTokens, Typography


_THEME = Template(r"""
QWidget {
    background: $bg; color: $text; font-family: "$font"; font-size: ${body}px;
    selection-background-color: $accent; selection-color: $accent_on;
}
QMainWindow { background: $bg; }
QLabel { background: transparent; }

/* Shell */
QFrame#sidebar { background: $surface; border-right: 1px solid $border; }
QFrame#topbar { background: $bg; border-bottom: 1px solid $border; }
QLabel#brandName { color: $text; font-size: 15px; font-weight: 700; }
QLabel#topbarTitle { color: $text; font-size: 20px; font-weight: 700; letter-spacing: -0.2px; }
QLabel#topbarSubtitle { color: $muted; font-size: 12px; }

/* Navigation */
QPushButton#navItem { min-height: 36px; padding: 0; text-align: left; border: 0; border-radius: ${r_sm}px; background: transparent; }
QPushButton#navItem:hover { background: $surface_2; }
QPushButton#navItem[active="true"] { background: $accent_soft; }
QLabel#navItemLabel { color: $secondary; font-size: 13px; font-weight: 500; }
QPushButton#navItem[active="true"] QLabel#navItemLabel { color: $accent; font-weight: 700; }
QLabel#navBadge { min-width: 16px; padding: 1px 5px; border-radius: 8px; color: $muted; background: $surface_2; font-size: 10px; font-weight: 700; }
QPushButton#navItem[active="true"] QLabel#navBadge { color: $accent; background: $surface; }
QFrame#navDivider { background: $border; border: 0; margin: 8px 4px; }
QPushButton#paletteTrigger { min-height: 34px; padding: 0 10px; text-align: left; color: $muted; background: $surface_2; border: 1px solid transparent; border-radius: ${r_sm}px; font-size: 12px; }
QPushButton#paletteTrigger:hover { color: $secondary; border-color: $border_strong; background: $surface_3; }
QPushButton#themeSwitch { min-height: 28px; padding: 0 6px; text-align: left; color: $secondary; background: transparent; border: 0; border-radius: ${r_sm}px; font-size: 12px; }
QPushButton#themeSwitch:hover { background: $surface_2; }
QLabel#sessionAvatar { background: $accent_soft; color: $accent; border-radius: 14px; font-size: 11px; font-weight: 800; }
QLabel#sessionName { color: $text; font-size: 12px; font-weight: 700; }

/* Cards & dashboard */
QFrame#metricCard, QFrame#panel { background: $surface; border: 1px solid $border; border-radius: ${r_lg}px; }
QFrame#metricCard:hover, QFrame#panel:hover { border-color: $border_strong; }
QLabel#metricValue { color: $text; font-size: 26px; font-weight: 700; }
QLabel#metricLabel { color: $secondary; font-size: 12px; font-weight: 600; }
QLabel#metricIcon { font-size: 12px; }
QLabel#metricTrend, QLabel#panelHint, QLabel#eventTime, QLabel#chartLabel { color: $muted; font-size: 11px; }
QLabel#panelTitle { color: $text; font-size: 14px; font-weight: 700; }
QLabel#chartBar { background: $accent_soft; border-radius: 4px; min-width: 18px; }
QLabel#chartBar[today="true"] { background: $accent; }
QLabel#eventText, QLabel#serviceName { color: $secondary; font-size: 12px; }
QLabel#eventDot { font-size: 11px; }
QLabel#eventDot[tone="success"], QLabel#serviceDot { color: $success; }
QLabel#eventDot[tone="accent"], QLabel#metricIcon[tone="accent"], QLabel#metricTrend[tone="accent"] { color: $accent; }
QLabel#eventDot[tone="neutral"] { color: $muted; }
QLabel#metricIcon[tone="success"], QLabel#metricTrend[tone="success"] { color: $success; }
QLabel#metricIcon[tone="warning"], QLabel#metricTrend[tone="warning"] { color: $warning; }
QLabel#metricIcon[tone="danger"], QLabel#metricTrend[tone="danger"] { color: $danger; }
QLabel#statusBadge { padding: 3px 8px; border-radius: 9px; font-size: 10px; font-weight: 700; }
QLabel#statusBadge[tone="success"] { background: $success_soft; color: $success; }
QLabel#aboutKey { color: $muted; font-size: 12px; }
QLabel#aboutValue { color: $text; font-size: 12px; font-weight: 700; }

/* Controls */
QPushButton { min-height: 32px; padding: 0 12px; color: $text; background: $surface_2; border: 1px solid $border; border-radius: ${r_sm}px; font-size: 12px; font-weight: 700; }
QPushButton:hover { background: $surface_3; border-color: $border_strong; }
QPushButton:pressed { background: $border; }
QPushButton:disabled { color: $muted; background: $surface_2; border-color: $border; }
QPushButton[primary="true"], QPushButton[variant="primary"] { color: $accent_on; background: $accent; border-color: $accent; }
QPushButton[primary="true"]:hover, QPushButton[variant="primary"]:hover { background: $accent_hover; border-color: $accent_hover; }
QPushButton[variant="ghost"], QPushButton#iconButton { padding: 0; background: transparent; border: 0; color: $secondary; }
QPushButton#iconButton:hover, QPushButton[variant="ghost"]:hover { background: $surface_2; }
QPushButton[variant="danger"] { background: $danger; color: #fff; border-color: $danger; }

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox { min-height: 32px; padding: 0 10px; color: $text; background: $surface; border: 1px solid $border; border-radius: ${r_sm}px; }
QTextEdit, QPlainTextEdit { padding: 8px 10px; }
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QComboBox:hover, QSpinBox:hover { border-color: $border_strong; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid $accent; }
QComboBox::drop-down { border: 0; width: 26px; }
QComboBox::down-arrow { width: 8px; height: 8px; }
QComboBox QAbstractItemView { background: $surface; color: $text; border: 1px solid $border; border-radius: ${r_sm}px; padding: 4px; selection-background-color: $accent_soft; selection-color: $accent; outline: 0; }
QSpinBox::up-button, QSpinBox::down-button { width: 18px; border: 0; background: transparent; }

/* Data views */
QTableView { background: $surface; alternate-background-color: $surface_2; color: $secondary; border: 1px solid $border; border-radius: ${r_lg}px; gridline-color: transparent; selection-background-color: $accent_soft; selection-color: $accent; outline: 0; }
QTableView::item { padding: 8px 12px; border-bottom: 1px solid $border; }
QTableView::item:selected { color: $accent; }
QHeaderView::section { height: 34px; padding: 0 12px; color: $muted; background: $surface; border: 0; border-bottom: 1px solid $border; font-size: 10px; font-weight: 800; }
QTableCornerButton::section { background: $surface; border: 0; border-bottom: 1px solid $border; }

/* Dialogs and feedback */
QDialog, QMessageBox, QProgressDialog { background: $surface; border: 1px solid $border; border-radius: ${r_lg}px; }
QDialogButtonBox { border-top: 1px solid $border; padding-top: 12px; }
QToolTip { padding: 5px 8px; color: $text; background: $surface_3; border: 1px solid $border_strong; border-radius: ${r_sm}px; }
QStatusBar { min-height: 24px; color: $muted; background: $surface; border-top: 1px solid $border; font-size: 11px; }
QScrollBar:vertical { width: 10px; margin: 4px 2px; background: transparent; }
QScrollBar::handle:vertical { min-height: 28px; background: $border_strong; border-radius: 4px; }
QScrollBar::handle:vertical:hover { background: $muted; }
QScrollBar:horizontal { height: 10px; margin: 2px 4px; background: transparent; }
QScrollBar::handle:horizontal { min-width: 28px; background: $border_strong; border-radius: 4px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; background: transparent; }
QProgressBar { height: 8px; text-align: center; background: $surface_2; border: 0; border-radius: 4px; }
QProgressBar::chunk { background: $accent; border-radius: 4px; }
QCheckBox { color: $secondary; spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid $border_strong; border-radius: 5px; background: $surface; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; }
""")


def _colors(colors: ColorTokens | None) -> dict[str, str]:
    if colors is None:
        return dict(bg="palette(window)", surface="palette(base)", surface_2="palette(alternatebase)", surface_3="palette(alternatebase)", border="palette(mid)", border_strong="palette(dark)", text="palette(windowtext)", secondary="palette(windowtext)", muted="palette(mid)", accent="palette(highlight)", accent_hover="palette(highlight)", accent_on="palette(highlightedtext)", accent_soft="palette(alternatebase)", success="#238556", success_soft="palette(alternatebase)", warning="#B76A13", danger="#C23B32")
    return dict(bg=colors.bg, surface=colors.surface, surface_2=colors.surface_2, surface_3=colors.surface_3, border=colors.border, border_strong=colors.border_strong, text=colors.text_primary, secondary=colors.text_secondary, muted=colors.text_tertiary, accent=colors.accent, accent_hover=colors.accent_hover, accent_on=colors.accent_text_on, accent_soft=colors.accent_soft, success=colors.success, success_soft=colors.success_soft, warning=colors.warning, danger=colors.danger)


def build_stylesheet(colors: ColorTokens | None, typography: Typography) -> str:
    mapping = _colors(colors)
    mapping.update(font=typography.family_ui, body=str(typography.size_body), r_sm=str(RADII.sm), r_lg=str(RADII.lg))
    return _THEME.substitute(mapping)
