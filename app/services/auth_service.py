from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token,
    hash_password,
    password_hash_needs_rehash,
    verify_password,
)
from app.core.config import settings
from app.core.enums import AuditAction, UserStatus
from app.core.exceptions import (
    AuthenticationException,
    ConflictException,
)
from app.core.security import validate_password_strength
from app.core.timezone import utc_now
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.services.audit_log_service import AuditLogService
from app.services.refresh_token_service import RefreshTokenService

_user_repository = UserRepository()
_refresh_token_service = RefreshTokenService()
_audit_log_service = AuditLogService()


class AuthService:
    async def register(
        self,
        session: AsyncSession,
        payload: RegisterRequest,
        *,
        user_agent: str | None,
        ip_address: str | None,
    ) -> User:
        validate_password_strength(payload.password)

        existing_user = await _user_repository.get_by_email_or_username(
            session,
            email=payload.email,
            username=payload.username,
        )

        if existing_user is not None:
            if existing_user.email == payload.email:
                raise ConflictException(
                    message="Email đã được sử dụng",
                )

            raise ConflictException(
                message="Tên đăng nhập đã được sử dụng",
            )

        user = User(
            username=payload.username,
            email=payload.email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )

        await _user_repository.add(session, user)

        await _audit_log_service.record(
            session,
            action=AuditAction.REGISTER,
            user_id=user.id,
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )

        await session.commit()
        await session.refresh(user)

        return user

    async def login(
        self,
        session: AsyncSession,
        payload: LoginRequest,
        *,
        user_agent: str | None,
        ip_address: str | None,
    ) -> TokenPairResponse:
        user = await _user_repository.get_by_email(
            session,
            payload.email,
        )

        if user is None or not verify_password(
            payload.password,
            user.password_hash,
        ):
            raise AuthenticationException()

        if user.status != UserStatus.ACTIVE:
            raise AuthenticationException(
                message="Tài khoản không ở trạng thái hoạt động",
            )

        if password_hash_needs_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)

        user.last_login_at = utc_now()
        user.failed_login_attempts = 0

        issued_refresh_token = await _refresh_token_service.issue(
            session,
            user_id=user.id,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        await _audit_log_service.record(
            session,
            action=AuditAction.LOGIN,
            user_id=user.id,
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )

        await session.commit()

        return TokenPairResponse(
            access_token=create_access_token(user.id),
            refresh_token=issued_refresh_token.raw_token,
            access_token_expires_in_seconds=(settings.access_token_expire_minutes * 60),
        )

    async def refresh(
        self,
        session: AsyncSession,
        *,
        raw_refresh_token: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> TokenPairResponse:
        issued_refresh_token = await _refresh_token_service.rotate(
            session,
            raw_token=raw_refresh_token,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        user = await _user_repository.get_by_id(
            session,
            issued_refresh_token.database_record.user_id,
        )

        if user is None or user.status != UserStatus.ACTIVE:
            raise AuthenticationException(
                message="Tài khoản không hợp lệ",
            )

        await session.commit()

        return TokenPairResponse(
            access_token=create_access_token(user.id),
            refresh_token=issued_refresh_token.raw_token,
            access_token_expires_in_seconds=(settings.access_token_expire_minutes * 60),
        )

    async def logout(
        self,
        session: AsyncSession,
        *,
        raw_refresh_token: str,
        user_agent: str | None,
        ip_address: str | None,
    ) -> None:
        database_record = await _refresh_token_service.revoke(
            session,
            raw_refresh_token,
        )

        await _audit_log_service.record(
            session,
            action=AuditAction.LOGOUT,
            user_id=database_record.user_id,
            resource_type="refresh_token",
            resource_id=str(database_record.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )

        await session.commit()
