from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TextLimitPolicy:
    default_max_characters: int = 50_000
    hard_max_characters: int = 500_000

    def validate(self, text: str, *, requested_limit: int | None = None) -> int:
        active_limit = requested_limit or self.default_max_characters
        if active_limit < 1 or active_limit > self.hard_max_characters:
            raise ValueError(f"Giới hạn ký tự phải từ 1 đến {self.hard_max_characters:,}")
        count = len(text)
        if count > active_limit:
            raise ValueError(f"Nội dung có {count:,} ký tự, vượt giới hạn {active_limit:,} ký tự")
        return count

    def estimate_chunks(self, character_count: int, chunk_size: int) -> int:
        if character_count < 0:
            raise ValueError("Số ký tự không được âm")
        if chunk_size < 1:
            raise ValueError("Chunk size phải lớn hơn 0")
        return max(1, (character_count + chunk_size - 1) // chunk_size)
