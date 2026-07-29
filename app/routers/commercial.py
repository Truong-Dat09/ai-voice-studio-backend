from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Request, status

from app.core.config import settings
from app.core.enums import VoiceProvider
from app.core.exceptions import ResourceNotFoundException
from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentAdmin, CurrentUser
from app.repositories.user_repository import UserRepository
from app.schemas.commercial import (
    EngineConfigResponse,
    EngineConfigUpdateRequest,
    QuotaUpdateRequest,
    SystemHealthResponse,
    TTSModelCreateRequest,
    TTSModelResponse,
    UsageSummaryResponse,
)
from app.services.commercial_service import CommercialService

router = APIRouter(tags=["Commercial TTS"])
_service = CommercialService()


@router.get(
    "/usage/me",
    response_model=ApiResponse[UsageSummaryResponse],
    summary="Get current usage and quota",
)
async def get_my_usage(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[UsageSummaryResponse]:
    return create_success_response(await _service.usage_summary(session, user=current_user))


@router.get(
    "/admin/tts/models",
    response_model=ApiResponse[list[TTSModelResponse]],
    summary="List registered TTS models",
)
async def list_models(
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[list[TTSModelResponse]]:
    return create_success_response(await _service.list_models(session))


@router.post(
    "/admin/tts/models",
    response_model=ApiResponse[TTSModelResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a TTS model",
)
async def create_model(
    payload: TTSModelCreateRequest,
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[TTSModelResponse]:
    return create_success_response(await _service.create_model(session, payload))


@router.get(
    "/admin/tts/engines",
    response_model=ApiResponse[list[EngineConfigResponse]],
    summary="List engine configurations",
)
async def list_engine_configs(
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[list[EngineConfigResponse]]:
    return create_success_response(await _service.list_engines(session))


@router.patch(
    "/admin/tts/engines/{provider}",
    response_model=ApiResponse[EngineConfigResponse],
    summary="Update an engine configuration",
)
async def update_engine_config(
    provider: VoiceProvider,
    payload: EngineConfigUpdateRequest,
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[EngineConfigResponse]:
    return create_success_response(
        await _service.update_engine(session, provider=provider, payload=payload)
    )


@router.put(
    "/admin/users/{user_id}/quota",
    response_model=ApiResponse[UsageSummaryResponse],
    summary="Set a user's commercial quota",
)
async def set_user_quota(
    user_id: UUID,
    payload: QuotaUpdateRequest,
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[UsageSummaryResponse]:
    await _service.update_quota(session, user_id=user_id, payload=payload)
    user = await UserRepository().get_by_id(session, user_id)
    if user is None:
        raise ResourceNotFoundException("người dùng", resource_id=str(user_id))
    return create_success_response(await _service.usage_summary(session, user=user))


@router.get(
    "/admin/system/health",
    response_model=ApiResponse[SystemHealthResponse],
    summary="Get detailed commercial system health",
)
async def get_system_health(
    request: Request,
    session: DatabaseSession,
    current_admin: CurrentAdmin,
) -> ApiResponse[SystemHealthResponse]:
    engines = await _service.list_engines(session)
    storage_root = Path(settings.storage_root).resolve()
    storage_root.mkdir(parents=True, exist_ok=True)
    probe = storage_root / ".write-probe"
    storage_writable = True
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except OSError:
        storage_writable = False
    queue = request.app.state.job_queue
    manager = request.app.state.worker_manager
    healthy = sum(1 for item in engines if item.health.value == "healthy")
    payload = SystemHealthResponse(
        status="ok" if storage_writable and manager.is_running else "degraded",
        queue_size=queue.size(),
        workers_running=manager.is_running,
        storage_writable=storage_writable,
        engines_total=len(engines),
        engines_enabled=sum(1 for item in engines if item.is_enabled),
        engines_healthy=healthy,
    )
    return create_success_response(payload)
