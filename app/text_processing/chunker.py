from __future__ import annotations

from app.text_processing.types import SentenceUnit, TextChunk


class SmartChunker:
    def chunk(
        self,
        sentences: list[SentenceUnit],
        *,
        max_chars: int,
        min_chars: int,
    ) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        current: list[SentenceUnit] = []
        current_length = 0

        def flush() -> None:
            nonlocal current, current_length
            if not current:
                return
            text = " ".join(item.text for item in current)
            chunks.append(
                TextChunk(
                    index=len(chunks),
                    text=text,
                    character_count=len(text),
                    sentence_count=len(current),
                    estimated_pause_ms=sum(item.pause_after_ms for item in current),
                )
            )
            current = []
            current_length = 0

        for sentence in sentences:
            if sentence.character_count > max_chars:
                flush()
                for piece in self._split_long_sentence(sentence.text, max_chars=max_chars):
                    chunks.append(
                        TextChunk(
                            index=len(chunks),
                            text=piece,
                            character_count=len(piece),
                            sentence_count=1,
                            estimated_pause_ms=sentence.pause_after_ms,
                        )
                    )
                continue

            candidate_length = current_length + sentence.character_count + (1 if current else 0)
            if current and candidate_length > max_chars:
                flush()
            current.append(sentence)
            current_length += sentence.character_count + (1 if current_length else 0)

        flush()
        return self._rebalance_small_tail(chunks, min_chars=min_chars, max_chars=max_chars)

    @staticmethod
    def _split_long_sentence(text: str, *, max_chars: int) -> list[str]:
        words = text.split()
        pieces: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and len(candidate) > max_chars:
                pieces.append(current)
                current = word
            else:
                current = candidate
        if current:
            pieces.append(current)
        return pieces

    @staticmethod
    def _rebalance_small_tail(
        chunks: list[TextChunk],
        *,
        min_chars: int,
        max_chars: int,
    ) -> list[TextChunk]:
        if len(chunks) < 2 or chunks[-1].character_count >= min_chars:
            return chunks
        previous = chunks[-2]
        tail = chunks[-1]
        merged_text = f"{previous.text} {tail.text}"
        if len(merged_text) > max_chars:
            return chunks
        merged = TextChunk(
            index=previous.index,
            text=merged_text,
            character_count=len(merged_text),
            sentence_count=previous.sentence_count + tail.sentence_count,
            estimated_pause_ms=previous.estimated_pause_ms + tail.estimated_pause_ms,
        )
        return [*chunks[:-2], merged]
