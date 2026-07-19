"""Centralized safe storage for imported folders and files."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from task_platform.application.services.progress import NULL_PROGRESS, ProgressReporter
from task_platform.domain.errors import OperationCancelledError, ValidationError


class FileStorageManager:
    """Owns application-managed files and prevents operations outside its root."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def ensure_directory(self, relative_path: str) -> Path:
        """Create and return an application-owned child directory."""
        directory = self._owned_path(relative_path)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def copy_directory(
        self,
        source: Path,
        destination_relative_path: str,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
    ) -> Path:
        """Copy a complete profile directory to a new managed destination."""
        resolved_source = source.expanduser().resolve(strict=True)
        if not resolved_source.is_dir():
            raise ValidationError("The selected profile path is not a directory.")
        if resolved_source == self._root or self._root in resolved_source.parents:
            raise ValidationError("Profiles already inside application storage cannot be imported.")
        destination = self._owned_path(destination_relative_path)
        if destination.exists():
            raise ValidationError("The managed profile destination already exists.")
        destination.parent.mkdir(parents=True, exist_ok=True)

        progress.report("Verifying source folder")
        source_fingerprint = self.directory_sha256(resolved_source, progress=progress)
        self._raise_if_cancelled(progress)

        try:
            progress.report("Copying files")
            self._copy_tree_cancelable(resolved_source, destination, progress)
        except (OSError, OperationCancelledError):
            if destination.exists():
                shutil.rmtree(destination, ignore_errors=True)
            raise
        except Exception as exc:  # defensive: never leave a partial copy behind
            if destination.exists():
                shutil.rmtree(destination, ignore_errors=True)
            raise ValidationError(f"Profile copy failed: {exc}") from exc

        progress.report("Verifying copied files")
        if self.directory_sha256(destination, progress=progress) != source_fingerprint:
            shutil.rmtree(destination, ignore_errors=True)
            raise ValidationError("Profile copy failed integrity verification.")
        return destination

    def copy_file(
        self,
        source: Path,
        destination_relative_path: str,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
    ) -> Path:
        """Copy one regular file into application-managed storage."""
        resolved_source = source.expanduser().resolve(strict=True)
        if not resolved_source.is_file():
            raise ValidationError("The selected package is not a file.")
        if self._root in resolved_source.parents:
            raise ValidationError("Packages already inside application storage cannot be imported.")
        destination = self._owned_path(destination_relative_path)
        if destination.exists():
            raise ValidationError("The managed package destination already exists.")
        destination.parent.mkdir(parents=True, exist_ok=True)

        progress.report("Verifying source file")
        source_checksum = self.file_sha256(resolved_source, progress=progress)
        self._raise_if_cancelled(progress)

        progress.report("Copying file")
        try:
            shutil.copy2(resolved_source, destination)
        except OSError as exc:
            raise ValidationError(f"Package copy failed: {exc}") from exc

        progress.report("Verifying copied file")
        if self.file_sha256(destination, progress=progress) != source_checksum:
            destination.unlink(missing_ok=True)
            raise ValidationError("Package copy failed integrity verification.")
        return destination

    def delete_directory(self, relative_path: str) -> None:
        """Delete one managed directory only after validating containment."""
        path = self._owned_path(relative_path)
        if path.exists():
            shutil.rmtree(path)

    def delete_file(self, relative_path: str) -> None:
        """Delete one managed file only after validating containment."""
        path = self._owned_path(relative_path)
        if path.exists():
            path.unlink()

    @staticmethod
    def file_sha256(path: Path, *, progress: ProgressReporter = NULL_PROGRESS) -> str:
        """Return the SHA-256 checksum of a regular file."""
        digest = hashlib.sha256()
        total = path.stat().st_size
        processed = 0
        with path.open("rb") as file_handle:
            for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
                if progress.is_cancelled():
                    raise OperationCancelledError("Operation was cancelled.")
                digest.update(chunk)
                processed += len(chunk)
                progress.report("Hashing file", processed, total or None)
        return digest.hexdigest()

    @staticmethod
    def directory_sha256(path: Path, *, progress: ProgressReporter = NULL_PROGRESS) -> str:
        """Return a deterministic content-and-path fingerprint for a directory."""
        digest = hashlib.sha256()
        entries = sorted(path.rglob("*"), key=lambda item: item.relative_to(path).as_posix())
        total = len(entries)
        for index, child in enumerate(entries, start=1):
            if progress.is_cancelled():
                raise OperationCancelledError("Operation was cancelled.")
            relative = child.relative_to(path).as_posix()
            if child.is_symlink():
                raise ValidationError("Symbolic links are not supported in imported profiles.")
            digest.update(relative.encode("utf-8"))
            if child.is_file():
                digest.update(b"F")
                with child.open("rb") as file_handle:
                    for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
                        digest.update(chunk)
            elif child.is_dir():
                digest.update(b"D")
            progress.report("Verifying files", index, total or None)
        return digest.hexdigest()

    def relative_path(self, path: Path) -> str:
        """Return a portable application-root-relative path for a managed item."""
        return path.resolve().relative_to(self._root).as_posix()

    def _copy_tree_cancelable(self, source: Path, destination: Path, progress: ProgressReporter) -> None:
        """Recursively copy a directory tree, checking cancellation between entries.

        Replaces ``shutil.copytree`` because it collects per-file errors and keeps
        copying the remaining tree instead of stopping immediately, which would make
        cancellation feel unresponsive on large profile folders.
        """
        destination.mkdir(parents=True, exist_ok=True)
        entries = sorted(source.iterdir(), key=lambda item: item.name)
        for index, entry in enumerate(entries, start=1):
            if progress.is_cancelled():
                raise OperationCancelledError("Profile import was cancelled.")
            target = destination / entry.name
            if entry.is_symlink():
                raise ValidationError("Symbolic links are not supported in imported profiles.")
            if entry.is_dir():
                self._copy_tree_cancelable(entry, target, progress)
            else:
                shutil.copy2(entry, target)
                progress.report("Copying files", index, len(entries))

    @staticmethod
    def _raise_if_cancelled(progress: ProgressReporter) -> None:
        if progress.is_cancelled():
            raise OperationCancelledError("Operation was cancelled.")

    def _owned_path(self, relative_path: str) -> Path:
        candidate = (self._root / relative_path).resolve()
        if candidate != self._root and self._root not in candidate.parents:
            raise ValidationError("Filesystem operation escapes application storage.")
        return candidate
