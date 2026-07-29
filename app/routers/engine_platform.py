from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentUser
from app.schemas.engine_platform import (
    EnginePlatformOverviewResponse,
    TextCapacityRequest,
    TextCapacityResponse,
    TuningConstraintsResponse,
)
from app.services.engine_platform_service import EnginePlatformService

router = APIRouter(prefix="/engine-platform", tags=["Engine Platform"])


def get_engine_platform_service() -> EnginePlatformService:
    return EnginePlatformService()


EnginePlatformServiceDependency = Annotated[
    EnginePlatformService,
    Depends(get_engine_platform_service),
]


@router.get(
    "/overview",
    response_model=ApiResponse[EnginePlatformOverviewResponse],
    summary="Inspect hardware and recommend a free local TTS engine",
)
async def get_overview(
    current_user: CurrentUser,
    service: EnginePlatformServiceDependency,
    prefer_quality: Annotated[bool, Query()] = False,
) -> ApiResponse[EnginePlatformOverviewResponse]:
    del current_user
    return create_success_response(service.overview(prefer_quality=prefer_quality))


@router.get(
    "/tuning-constraints",
    response_model=ApiResponse[TuningConstraintsResponse],
    summary="Get supported speed, pitch and volume controls",
)
async def get_tuning_constraints(
    current_user: CurrentUser,
    service: EnginePlatformServiceDependency,
) -> ApiResponse[TuningConstraintsResponse]:
    del current_user
    return create_success_response(service.tuning_constraints())


@router.post(
    "/capacity",
    response_model=ApiResponse[TextCapacityResponse],
    summary="Estimate chunk count for long-form synthesis",
)
async def estimate_capacity(
    payload: TextCapacityRequest,
    current_user: CurrentUser,
    service: EnginePlatformServiceDependency,
) -> ApiResponse[TextCapacityResponse]:
    del current_user
    return create_success_response(
        service.estimate_capacity(payload.character_count, payload.chunk_size)
    )
