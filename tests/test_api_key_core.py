from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.schemas.api_key import APIKeyCreateRequest
from app.services.api_key_service import APIKeyService


def test_api_key_hash_is_deterministic() -> None:
    assert APIKeyService.hash_key("avs_secret") == APIKeyService.hash_key("avs_secret")
    assert len(APIKeyService.hash_key("avs_secret")) == 64


def test_api_key_scopes_are_normalized() -> None:
    payload = APIKeyCreateRequest(
        name="Electron",
        scopes=["jobs:write", "jobs:read", "jobs:write"],
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    assert payload.scopes == ["jobs:read", "jobs:write"]


def test_api_key_rejects_unknown_scope() -> None:
    with pytest.raises(ValidationError):
        APIKeyCreateRequest(name="Bad", scopes=["admin:all"])
