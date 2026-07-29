from __future__ import annotations

import asyncio
import wave
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.core.enums import OutputFormat, PronunciationMatchType, TTSStage
from app.text_processing import ProcessingOptions, TextProcessor, create_default_text_processor
from app.text_processing.pronunciation import PronunciationEngine, PronunciationRuleSpec
from app.tts.context import TTSContext
from app.tts.engine import SynthesisRequest
from app.tts.registry import EngineRegistry
from app.tts.result import TTSResult
from app.tts.runtime import EngineOrchestrator
from app.tts.tuning import VoiceTuning
from app.tts.voices import VoiceCatalog

ProgressCallback = Callable[[TTSStage, int], Awaitable[None]]
CancellationCallback = Callable[[], Awaitable[bool]]


class TTSPipelineCancelledError(Exception):
    """Raised when the caller requests cancellation."""


class TTSPipeline:
    def __init__(
        self,
        *,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
        chunk_size: int = 500,
        text_processor: TextProcessor | None = None,
        orchestrator: EngineOrchestrator | None = None,
    ) -> None:
        self._chunk_size = chunk_size
        self._engine_registry = engine_registry
        self._voice_catalog = voice_catalog
        self._text_processor = text_processor or create_default_text_processor()
        self._orchestrator = orchestrator

    async def run(
        self,
        context: TTSContext,
        *,
        update_progress: ProgressCallback,
        is_cancelled: CancellationCallback,
        tuning: VoiceTuning | None = None,
        pronunciation_rules: list[dict[str, object]] | None = None,
    ) -> TTSResult:
        await self._checkpoint(is_cancelled)
        await update_progress(TTSStage.PREPARING, 5)
        context.workspace.mkdir(parents=True, exist_ok=True)

        voice = self._voice_catalog.resolve(
            voice_id=context.voice,
            provider=context.engine,
            language=context.language,
        )
        engine = self._engine_registry.get(context.engine)

        await self._checkpoint(is_cancelled)
        await update_progress(TTSStage.PREPROCESSING, 12)
        source_text = context.text
        if pronunciation_rules:
            rule_specs = [
                PronunciationRuleSpec(
                    source=str(item["source"]),
                    replacement=str(item["replacement"]),
                    match_type=PronunciationMatchType(str(item["match_type"])),
                    case_sensitive=bool(item.get("case_sensitive", False)),
                    priority=int(str(item.get("priority", 100))),
                )
                for item in pronunciation_rules
            ]
            source_text = PronunciationEngine().apply(source_text, rule_specs).text
        processed = self._text_processor.process(
            source_text,
            options=ProcessingOptions(
                language=context.language,
                max_chunk_chars=self._chunk_size,
                min_chunk_chars=min(120, self._chunk_size),
            ),
        )
        context.normalized_text = processed.normalized_text

        await self._checkpoint(is_cancelled)
        await update_progress(TTSStage.CHUNKING, 20)
        context.chunks = [chunk.text for chunk in processed.chunks]

        active_tuning = tuning or VoiceTuning()
        chunk_paths: list[Path] = []
        total_duration = 0.0
        for index, chunk in enumerate(context.chunks):
            await self._checkpoint(is_cancelled)
            progress = 25 + int(((index + 1) / len(context.chunks)) * 55)
            await update_progress(TTSStage.SYNTHESIZING, progress)
            chunk_path = context.workspace / f"chunk-{index + 1:04d}.wav"
            request = SynthesisRequest(
                text=chunk,
                output_path=chunk_path,
                sample_rate=context.sample_rate,
                speed=context.speed,
                volume=context.volume,
                voice_id=voice.id,
                language=context.language,
                output_format=context.output_format,
                pitch=active_tuning.pitch,
                stability=active_tuning.stability,
                similarity_boost=active_tuning.similarity_boost,
                style_intensity=active_tuning.style_intensity,
                use_speaker_boost=active_tuning.use_speaker_boost,
                speaking_style=active_tuning.speaking_style,
                emotion=active_tuning.emotion,
            )
            if self._orchestrator is None:
                result = await engine.synthesize(request)
            else:
                result = await self._orchestrator.synthesize(context.engine, request)
            chunk_paths.append(result.output_path)
            total_duration += result.duration_seconds

        await self._checkpoint(is_cancelled)
        await update_progress(TTSStage.POSTPROCESSING, 88)
        output_path = context.workspace / f"result.{context.output_format.value}"
        if context.output_format is OutputFormat.WAV:
            self._merge_wav_files(chunk_paths, output_path, context.sample_rate)
        else:
            raise ValueError(f"Pipeline hiện chưa có bộ ghép cho {context.output_format.value}")

        await update_progress(TTSStage.SAVING, 96)
        await asyncio.sleep(0)
        return TTSResult(
            output_path=output_path,
            duration_seconds=total_duration,
            chunk_count=len(context.chunks),
        )

    @staticmethod
    async def _checkpoint(is_cancelled: CancellationCallback) -> None:
        if await is_cancelled():
            raise TTSPipelineCancelledError

    @staticmethod
    def _merge_wav_files(paths: list[Path], output_path: Path, sample_rate: int) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            for path in paths:
                with wave.open(str(path), "rb") as source:
                    if (
                        source.getnchannels() != 1
                        or source.getsampwidth() != 2
                        or source.getframerate() != sample_rate
                    ):
                        raise ValueError("Định dạng WAV của chunk không đồng nhất")
                    output.writeframes(source.readframes(source.getnframes()))
