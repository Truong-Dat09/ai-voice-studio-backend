from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    project_id: UUID | None
    filename: str
    title: str
    format: str
    media_type: str
    size_bytes: int
    sha256: str
    language: str | None
    paragraph_count: int
    word_count: int
    character_count: int
    metadata_json: dict[str, Any]
    is_cached: bool
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentResponse):
    content: str


class DocumentChapterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    document_id: UUID
    chapter_index: int
    title: str
    content: str
    start_offset: int
    end_offset: int
    word_count: int
    character_count: int


class DocumentImportOptions(BaseModel):
    project_id: UUID | None = None
    language: str | None = Field(default=None, min_length=2, max_length=16)
    force_reparse: bool = False


class DocumentDeleteResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    deleted: bool = True
    source_deleted: bool


class DocumentFormatsResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    extensions: tuple[str, ...]
    max_upload_bytes: int
