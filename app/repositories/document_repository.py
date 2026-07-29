from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChapter


class DocumentRepository:
    async def add(
        self,
        session: AsyncSession,
        document: Document,
    ) -> Document:
        session.add(document)
        await session.flush()
        return document

    async def get_for_user(
        self,
        session: AsyncSession,
        *,
        document_id: UUID,
        user_id: UUID,
    ) -> Document | None:
        result = await session.execute(
            select(Document).where(
                Document.id == document_id,
                Document.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def find_cached(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        sha256: str,
        filename: str,
    ) -> Document | None:
        result = await session.execute(
            select(Document).where(
                Document.user_id == user_id,
                Document.sha256 == sha256,
                Document.filename == filename,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        project_id: UUID | None,
    ) -> list[Document]:
        statement = select(Document).where(Document.user_id == user_id)
        if project_id is not None:
            statement = statement.where(Document.project_id == project_id)
        result = await session.execute(statement.order_by(Document.created_at.desc()))
        return list(result.scalars().all())

    async def replace_chapters(
        self,
        session: AsyncSession,
        *,
        document_id: UUID,
        chapters: list[DocumentChapter],
    ) -> None:
        existing = await self.list_chapters(
            session,
            document_id=document_id,
        )
        for chapter in existing:
            await session.delete(chapter)
        session.add_all(chapters)
        await session.flush()

    async def list_chapters(
        self,
        session: AsyncSession,
        *,
        document_id: UUID,
    ) -> list[DocumentChapter]:
        result = await session.execute(
            select(DocumentChapter)
            .where(DocumentChapter.document_id == document_id)
            .order_by(DocumentChapter.chapter_index)
        )
        return list(result.scalars().all())

    async def delete(
        self,
        session: AsyncSession,
        document: Document,
    ) -> None:
        await session.delete(document)
        await session.flush()
