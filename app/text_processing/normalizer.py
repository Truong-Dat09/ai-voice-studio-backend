from __future__ import annotations

import re
import unicodedata

from app.text_processing.abbreviations import AbbreviationExpander
from app.text_processing.datetime_vi import VietnameseDateTimeExpander
from app.text_processing.numbers_vi import VietnameseNumberExpander
from app.text_processing.types import ProcessingOptions
from app.text_processing.units_vi import VietnameseUnitExpander

_MARKDOWN_MARKERS_RE = re.compile(r"(?:^|\n)\s{0,3}(?:#{1,6}\s*|[-*+]\s+|>\s*)")
_INLINE_MARKDOWN_RE = re.compile(r"(?:\*\*|__|~~|`)")
_HORIZONTAL_SPACE_RE = re.compile(r"[ \t\f\v]+")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")


class TextNormalizer:
    def __init__(self) -> None:
        self._abbreviations = AbbreviationExpander()
        self._date_time = VietnameseDateTimeExpander()
        self._units = VietnameseUnitExpander()
        self._numbers = VietnameseNumberExpander()

    def normalize(
        self,
        text: str,
        *,
        options: ProcessingOptions,
    ) -> tuple[str, dict[str, int]]:
        normalized = unicodedata.normalize("NFC", text)
        normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
        normalized = _MARKDOWN_MARKERS_RE.sub("\n", normalized)
        normalized = _INLINE_MARKDOWN_RE.sub("", normalized)
        replacements: dict[str, int] = {}

        if options.language.startswith("vi"):
            if options.expand_abbreviations:
                normalized, replacements["abbreviations"] = self._abbreviations.expand(normalized)
            if options.expand_dates:
                normalized, replacements["dates"] = self._date_time.expand_dates(normalized)
            if options.expand_times:
                normalized, replacements["times"] = self._date_time.expand_times(normalized)
            if options.expand_units:
                normalized, replacements["units"] = self._units.expand(normalized)
            if options.expand_numbers:
                normalized, replacements["numbers"] = self._numbers.expand(normalized)

        lines = [_HORIZONTAL_SPACE_RE.sub(" ", line).strip() for line in normalized.split("\n")]
        normalized = "\n".join(lines)
        normalized = _EXCESS_NEWLINES_RE.sub("\n\n", normalized).strip()
        return normalized, replacements
