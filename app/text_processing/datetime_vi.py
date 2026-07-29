from __future__ import annotations

import re
from datetime import date

from app.text_processing.numbers_vi import integer_to_vietnamese

_DATE_PATTERN = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")
_TIME_PATTERN = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:h]([0-5]\d)(?!\d)", re.IGNORECASE)


class VietnameseDateTimeExpander:
    def expand_dates(self, text: str) -> tuple[str, int]:
        count = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal count
            day, month, year = (int(part) for part in match.groups())
            try:
                date(year, month, day)
            except ValueError:
                return match.group(0)
            count += 1
            return (
                f"ngày {integer_to_vietnamese(day)} "
                f"tháng {integer_to_vietnamese(month)} "
                f"năm {integer_to_vietnamese(year)}"
            )

        return _DATE_PATTERN.sub(replace, text), count

    def expand_times(self, text: str) -> tuple[str, int]:
        count = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal count
            hour = int(match.group(1))
            minute = int(match.group(2))
            count += 1
            if minute == 0:
                return f"{integer_to_vietnamese(hour)} giờ"
            return f"{integer_to_vietnamese(hour)} giờ {integer_to_vietnamese(minute)} phút"

        return _TIME_PATTERN.sub(replace, text), count
