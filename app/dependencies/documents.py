from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.services.document_service import DocumentService


def get_document_service(request: Request) -> DocumentService:
    service = getattr(request.app.state, "document_service", None)
    if not isinstance(service, DocumentService):
        raise RuntimeError("Document service is not initialized")
    return service


DocumentServiceDependency = Annotated[DocumentService, Depends(get_document_service)]
