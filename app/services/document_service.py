from __future__ import annotations

from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictException,
    ResourceNotFoundException,
    ValidationException,
)
from app.documents.errors import DocumentParseError
from app.documents.parser import DocumentParserRegistry
from app.models.document import Document, DocumentChapter
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.document import DocumentResponse
from app.storage.documents import DocumentStorage


class DocumentService:
    def __init__(
        self,
        *,
        parser_registry: DocumentParserRegistry,
        storage: DocumentStorage,
        max_upload_bytes: int,
    ) -> None:
        self._parsers = parser_registry
        self._storage = storage
        self._max_upload_bytes = max_upload_bytes
        self._documents = DocumentRepository()
        self._projects = ProjectRepository()

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        return self._parsers.supported_extensions

    @property
    def max_upload_bytes(self) -> int:
        return self._max_upload_bytes

    async def import_document(
        self,
        session: AsyncSession,
        *,
        user: User,
        filename: str,
        media_type: str,
        data: bytes,
        project_id: UUID | None,
        language: str | None,
        force_reparse: bool,
    ) -> Document:
        if not filename.strip():
            raise ValidationException("Tên tệp không hợp lệ")
        if not data:
            raise ValidationException("Tệp tải lên đang trống")
        if len(data) > self._max_upload_bytes:
            raise ValidationException(
                "Tệp vượt quá giới hạn tải lên",
                details={"max_upload_bytes": self._max_upload_bytes},
            )

        if project_id is not None:
            project = await self._projects.get_for_user(
                session,
                project_id=project_id,
                user_id=user.id,
            )
            if project is None:
                raise ResourceNotFoundException(
                    "dự án",
                    resource_id=str(project_id),
                )

        digest = self._storage.sha256(data)
        if not force_reparse:
            cached = await self._documents.find_cached(
                session,
                user_id=user.id,
                sha256=digest,
                filename=filename,
            )
            if cached is not None:
                cached.is_cached = True
                await session.commit()
                await session.refresh(cached)
                return cached

        try:
            parsed = self._parsers.parse(
                data,
                filename=filename,
                media_type=media_type,
            )
        except DocumentParseError as exc:
            raise ValidationException(str(exc)) from exc

        if not parsed.content:
            raise ValidationException("Không trích xuất được nội dung văn bản từ tài liệu")

        document_id = uuid4()
        source_path = self._storage.save(
            user_id=user.id,
            document_id=document_id,
            filename=filename,
            data=data,
        )
        document = Document(
            id=document_id,
            user_id=user.id,
            project_id=project_id,
            filename=Path(filename).name[:255],
            title=parsed.title[:200],
            format=parsed.format,
            media_type=parsed.media_type,
            size_bytes=len(data),
            sha256=digest,
            source_path=str(source_path),
            content=parsed.content,
            language=language,
            paragraph_count=parsed.paragraph_count,
            word_count=parsed.word_count,
            character_count=parsed.character_count,
            metadata_json=parsed.metadata,
        )
        await self._documents.add(session, document)
        session.add_all(
            [
                DocumentChapter(
                    document_id=document.id,
                    chapter_index=chapter.index,
                    title=chapter.title,
                    content=chapter.content,
                    start_offset=chapter.start_offset,
                    end_offset=chapter.end_offset,
                    word_count=chapter.word_count,
                    character_count=chapter.character_count,
                )
                for chapter in parsed.chapters
            ]
        )
        await session.commit()
        await session.refresh(document)
        return document

    async def get(
        self,
        session: AsyncSession,
        *,
        user: User,
        document_id: UUID,
    ) -> Document:
        document = await self._documents.get_for_user(
            session,
            document_id=document_id,
            user_id=user.id,
        )
        if document is None:
            raise ResourceNotFoundException(
                "tài liệu",
                resource_id=str(document_id),
            )
        return document

    async def list_documents(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID | None,
    ) -> list[DocumentResponse]:
        documents = await self._documents.list_for_user(
            session,
            user_id=user.id,
            project_id=project_id,
        )
        return [DocumentResponse.model_validate(document) for document in documents]

    async def list_chapters(
        self,
        session: AsyncSession,
        *,
        user: User,
        document_id: UUID,
    ) -> list[DocumentChapter]:
        document = await self.get(
            session,
            user=user,
            document_id=document_id,
        )
        return await self._documents.list_chapters(
            session,
            document_id=document.id,
        )

    async def delete(
        self,
        session: AsyncSession,
        *,
        user: User,
        document_id: UUID,
    ) -> bool:
        document = await self.get(
            session,
            user=user,
            document_id=document_id,
        )
        try:
            source_deleted = self._storage.delete(document.source_path)
        except ValueError as exc:
            raise ConflictException(
                "Không thể xóa tệp nguồn do đường dẫn lưu trữ không hợp lệ"
            ) from exc
        await self._documents.delete(session, document)
        await session.commit()
        return source_deleted
