from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    async def get_by_hash(
        self,
        session: AsyncSession,
        token_hash: str,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def add(
        self,
        session: AsyncSession,
        refresh_token: RefreshToken,
    ) -> RefreshToken:
        session.add(refresh_token)
        await session.flush()
        return refresh_token

    async def revoke(
        self,
        session: AsyncSession,
        refresh_token: RefreshToken,
        revoked_at: datetime,
    ) -> None:
        refresh_token.revoked_at = revoked_at
        await session.flush()

    async def list_active_for_user(
        self,
        session: AsyncSession,
        user_id: UUID,
        *,
        now: datetime,
    ) -> list[RefreshToken]:
        statement = (
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
            .order_by(RefreshToken.created_at.desc())
        )
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def get_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        token_id: UUID,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(
            RefreshToken.id == token_id,
            RefreshToken.user_id == user_id,
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def revoke_all_for_user(
        self,
        session: AsyncSession,
        user_id: UUID,
        revoked_at: datetime,
    ) -> int:
        statement = (
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )

        result = await session.execute(statement)
        return int(result.rowcount or 0)
