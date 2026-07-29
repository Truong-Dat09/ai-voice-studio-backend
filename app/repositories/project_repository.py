from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.job import Job
from app.models.project import Project, ProjectFolder, ProjectJob, ProjectRevision


class ProjectRepository:
    async def add(self, session: AsyncSession, project: Project) -> Project:
        session.add(project)
        await session.flush()
        return project

    async def get_for_user(
        self,
        session: AsyncSession,
        *,
        project_id: UUID,
        user_id: UUID,
        include_deleted: bool = False,
    ) -> Project | None:
        statement = select(Project).where(Project.id == project_id, Project.user_id == user_id)
        if not include_deleted:
            statement = statement.where(Project.deleted_at.is_(None))
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        include_archived: bool,
        deleted_only: bool = False,
        folder_id: UUID | None = None,
        favorites_only: bool = False,
    ) -> list[Project]:
        statement = select(Project).where(Project.user_id == user_id)
        if deleted_only:
            statement = statement.where(Project.deleted_at.is_not(None))
        else:
            statement = statement.where(Project.deleted_at.is_(None))
        if not include_archived:
            statement = statement.where(Project.is_archived.is_(False))
        if folder_id is not None:
            statement = statement.where(Project.folder_id == folder_id)
        if favorites_only:
            statement = statement.where(Project.is_favorite.is_(True))
        statement = statement.order_by(Project.is_favorite.desc(), Project.updated_at.desc())
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def name_exists(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        statement = select(func.count(Project.id)).where(
            Project.user_id == user_id,
            func.lower(Project.name) == name.lower(),
        )
        if exclude_id is not None:
            statement = statement.where(Project.id != exclude_id)
        result = await session.execute(statement)
        return int(result.scalar_one()) > 0

    async def attach_job(
        self,
        session: AsyncSession,
        *,
        project_id: UUID,
        job_id: UUID,
    ) -> bool:
        existing = await session.get(ProjectJob, (project_id, job_id))
        if existing is not None:
            return False
        session.add(ProjectJob(project_id=project_id, job_id=job_id))
        await session.flush()
        return True

    async def detach_job(
        self,
        session: AsyncSession,
        *,
        project_id: UUID,
        job_id: UUID,
    ) -> bool:
        existing = await session.get(ProjectJob, (project_id, job_id))
        if existing is None:
            return False
        await session.delete(existing)
        await session.flush()
        return True

    async def list_jobs(
        self,
        session: AsyncSession,
        *,
        project_id: UUID,
        user_id: UUID,
    ) -> list[Job]:
        statement = (
            select(Job)
            .join(ProjectJob, ProjectJob.job_id == Job.id)
            .where(ProjectJob.project_id == project_id, Job.user_id == user_id)
            .order_by(Job.created_at.desc())
        )
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def delete(self, session: AsyncSession, project: Project) -> None:
        await session.delete(project)
        await session.flush()

    async def add_folder(self, session: AsyncSession, folder: ProjectFolder) -> ProjectFolder:
        session.add(folder)
        await session.flush()
        return folder

    async def get_folder_for_user(
        self, session: AsyncSession, *, folder_id: UUID, user_id: UUID
    ) -> ProjectFolder | None:
        result = await session.execute(
            select(ProjectFolder).where(
                ProjectFolder.id == folder_id,
                ProjectFolder.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_folders(self, session: AsyncSession, *, user_id: UUID) -> list[ProjectFolder]:
        result = await session.execute(
            select(ProjectFolder)
            .where(ProjectFolder.user_id == user_id)
            .order_by(ProjectFolder.name.asc())
        )
        return list(result.scalars().all())

    async def folder_name_exists(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        statement = select(func.count(ProjectFolder.id)).where(
            ProjectFolder.user_id == user_id,
            func.lower(ProjectFolder.name) == name.lower(),
        )
        if exclude_id is not None:
            statement = statement.where(ProjectFolder.id != exclude_id)
        result = await session.execute(statement)
        return int(result.scalar_one()) > 0

    async def delete_folder(self, session: AsyncSession, folder: ProjectFolder) -> None:
        await session.delete(folder)
        await session.flush()

    async def add_revision(
        self, session: AsyncSession, revision: ProjectRevision
    ) -> ProjectRevision:
        session.add(revision)
        await session.flush()
        return revision

    async def list_revisions(
        self, session: AsyncSession, *, project_id: UUID
    ) -> list[ProjectRevision]:
        result = await session.execute(
            select(ProjectRevision)
            .where(ProjectRevision.project_id == project_id)
            .order_by(ProjectRevision.version.desc())
        )
        return list(result.scalars().all())

    async def get_revision(
        self, session: AsyncSession, *, project_id: UUID, version: int
    ) -> ProjectRevision | None:
        result = await session.execute(
            select(ProjectRevision).where(
                ProjectRevision.project_id == project_id,
                ProjectRevision.version == version,
            )
        )
        return result.scalar_one_or_none()

    async def storage_counts(
        self, session: AsyncSession, *, project_id: UUID, user_id: UUID
    ) -> tuple[int, int, int]:
        jobs_result = await session.execute(
            select(func.count(Job.id))
            .join(ProjectJob, ProjectJob.job_id == Job.id)
            .where(ProjectJob.project_id == project_id, Job.user_id == user_id)
        )
        documents_result = await session.execute(
            select(func.count(Document.id), func.coalesce(func.sum(Document.size_bytes), 0)).where(
                Document.project_id == project_id,
                Document.user_id == user_id,
            )
        )
        document_count, document_bytes = documents_result.one()
        return int(jobs_result.scalar_one()), int(document_count), int(document_bytes)
