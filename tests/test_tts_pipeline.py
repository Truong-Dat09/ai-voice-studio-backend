from __future__ import annotations

import wave
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.enums import OutputFormat, TTSStage, VoiceProvider
from app.tts.context import TTSContext
from app.tts.pipeline import TTSPipeline, TTSPipelineCancelledError
from app.tts.registry import create_default_engine_registry
from app.tts.voices import create_default_voice_catalog


@pytest.mark.asyncio
async def test_pipeline_creates_valid_wav(tmp_path: Path) -> None:
    stages: list[tuple[TTSStage, int]] = []
    context = TTSContext(
        job_id=uuid4(),
        text="Xin chào. Đây là bài kiểm tra pipeline tiếng Việt.",
        voice="default",
        language="vi",
        engine=VoiceProvider.DEVELOPMENT,
        output_format=OutputFormat.WAV,
        speed=1.0,
        volume=1.0,
        sample_rate=24000,
        workspace=tmp_path / "job",
    )

    async def update_progress(stage: TTSStage, progress: int) -> None:
        stages.append((stage, progress))

    async def is_cancelled() -> bool:
        return False

    result = await TTSPipeline(
        engine_registry=create_default_engine_registry(),
        voice_catalog=create_default_voice_catalog(),
        chunk_size=100,
    ).run(
        context,
        update_progress=update_progress,
        is_cancelled=is_cancelled,
    )

    assert result.output_path.exists()
    assert result.duration_seconds > 0
    assert result.chunk_count >= 1
    assert stages[0] == (TTSStage.PREPARING, 5)
    assert stages[-1] == (TTSStage.SAVING, 96)
    with wave.open(str(result.output_path), "rb") as wav_file:
        assert wav_file.getframerate() == 24000
        assert wav_file.getnchannels() == 1


@pytest.mark.asyncio
async def test_pipeline_honors_cancellation(tmp_path: Path) -> None:
    context = TTSContext(
        job_id=uuid4(),
        text="Nội dung bị hủy.",
        voice="default",
        language="vi",
        engine=VoiceProvider.DEVELOPMENT,
        output_format=OutputFormat.WAV,
        speed=1.0,
        volume=1.0,
        sample_rate=24000,
        workspace=tmp_path,
    )

    async def update_progress(stage: TTSStage, progress: int) -> None:
        del stage, progress

    async def is_cancelled() -> bool:
        return True

    with pytest.raises(TTSPipelineCancelledError):
        await TTSPipeline(
            engine_registry=create_default_engine_registry(),
            voice_catalog=create_default_voice_catalog(),
        ).run(
            context,
            update_progress=update_progress,
            is_cancelled=is_cancelled,
        )
