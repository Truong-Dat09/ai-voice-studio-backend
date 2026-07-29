from __future__ import annotations

from pathlib import Path

import pytest

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import DevelopmentTTSEngine, SynthesisRequest
from app.tts.registry import (
    EngineAlreadyRegisteredError,
    EngineNotAvailableError,
    EngineRegistry,
)


def test_registry_rejects_duplicate_provider() -> None:
    registry = EngineRegistry((DevelopmentTTSEngine(),))

    with pytest.raises(EngineAlreadyRegisteredError):
        registry.register(DevelopmentTTSEngine())


def test_registry_reports_unavailable_provider() -> None:
    registry = EngineRegistry()

    with pytest.raises(EngineNotAvailableError):
        registry.get(VoiceProvider.PIPER)


@pytest.mark.asyncio
async def test_development_engine_creates_supported_wav(tmp_path: Path) -> None:
    engine = DevelopmentTTSEngine()
    output_path = tmp_path / "sample.wav"

    result = await engine.synthesize(
        SynthesisRequest(
            text="Xin chào AI Voice Studio",
            output_path=output_path,
            sample_rate=24000,
            speed=1.0,
            volume=1.0,
            voice_id="default",
            language="vi",
            output_format=OutputFormat.WAV,
        )
    )

    assert result.output_path == output_path
    assert output_path.exists()
    assert result.duration_seconds > 0
