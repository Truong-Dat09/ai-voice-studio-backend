from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.enums import (
    OutputFormat,
    PronunciationMatchType,
    SpeakingStyle,
    VoiceEmotion,
    VoiceProvider,
)


class PronunciationRuleCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    source: str = Field(min_length=1, max_length=240)
    replacement: str = Field(min_length=1, max_length=500)
    match_type: PronunciationMatchType = PronunciationMatchType.WHOLE_WORD
    case_sensitive: bool = False
    priority: int = Field(default=100, ge=0, le=1000)
    is_enabled: bool = True


class PronunciationRuleUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    source: str | None = Field(default=None, min_length=1, max_length=240)
    replacement: str | None = Field(default=None, min_length=1, max_length=500)
    match_type: PronunciationMatchType | None = None
    case_sensitive: bool | None = None
    priority: int | None = Field(default=None, ge=0, le=1000)
    is_enabled: bool | None = None

    @model_validator(mode="after")
    def require_changes(self) -> PronunciationRuleUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("Cần cung cấp ít nhất một trường để cập nhật")
        return self


class PronunciationRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    dictionary_id: UUID
    source: str
    replacement: str
    match_type: PronunciationMatchType
    case_sensitive: bool
    priority: int
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class PronunciationDictionaryCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    language: str = Field(default="vi", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    is_default: bool = False

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Tên từ điển không được để trống")
        return normalized


class PronunciationDictionaryUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    language: str | None = Field(default=None, pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    is_default: bool | None = None

    @model_validator(mode="after")
    def require_changes(self) -> PronunciationDictionaryUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("Cần cung cấp ít nhất một trường để cập nhật")
        return self


class PronunciationDictionaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    name: str
    description: str | None
    language: str
    is_default: bool
    rule_count: int = 0
    created_at: datetime
    updated_at: datetime


class VoiceStudioSettings(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    voice: str = Field(default="default", min_length=1, max_length=120)
    language: str = Field(default="vi", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    engine: VoiceProvider = VoiceProvider.DEVELOPMENT
    output_format: OutputFormat = OutputFormat.WAV
    speaking_style: SpeakingStyle = SpeakingStyle.NEUTRAL
    emotion: VoiceEmotion = VoiceEmotion.NEUTRAL
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    pitch: float = Field(default=0.0, ge=-12.0, le=12.0)
    stability: float = Field(default=0.5, ge=0.0, le=1.0)
    similarity_boost: float = Field(default=0.75, ge=0.0, le=1.0)
    style_intensity: float = Field(default=0.0, ge=0.0, le=1.0)
    use_speaker_boost: bool = True
    sample_rate: int = Field(default=24000, ge=8000, le=96000)
    pause_short_ms: int = Field(default=150, ge=0, le=5000)
    pause_sentence_ms: int = Field(default=420, ge=0, le=5000)
    pause_long_ms: int = Field(default=700, ge=0, le=5000)
    pronunciation_dictionary_id: UUID | None = None

    @model_validator(mode="after")
    def validate_pauses(self) -> VoiceStudioSettings:
        if not self.pause_short_ms <= self.pause_sentence_ms <= self.pause_long_ms:
            raise ValueError("Khoảng nghỉ phải tăng dần: ngắn <= câu <= dài")
        return self


class VoiceStudioProfileCreateRequest(VoiceStudioSettings):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    is_default: bool = False


class VoiceStudioProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    voice: str | None = Field(default=None, min_length=1, max_length=120)
    language: str | None = Field(default=None, pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    engine: VoiceProvider | None = None
    output_format: OutputFormat | None = None
    speaking_style: SpeakingStyle | None = None
    emotion: VoiceEmotion | None = None
    speed: float | None = Field(default=None, ge=0.5, le=2.0)
    volume: float | None = Field(default=None, ge=0.0, le=2.0)
    pitch: float | None = Field(default=None, ge=-12.0, le=12.0)
    stability: float | None = Field(default=None, ge=0.0, le=1.0)
    similarity_boost: float | None = Field(default=None, ge=0.0, le=1.0)
    style_intensity: float | None = Field(default=None, ge=0.0, le=1.0)
    use_speaker_boost: bool | None = None
    sample_rate: int | None = Field(default=None, ge=8000, le=96000)
    pause_short_ms: int | None = Field(default=None, ge=0, le=5000)
    pause_sentence_ms: int | None = Field(default=None, ge=0, le=5000)
    pause_long_ms: int | None = Field(default=None, ge=0, le=5000)
    pronunciation_dictionary_id: UUID | None = None
    is_default: bool | None = None

    @model_validator(mode="after")
    def require_changes(self) -> VoiceStudioProfileUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("Cần cung cấp ít nhất một trường để cập nhật")
        return self


class VoiceStudioProfileResponse(VoiceStudioSettings):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    user_id: UUID
    name: str
    description: str | None
    is_default: bool
    created_at: datetime
    updated_at: datetime


class VoiceStudioPreviewRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=100_000)
    dictionary_id: UUID | None = None


class VoiceStudioPreviewResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    original_text: str
    processed_text: str
    replacements: int


class CreateJobFromVoiceProfileRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=100_000)


class EngineReadinessResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    provider: VoiceProvider
    display_name: str
    ready: bool
    supported_languages: list[str]
    supported_formats: list[OutputFormat]
    supported_sample_rates: list[int]
    supports_streaming: bool
    supports_voice_cloning: bool
    supports_pitch: bool
    supports_emotion: bool
    supports_speaking_style: bool
