from __future__ import annotations

import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.core.config import settings
from app.core.enums import TTSStage
from app.models.job import Job
from app.models.voice_studio import JobVoiceConfiguration
from app.storage import StoragePaths
from app.text_processing import TextProcessor
from app.tts.context import TTSContext
from app.tts.pipeline import TTSPipeline, TTSPipelineCancelledError
from app.tts.registry import EngineRegistry
from app.tts.runtime import EngineOrchestrator
from app.tts.tuning import VoiceTuning
from app.tts.voices import VoiceCatalog

ProgressCallback = Callable[[TTSStage, int], Awaitable[None]]
CancellationCallback = Callable[[], Awaitable[bool]]


class JobCancelledError(Exception):
    """Raised when a queued job is cancelled during processing."""


class JobProcessor:
    def __init__(
        self,
        *,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
        storage: StoragePaths | None = None,
        text_processor: TextProcessor | None = None,
        orchestrator: EngineOrchestrator | None = None,
    ) -> None:
        self._storage = storage or StoragePaths(Path(settings.storage_root))
        self._storage.ensure()
        self._pipeline = TTSPipeline(
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
            chunk_size=settings.tts_chunk_size,
            text_processor=text_processor,
            orchestrator=orchestrator,
        )

    async def process(
        self,
        *,
        job: Job,
        update_progress: ProgressCallback,
        is_cancelled: CancellationCallback,
        voice_configuration: JobVoiceConfiguration | None = None,
    ) -> tuple[str, float]:
        context = TTSContext(
            job_id=job.id,
            text=job.text,
            voice=job.voice,
            language=job.language,
            engine=job.engine,
            output_format=job.output_format,
            speed=job.speed,
            volume=job.volume,
            sample_rate=job.sample_rate,
            workspace=self._storage.job_workspace(job.id),
        )
        tuning = None
        pronunciation_rules: list[dict[str, object]] = []
        if voice_configuration is not None:
            tuning = VoiceTuning(
                speaking_style=voice_configuration.speaking_style,
                emotion=voice_configuration.emotion,
                pitch=voice_configuration.pitch,
                stability=voice_configuration.stability,
                similarity_boost=voice_configuration.similarity_boost,
                style_intensity=voice_configuration.style_intensity,
                use_speaker_boost=voice_configuration.use_speaker_boost,
                pause_short_ms=voice_configuration.pause_short_ms,
                pause_sentence_ms=voice_configuration.pause_sentence_ms,
                pause_long_ms=voice_configuration.pause_long_ms,
            )
            pronunciation_rules = voice_configuration.pronunciation_rules
        try:
            result = await self._pipeline.run(
                context,
                update_progress=update_progress,
                is_cancelled=is_cancelled,
                tuning=tuning,
                pronunciation_rules=pronunciation_rules,
            )
        except TTSPipelineCancelledError as exception:
            raise JobCancelledError from exception

        output_path = self._storage.output_file(job.id, job.output_format.value)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(result.output_path, output_path)
        return str(output_path), result.duration_seconds
