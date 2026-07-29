from __future__ import annotations

import hashlib
import hmac
import secrets
import string

from app.core.constants import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
)
from app.core.exceptions import ValidationException

_UPPERCASE_CHARACTERS = frozenset(string.ascii_uppercase)
_LOWERCASE_CHARACTERS = frozenset(string.ascii_lowercase)
_DIGIT_CHARACTERS = frozenset(string.digits)
_SPECIAL_CHARACTERS = frozenset("!@#$%^&*()-_=+[]{};:,.?/")


def generate_secure_token(length: int = 48) -> str:
    if length < 16:
        raise ValueError("Token length must be at least 16 bytes")

    return secrets.token_urlsafe(length)


def generate_secret_key(length: int = 64) -> str:
    if length < 32:
        raise ValueError("Secret key length must be at least 32 bytes")

    alphabet = string.ascii_letters + string.digits + "-_"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def hash_token(token: str) -> str:
    if not token:
        raise ValueError("Token cannot be empty")

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_compare(
    first_value: str,
    second_value: str,
) -> bool:
    return hmac.compare_digest(
        first_value.encode("utf-8"),
        second_value.encode("utf-8"),
    )


def validate_password_strength(password: str) -> None:
    errors: list[str] = []

    if len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f"Mật khẩu phải có ít nhất {MIN_PASSWORD_LENGTH} ký tự")

    if len(password) > MAX_PASSWORD_LENGTH:
        errors.append(f"Mật khẩu không được vượt quá {MAX_PASSWORD_LENGTH} ký tự")

    password_characters = set(password)

    if not password_characters.intersection(_UPPERCASE_CHARACTERS):
        errors.append("Mật khẩu phải có ít nhất một chữ cái viết hoa")

    if not password_characters.intersection(_LOWERCASE_CHARACTERS):
        errors.append("Mật khẩu phải có ít nhất một chữ cái viết thường")

    if not password_characters.intersection(_DIGIT_CHARACTERS):
        errors.append("Mật khẩu phải có ít nhất một chữ số")

    if not password_characters.intersection(_SPECIAL_CHARACTERS):
        errors.append("Mật khẩu phải có ít nhất một ký tự đặc biệt")

    if errors:
        raise ValidationException(
            message="Mật khẩu chưa đạt yêu cầu bảo mật",
            details={
                "password": errors,
            },
        )
