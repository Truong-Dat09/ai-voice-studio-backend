from __future__ import annotations

import asyncio

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import EngineCapabilities, SynthesisRequest, SynthesisResult
from app.tts.kokoro.audio import write_mono_wav
from app.tts.kokoro.backend import KokoroBackend, NativeKokoroBackend
from app.tts.kokoro.types import KokoroRuntimeConfig, KokoroRuntimeStatus
from app.tts.plugins.base import ManagedTTSEngine


class KokoroTTSEngine(ManagedTTSEngine):
    _capabilities = EngineCapabilities(
        provider=VoiceProvider.KOKORO,
        display_name="Kokoro-82M",
        description="Kokoro local runtime qua package chính thức hexgrad/kokoro.",
        supported_languages=frozenset({"en"}),
        supported_formats=frozenset({OutputFormat.WAV}),
        supported_sample_rates=frozenset({24_000}),
        supports_streaming=True,
        supports_voice_cloning=False,
        is_local=True,
        supports_pitch=False,
        supports_emotion=False,
        supports_speaking_style=False,
    )

    def __init__(
        self,
        config: KokoroRuntimeConfig,
        *,
        backend: KokoroBackend | None = None,
    ) -> None:
        super().__init__()
        self._config = config
        self._backend = backend or NativeKokoroBackend(config)

    @property
    def capabilities(self) -> EngineCapabilities:
        return self._capabilities

    @property
    def runtime_status(self) -> KokoroRuntimeStatus:
        return self._backend.status()

    async def on_initialize(self) -> None:
        await asyncio.to_thread(self._backend.initialize)

    async def on_shutdown(self) -> None:
        await asyncio.to_thread(self._backend.shutdown)

    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        self.ensure_ready()
        self.validate_request(request)
        self._validate_kokoro_request(request)
        duration = await asyncio.to_thread(self._synthesize_sync, request)
        return SynthesisResult(
            output_path=request.output_path,
            duration_seconds=duration,
            sample_rate=request.sample_rate,
            output_format=request.output_format,
        )

    def _synthesize_sync(self, request: SynthesisRequest) -> float:
        segments = self._backend.generate(
            request.text,
            voice=request.voice_id or self._config.default_voice,
            speed=request.speed,
        )
        return write_mono_wav(
            request.output_path,
            segments,
            sample_rate=request.sample_rate,
            volume=request.volume,
        )

    @staticmethod
    def _validate_kokoro_request(request: SynthesisRequest) -> None:
        if not request.text.strip():
            raise ValueError("Văn bản tổng hợp không được để trống")
        if request.output_format is not OutputFormat.WAV:
            raise ValueError("Kokoro runtime hiện chỉ xuất WAV")
        if request.sample_rate != 24_000:
            raise ValueError("Kokoro runtime yêu cầu sample rate 24000 Hz")
        if not 0.5 <= request.speed <= 2.0:
            raise ValueError("Tốc độ Kokoro phải nằm trong khoảng 0.5x đến 2.0x")
        if not 0.0 < request.volume <= 2.0:
            raise ValueError("Âm lượng phải nằm trong khoảng (0, 2]")
        if request.pitch != 0.0:
            raise ValueError("Kokoro native runtime chưa hỗ trợ thay đổi pitch")
