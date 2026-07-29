from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import JWTUser
from app.schemas.api_key import (
    APIKeyCreatedResponse,
    APIKeyCreateRequest,
    APIKeyResponse,
    APIKeyRevokeResponse,
)
from app.services.api_key_service import APIKeyService

router = APIRouter(prefix="/api-keys", tags=["API Keys"])
_service = APIKeyService()


@router.get("", response_model=ApiResponse[list[APIKeyResponse]])
async def list_api_keys(
    session: DatabaseSession,
    current_user: JWTUser,
) -> ApiResponse[list[APIKeyResponse]]:
    return create_success_response(await _service.list_keys(session, user=current_user))


@router.post(
    "",
    response_model=ApiResponse[APIKeyCreatedResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_api_key(
    payload: APIKeyCreateRequest,
    session: DatabaseSession,
    current_user: JWTUser,
) -> ApiResponse[APIKeyCreatedResponse]:
    api_key, secret_key = await _service.create(session, user=current_user, payload=payload)
    response = _service.serialize(api_key)
    return create_success_response(
        APIKeyCreatedResponse(**response.model_dump(), secret_key=secret_key)
    )


@router.delete("/{key_id}", response_model=ApiResponse[APIKeyRevokeResponse])
async def revoke_api_key(
    key_id: UUID,
    session: DatabaseSession,
    current_user: JWTUser,
) -> ApiResponse[APIKeyRevokeResponse]:
    api_key = await _service.revoke(session, user=current_user, key_id=key_id)
    return create_success_response(APIKeyRevokeResponse(id=api_key.id))
