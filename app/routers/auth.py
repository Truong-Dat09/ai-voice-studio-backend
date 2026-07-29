from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentUser
from app.schemas.auth import (
    AuthSessionResponse,
    LoginRequest,
    LogoutAllResponse,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

_auth_service = AuthService()


def get_client_ip(request: Request) -> str | None:
    if request.client is None:
        return None

    return request.client.host


@router.post(
    "/register",
    response_model=ApiResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register account",
)
async def register(
    payload: RegisterRequest,
    request: Request,
    session: DatabaseSession,
) -> ApiResponse[UserResponse]:
    user = await _auth_service.register(
        session,
        payload,
        user_agent=request.headers.get("User-Agent"),
        ip_address=get_client_ip(request),
    )

    return create_success_response(
        UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=ApiResponse[TokenPairResponse],
    summary="Login",
)
async def login(
    payload: LoginRequest,
    request: Request,
    session: DatabaseSession,
) -> ApiResponse[TokenPairResponse]:
    token_pair = await _auth_service.login(
        session,
        payload,
        user_agent=request.headers.get("User-Agent"),
        ip_address=get_client_ip(request),
    )

    return create_success_response(token_pair)


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenPairResponse],
    summary="Refresh access token",
)
async def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    session: DatabaseSession,
) -> ApiResponse[TokenPairResponse]:
    token_pair = await _auth_service.refresh(
        session,
        raw_refresh_token=payload.refresh_token,
        user_agent=request.headers.get("User-Agent"),
        ip_address=get_client_ip(request),
    )

    return create_success_response(token_pair)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout",
)
async def logout(
    payload: LogoutRequest,
    request: Request,
    session: DatabaseSession,
) -> Response:
    await _auth_service.logout(
        session,
        raw_refresh_token=payload.refresh_token,
        user_agent=request.headers.get("User-Agent"),
        ip_address=get_client_ip(request),
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me",
    response_model=ApiResponse[UserResponse],
    summary="Current user",
)
async def get_me(
    current_user: CurrentUser,
) -> ApiResponse[UserResponse]:
    return create_success_response(
        UserResponse.model_validate(current_user),
    )


@router.get(
    "/sessions",
    response_model=ApiResponse[list[AuthSessionResponse]],
    summary="List active sessions",
)
async def list_sessions(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[list[AuthSessionResponse]]:
    sessions = await _auth_service.list_sessions(session, user_id=current_user.id)
    return create_success_response(
        [AuthSessionResponse.model_validate(item) for item in sessions],
    )


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke one session",
)
async def revoke_session(
    session_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    await _auth_service.revoke_session(
        session,
        user_id=current_user.id,
        token_id=session_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/logout-all",
    response_model=ApiResponse[LogoutAllResponse],
    summary="Revoke all sessions",
)
async def logout_all(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[LogoutAllResponse]:
    revoked = await _auth_service.logout_all(session, user_id=current_user.id)
    return create_success_response(LogoutAllResponse(revoked_sessions=revoked))

