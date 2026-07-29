from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

_ALLOWED_SCOPES = {
    "documents:read",
    "documents:write",
    "jobs:read",
    "jobs:write",
    "projects:read",
    "projects:write",
}


class APIKeyCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    scopes: list[str] = Field(default_factory=lambda: ["jobs:read", "jobs:write"])
    expires_at: datetime | None = None

    @field_validator("scopes")
    @classmethod
    def validate_scopes(cls, value: list[str]) -> list[str]:
        normalized = sorted(set(value))
        invalid = set(normalized) - _ALLOWED_SCOPES
        if invalid:
            raise ValueError(f"Scope không hợp lệ: {', '.join(sorted(invalid))}")
        if not normalized:
            raise ValueError("API key phải có ít nhất một scope")
        return normalized


class APIKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    name: str
    key_prefix: str
    scopes: list[str]
    is_active: bool
    expires_at: datetime | None
    last_used_at: datetime | None
    created_at: datetime


class APIKeyCreatedResponse(APIKeyResponse):
    secret_key: str


class APIKeyRevokeResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    revoked: bool = True
