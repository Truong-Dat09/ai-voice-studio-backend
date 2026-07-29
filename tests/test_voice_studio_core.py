import pytest
from pydantic import ValidationError

from app.core.enums import PronunciationMatchType, SpeakingStyle, VoiceEmotion
from app.schemas.voice_studio import VoiceStudioProfileCreateRequest
from app.text_processing.pronunciation import PronunciationEngine, PronunciationRuleSpec
from app.tts.engine import DevelopmentTTSEngine, SynthesisRequest


def test_pronunciation_engine_applies_priority_and_whole_word() -> None:
    result = PronunciationEngine().apply(
        "AI Voice và AIO",
        [
            PronunciationRuleSpec(
                source="AI",
                replacement="ây ai",
                match_type=PronunciationMatchType.WHOLE_WORD,
                priority=10,
            )
        ],
    )
    assert result.text == "ây ai Voice và AIO"
    assert result.replacements == 1


def test_voice_profile_validates_pause_order() -> None:
    with pytest.raises(ValidationError):
        VoiceStudioProfileCreateRequest(
            name="Sai khoảng nghỉ",
            pause_short_ms=500,
            pause_sentence_ms=200,
            pause_long_ms=700,
        )


def test_voice_profile_accepts_commercial_controls() -> None:
    profile = VoiceStudioProfileCreateRequest(
        name="Kể chuyện ấm",
        speaking_style=SpeakingStyle.AUDIOBOOK,
        emotion=VoiceEmotion.CALM,
        pitch=-1.5,
        stability=0.7,
        similarity_boost=0.8,
        style_intensity=0.35,
    )
    assert profile.speaking_style is SpeakingStyle.AUDIOBOOK
    assert profile.emotion is VoiceEmotion.CALM


def test_development_engine_validates_advanced_ranges(tmp_path) -> None:
    engine = DevelopmentTTSEngine()
    request = SynthesisRequest(
        text="Xin chào",
        output_path=tmp_path / "test.wav",
        sample_rate=24000,
        speed=1.0,
        volume=1.0,
        voice_id="default",
        language="vi",
        output_format=engine.capabilities.supported_formats.__iter__().__next__(),
        pitch=13.0,
    )
    with pytest.raises(ValueError, match="Pitch"):
        engine.validate_request(request)
