"""Core workspace, local-profile, and JSON-package entities."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TypeAlias

JsonScalar: TypeAlias = str | int | float | bool | None
JsonValue: TypeAlias = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]


class WorkspaceStatus(StrEnum):
    AVAILABLE = "available"
    BUSY = "busy"
    UNAVAILABLE = "unavailable"
    DISABLED = "disabled"


class ProfileState(StrEnum):
    READY = "ready"
    INVALID = "invalid"


class PackageState(StrEnum):
    READY = "ready"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class LocalProfile:
    id: str
    internal_name: str
    source_path: str
    managed_path: str
    fingerprint: str
    state: ProfileState
    metadata: dict[str, JsonValue]
    created_at: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class Workspace:
    id: str
    name: str
    profile_id: str | None
    status: WorkspaceStatus
    metadata: dict[str, JsonValue]
    created_at: str
    updated_at: str
    profile_name: str | None = None


@dataclass(frozen=True, slots=True)
class JsonPackage:
    id: str
    package_id: str
    name: str
    schema_version: int
    source_path: str
    managed_path: str
    checksum: str
    state: PackageState
    metadata: dict[str, JsonValue]
    definition: dict[str, JsonValue]
    created_at: str
    updated_at: str
