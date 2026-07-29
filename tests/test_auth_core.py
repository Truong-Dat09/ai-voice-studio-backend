from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    password_hash_needs_rehash,
    verify_password,
)
from app.core.exceptions import AuthenticationException


def test_password_hash_and_verify() -> None:
    password = "StrongPassword123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash) is True
    assert verify_password("WrongPassword123!", password_hash) is False


def test_valid_password_hash_does_not_need_rehash() -> None:
    password_hash = hash_password("StrongPassword123!")

    assert password_hash_needs_rehash(password_hash) is False


def test_access_token_round_trip() -> None:
    user_id = uuid4()
    token = create_access_token(user_id)

    assert decode_access_token(token) == user_id


def test_invalid_access_token_is_rejected() -> None:
    with pytest.raises(AuthenticationException):
        decode_access_token("not-a-valid-token")
