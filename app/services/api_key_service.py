from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.models.api_key import APIKey
from app.models.user import User
from app.repositories.api_key_repository import APIKeyRepository
from app.schemas.api_key import APIKeyCreateRequest, APIKeyResponse

_repository = APIKeyRepository()


class APIKeyService:
    @staticmethod
    def hash_key(secret_key: str) -> str:
        return hashlib.sha256(secret_key.encode("utf-8")).hexdigest()

    @staticmethod
    def serialize(api_key: APIKey) -> APIKeyResponse:
        return APIKeyResponse(
            id=api_key.id,
            name=api_key.name,
            key_prefix=api_key.key_prefix,
            scopes=[scope for scope in api_key.scopes.split(",") if scope],
            is_active=api_key.is_active,
            expires_at=api_key.expires_at,
            last_used_at=api_key.last_used_at,
            created_at=api_key.created_at,
        )

    async def create(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: APIKeyCreateRequest,
    ) -> tuple[APIKey, str]:
        if payload.expires_at is not None and payload.expires_at <= datetime.now(timezone.utc):
            raise ConflictException("Thời hạn API key phải nằm trong tương lai")
        secret_key = f"avs_{secrets.token_urlsafe(32)}"
        api_key = APIKey(
            user_id=user.id,
            name=payload.name,
            key_prefix=secret_key[:12],
            key_hash=self.hash_key(secret_key),
            scopes=",".join(payload.scopes),
            expires_at=payload.expires_at,
        )
        await _repository.add(session, api_key)
        await session.commit()
        await session.refresh(api_key)
        return api_key, secret_key

    async def list_keys(
        self,
        session: AsyncSession,
        *,
        user: User,
    ) -> list[APIKeyResponse]:
        keys = await _repository.list_for_user(session, user_id=user.id)
        return [self.serialize(api_key) for api_key in keys]

    async def revoke(
        self,
        session: AsyncSession,
        *,
        user: User,
        key_id: UUID,
    ) -> APIKey:
        api_key = await _repository.get_for_user(
            session,
            key_id=key_id,
            user_id=user.id,
        )
        if api_key is None:
            raise ResourceNotFoundException("API key", resource_id=str(key_id))
        api_key.is_active = False
        await session.commit()
        await session.refresh(api_key)
        return api_key
