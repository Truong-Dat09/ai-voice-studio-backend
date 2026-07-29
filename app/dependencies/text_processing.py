from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.services.text_processing_service import TextProcessingService


def get_text_processing_service(request: Request) -> TextProcessingService:
    return cast(TextProcessingService, request.app.state.text_processing_service)


TextProcessingServiceDependency = Annotated[
    TextProcessingService,
    Depends(get_text_processing_service),
]
