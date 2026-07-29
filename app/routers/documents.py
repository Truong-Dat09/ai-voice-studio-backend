from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import DocumentsReader, DocumentsWriter
from app.dependencies.documents import DocumentServiceDependency
from app.schemas.document import (
    DocumentChapterResponse,
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentFormatsResponse,
    DocumentResponse,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("/formats", response_model=ApiResponse[DocumentFormatsResponse])
async def list_formats(
    service: DocumentServiceDependency,
    current_user: DocumentsReader,
) -> ApiResponse[DocumentFormatsResponse]:
    return create_success_response(
        DocumentFormatsResponse(
            extensions=service.supported_extensions,
            max_upload_bytes=service.max_upload_bytes,
        )
    )


@router.post(
    "",
    response_model=ApiResponse[DocumentResponse],
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    session: DatabaseSession,
    current_user: DocumentsWriter,
    service: DocumentServiceDependency,
    file: Annotated[UploadFile, File()],
    project_id: Annotated[UUID | None, Form()] = None,
    language: Annotated[str | None, Form(min_length=2, max_length=16)] = None,
    force_reparse: Annotated[bool, Form()] = False,
) -> ApiResponse[DocumentResponse]:
    data = await file.read(service.max_upload_bytes + 1)
    document = await service.import_document(
        session,
        user=current_user,
        filename=file.filename or "document.bin",
        media_type=file.content_type or "application/octet-stream",
        data=data,
        project_id=project_id,
        language=language,
        force_reparse=force_reparse,
    )
    return create_success_response(DocumentResponse.model_validate(document))


@router.get("", response_model=ApiResponse[list[DocumentResponse]])
async def list_documents(
    session: DatabaseSession,
    current_user: DocumentsReader,
    service: DocumentServiceDependency,
    project_id: Annotated[UUID | None, Query()] = None,
) -> ApiResponse[list[DocumentResponse]]:
    documents = await service.list_documents(
        session,
        user=current_user,
        project_id=project_id,
    )
    return create_success_response(documents)


@router.get("/{document_id}", response_model=ApiResponse[DocumentDetailResponse])
async def get_document(
    document_id: UUID,
    session: DatabaseSession,
    current_user: DocumentsReader,
    service: DocumentServiceDependency,
) -> ApiResponse[DocumentDetailResponse]:
    document = await service.get(
        session,
        user=current_user,
        document_id=document_id,
    )
    return create_success_response(DocumentDetailResponse.model_validate(document))


@router.get(
    "/{document_id}/chapters",
    response_model=ApiResponse[list[DocumentChapterResponse]],
)
async def list_document_chapters(
    document_id: UUID,
    session: DatabaseSession,
    current_user: DocumentsReader,
    service: DocumentServiceDependency,
) -> ApiResponse[list[DocumentChapterResponse]]:
    chapters = await service.list_chapters(
        session,
        user=current_user,
        document_id=document_id,
    )
    return create_success_response(
        [DocumentChapterResponse.model_validate(chapter) for chapter in chapters]
    )


@router.delete(
    "/{document_id}",
    response_model=ApiResponse[DocumentDeleteResponse],
)
async def delete_document(
    document_id: UUID,
    session: DatabaseSession,
    current_user: DocumentsWriter,
    service: DocumentServiceDependency,
) -> ApiResponse[DocumentDeleteResponse]:
    source_deleted = await service.delete(
        session,
        user=current_user,
        document_id=document_id,
    )
    return create_success_response(
        DocumentDeleteResponse(id=document_id, source_deleted=source_deleted)
    )
