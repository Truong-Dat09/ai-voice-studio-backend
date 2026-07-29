from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AudioTechnicalMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    duration_seconds: float = Field(ge=0)
    sample_rate: int = Field(gt=0)
    channels: int = Field(gt=0)
    sample_width_bits: int = Field(gt=0)
    frame_count: int = Field(ge=0)


class AudioArtifactResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    job_id: UUID
    filename: str
    media_type: str
    size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    metadata: AudioTechnicalMetadata | None
    download_url: str


class AudioArtifactDeleteResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    job_id: UUID
    deleted: bool
