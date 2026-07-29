from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_key import APIKey


class APIKeyRepository:
    async def add(self, session: AsyncSession, api_key: APIKey) -> APIKey:
        session.add(api_key)
        await session.flush()
        return api_key

    async def list_for_user(self, session: AsyncSession, *, user_id: UUID) -> list[APIKey]:
        result = await session.execute(
            select(APIKey).where(APIKey.user_id == user_id).order_by(APIKey.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_for_user(
        self,
        session: AsyncSession,
        *,
        key_id: UUID,
        user_id: UUID,
    ) -> APIKey | None:
        result = await session.execute(
            select(APIKey).where(APIKey.id == key_id, APIKey.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_hash(self, session: AsyncSession, *, key_hash: str) -> APIKey | None:
        result = await session.execute(
            select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active.is_(True))
        )
        return result.scalar_one_or_none()

    async def touch(self, session: AsyncSession, api_key: APIKey, *, now: datetime) -> None:
        api_key.last_used_at = now
        await session.flush()
