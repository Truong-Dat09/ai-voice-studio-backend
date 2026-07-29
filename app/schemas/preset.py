from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.enums import OutputFormat, VoiceProvider


class PresetSettings(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    voice: str = Field(default="default", min_length=1, max_length=120)
    language: str = Field(default="vi", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    engine: VoiceProvider = VoiceProvider.DEVELOPMENT
    output_format: OutputFormat = OutputFormat.WAV
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    sample_rate: int = Field(default=24000, ge=8000, le=96000)


class PresetCreateRequest(PresetSettings):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    is_default: bool = False

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tên cấu hình không được để trống")
        return normalized


class PresetUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    voice: str | None = Field(default=None, min_length=1, max_length=120)
    language: str | None = Field(default=None, pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    engine: VoiceProvider | None = None
    output_format: OutputFormat | None = None
    speed: float | None = Field(default=None, ge=0.5, le=2.0)
    volume: float | None = Field(default=None, ge=0.0, le=2.0)
    sample_rate: int | None = Field(default=None, ge=8000, le=96000)
    is_default: bool | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tên cấu hình không được để trống")
        return normalized

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> PresetUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("Cần cung cấp ít nhất một trường để cập nhật")
        return self


class PresetResponse(PresetSettings):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    name: str
    description: str | None
    is_default: bool
    created_at: datetime
    updated_at: datetime


class CreateJobFromPresetRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=100_000)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tiêu đề công việc không được để trống")
        return normalized

    @field_validator("text")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Nội dung đọc không được để trống")
        return normalized
