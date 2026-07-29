from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ModelArchiveType(str, Enum):
    FILE = "file"
    ZIP = "zip"
    TAR = "tar"


class ModelInstallationState(str, Enum):
    MISSING = "missing"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    INSTALLING = "installing"
    INSTALLED = "installed"
    CORRUPT = "corrupt"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class ModelArtifact:
    filename: str
    source: str
    sha256: str
    size_bytes: int | None = None
    archive_type: ModelArchiveType = ModelArchiveType.FILE


@dataclass(frozen=True, slots=True)
class ModelManifest:
    model_id: str
    provider: str
    version: str
    display_name: str
    artifacts: tuple[ModelArtifact, ...]
    license_name: str = ""
    description: str = ""


@dataclass(frozen=True, slots=True)
class ModelInstallation:
    model_id: str
    version: str
    state: ModelInstallationState
    path: Path | None
    active: bool
    installed_bytes: int
    message: str | None = None
