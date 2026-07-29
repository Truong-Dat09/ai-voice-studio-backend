from __future__ import annotations

import re

_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
_SCALE_NAMES = ("", "nghìn", "triệu", "tỷ", "nghìn tỷ", "triệu tỷ")
_NUMBER_PATTERN = re.compile(r"(?<![\w/])[-+]?\d{1,18}(?:[.,]\d+)?(?![\w/])")


def _read_triplet(value: int, *, full: bool) -> str:
    hundreds = value // 100
    tens = (value % 100) // 10
    units = value % 10
    words: list[str] = []

    if hundreds > 0 or full:
        words.extend((_DIGITS[hundreds], "trăm"))

    if tens > 1:
        words.extend((_DIGITS[tens], "mươi"))
        if units == 1:
            words.append("mốt")
        elif units == 4:
            words.append("tư")
        elif units == 5:
            words.append("lăm")
        elif units > 0:
            words.append(_DIGITS[units])
    elif tens == 1:
        words.append("mười")
        if units == 5:
            words.append("lăm")
        elif units > 0:
            words.append(_DIGITS[units])
    elif units > 0:
        if hundreds > 0 or full:
            words.append("lẻ")
        words.append(_DIGITS[units])

    return " ".join(words)


def integer_to_vietnamese(value: int) -> str:
    if value == 0:
        return _DIGITS[0]
    if value < 0:
        return f"âm {integer_to_vietnamese(abs(value))}"

    groups: list[int] = []
    remaining = value
    while remaining:
        groups.append(remaining % 1000)
        remaining //= 1000

    if len(groups) > len(_SCALE_NAMES):
        return " ".join(_DIGITS[int(digit)] for digit in str(value))

    words: list[str] = []
    highest = len(groups) - 1
    for index in range(highest, -1, -1):
        group = groups[index]
        if group == 0:
            continue
        full = index < highest and group < 100
        triplet = _read_triplet(group, full=full)
        if triplet:
            words.append(triplet)
        if _SCALE_NAMES[index]:
            words.append(_SCALE_NAMES[index])
    return " ".join(words)


def decimal_to_vietnamese(value: str) -> str:
    normalized = value.replace(",", ".")
    sign = ""
    if normalized.startswith(("+", "-")):
        sign = "âm " if normalized[0] == "-" else "dương "
        normalized = normalized[1:]

    if "." not in normalized:
        return f"{sign}{integer_to_vietnamese(int(normalized))}".strip()

    integer_part, decimal_part = normalized.split(".", maxsplit=1)
    decimal_words = " ".join(_DIGITS[int(digit)] for digit in decimal_part)
    return f"{sign}{integer_to_vietnamese(int(integer_part))} phẩy {decimal_words}".strip()


class VietnameseNumberExpander:
    def expand(self, text: str) -> tuple[str, int]:
        count = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal count
            count += 1
            return decimal_to_vietnamese(match.group(0))

        return _NUMBER_PATTERN.sub(replace, text), count
