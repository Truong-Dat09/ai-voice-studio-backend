from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ProcessingOptions:
    language: str = "vi"
    max_chunk_chars: int = 500
    min_chunk_chars: int = 120
    expand_numbers: bool = True
    expand_dates: bool = True
    expand_times: bool = True
    expand_units: bool = True
    expand_abbreviations: bool = True

    def __post_init__(self) -> None:
        if self.max_chunk_chars < 50:
            raise ValueError("max_chunk_chars phải từ 50 trở lên")
        if self.min_chunk_chars < 1:
            raise ValueError("min_chunk_chars phải lớn hơn 0")
        if self.min_chunk_chars > self.max_chunk_chars:
            raise ValueError("min_chunk_chars không được lớn hơn max_chunk_chars")


@dataclass(frozen=True, slots=True)
class SentenceUnit:
    text: str
    pause_after_ms: int
    character_count: int


@dataclass(frozen=True, slots=True)
class TextChunk:
    index: int
    text: str
    character_count: int
    sentence_count: int
    estimated_pause_ms: int


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    original_text: str
    normalized_text: str
    chunks: tuple[TextChunk, ...]
    original_character_count: int
    normalized_character_count: int
    sentence_count: int
    replacements: dict[str, int] = field(default_factory=dict)
