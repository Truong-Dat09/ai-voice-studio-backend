from __future__ import annotations

from app.schemas.text_processing import (
    TextChunkPreview,
    TextProcessingPreviewRequest,
    TextProcessingPreviewResponse,
)
from app.text_processing import ProcessingOptions, TextProcessor


class TextProcessingService:
    def __init__(self, processor: TextProcessor) -> None:
        self._processor = processor

    def preview(
        self,
        payload: TextProcessingPreviewRequest,
    ) -> TextProcessingPreviewResponse:
        result = self._processor.process(
            payload.text,
            options=ProcessingOptions(
                language=payload.language,
                max_chunk_chars=payload.max_chunk_chars,
                min_chunk_chars=payload.min_chunk_chars,
                expand_numbers=payload.expand_numbers,
                expand_dates=payload.expand_dates,
                expand_times=payload.expand_times,
                expand_units=payload.expand_units,
                expand_abbreviations=payload.expand_abbreviations,
            ),
        )
        return TextProcessingPreviewResponse(
            normalized_text=result.normalized_text,
            chunks=[
                TextChunkPreview(
                    index=chunk.index,
                    text=chunk.text,
                    character_count=chunk.character_count,
                    sentence_count=chunk.sentence_count,
                    estimated_pause_ms=chunk.estimated_pause_ms,
                )
                for chunk in result.chunks
            ],
            original_character_count=result.original_character_count,
            normalized_character_count=result.normalized_character_count,
            sentence_count=result.sentence_count,
            replacements=result.replacements,
        )
