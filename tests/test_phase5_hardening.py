from __future__ import annotations

import asyncio
import json
import wave
from pathlib import Path

import pytest

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import SynthesisRequest, SynthesisResult
from app.tts.registry import create_default_engine_registry
from app.tts.runtime import EngineOrchestrator, RuntimePolicy, SynthesisCache


def _request(output_path: Path) -> SynthesisRequest:
    return SynthesisRequest(
        text="Xin chào Phase 5",
        output_path=output_path,
        sample_rate=24_000,
        speed=1.0,
        volume=1.0,
        voice_id="default",
        language="vi",
        output_format=OutputFormat.WAV,
    )


def _write_wave(path: Path) -> None:
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(24_000)
        wav_file.writeframes(b"\x00\x00" * 100)


def test_cache_detects_corruption_and_removes_entry(tmp_path: Path) -> None:
    cache = SynthesisCache(tmp_path / "cache")
    source = tmp_path / "source.wav"
    _write_wave(source)
    request = _request(tmp_path / "restored.wav")
    key = cache.key_for(request, provider="development")
    cache.store(
        key,
        SynthesisResult(source, 1.0, 24_000, OutputFormat.WAV),
    )

    audio_path = tmp_path / "cache" / f"{key}.audio"
    audio_path.write_bytes(b"corrupted")

    assert cache.restore(key, request.output_path) is None
    assert not audio_path.exists()
    assert cache.stats().corruptions == 1
    assert cache.stats().misses == 1


def test_cache_rejects_unknown_metadata_version(tmp_path: Path) -> None:
    cache = SynthesisCache(tmp_path / "cache")
    source = tmp_path / "source.wav"
    _write_wave(source)
    request = _request(tmp_path / "restored.wav")
    key = cache.key_for(request, provider="development")
    cache.store(key, SynthesisResult(source, 1.0, 24_000, OutputFormat.WAV))

    metadata_path = tmp_path / "cache" / f"{key}.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["version"] = 999
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

    assert cache.restore(key, request.output_path) is None
    assert cache.stats().corruptions == 1


@pytest.mark.asyncio
async def test_orchestrator_releases_singleflight_locks(tmp_path: Path) -> None:
    orchestrator = EngineOrchestrator(
        registry=create_default_engine_registry(),
        cache=SynthesisCache(tmp_path / "cache"),
        policy=RuntimePolicy(),
    )
    request = _request(tmp_path / "result.wav")

    await orchestrator.synthesize(VoiceProvider.DEVELOPMENT, request)
    await asyncio.sleep(0)

    assert orchestrator._singleflight == {}
