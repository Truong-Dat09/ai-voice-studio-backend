from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
)


def test_register_request_normalizes_identity_fields() -> None:
    payload = RegisterRequest(
        username="  Test.User  ",
        email="  TEST@EXAMPLE.COM  ",
        password="StrongPassword123!",
        display_name="Test User",
    )

    assert payload.username == "test.user"
    assert payload.email == "test@example.com"


def test_login_request_normalizes_email() -> None:
    payload = LoginRequest(
        email="  TEST@EXAMPLE.COM ",
        password="StrongPassword123!",
    )

    assert payload.email == "test@example.com"


@pytest.mark.parametrize(
    "schema_type",
    [RefreshTokenRequest, LogoutRequest],
)
def test_refresh_token_payload_rejects_short_tokens(
    schema_type: type[RefreshTokenRequest] | type[LogoutRequest],
) -> None:
    with pytest.raises(ValidationError):
        schema_type(refresh_token="too-short")
