import wave
from pathlib import Path

from app.core.enums import OutputFormat
from app.tts.engine import SynthesisRequest, SynthesisResult
from app.tts.runtime import SynthesisCache


def _request(output_path: Path) -> SynthesisRequest:
    return SynthesisRequest(
        text="Xin chào",
        output_path=output_path,
        sample_rate=24000,
        speed=1.0,
        volume=1.0,
        voice_id="default",
        language="vi",
        output_format=OutputFormat.WAV,
    )


def test_synthesis_cache_round_trip(tmp_path: Path) -> None:
    cache = SynthesisCache(tmp_path / "cache")
    source = tmp_path / "source.wav"
    with wave.open(str(source), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(24000)
        wav_file.writeframes(b"\x00\x00" * 100)
    request = _request(tmp_path / "destination.wav")
    key = cache.key_for(request, provider="development")
    cache.store(
        key,
        SynthesisResult(
            output_path=source,
            duration_seconds=1.0,
            sample_rate=24000,
            output_format=OutputFormat.WAV,
        ),
    )
    restored = cache.restore(key, request.output_path)
    assert restored is not None
    assert restored.output_path.is_file()
    assert restored.duration_seconds == 1.0
    assert cache.stats().hits == 1
