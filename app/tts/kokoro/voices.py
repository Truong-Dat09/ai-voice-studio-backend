from __future__ import annotations

from app.core.enums import VoiceGender, VoiceProvider, VoiceTone
from app.tts.voices import VoiceProfile


def kokoro_voice_profiles() -> tuple[VoiceProfile, ...]:
    return (
        VoiceProfile(
            id="af_heart",
            name="Kokoro Heart",
            provider=VoiceProvider.KOKORO,
            languages=frozenset({"en"}),
            gender=VoiceGender.FEMALE,
            tone=VoiceTone.WARM,
            description="Giọng nữ Mỹ mặc định của Kokoro.",
            is_default=True,
        ),
        VoiceProfile(
            id="af_bella",
            name="Kokoro Bella",
            provider=VoiceProvider.KOKORO,
            languages=frozenset({"en"}),
            gender=VoiceGender.FEMALE,
            tone=VoiceTone.NARRATIVE,
            description="Giọng nữ Mỹ phù hợp thuyết minh.",
        ),
        VoiceProfile(
            id="am_adam",
            name="Kokoro Adam",
            provider=VoiceProvider.KOKORO,
            languages=frozenset({"en"}),
            gender=VoiceGender.MALE,
            tone=VoiceTone.DEEP,
            description="Giọng nam Mỹ trầm.",
        ),
        VoiceProfile(
            id="am_michael",
            name="Kokoro Michael",
            provider=VoiceProvider.KOKORO,
            languages=frozenset({"en"}),
            gender=VoiceGender.MALE,
            tone=VoiceTone.NARRATIVE,
            description="Giọng nam Mỹ kể chuyện.",
        ),
    )
