from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.core.response import ApiResponse, create_success_response
from app.schemas.system import ApiInfoResponse

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/info", response_model=ApiResponse[ApiInfoResponse], summary="Get API information")
async def get_api_info() -> ApiResponse[ApiInfoResponse]:
    docs_enabled = settings.api_docs_enabled
    return create_success_response(
        ApiInfoResponse(
            application=settings.app_name,
            version=settings.app_version,
            environment=settings.app_environment,
            documentation_url="/docs" if docs_enabled else None,
            openapi_url="/openapi.json" if docs_enabled else None,
        )
    )
