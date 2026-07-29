from __future__ import annotations

import re
from collections.abc import Mapping

_DEFAULT_VIETNAMESE_ABBREVIATIONS: dict[str, str] = {
    "TP.HCM": "Thành phố Hồ Chí Minh",
    "TP HCM": "Thành phố Hồ Chí Minh",
    "TP. HCM": "Thành phố Hồ Chí Minh",
    "HN": "Hà Nội",
    "Q.": "quận",
    "P.": "phường",
    "ĐC": "địa chỉ",
    "SĐT": "số điện thoại",
    "TS.": "tiến sĩ",
    "ThS.": "thạc sĩ",
    "GS.": "giáo sư",
    "PGS.": "phó giáo sư",
}


class AbbreviationExpander:
    def __init__(self, replacements: Mapping[str, str] | None = None) -> None:
        source = replacements or _DEFAULT_VIETNAMESE_ABBREVIATIONS
        self._replacements = dict(source)
        ordered = sorted(self._replacements, key=len, reverse=True)
        self._pattern = re.compile(
            "|".join(re.escape(item) for item in ordered),
            flags=re.IGNORECASE,
        )

    def expand(self, text: str) -> tuple[str, int]:
        count = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal count
            count += 1
            matched = match.group(0)
            for abbreviation, expanded in self._replacements.items():
                if abbreviation.casefold() == matched.casefold():
                    return expanded
            return matched

        return self._pattern.sub(replace, text), count
