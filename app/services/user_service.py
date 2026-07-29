from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import hash_password, verify_password
from app.core.enums import AuditAction, UserRole, UserStatus
from app.core.exceptions import AuthenticationException, ResourceNotFoundException
from app.core.pagination import Page, PaginationParams, create_page
from app.core.security import validate_password_strength
from app.core.timezone import utc_now
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    AdminUpdateUserRequest,
    ChangePasswordRequest,
    UpdateProfileRequest,
    UserResponse,
)
from app.services.audit_log_service import AuditLogService

_user_repository = UserRepository()
_audit_log_service = AuditLogService()
_refresh_token_repository = RefreshTokenRepository()


class UserService:
    async def update_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: UpdateProfileRequest,
        ip_address: str | None,
        user_agent: str | None,
    ) -> User:
        user.display_name = payload.display_name or None

        await _audit_log_service.record(
            session,
            action=AuditAction.UPDATE,
            user_id=user.id,
            resource_type="user_profile",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()
        await session.refresh(user)
        return user

    async def change_password(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: ChangePasswordRequest,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise AuthenticationException(message="Mật khẩu hiện tại không chính xác")

        validate_password_strength(payload.new_password)
        user.password_hash = hash_password(payload.new_password)

        await _refresh_token_repository.revoke_all_for_user(
            session,
            user.id,
            utc_now(),
        )
        await _audit_log_service.record(
            session,
            action=AuditAction.UPDATE,
            user_id=user.id,
            resource_type="user_password",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()

    async def list_users(
        self,
        session: AsyncSession,
        *,
        pagination: PaginationParams,
        search: str | None,
        role: UserRole | None,
        status: UserStatus | None,
    ) -> Page[UserResponse]:
        users = await _user_repository.list_users(
            session,
            offset=pagination.offset,
            limit=pagination.limit,
            search=search,
            role=role,
            status=status,
        )
        total = await _user_repository.count_users(
            session,
            search=search,
            role=role,
            status=status,
        )
        return create_page(
            items=[UserResponse.model_validate(user) for user in users],
            total=total,
            pagination=pagination,
        )

    async def admin_update_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        payload: AdminUpdateUserRequest,
        actor: User,
        ip_address: str | None,
        user_agent: str | None,
    ) -> User:
        user = await _user_repository.get_by_id(session, user_id)
        if user is None:
            raise ResourceNotFoundException(
                "người dùng",
                resource_id=str(user_id),
            )

        if user.id == actor.id and payload.role is not None and payload.role != UserRole.ADMIN:
            raise AuthenticationException(message="Quản trị viên không thể tự hạ quyền")

        for field_name, value in payload.model_dump(exclude_unset=True).items():
            setattr(user, field_name, value)

        await _audit_log_service.record(
            session,
            action=AuditAction.UPDATE,
            user_id=actor.id,
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"updated_fields": sorted(payload.model_fields_set)},
        )
        await session.commit()
        await session.refresh(user)
        return user
