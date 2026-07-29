from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationException
from app.core.refresh_tokens import (
    generate_refresh_token,
    get_refresh_token_expiration,
    get_refresh_token_hash,
)
from app.core.timezone import ensure_utc, utc_now
from app.models.refresh_token import RefreshToken
from app.repositories.refresh_token_repository import RefreshTokenRepository

_refresh_token_repository = RefreshTokenRepository()


@dataclass(frozen=True, slots=True)
class IssuedRefreshToken:
    raw_token: str
    database_record: RefreshToken


class RefreshTokenService:
    async def issue(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        user_agent: str | None,
        ip_address: str | None,
    ) -> IssuedRefreshToken:
        raw_token = generate_refresh_token()

        database_record = RefreshToken(
            user_id=user_id,
            token_hash=get_refresh_token_hash(raw_token),
            expires_at=get_refresh_token_expiration(),
            user_agent=user_agent,
            ip_address=ip_address,
        )

        await _refresh_token_repository.add(
            session,
            database_record,
        )

        return IssuedRefreshToken(
            raw_token=raw_token,
            database_record=database_record,
        )

    async def validate(
        self,
        session: AsyncSession,
        raw_token: str,
    ) -> RefreshToken:
        database_record = await _refresh_token_repository.get_by_hash(
            session,
            get_refresh_token_hash(raw_token),
        )

        if database_record is None:
            raise AuthenticationException(
                message="Refresh token không hợp lệ",
            )

        if database_record.is_revoked:
            raise AuthenticationException(
                message="Refresh token đã bị thu hồi",
            )

        if ensure_utc(database_record.expires_at) <= utc_now():
            raise AuthenticationException(
                message="Refresh token đã hết hạn",
            )

        return database_record

    async def rotate(
        self,
        session: AsyncSession,
        *,
        raw_token: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> IssuedRefreshToken:
        current_token = await self.validate(
            session,
            raw_token,
        )

        await _refresh_token_repository.revoke(
            session,
            current_token,
            utc_now(),
        )

        return await self.issue(
            session,
            user_id=current_token.user_id,
            user_agent=user_agent,
            ip_address=ip_address,
        )

    async def revoke(
        self,
        session: AsyncSession,
        raw_token: str,
    ) -> RefreshToken:
        database_record = await self.validate(
            session,
            raw_token,
        )

        await _refresh_token_repository.revoke(
            session,
            database_record,
            utc_now(),
        )

        return database_record

    async def list_active(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[RefreshToken]:
        return await _refresh_token_repository.list_active_for_user(
            session,
            user_id,
            now=utc_now(),
        )

    async def revoke_session(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        token_id: UUID,
    ) -> RefreshToken:
        database_record = await _refresh_token_repository.get_for_user(
            session,
            user_id=user_id,
            token_id=token_id,
        )
        if database_record is None:
            raise AuthenticationException(message="Phiên đăng nhập không tồn tại")
        if not database_record.is_revoked:
            await _refresh_token_repository.revoke(session, database_record, utc_now())
        return database_record

    async def revoke_all(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> int:
        return await _refresh_token_repository.revoke_all_for_user(
            session,
            user_id,
            utc_now(),
        )

