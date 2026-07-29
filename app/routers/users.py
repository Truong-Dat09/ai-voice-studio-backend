from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response, status

from app.core.enums import UserRole, UserStatus
from app.core.pagination import Page, PaginationParams
from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentAdmin, CurrentUser
from app.schemas.user import (
    AdminUpdateUserRequest,
    ChangePasswordRequest,
    UpdateProfileRequest,
    UserResponse,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])
_user_service = UserService()


def get_client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


@router.patch("/me", response_model=ApiResponse[UserResponse], summary="Update profile")
async def update_profile(
    payload: UpdateProfileRequest,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[UserResponse]:
    user = await _user_service.update_profile(
        session,
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(UserResponse.model_validate(user))


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    await _user_service.change_password(
        session,
        user=current_user,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=ApiResponse[Page[UserResponse]], summary="List users")
async def list_users(
    session: DatabaseSession,
    current_admin: CurrentAdmin,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
    role: UserRole | None = None,
    user_status: Annotated[UserStatus | None, Query(alias="status")] = None,
) -> ApiResponse[Page[UserResponse]]:
    del current_admin
    result = await _user_service.list_users(
        session,
        pagination=PaginationParams(page=page, page_size=page_size),
        search=search,
        role=role,
        status=user_status,
    )
    return create_success_response(result)


@router.patch("/{user_id}", response_model=ApiResponse[UserResponse])
async def admin_update_user(
    user_id: UUID,
    payload: AdminUpdateUserRequest,
    request: Request,
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[UserResponse]:
    user = await _user_service.admin_update_user(
        session,
        user_id=user_id,
        payload=payload,
        actor=current_admin,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(UserResponse.model_validate(user))
