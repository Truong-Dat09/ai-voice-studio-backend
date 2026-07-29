from __future__ import annotations

import wave
from collections.abc import Iterable, Sequence
from pathlib import Path

import pytest

from app.core.enums import OutputFormat
from app.tts.engine import SynthesisRequest
from app.tts.kokoro import KokoroRuntimeConfig, KokoroRuntimeStatus, KokoroTTSEngine


class FakeKokoroBackend:
    def __init__(self) -> None:
        self.initialized = False
        self.calls: list[tuple[str, str, float]] = []

    def initialize(self) -> None:
        self.initialized = True

    def shutdown(self) -> None:
        self.initialized = False

    def generate(self, text: str, *, voice: str, speed: float) -> Iterable[Sequence[float]]:
        self.calls.append((text, voice, speed))
        yield [0.0, 0.25, -0.25, 1.5, -1.5]

    def status(self) -> KokoroRuntimeStatus:
        return KokoroRuntimeStatus(
            available=True,
            initialized=self.initialized,
            device="cpu",
            lang_code="a",
            sample_rate=24_000,
            package_version="test",
        )


@pytest.mark.asyncio
async def test_kokoro_engine_writes_atomic_pcm_wav(tmp_path: Path) -> None:
    backend = FakeKokoroBackend()
    engine = KokoroTTSEngine(KokoroRuntimeConfig(), backend=backend)
    await engine.initialize()
    output = tmp_path / "speech.wav"

    result = await engine.synthesize(
        SynthesisRequest(
            text="Hello from Kokoro",
            output_path=output,
            sample_rate=24_000,
            speed=1.0,
            volume=1.0,
            voice_id="af_heart",
            language="en-US",
            output_format=OutputFormat.WAV,
        )
    )

    assert result.output_path == output
    assert result.duration_seconds == pytest.approx(5 / 24_000)
    assert backend.calls == [("Hello from Kokoro", "af_heart", 1.0)]
    assert not output.with_name("speech.wav.part").exists()
    with wave.open(str(output), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getframerate() == 24_000
        assert wav_file.getnframes() == 5

    await engine.shutdown()
    assert not backend.initialized


@pytest.mark.asyncio
async def test_kokoro_engine_rejects_unsupported_pitch(tmp_path: Path) -> None:
    engine = KokoroTTSEngine(KokoroRuntimeConfig(), backend=FakeKokoroBackend())
    await engine.initialize()

    with pytest.raises(ValueError, match="pitch"):
        await engine.synthesize(
            SynthesisRequest(
                text="Hello",
                output_path=tmp_path / "speech.wav",
                sample_rate=24_000,
                speed=1.0,
                volume=1.0,
                voice_id="af_heart",
                language="en",
                output_format=OutputFormat.WAV,
                pitch=1.0,
            )
        )


@pytest.mark.asyncio
async def test_kokoro_engine_rejects_vietnamese_until_supported(tmp_path: Path) -> None:
    engine = KokoroTTSEngine(KokoroRuntimeConfig(), backend=FakeKokoroBackend())
    await engine.initialize()

    with pytest.raises(ValueError, match="không hỗ trợ ngôn ngữ"):
        await engine.synthesize(
            SynthesisRequest(
                text="Xin chào",
                output_path=tmp_path / "speech.wav",
                sample_rate=24_000,
                speed=1.0,
                volume=1.0,
                voice_id="af_heart",
                language="vi",
                output_format=OutputFormat.WAV,
            )
        )
