from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from app.core.constants import (
    MAX_EMAIL_LENGTH,
    MAX_USERNAME_LENGTH,
    MIN_USERNAME_LENGTH,
)
from app.core.exceptions import ValidationException

_EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)

_USERNAME_PATTERN = re.compile(r"^[a-z0-9._-]+$")

_INVALID_FILENAME_CHARACTERS_PATTERN = re.compile(r'[<>:"/\\|?*\x00-\x1F]')

_MULTIPLE_WHITESPACE_PATTERN = re.compile(r"\s+")


def normalize_email(value: str) -> str:
    normalized_value = value.strip().lower()

    if not normalized_value:
        raise ValidationException(message="Email không được để trống")

    if len(normalized_value) > MAX_EMAIL_LENGTH:
        raise ValidationException(message="Email vượt quá độ dài cho phép")

    if not _EMAIL_PATTERN.fullmatch(normalized_value):
        raise ValidationException(message="Email không đúng định dạng")

    return normalized_value


def normalize_username(value: str) -> str:
    normalized_value = value.strip().lower()

    if not (MIN_USERNAME_LENGTH <= len(normalized_value) <= MAX_USERNAME_LENGTH):
        raise ValidationException(
            message=(f"Tên đăng nhập phải từ {MIN_USERNAME_LENGTH} đến {MAX_USERNAME_LENGTH} ký tự")
        )

    if not _USERNAME_PATTERN.fullmatch(normalized_value):
        raise ValidationException(
            message=(
                "Tên đăng nhập chỉ được chứa chữ thường, số, dấu chấm, gạch ngang và gạch dưới"
            )
        )

    return normalized_value


def normalize_text(value: str) -> str:
    normalized_value = unicodedata.normalize(
        "NFC",
        value,
    ).strip()

    return normalized_value


def normalize_single_line_text(value: str) -> str:
    normalized_value = normalize_text(value)

    return _MULTIPLE_WHITESPACE_PATTERN.sub(
        " ",
        normalized_value,
    )


def validate_non_empty_text(
    value: str,
    *,
    field_name: str = "text",
) -> str:
    normalized_value = normalize_text(value)

    if not normalized_value:
        raise ValidationException(
            message=f"{field_name} không được để trống",
            details={
                "field": field_name,
            },
        )

    return normalized_value


def sanitize_filename(
    filename: str,
    *,
    default_name: str = "audio",
) -> str:
    original_path = Path(filename)
    suffix = original_path.suffix.lower()

    sanitized_stem = _INVALID_FILENAME_CHARACTERS_PATTERN.sub(
        "_",
        original_path.stem,
    )

    sanitized_stem = normalize_single_line_text(sanitized_stem).strip(" ._")

    if not sanitized_stem:
        sanitized_stem = default_name

    return f"{sanitized_stem}{suffix}"
