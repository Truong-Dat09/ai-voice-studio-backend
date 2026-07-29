from __future__ import annotations

from fastapi import APIRouter, Response, status
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.metrics import application_metrics
from app.core.production import evaluate_production_configuration
from app.db.health import check_database_connection
from app.db.session import engine

router = APIRouter(prefix="/operations", tags=["Operations"])


@router.get("/metrics", include_in_schema=False)
async def get_metrics() -> Response:
    content = await application_metrics.render_prometheus()
    return Response(content=content, media_type="text/plain; version=0.0.4; charset=utf-8")


@router.get("/readiness", include_in_schema=False)
async def get_operational_readiness() -> Response:
    try:
        await check_database_connection(engine)
    except SQLAlchemyError:
        return Response(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/configuration", include_in_schema=False)
async def get_configuration_status() -> dict[str, object]:
    checks = evaluate_production_configuration(settings)
    return {
        "environment": settings.app_environment,
        "ready": all(check.ok for check in checks),
        "checks": [
            {"name": check.name, "ok": check.ok, "message": check.message} for check in checks
        ],
    }
