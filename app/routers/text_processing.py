from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentUser
from app.dependencies.text_processing import TextProcessingServiceDependency
from app.schemas.text_processing import (
    TextProcessingPreviewRequest,
    TextProcessingPreviewResponse,
)

router = APIRouter(prefix="/text-processing", tags=["Text Processing"])


@router.post("/preview", response_model=ApiResponse[TextProcessingPreviewResponse])
async def preview_text_processing(
    payload: TextProcessingPreviewRequest,
    current_user: CurrentUser,
    service: TextProcessingServiceDependency,
) -> ApiResponse[TextProcessingPreviewResponse]:
    del current_user
    return create_success_response(service.preview(payload))
