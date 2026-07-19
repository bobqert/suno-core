"""Qt-native product design tokens shared by every live UI surface."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Radii:
    """``--radius-*`` tokens."""

    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 22


@dataclass(frozen=True)
class Metrics:
    """Layout constants that are literals (not CSS custom properties) in the
    prototype but are reused in several places, so they are centralized here.
    """

    sidebar_width: int = 248
    sidebar_width_collapsed: int = 72


@dataclass(frozen=True)
class Motion:
    """``--ease`` / ``--dur-*`` tokens.

    Qt Style Sheets do not support CSS transitions, so these are not used by
    ``qss.py``. They are reserved for the animation work in the final
    migration phase, where equivalent effects are built with
    ``QPropertyAnimation`` using these same durations/easing.
    """

    duration_fast_ms: int = 140
    duration_medium_ms: int = 220
    easing_curve: str = "OutCubic"  # closest QEasingCurve match to cubic-bezier(.4,0,.2,1)


@dataclass(frozen=True)
class ColorTokens:
    """One theme's full color palette (mirrors a ``:root`` / ``[data-theme]`` block)."""

    bg: str
    surface: str
    surface_2: str
    surface_3: str
    border: str
    border_strong: str
    text_primary: str
    text_secondary: str
    text_tertiary: str

    accent: str
    accent_hover: str
    accent_press: str
    accent_soft: str
    accent_text_on: str

    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    neutral_soft: str

    shadow_sm: str
    shadow_md: str
    shadow_lg: str


@dataclass(frozen=True)
class Typography:
    """Resolved font families plus the type scale used across the UI.

    ``family_ui`` / ``family_mono`` are supplied by
    :mod:`task_platform.ui.design.fonts` at runtime (they depend on what is
    actually installed/bundled) — the sizes below are static, ported from
    the prototype's font-size declarations, rounded to the nearest pixel.
    """

    family_ui: str
    family_mono: str

    size_micro: int = 11        # .panel-hint, .service-status, .about-row (11-11.5px)
    size_caption: int = 12      # metricCaption, .metric-label, .field-copy p (~12-12.5px)
    size_body_secondary: int = 13  # table cell text, secondary copy (13px)
    size_body: int = 14         # base body text (14px, matches CSS body{font-size:14px})
    size_label: int = 13        # form field labels (12.5px)
    size_button: int = 13       # .btn (13px)
    size_nav_item: int = 14     # .nav-item span (13.5px)
    size_brand_name: int = 15   # .brand-name (14.5px)
    size_panel_title: int = 15  # .panel-header h2 (14.5px)
    size_dialog_title: int = 16 # .dialog-header h3 (15.5px)
    size_topbar_title: int = 19 # .topbar-title h1 (19px)
    size_page_title: int = 26   # #pageTitle (matches .metric-value scale)
    size_metric_value: int = 26 # .metric-value (26px)

    weight_regular: int = 400
    weight_medium: int = 500
    weight_semibold: int = 600
    weight_bold: int = 700


RADII = Radii()
METRICS = Metrics()
MOTION = Motion()

LIGHT = ColorTokens(
    bg="#F8F9FC",
    surface="#FFFFFF",
    surface_2="#F2F4F8",
    surface_3="#E9ECF3",
    border="#E4E7EE",
    border_strong="#D5D9E4",
    text_primary="#171A22",
    text_secondary="#697386",
    text_tertiary="#98A2B3",
    accent="#635BFF",
    accent_hover="#554CE8",
    accent_press="#4840D4",
    accent_soft="#EEEDFF",
    accent_text_on="#FFFFFF",
    success="#17875A",
    success_soft="#E5F5EE",
    warning="#B4650A",
    warning_soft="#FBF0DF",
    danger="#C0362C",
    danger_soft="#FBEAE8",
    neutral_soft="#EEEFF3",
    shadow_sm="0 1px 2px rgba(20,22,30,.04), 0 1px 1px rgba(20,22,30,.03)",
    shadow_md="0 4px 16px rgba(20,22,30,.07), 0 1px 2px rgba(20,22,30,.05)",
    shadow_lg="0 16px 48px rgba(20,22,30,.14), 0 4px 12px rgba(20,22,30,.06)",
)

DARK = ColorTokens(
    bg="#101116",
    surface="#181A20",
    surface_2="#20232B",
    surface_3="#292D37",
    border="#2B2F39",
    border_strong="#3A3F4B",
    text_primary="#F0F2F6",
    text_secondary="#A1A7B5",
    text_tertiary="#727988",
    accent="#8B84FF",
    accent_hover="#A09AFF",
    accent_press="#756DE8",
    accent_soft="rgba(139,132,255,34)",
    accent_text_on="#17142B",
    success="#33C58A",
    success_soft="rgba(51,197,138,33)",   # source: rgba(51,197,138,.13)
    warning="#E3A63E",
    warning_soft="rgba(227,166,62,33)",   # source: rgba(227,166,62,.13)
    danger="#EA6A60",
    danger_soft="rgba(234,106,96,33)",    # source: rgba(234,106,96,.13)
    neutral_soft="rgba(255,255,255,15)",  # source: rgba(255,255,255,.06)
    shadow_sm="0 1px 2px rgba(0,0,0,.24)",
    shadow_md="0 8px 24px rgba(0,0,0,.36), 0 1px 2px rgba(0,0,0,.3)",
    shadow_lg="0 24px 64px rgba(0,0,0,.5), 0 2px 8px rgba(0,0,0,.4)",
)
