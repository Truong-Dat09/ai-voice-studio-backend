from __future__ import annotations

import re

from app.text_processing.numbers_vi import decimal_to_vietnamese

_UNIT_NAMES: dict[str, str] = {
    "%": "phần trăm",
    "kg": "ki lô gam",
    "g": "gam",
    "km": "ki lô mét",
    "m": "mét",
    "cm": "xen ti mét",
    "mm": "mi li mét",
    "l": "lít",
    "ml": "mi li lít",
    "hz": "héc",
    "khz": "ki lô héc",
    "mhz": "mê ga héc",
    "gb": "ghi ga bai",
    "mb": "mê ga bai",
    "kb": "ki lô bai",
    "°c": "độ C",
}
_UNIT_PATTERN = re.compile(
    r"(?<!\w)([-+]?\d+(?:[.,]\d+)?)\s*(%|kg|khz|mhz|km|cm|mm|ml|hz|gb|mb|kb|°c|g|m|l)(?!\w)",
    re.IGNORECASE,
)


class VietnameseUnitExpander:
    def expand(self, text: str) -> tuple[str, int]:
        count = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal count
            count += 1
            value = decimal_to_vietnamese(match.group(1))
            unit = _UNIT_NAMES[match.group(2).casefold()]
            return f"{value} {unit}"

        return _UNIT_PATTERN.sub(replace, text), count
