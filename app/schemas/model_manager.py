from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.model_manager.types import ModelArchiveType, ModelInstallationState


class ModelArtifactRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    filename: str = Field(min_length=1, max_length=255)
    source: str = Field(min_length=1, max_length=2048)
    sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    size_bytes: int | None = Field(default=None, ge=0)
    archive_type: ModelArchiveType = ModelArchiveType.FILE


class ModelManifestRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9._-]+$")
    provider: str = Field(min_length=1, max_length=80)
    version: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._-]+$")
    display_name: str = Field(min_length=1, max_length=200)
    license_name: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=2000)
    artifacts: list[ModelArtifactRequest] = Field(min_length=1)
    replace: bool = False


class ModelArtifactResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    filename: str
    source: str
    sha256: str
    size_bytes: int | None
    archive_type: ModelArchiveType


class ModelManifestResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str
    provider: str
    version: str
    display_name: str
    license_name: str
    description: str
    artifacts: list[ModelArtifactResponse]


class ModelInstallationResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str
    version: str
    state: ModelInstallationState
    path: str | None
    active: bool
    installed_bytes: int
    message: str | None


class ModelActionResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str
    version: str
    state: ModelInstallationState
    active: bool


class ModelStorageResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    downloads_bytes: int
    installed_bytes: int
    total_bytes: int


class ModelPruneResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    removed_bytes: int
