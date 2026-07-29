from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import SpeakingStyle, VoiceEmotion


@dataclass(frozen=True, slots=True)
class VoiceTuning:
    speaking_style: SpeakingStyle = SpeakingStyle.NEUTRAL
    emotion: VoiceEmotion = VoiceEmotion.NEUTRAL
    pitch: float = 0.0
    stability: float = 0.5
    similarity_boost: float = 0.75
    style_intensity: float = 0.0
    use_speaker_boost: bool = True
    pause_short_ms: int = 150
    pause_sentence_ms: int = 420
    pause_long_ms: int = 700
