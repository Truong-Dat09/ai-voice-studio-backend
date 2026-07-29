from __future__ import annotations

import re

from app.text_processing.types import SentenceUnit

_BOUNDARY_RE = re.compile(r"(?<=[.!?…])(?:[\"')\]]*)\s+(?=[\"'(\[]*[A-ZÀ-Ỹ0-9])")
_PARAGRAPH_RE = re.compile(r"\n{2,}")


def pause_for_sentence(text: str) -> int:
    stripped = text.rstrip()
    if stripped.endswith("…"):
        return 700
    if stripped.endswith(("!", "?")):
        return 520
    if stripped.endswith("."):
        return 420
    if stripped.endswith((";", ":")):
        return 300
    if stripped.endswith(","):
        return 180
    return 240


class SentenceSplitter:
    def split(self, text: str) -> list[SentenceUnit]:
        units: list[SentenceUnit] = []
        for paragraph in _PARAGRAPH_RE.split(text):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            parts = _BOUNDARY_RE.split(paragraph)
            for part in parts:
                sentence = part.strip()
                if sentence:
                    units.append(
                        SentenceUnit(
                            text=sentence,
                            pause_after_ms=pause_for_sentence(sentence),
                            character_count=len(sentence),
                        )
                    )
        return units
