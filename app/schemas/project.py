from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    folder_id: UUID | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tên dự án không được để trống")
        return normalized


class ProjectUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    folder_id: UUID | None = None
    is_archived: bool | None = None
    is_favorite: bool | None = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    folder_id: UUID | None = None
    name: str
    description: str | None
    is_archived: bool
    is_favorite: bool = False
    deleted_at: datetime | None = None
    version: int = 1
    created_at: datetime
    updated_at: datetime


class ProjectJobAttachRequest(BaseModel):
    job_id: UUID


class ProjectJobResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    project_id: UUID
    job_id: UUID
    attached: bool = True


class ProjectFolderCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)


class ProjectFolderUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)


class ProjectFolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    name: str
    created_at: datetime
    updated_at: datetime


class ProjectDuplicateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    include_jobs: bool = True


class ProjectRevisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    project_id: UUID
    version: int
    created_at: datetime


class ProjectRestoreRevisionRequest(BaseModel):
    version: int = Field(ge=1)


class ProjectStorageSummaryResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    project_id: UUID
    job_count: int = Field(ge=0)
    document_count: int = Field(ge=0)
    audio_bytes: int = Field(ge=0)
    document_bytes: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
