from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import EngineHealth, ErrorCategory, ModelStatus, VoiceProvider


class TTSModelCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    provider: VoiceProvider
    model_key: str = Field(min_length=1, max_length=120)
    display_name: str = Field(min_length=1, max_length=160)
    version: str = Field(default="1.0", min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=1000)
    local_path: str | None = Field(default=None, max_length=1024)
    checksum_sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    size_bytes: int | None = Field(default=None, ge=0)
    languages: list[str] = Field(default_factory=lambda: ["vi", "en"], min_length=1)
    is_enabled: bool = True
    is_default: bool = False


class TTSModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    provider: VoiceProvider
    model_key: str
    display_name: str
    version: str
    description: str | None
    local_path: str | None
    checksum_sha256: str | None
    size_bytes: int | None
    status: ModelStatus
    is_enabled: bool
    is_default: bool
    languages: list[str]
    created_at: datetime
    updated_at: datetime


class EngineConfigUpdateRequest(BaseModel):
    is_enabled: bool | None = None
    max_text_length: int | None = Field(default=None, ge=1, le=1_000_000)
    timeout_seconds: int | None = Field(default=None, ge=1, le=86_400)
    max_retries: int | None = Field(default=None, ge=0, le=10)
    supported_speed_min: float | None = Field(default=None, ge=0.1, le=4.0)
    supported_speed_max: float | None = Field(default=None, ge=0.1, le=4.0)
    settings: dict[str, object] | None = None


class EngineConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    provider: VoiceProvider
    display_name: str
    is_enabled: bool
    health: EngineHealth
    max_text_length: int
    timeout_seconds: int
    max_retries: int
    supported_speed_min: float
    supported_speed_max: float
    settings: dict[str, object]
    last_error: str | None


class QuotaUpdateRequest(BaseModel):
    monthly_character_limit: int = Field(ge=0)
    monthly_job_limit: int = Field(ge=0)
    storage_limit_bytes: int = Field(ge=0)
    max_concurrent_jobs: int = Field(ge=1, le=100)
    is_unlimited: bool = False


class UsageSummaryResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    period_start: datetime
    characters_used: int
    character_limit: int
    jobs_used: int
    job_limit: int
    storage_bytes_used: int
    storage_limit_bytes: int
    active_jobs: int
    max_concurrent_jobs: int
    is_unlimited: bool


class JobAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    job_id: UUID
    attempt_number: int
    timeout_seconds: int
    error_category: ErrorCategory | None
    error_message: str | None
    retryable: bool
    dead_lettered: bool
    started_at: datetime
    completed_at: datetime | None


class SystemHealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    queue_size: int
    workers_running: bool
    storage_writable: bool
    engines_total: int
    engines_enabled: int
    engines_healthy: int
