from __future__ import annotations

from fastapi import APIRouter

from app.core.enums import VoiceProvider
from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentAdmin
from app.dependencies.runtime import ApplicationEngineOrchestrator
from app.schemas.runtime import (
    CachePruneRequest,
    CacheStatsResponse,
    EngineRuntimeResponse,
    MaintenanceResponse,
)

router = APIRouter(prefix="/admin/runtime", tags=["Runtime Administration"])


@router.get("/engines", response_model=ApiResponse[list[EngineRuntimeResponse]])
async def list_engine_runtime(
    current_admin: CurrentAdmin,
    orchestrator: ApplicationEngineOrchestrator,
) -> ApiResponse[list[EngineRuntimeResponse]]:
    del current_admin
    payload = [
        EngineRuntimeResponse.model_validate(snapshot) for snapshot in orchestrator.snapshots()
    ]
    return create_success_response(payload)


@router.post(
    "/engines/{provider}/circuit/reset",
    response_model=ApiResponse[dict[str, bool]],
)
async def reset_engine_circuit(
    provider: VoiceProvider,
    current_admin: CurrentAdmin,
    orchestrator: ApplicationEngineOrchestrator,
) -> ApiResponse[dict[str, bool]]:
    del current_admin
    orchestrator.reset_circuit(provider)
    return create_success_response({"reset": True})


@router.get("/cache", response_model=ApiResponse[CacheStatsResponse])
async def get_cache_stats(
    current_admin: CurrentAdmin,
    orchestrator: ApplicationEngineOrchestrator,
) -> ApiResponse[CacheStatsResponse]:
    del current_admin
    stats = orchestrator.cache_stats()
    return create_success_response(CacheStatsResponse.model_validate(stats, from_attributes=True))


@router.delete("/cache", response_model=ApiResponse[MaintenanceResponse])
async def clear_cache(
    current_admin: CurrentAdmin,
    orchestrator: ApplicationEngineOrchestrator,
) -> ApiResponse[MaintenanceResponse]:
    del current_admin
    return create_success_response(MaintenanceResponse(affected_entries=orchestrator.clear_cache()))


@router.post("/cache/prune", response_model=ApiResponse[MaintenanceResponse])
async def prune_cache(
    payload: CachePruneRequest,
    current_admin: CurrentAdmin,
    orchestrator: ApplicationEngineOrchestrator,
) -> ApiResponse[MaintenanceResponse]:
    del current_admin
    affected = orchestrator.prune_cache(max_age_seconds=payload.max_age_hours * 3600.0)
    return create_success_response(MaintenanceResponse(affected_entries=affected))
