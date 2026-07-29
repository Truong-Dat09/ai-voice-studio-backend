from __future__ import annotations

from datetime import timedelta
from typing import Any, Final, cast
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings
from app.core.constants import ACCESS_TOKEN_TYPE
from app.core.exceptions import AuthenticationException
from app.core.timezone import utc_now

JWT_ALGORITHM: Final[str] = "HS256"
JWT_ISSUER: Final[str] = "ai-voice-studio"

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_hash_needs_rehash(password_hash: str) -> bool:
    try:
        return _password_hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def create_access_token(user_id: UUID) -> str:
    issued_at = utc_now()
    expires_at = issued_at + timedelta(
        minutes=settings.access_token_expire_minutes,
    )

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": ACCESS_TOKEN_TYPE,
        "iat": issued_at,
        "exp": expires_at,
        "iss": JWT_ISSUER,
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> UUID:
    try:
        raw_payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            options={
                "require": ["sub", "type", "iat", "exp", "iss", "jti"],
            },
        )
    except jwt.PyJWTError as exception:
        raise AuthenticationException(
            message="Phiên đăng nhập không hợp lệ hoặc đã hết hạn",
        ) from exception

    payload = cast(dict[str, Any], raw_payload)

    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise AuthenticationException(
            message="Loại token không hợp lệ",
        )

    subject = payload.get("sub")

    if not isinstance(subject, str):
        raise AuthenticationException(
            message="Token không chứa thông tin người dùng hợp lệ",
        )

    try:
        return UUID(subject)
    except ValueError as exception:
        raise AuthenticationException(
            message="Định danh người dùng trong token không hợp lệ",
        ) from exception
