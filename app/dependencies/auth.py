from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import decode_access_token
from app.core.enums import UserRole, UserStatus
from app.core.exceptions import AuthenticationException, AuthorizationException
from app.db.session import get_db_session
from app.models.user import User
from app.repositories.api_key_repository import APIKeyRepository
from app.repositories.user_repository import UserRepository
from app.services.api_key_service import APIKeyService

_bearer_scheme = HTTPBearer(auto_error=False)
_user_repository = UserRepository()
_api_key_repository = APIKeyRepository()


async def _validate_user(session: AsyncSession, user_id: UUID) -> User:
    user = await _user_repository.get_by_id(session, user_id)
    if user is None:
        raise AuthenticationException(message="Tài khoản không tồn tại")
    if user.status != UserStatus.ACTIVE:
        raise AuthenticationException(message="Tài khoản không ở trạng thái hoạt động")
    return user


async def get_current_jwt_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(_bearer_scheme),
    ],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    if credentials is None:
        raise AuthenticationException(message="Bạn cần đăng nhập bằng access token")
    return await _validate_user(session, decode_access_token(credentials.credentials))


async def get_current_user(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(_bearer_scheme),
    ],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    api_key_header: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> User:
    if credentials is not None:
        request.state.auth_scopes = {"*"}
        request.state.auth_method = "bearer"
        return await _validate_user(session, decode_access_token(credentials.credentials))

    if api_key_header is None:
        raise AuthenticationException(message="Bạn chưa đăng nhập")

    key_hash = APIKeyService.hash_key(api_key_header)
    api_key = await _api_key_repository.get_by_hash(session, key_hash=key_hash)
    if api_key is None:
        raise AuthenticationException(message="API key không hợp lệ")

    now = datetime.now(timezone.utc)
    if api_key.expires_at is not None and api_key.expires_at <= now:
        raise AuthenticationException(message="API key đã hết hạn")

    request.state.auth_scopes = set(api_key.scopes.split(","))
    request.state.auth_method = "api_key"
    await _api_key_repository.touch(session, api_key, now=now)
    await session.commit()
    return await _validate_user(session, api_key.user_id)


def require_scope(scope: str) -> Callable[..., Awaitable[User]]:
    async def dependency(
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        scopes: set[str] = getattr(request.state, "auth_scopes", set())
        if "*" not in scopes and scope not in scopes:
            raise AuthorizationException(message=f"API key thiếu quyền {scope}")
        return current_user

    return dependency


def require_admin(current_user: Annotated[User, Depends(get_current_jwt_user)]) -> User:
    if current_user.role != UserRole.ADMIN:
        raise AuthorizationException(message="Chức năng này chỉ dành cho quản trị viên")
    return current_user


CurrentUser = Annotated[User, Depends(get_current_user)]
JWTUser = Annotated[User, Depends(get_current_jwt_user)]
CurrentAdmin = Annotated[User, Depends(require_admin)]
JobsReader = Annotated[User, Depends(require_scope("jobs:read"))]
JobsWriter = Annotated[User, Depends(require_scope("jobs:write"))]
ProjectsReader = Annotated[User, Depends(require_scope("projects:read"))]
ProjectsWriter = Annotated[User, Depends(require_scope("projects:write"))]
DocumentsReader = Annotated[User, Depends(require_scope("documents:read"))]
DocumentsWriter = Annotated[User, Depends(require_scope("documents:write"))]
