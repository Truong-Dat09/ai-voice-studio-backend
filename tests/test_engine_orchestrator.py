from pathlib import Path

import pytest

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import SynthesisRequest
from app.tts.registry import create_default_engine_registry
from app.tts.runtime import EngineOrchestrator, RuntimePolicy, SynthesisCache


@pytest.mark.asyncio
async def test_orchestrator_uses_cache(tmp_path: Path) -> None:
    orchestrator = EngineOrchestrator(
        registry=create_default_engine_registry(),
        cache=SynthesisCache(tmp_path / "cache"),
        policy=RuntimePolicy(),
    )
    first_request = SynthesisRequest(
        text="Một câu kiểm thử.",
        output_path=tmp_path / "first.wav",
        sample_rate=24000,
        speed=1.0,
        volume=1.0,
        voice_id="default",
        language="vi",
        output_format=OutputFormat.WAV,
    )
    await orchestrator.synthesize(VoiceProvider.DEVELOPMENT, first_request)
    second_request = SynthesisRequest(
        text=first_request.text,
        output_path=tmp_path / "second.wav",
        sample_rate=first_request.sample_rate,
        speed=first_request.speed,
        volume=first_request.volume,
        voice_id=first_request.voice_id,
        language=first_request.language,
        output_format=first_request.output_format,
    )
    await orchestrator.synthesize(VoiceProvider.DEVELOPMENT, second_request)
    snapshot = orchestrator.snapshots()[0]
    assert snapshot.success_count == 1
    assert snapshot.cache_hit_count == 1
    assert second_request.output_path.is_file()
