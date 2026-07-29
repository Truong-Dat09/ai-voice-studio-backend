from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.core.enums import OutputFormat, VoiceGender, VoiceProvider, VoiceTone
from app.tts.engine import EngineCapabilities
from app.tts.voices import VoiceProfile


class EngineCapabilitiesResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    provider: VoiceProvider
    display_name: str
    description: str
    supported_languages: list[str]
    supported_formats: list[OutputFormat]
    supported_sample_rates: list[int]
    supports_streaming: bool
    supports_voice_cloning: bool
    is_local: bool

    @classmethod
    def from_capabilities(cls, value: EngineCapabilities) -> EngineCapabilitiesResponse:
        return cls(
            provider=value.provider,
            display_name=value.display_name,
            description=value.description,
            supported_languages=sorted(value.supported_languages),
            supported_formats=sorted(value.supported_formats, key=lambda item: item.value),
            supported_sample_rates=sorted(value.supported_sample_rates),
            supports_streaming=value.supports_streaming,
            supports_voice_cloning=value.supports_voice_cloning,
            is_local=value.is_local,
        )


class VoiceResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    provider: VoiceProvider
    languages: list[str]
    gender: VoiceGender
    tone: VoiceTone
    description: str
    preview_url: str | None
    is_default: bool

    @classmethod
    def from_profile(cls, value: VoiceProfile) -> VoiceResponse:
        return cls(
            id=value.id,
            name=value.name,
            provider=value.provider,
            languages=sorted(value.languages),
            gender=value.gender,
            tone=value.tone,
            description=value.description,
            preview_url=value.preview_url,
            is_default=value.is_default,
        )
