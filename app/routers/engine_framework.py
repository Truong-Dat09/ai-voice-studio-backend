from __future__ import annotations

from fastapi import APIRouter

from app.core.enums import VoiceProvider
from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentAdmin, CurrentUser
from app.dependencies.engine_plugins import ApplicationEnginePluginManager
from app.schemas.engine_framework import EnginePluginActionResponse, EnginePluginResponse

router = APIRouter(prefix="/engine-framework", tags=["Engine Framework"])


@router.get("/plugins", response_model=ApiResponse[list[EnginePluginResponse]])
async def list_plugins(
    current_user: CurrentUser,
    manager: ApplicationEnginePluginManager,
) -> ApiResponse[list[EnginePluginResponse]]:
    del current_user
    payload = [EnginePluginResponse.model_validate(item) for item in manager.snapshots()]
    return create_success_response(payload)


@router.get(
    "/plugins/{provider}",
    response_model=ApiResponse[EnginePluginResponse],
)
async def get_plugin(
    provider: VoiceProvider,
    current_user: CurrentUser,
    manager: ApplicationEnginePluginManager,
) -> ApiResponse[EnginePluginResponse]:
    del current_user
    return create_success_response(EnginePluginResponse.model_validate(manager.snapshot(provider)))


@router.post(
    "/plugins/initialize",
    response_model=ApiResponse[EnginePluginActionResponse],
)
async def initialize_plugins(
    current_admin: CurrentAdmin,
    manager: ApplicationEnginePluginManager,
) -> ApiResponse[EnginePluginActionResponse]:
    del current_admin
    await manager.initialize_all(strict=False)
    return create_success_response(
        EnginePluginActionResponse(affected_plugins=len(manager.snapshots()))
    )


@router.post(
    "/plugins/shutdown",
    response_model=ApiResponse[EnginePluginActionResponse],
)
async def shutdown_plugins(
    current_admin: CurrentAdmin,
    manager: ApplicationEnginePluginManager,
) -> ApiResponse[EnginePluginActionResponse]:
    del current_admin
    count = len(manager.snapshots())
    await manager.shutdown_all()
    return create_success_response(EnginePluginActionResponse(affected_plugins=count))
