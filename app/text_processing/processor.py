from __future__ import annotations

from app.text_processing.chunker import SmartChunker
from app.text_processing.normalizer import TextNormalizer
from app.text_processing.sentences import SentenceSplitter
from app.text_processing.types import ProcessingOptions, ProcessingResult


class TextProcessor:
    def __init__(
        self,
        *,
        normalizer: TextNormalizer,
        sentence_splitter: SentenceSplitter,
        chunker: SmartChunker,
    ) -> None:
        self._normalizer = normalizer
        self._sentence_splitter = sentence_splitter
        self._chunker = chunker

    def process(
        self,
        text: str,
        *,
        options: ProcessingOptions | None = None,
    ) -> ProcessingResult:
        resolved_options = options or ProcessingOptions()
        normalized, replacements = self._normalizer.normalize(
            text,
            options=resolved_options,
        )
        if not normalized:
            raise ValueError("Nội dung không còn ký tự có thể đọc sau khi chuẩn hóa")
        sentences = self._sentence_splitter.split(normalized)
        if not sentences:
            raise ValueError("Không thể tách nội dung thành câu")
        chunks = self._chunker.chunk(
            sentences,
            max_chars=resolved_options.max_chunk_chars,
            min_chars=resolved_options.min_chunk_chars,
        )
        return ProcessingResult(
            original_text=text,
            normalized_text=normalized,
            chunks=tuple(chunks),
            original_character_count=len(text),
            normalized_character_count=len(normalized),
            sentence_count=len(sentences),
            replacements=replacements,
        )


def create_default_text_processor() -> TextProcessor:
    return TextProcessor(
        normalizer=TextNormalizer(),
        sentence_splitter=SentenceSplitter(),
        chunker=SmartChunker(),
    )
