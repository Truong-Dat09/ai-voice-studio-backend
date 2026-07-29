from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.models.project import Project, ProjectJob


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
    ) -> Project | None:
        result = await session.execute(
            select(Project).where(Project.id == project_id, Project.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        include_archived: bool,
    ) -> list[Project]:
        statement = select(Project).where(Project.user_id == user_id)
        if not include_archived:
            statement = statement.where(Project.is_archived.is_(False))
        result = await session.execute(statement.order_by(Project.updated_at.desc()))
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
