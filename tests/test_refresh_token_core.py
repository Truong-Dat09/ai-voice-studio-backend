from __future__ import annotations

from app.core.refresh_tokens import (
    generate_refresh_token,
    get_refresh_token_expiration,
    get_refresh_token_hash,
)
from app.core.timezone import utc_now


def test_generate_refresh_token_is_random_and_long() -> None:
    first_token = generate_refresh_token()
    second_token = generate_refresh_token()

    assert first_token != second_token
    assert len(first_token) >= 64
    assert len(second_token) >= 64


def test_refresh_token_hash_is_stable() -> None:
    token = generate_refresh_token()

    assert get_refresh_token_hash(token) == get_refresh_token_hash(token)
    assert get_refresh_token_hash(token) != token


def test_refresh_token_expiration_is_in_future() -> None:
    assert get_refresh_token_expiration() > utc_now()
