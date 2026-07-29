from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import JobStatus, OutputFormat, TTSStage, VoiceProvider


class JobCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=500_000)
    voice: str = Field(default="default", min_length=1, max_length=120)
    language: str = Field(default="vi", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    engine: VoiceProvider = VoiceProvider.DEVELOPMENT
    output_format: OutputFormat = OutputFormat.WAV
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    volume: float = Field(default=1.0, ge=0.5, le=1.5)
    sample_rate: int = Field(default=24000, ge=8000, le=96000)
    priority: int = Field(default=50, ge=0, le=100)
    scheduled_for: datetime | None = None
    max_attempts: int = Field(default=3, ge=1, le=11)

    @field_validator("scheduled_for")
    @classmethod
    def validate_scheduled_for(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Thời gian lên lịch phải có múi giờ")
        return value.astimezone(timezone.utc)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tiêu đề công việc không được để trống")
        return normalized

    @field_validator("output_format")
    @classmethod
    def validate_output_format(cls, value: OutputFormat) -> OutputFormat:
        if value is not OutputFormat.WAV:
            raise ValueError("Sprint 09 hiện chỉ hỗ trợ định dạng WAV")
        return value

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Nội dung đọc không được để trống")
        return normalized


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    title: str
    text: str
    voice: str
    language: str
    engine: VoiceProvider
    output_format: OutputFormat
    speed: float
    volume: float
    sample_rate: int
    estimated_duration_seconds: float | None
    priority: int = Field(ge=0, le=100)
    scheduled_for: datetime | None
    max_attempts: int = Field(ge=1, le=11)
    current_stage: TTSStage
    status: JobStatus
    progress: int = Field(ge=0, le=100)
    cancel_requested: bool
    output_file_path: str | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class JobSummaryResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    total: int = Field(ge=0)
    queued: int = Field(ge=0)
    processing: int = Field(ge=0)
    merging: int = Field(ge=0)
    completed: int = Field(ge=0)
    failed: int = Field(ge=0)
    cancelled: int = Field(ge=0)
    total_characters: int = Field(ge=0)
    total_estimated_duration_seconds: float = Field(ge=0.0)
    completed_with_artifact: int = Field(ge=0)


class JobDeleteResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    deleted: bool = True
    artifact_deleted: bool = False


class JobActionResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    status: JobStatus
    cancel_requested: bool


JobCancelResponse = JobActionResponse
JobRetryResponse = JobActionResponse
