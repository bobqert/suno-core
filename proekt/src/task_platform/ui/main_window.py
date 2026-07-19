"""The live desktop application shell."""

from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QSpinBox, QStackedWidget, QStatusBar, QVBoxLayout, QWidget,
)

from task_platform.infrastructure.settings.service import SettingsService
from task_platform.ui.design.icons import IconProvider
from task_platform.ui.pages.core_data_pages import PackagePage, ProfilePage, WorkspacePage
from task_platform.ui.pages.job_pages import JobsPage
from task_platform.ui.sidebar import NAV_ENTRIES, SETTINGS_ENTRY, Sidebar
from task_platform.ui.theme import ThemeManager
from task_platform.ui.viewmodels.core_data_view_model import CoreDataViewModel
from task_platform.ui.viewmodels.job_view_model import JobViewModel

_PAGE_META = {
    "overview": ("Overview", "Platform status and activity for today"),
    "workspaces": ("Workspaces", "Isolated task execution environments"),
    "profiles": ("Local profiles", "Credentials and environments for connecting"),
    "packages": ("JSON packages", "Task definitions ready to run"),
    "jobs": ("Jobs", "History and current task execution"),
    "settings": ("Application settings", "Application and scheduler preferences"),
}
_PAGE_ORDER = tuple(entry.key for entry in NAV_ENTRIES) + (SETTINGS_ENTRY.key,)


