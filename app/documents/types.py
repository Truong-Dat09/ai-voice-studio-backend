from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ParsedChapter:
    index: int
    title: str
    content: str
    start_offset: int
    end_offset: int
    word_count: int
    character_count: int


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    title: str
    content: str
    format: str
    media_type: str
    metadata: dict[str, Any] = field(default_factory=dict)
    chapters: tuple[ParsedChapter, ...] = ()

    @property
    def character_count(self) -> int:
        return len(self.content)

    @property
    def word_count(self) -> int:
        return len(self.content.split())

    @property
    def paragraph_count(self) -> int:
        return sum(1 for part in self.content.split("\n\n") if part.strip())
