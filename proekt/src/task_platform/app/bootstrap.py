"""Application startup and dependency composition."""

from __future__ import annotations

import logging
import sys
import traceback
from types import TracebackType

from PySide6.QtWidgets import QApplication

from task_platform import __version__
from task_platform.app.configuration import DEFAULT_SETTINGS, StartupConfiguration
from task_platform.application.services.job_scheduler import JobScheduler
from task_platform.application.services.package_service import PackageService
from task_platform.application.services.profile_service import ProfileService
from task_platform.application.services.workspace_service import WorkspaceService
from task_platform.infrastructure.database.connection import Database
from task_platform.infrastructure.database.core_data_repository import CoreDataRepository
from task_platform.infrastructure.database.events_repository import EventsRepository
from task_platform.infrastructure.database.jobs_repository import JobsRepository
from task_platform.infrastructure.database.settings_repository import SettingsRepository
from task_platform.infrastructure.logging.database_handler import DatabaseEventHandler
from task_platform.infrastructure.logging.retention import EventRetentionWorker
from task_platform.infrastructure.logging.setup import configure_logging
from task_platform.infrastructure.files.storage import FileStorageManager
from task_platform.infrastructure.providers import create_provider
from task_platform.infrastructure.settings.service import SettingsService
from task_platform.ui.main_window import MainWindow
from task_platform.ui.theme import ThemeManager
from task_platform.ui.viewmodels.core_data_view_model import CoreDataViewModel
from task_platform.ui.viewmodels.job_view_model import JobViewModel


class ApplicationBootstrap:
    """Creates, runs, and shuts down the application in a controlled order."""

    def __init__(self, arguments: list[str]) -> None:
        self._configuration = StartupConfiguration.parse(arguments)
        self._database: Database | None = None
        self._event_handler: DatabaseEventHandler | None = None
        self._event_retention_worker: EventRetentionWorker | None = None
        self._original_exception_hook = sys.excepthook

    def run(self) -> int:
        """Initialize infrastructure, show the window, and enter the Qt event loop."""
        self._configuration.paths.ensure_exists()
        logger = configure_logging(self._configuration.paths.logs, debug=self._configuration.debug)
        try:
            database = Database(self._configuration.paths.database)
            self._database = database
            database.initialize()
            application_logger = logging.getLogger("task_platform")
            self._event_handler = DatabaseEventHandler(EventsRepository(database))
            application_logger.addHandler(self._event_handler)
            application_logger.info("Starting Task Platform %s", __version__)

            settings = SettingsService(SettingsRepository(database), DEFAULT_SETTINGS)
            settings.ensure_defaults()
            self._event_retention_worker = EventRetentionWorker(EventsRepository(database), settings)
            self._event_retention_worker.start()
            core_data_repository = CoreDataRepository(database)
            core_data_view_model = CoreDataViewModel(
                WorkspaceService(core_data_repository),
                ProfileService(core_data_repository, FileStorageManager(self._configuration.paths.profiles)),
                PackageService(core_data_repository, FileStorageManager(self._configuration.paths.packages)),
            )
            provider = create_provider(str(settings.get("provider.kind")))
            job_scheduler = JobScheduler(
                JobsRepository(database),
                core_data_repository,
                provider,
                settings,
                self._configuration.paths.exports,
            )
            job_view_model = JobViewModel(job_scheduler)
            self._install_exception_hook()
            app = QApplication.instance() or QApplication([sys.argv[0]])
            app.setApplicationName("Task Platform")
            app.setOrganizationName("Task Platform")
            app.setApplicationVersion(__version__)
            app.setQuitOnLastWindowClosed(True)

            theme_manager = ThemeManager(app, settings)
            theme_manager.apply_saved_theme()
            window = MainWindow(
                settings=settings,
                theme_manager=theme_manager,
                core_data_view_model=core_data_view_model,
                job_view_model=job_view_model,
            )
            app.aboutToQuit.connect(self._shutdown)
            window.show()
            return app.exec()
        except Exception:
            logger.exception("Application startup failed")
            self._shutdown()
            raise

    def _install_exception_hook(self) -> None:
        """Record uncaught exceptions before delegating to Python's default reporter."""
        def log_exception(
            exc_type: type[BaseException],
            exc_value: BaseException,
            exc_traceback: TracebackType | None,
        ) -> None:
            logging.getLogger("task_platform").critical(
                "Unhandled application exception: %s\n%s",
                exc_value,
                "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
            )
            self._original_exception_hook(exc_type, exc_value, exc_traceback)

        sys.excepthook = log_exception

    def _shutdown(self) -> None:
        logging.getLogger(__name__).info("Shutting down Task Platform")
        if self._event_retention_worker is not None:
            self._event_retention_worker.stop()
            self._event_retention_worker = None
        application_logger = logging.getLogger("task_platform")
        if self._event_handler is not None:
            application_logger.removeHandler(self._event_handler)
            self._event_handler.close()
            self._event_handler = None
        if self._database is not None:
            self._database.close()
            self._database = None
        sys.excepthook = self._original_exception_hook