class MainWindow(QMainWindow):
    """Operational desktop UI using the existing view models and services."""

    def __init__(self, *, settings: SettingsService, theme_manager: ThemeManager,
                 core_data_view_model: CoreDataViewModel, job_view_model: JobViewModel) -> None:
        super().__init__()
        self._settings, self._theme_manager = settings, theme_manager
        self._core_data_view_model, self._job_view_model = core_data_view_model, job_view_model
        self.setWindowTitle("Task Platform")
        self.setMinimumSize(940, 620)
        self._create_layout()
        self._wire_view_models()
        self._restore_window_state()
        self._on_theme_applied()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._save_window_state()
        super().closeEvent(event)

    def _create_layout(self) -> None:
        container = QWidget(self)
        shell = QHBoxLayout(container); shell.setContentsMargins(0, 0, 0, 0); shell.setSpacing(0)
        self._sidebar = Sidebar()
        self._sidebar.navigate_requested.connect(self._navigate)
        self._sidebar.theme_toggle_requested.connect(self._toggle_theme)
        self._sidebar.search_requested.connect(lambda: self.statusBar().showMessage("Quick search is coming soon.", 3000))
        shell.addWidget(self._sidebar)
        content = QWidget(); content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0); content_layout.setSpacing(0)
        content_layout.addWidget(self._create_topbar())
        self._pages = QStackedWidget()
        self._pages.addWidget(self._create_overview_page())
        self._pages.addWidget(WorkspacePage(self._core_data_view_model))
        self._pages.addWidget(ProfilePage(self._core_data_view_model))
        self._pages.addWidget(PackagePage(self._core_data_view_model))
        self._pages.addWidget(JobsPage(self._job_view_model, self._core_data_view_model))
        self._pages.addWidget(self._create_settings_page())
        content_layout.addWidget(self._pages, 1); shell.addWidget(content, 1)
        self.setCentralWidget(container)
        status = QStatusBar(); status.showMessage("Platform services initialized")
        self.setStatusBar(status)
        self._core_data_view_model.changed.connect(lambda m: self.statusBar().showMessage(m, 3000))
        self._job_view_model.changed.connect(lambda m: self.statusBar().showMessage(m, 3000))
        self._theme_manager.theme_applied.connect(self._on_theme_applied)
        self._sidebar.set_active("overview"); self._apply_page_meta("overview")

    def _create_topbar(self) -> QFrame:
        bar = QFrame(); bar.setObjectName("topbar")
        layout = QHBoxLayout(bar); layout.setContentsMargins(28, 16, 28, 16)
        labels = QVBoxLayout(); labels.setSpacing(2)
        self._topbar_title = QLabel(); self._topbar_title.setObjectName("topbarTitle")
        self._topbar_subtitle = QLabel(); self._topbar_subtitle.setObjectName("topbarSubtitle")
        labels.addWidget(self._topbar_title); labels.addWidget(self._topbar_subtitle); layout.addLayout(labels, 1)
        self._notification_button = QPushButton(); self._notification_button.setObjectName("iconButton")
        self._notification_button.setFixedSize(32, 32); self._notification_button.setToolTip("Notifications")
        self._notification_button.clicked.connect(lambda: self.statusBar().showMessage("No new notifications", 3000))
        layout.addWidget(self._notification_button)
        return bar

    def _create_overview_page(self) -> QWidget:
        page = QWidget(); layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 28); layout.setSpacing(18)
        metrics = QHBoxLayout(); metrics.setSpacing(14)
        self._queued_metric = self._metric_card("0", "Tasks in queue", "+0 this hour", "accent")
        self._workspace_metric = self._metric_card("0", "Active workspaces", "no changes", "success")
        self._download_metric = self._metric_card("0", "Downloads today", "local storage", "warning")
        self._error_metric = self._metric_card("0", "Errors today", "all clear", "danger")
        for card in (self._queued_metric, self._workspace_metric, self._download_metric, self._error_metric): metrics.addWidget(card)
        layout.addLayout(metrics)
        panels = QHBoxLayout(); panels.setSpacing(18)
        panels.addWidget(self._activity_panel(), 1); panels.addWidget(self._events_panel(), 1)
        layout.addLayout(panels)
        layout.addWidget(self._services_panel())
        layout.addStretch(1)
        return page

    def _metric_card(self, value: str, label: str, trend: str, tone: str) -> QFrame:
        card = QFrame(); card.setObjectName("metricCard"); card.setProperty("tone", tone); card.setMinimumHeight(132)
        box = QVBoxLayout(card); box.setContentsMargins(18, 16, 18, 14); box.setSpacing(3)
        icon = QLabel("●"); icon.setObjectName("metricIcon"); icon.setProperty("tone", tone)
        value_label = QLabel(value); value_label.setObjectName("metricValue")
        label_widget = QLabel(label); label_widget.setObjectName("metricLabel")
        trend_widget = QLabel(trend); trend_widget.setObjectName("metricTrend"); trend_widget.setProperty("tone", tone)
        box.addWidget(icon); box.addWidget(value_label); box.addWidget(label_widget); box.addWidget(trend_widget)
        card._value_label = value_label  # type: ignore[attr-defined]
        return card

    def _panel(self, title: str, hint: str = "") -> tuple[QFrame, QVBoxLayout]:
        panel = QFrame(); panel.setObjectName("panel")
        box = QVBoxLayout(panel); box.setContentsMargins(18, 16, 18, 16); box.setSpacing(12)
        header = QHBoxLayout(); heading = QLabel(title); heading.setObjectName("panelTitle"); header.addWidget(heading)
        if hint:
            note = QLabel(hint); note.setObjectName("panelHint"); header.addWidget(note, 1, Qt.AlignmentFlag.AlignRight)
        box.addLayout(header); return panel, box

    def _activity_panel(self) -> QFrame:
        panel, box = self._panel("Execution activity", "Last 7 days")
        chart = QHBoxLayout(); chart.setSpacing(10)
        for day, height, today in (("Mon", 38, False), ("Tue", 52, False), ("Wed", 31, False), ("Thu", 67, False), ("Fri", 45, False), ("Sat", 24, False), ("Sun", 58, True)):
            column = QVBoxLayout(); column.setSpacing(5)
            fill = QLabel(); fill.setObjectName("chartBar"); fill.setProperty("today", today); fill.setFixedHeight(height)
            column.addStretch(1); column.addWidget(fill); caption = QLabel(day); caption.setObjectName("chartLabel"); caption.setAlignment(Qt.AlignmentFlag.AlignCenter); column.addWidget(caption)
            chart.addLayout(column)
        chart_widget = QWidget(); chart_widget.setLayout(chart); chart_widget.setMinimumHeight(150); box.addWidget(chart_widget)
        return panel

    def _events_panel(self) -> QFrame:
        panel, box = self._panel("Recent events", "Live feed")
        for tone, text, time in (("success", "Platform services started successfully", "just now"), ("accent", "Job scheduler is ready", "just now"), ("neutral", "Settings loaded from local storage", "today"), ("neutral", "Local database connected", "today")):
            row = QHBoxLayout(); dot = QLabel("●"); dot.setObjectName("eventDot"); dot.setProperty("tone", tone)
            copy = QVBoxLayout(); copy.setSpacing(1); body = QLabel(text); body.setObjectName("eventText"); stamp = QLabel(time); stamp.setObjectName("eventTime"); copy.addWidget(body); copy.addWidget(stamp)
            row.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop); row.addLayout(copy, 1); box.addLayout(row)
        box.addStretch(1); return panel

    def _services_panel(self) -> QFrame:
        panel, box = self._panel("Service status", "Updated just now")
        grid = QGridLayout(); grid.setHorizontalSpacing(30); grid.setVerticalSpacing(12)
        for index, name in enumerate(("Database", "Platform services", "Job scheduler", "Local storage")):
            row = QWidget(); row_box = QHBoxLayout(row); row_box.setContentsMargins(0, 0, 0, 0)
            dot = QLabel("●"); dot.setObjectName("serviceDot"); label = QLabel(name); label.setObjectName("serviceName")
            badge = QLabel("Normal"); badge.setObjectName("statusBadge"); badge.setProperty("tone", "success")
            row_box.addWidget(dot); row_box.addWidget(label, 1); row_box.addWidget(badge)
            grid.addWidget(row, index // 2, index % 2)
        box.addLayout(grid); return panel

    def _create_settings_page(self) -> QWidget:
        page = QWidget(); layout = QHBoxLayout(page); layout.setContentsMargins(28, 24, 28, 28); layout.setSpacing(18)
        left = QVBoxLayout(); left.setSpacing(16)
        appearance, appearance_box = self._panel("Appearance")
        appearance_box.addWidget(QLabel("Choose how Task Platform looks on this device."))
        self._theme_selector = QComboBox(); self._theme_selector.addItem("Follow system", "system"); self._theme_selector.addItem("Light", "light"); self._theme_selector.addItem("Dark", "dark")
        self._theme_selector.setCurrentIndex(max(0, self._theme_selector.findData(str(self._settings.get("appearance.theme")))))
        self._theme_selector.currentIndexChanged.connect(self._on_theme_changed); appearance_box.addWidget(self._theme_selector)
        left.addWidget(appearance)
        scheduler, scheduler_box = self._panel("Task scheduler")
        self._concurrency = QSpinBox(); self._concurrency.setRange(1, 64); self._concurrency.setValue(int(self._settings.get("scheduler.max_concurrent_tasks"))); self._concurrency.setPrefix("Maximum concurrent tasks: ")
        self._event_retention_days = QSpinBox(); self._event_retention_days.setRange(1, 3650); self._event_retention_days.setValue(int(self._settings.get("logging.event_retention_days"))); self._event_retention_days.setSuffix(" days event history")
        scheduler_box.addWidget(self._concurrency); scheduler_box.addWidget(self._event_retention_days); left.addWidget(scheduler)
        save = QPushButton("Save settings"); save.setProperty("primary", True); save.clicked.connect(self._save_settings); left.addWidget(save, 0, Qt.AlignmentFlag.AlignRight); left.addStretch(1)
        right = QVBoxLayout(); about, about_box = self._panel("About the application")
        for key, value in (("Version", "1.4.0"), ("Database", "SQLite · local"), ("Provider", "Connected"), ("Mode", "Standalone")):
            row = QHBoxLayout(); k = QLabel(key); k.setObjectName("aboutKey"); v = QLabel(value); v.setObjectName("aboutValue"); row.addWidget(k); row.addWidget(v, 1, Qt.AlignmentFlag.AlignRight); about_box.addLayout(row)
        right.addWidget(about); right.addStretch(1); layout.addLayout(left, 3); layout.addLayout(right, 2)
        return page

    def _wire_view_models(self) -> None:
        self._core_data_view_model.workspaces.modelReset.connect(self._refresh_overview)
        self._job_view_model.jobs.modelReset.connect(self._refresh_overview)
        self._refresh_overview()

    def _refresh_overview(self) -> None:
        workspaces = self._core_data_view_model.workspaces.rowCount(); jobs = self._job_view_model.jobs
        active = sum(1 for row in range(jobs.rowCount()) if not jobs.item_at(row).status.is_terminal)
        self._workspace_metric._value_label.setText(str(workspaces))  # type: ignore[attr-defined]
        self._queued_metric._value_label.setText(str(active))  # type: ignore[attr-defined]
        self._sidebar.set_badge("workspaces", workspaces); self._sidebar.set_badge("jobs", active)

    def _navigate(self, key: str) -> None:
        self._pages.setCurrentIndex(_PAGE_ORDER.index(key)); self._sidebar.set_active(key); self._apply_page_meta(key)

    def _apply_page_meta(self, key: str) -> None:
        self._topbar_title.setText(_PAGE_META[key][0]); self._topbar_subtitle.setText(_PAGE_META[key][1])

    def _toggle_theme(self) -> None:
        next_theme = "light" if self._theme_manager.current_theme == "dark" else "dark"; self._theme_manager.set_theme(next_theme)
        self._theme_selector.setCurrentIndex(max(0, self._theme_selector.findData(next_theme)))

    def _on_theme_changed(self) -> None: self._theme_manager.preview(str(self._theme_selector.currentData()))

    def _on_theme_applied(self) -> None:
        colors = self._theme_manager.colors(); self._sidebar.set_theme_label(self._theme_manager.current_theme); self._sidebar.refresh_colors(colors)
        self._notification_button.setIcon(IconProvider.icon("bell", colors.text_secondary, 17))

    def _save_settings(self) -> None:
        self._theme_manager.set_theme(str(self._theme_selector.currentData())); self._settings.set("scheduler.max_concurrent_tasks", self._concurrency.value()); self._settings.set("logging.event_retention_days", self._event_retention_days.value()); self.statusBar().showMessage("Settings saved", 3000)

    def _restore_window_state(self) -> None:
        settings = QSettings(); geometry = settings.value("main_window/geometry")
        if geometry is not None: self.restoreGeometry(geometry)
        else: self.resize(1180, 760)
        state = settings.value("main_window/state")
        if state is not None: self.restoreState(state)

    def _save_window_state(self) -> None:
        settings = QSettings(); settings.setValue("main_window/geometry", self.saveGeometry()); settings.setValue("main_window/state", self.saveState())
