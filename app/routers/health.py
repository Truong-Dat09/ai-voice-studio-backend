from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.health import check_database_connection
from app.db.session import engine

logger = logging.getLogger("app.health")

router = APIRouter(prefix="/health", tags=["Health"])


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["ok"]
    application: str
    version: str
    environment: str
    timestamp: datetime


class ProbeResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["ok"]


@router.get(
    "",
    response_model=HealthResponse,
    summary="Application health",
)
async def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        application=settings.app_name,
        version=settings.app_version,
        environment=settings.app_environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/live",
    response_model=ProbeResponse,
    summary="Liveness probe",
)
async def get_liveness() -> ProbeResponse:
    return ProbeResponse(status="ok")


@router.get(
    "/ready",
    response_model=ProbeResponse,
    summary="Readiness probe",
)
async def get_readiness() -> ProbeResponse:
    try:
        await check_database_connection(engine)
    except SQLAlchemyError as exception:
        logger.exception("Database readiness check failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "database_unavailable",
                "message": "Database is unavailable",
            },
        ) from exception

    return ProbeResponse(status="ok")
