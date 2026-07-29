from __future__ import annotations

import wave
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from app.core.enums import (
    OutputFormat,
    SpeakingStyle,
    VoiceEmotion,
    VoiceProvider,
)


@dataclass(frozen=True, slots=True)
class EngineCapabilities:
    provider: VoiceProvider
    display_name: str
    description: str
    supported_languages: frozenset[str]
    supported_formats: frozenset[OutputFormat]
    supported_sample_rates: frozenset[int]
    supports_streaming: bool = False
    supports_voice_cloning: bool = False
    is_local: bool = True
    supports_pitch: bool = False
    supports_emotion: bool = False
    supports_speaking_style: bool = False


@dataclass(frozen=True, slots=True)
class SynthesisRequest:
    text: str
    output_path: Path
    sample_rate: int
    speed: float
    volume: float
    voice_id: str
    language: str
    output_format: OutputFormat
    pitch: float = 0.0
    stability: float = 0.5
    similarity_boost: float = 0.75
    style_intensity: float = 0.0
    use_speaker_boost: bool = True
    speaking_style: SpeakingStyle = SpeakingStyle.NEUTRAL
    emotion: VoiceEmotion = VoiceEmotion.NEUTRAL


@dataclass(frozen=True, slots=True)
class SynthesisResult:
    output_path: Path
    duration_seconds: float
    sample_rate: int
    output_format: OutputFormat


class TTSEngine(ABC):
    @property
    @abstractmethod
    def capabilities(self) -> EngineCapabilities:
        """Describe the immutable capabilities of this engine."""

    @abstractmethod
    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        """Synthesize one text chunk and return its audio metadata."""

    def validate_request(self, request: SynthesisRequest) -> None:
        capabilities = self.capabilities
        if request.output_format not in capabilities.supported_formats:
            raise ValueError(
                f"Engine {capabilities.provider.value} không hỗ trợ "
                f"định dạng {request.output_format.value}"
            )
        if request.sample_rate not in capabilities.supported_sample_rates:
            raise ValueError(
                f"Engine {capabilities.provider.value} không hỗ trợ sample rate "
                f"{request.sample_rate} Hz"
            )
        base_language = request.language.split("-", maxsplit=1)[0].lower()
        if base_language not in capabilities.supported_languages:
            raise ValueError(
                f"Engine {capabilities.provider.value} không hỗ trợ ngôn ngữ {request.language}"
            )
        if not -12.0 <= request.pitch <= 12.0:
            raise ValueError("Pitch phải nằm trong khoảng -12 đến 12 bán âm")
        for field_name, value in (
            ("stability", request.stability),
            ("similarity_boost", request.similarity_boost),
            ("style_intensity", request.style_intensity),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{field_name} phải nằm trong khoảng 0 đến 1")


class DevelopmentTTSEngine(TTSEngine):
    """Deterministic silent WAV engine for end-to-end development and tests."""

    _capabilities = EngineCapabilities(
        provider=VoiceProvider.DEVELOPMENT,
        display_name="Development Engine",
        description="Sinh WAV im lặng có thời lượng xác định để kiểm thử pipeline.",
        supported_languages=frozenset({"vi", "en"}),
        supported_formats=frozenset({OutputFormat.WAV}),
        supported_sample_rates=frozenset({16000, 22050, 24000, 44100, 48000}),
    )

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        self.validate_request(request)
        words = max(1, len(request.text.split()))
        duration = max(0.25, words / (2.6 * request.speed))
        frame_count = max(1, int(duration * request.sample_rate))
        request.output_path.parent.mkdir(parents=True, exist_ok=True)

        frame = b"\x00\x00"
        with wave.open(str(request.output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(request.sample_rate)
            wav_file.writeframes(frame * frame_count)

        return SynthesisResult(
            output_path=request.output_path,
            duration_seconds=frame_count / request.sample_rate,
            sample_rate=request.sample_rate,
            output_format=request.output_format,
        )
