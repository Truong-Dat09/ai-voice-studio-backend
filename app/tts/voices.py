from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.core.enums import VoiceGender, VoiceProvider, VoiceTone


@dataclass(frozen=True, slots=True)
class VoiceProfile:
    id: str
    name: str
    provider: VoiceProvider
    languages: frozenset[str]
    gender: VoiceGender
    tone: VoiceTone
    description: str
    preview_url: str | None = None
    is_default: bool = False

    def supports_language(self, language: str) -> bool:
        base_language = language.split("-", maxsplit=1)[0].lower()
        return base_language in self.languages


class VoiceNotFoundError(LookupError):
    """Raised when a voice identifier does not exist in the catalog."""


class VoiceCatalog:
    def __init__(self, voices: Iterable[VoiceProfile] = ()) -> None:
        self._voices: dict[str, VoiceProfile] = {}
        for voice in voices:
            self.register(voice)

    def register(self, voice: VoiceProfile, *, replace: bool = False) -> None:
        normalized_id = voice.id.strip().lower()
        if not normalized_id:
            raise ValueError("Voice ID không được để trống")
        if normalized_id in self._voices and not replace:
            raise ValueError(f"Voice đã được đăng ký: {voice.id}")
        self._voices[normalized_id] = voice

    def get(self, voice_id: str) -> VoiceProfile:
        voice = self._voices.get(voice_id.strip().lower())
        if voice is None:
            raise VoiceNotFoundError(f"Không tìm thấy giọng đọc: {voice_id}")
        return voice

    def resolve(
        self,
        *,
        voice_id: str,
        provider: VoiceProvider,
        language: str,
    ) -> VoiceProfile:
        voice = self.get(voice_id)
        if voice.provider is not provider:
            raise ValueError(
                f"Giọng {voice.id} thuộc engine {voice.provider.value}, không phải {provider.value}"
            )
        if not voice.supports_language(language):
            raise ValueError(f"Giọng {voice.id} không hỗ trợ ngôn ngữ {language}")
        return voice

    def list(
        self,
        *,
        provider: VoiceProvider | None = None,
        language: str | None = None,
    ) -> tuple[VoiceProfile, ...]:
        voices: Iterable[VoiceProfile] = self._voices.values()
        if provider is not None:
            voices = (voice for voice in voices if voice.provider is provider)
        if language is not None:
            voices = (voice for voice in voices if voice.supports_language(language))
        return tuple(sorted(voices, key=lambda voice: (voice.provider.value, voice.name)))


def create_default_voice_catalog(*, include_kokoro: bool = False) -> VoiceCatalog:
    voices = [
        VoiceProfile(
            id="default",
            name="Giọng mặc định",
            provider=VoiceProvider.DEVELOPMENT,
            languages=frozenset({"vi", "en"}),
            gender=VoiceGender.NEUTRAL,
            tone=VoiceTone.NARRATIVE,
            description="Giọng kiểm thử mặc định của Development Engine.",
            is_default=True,
        ),
        VoiceProfile(
            id="development-female",
            name="Development Nữ",
            provider=VoiceProvider.DEVELOPMENT,
            languages=frozenset({"vi", "en"}),
            gender=VoiceGender.FEMALE,
            tone=VoiceTone.WARM,
            description="Hồ sơ giọng nữ dùng để kiểm thử lựa chọn giọng.",
        ),
        VoiceProfile(
            id="development-male",
            name="Development Nam",
            provider=VoiceProvider.DEVELOPMENT,
            languages=frozenset({"vi", "en"}),
            gender=VoiceGender.MALE,
            tone=VoiceTone.DEEP,
            description="Hồ sơ giọng nam dùng để kiểm thử lựa chọn giọng.",
        ),
    ]
    if include_kokoro:
        from app.tts.kokoro.voices import kokoro_voice_profiles

        voices.extend(kokoro_voice_profiles())
    return VoiceCatalog(voices)
