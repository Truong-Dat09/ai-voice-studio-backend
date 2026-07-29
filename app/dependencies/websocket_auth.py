from __future__ import annotations

from typing import Annotated

from fastapi import Query, WebSocketException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import decode_access_token
from app.core.enums import UserStatus
from app.core.exceptions import AuthenticationException
from app.db.session import SessionFactory
from app.models.user import User
from app.repositories.user_repository import UserRepository

_user_repository = UserRepository()


async def authenticate_websocket_user(token: str) -> User:
    try:
        user_id = decode_access_token(token)
    except AuthenticationException as exception:
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason=exception.message,
        ) from exception

    async with SessionFactory() as session:
        typed_session: AsyncSession = session
        user = await _user_repository.get_by_id(typed_session, user_id)

    if user is None or user.status != UserStatus.ACTIVE:
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Tài khoản không hợp lệ hoặc không hoạt động",
        )

    return user


WebSocketAccessToken = Annotated[str, Query(min_length=20, max_length=4096)]
