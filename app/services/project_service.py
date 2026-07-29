from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.models.project import Project
from app.models.user import User
from app.repositories.job_repository import JobRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.job import JobResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectResponse,
    ProjectUpdateRequest,
)

_project_repository = ProjectRepository()
_job_repository = JobRepository()


class ProjectService:
    async def list_projects(
        self,
        session: AsyncSession,
        *,
        user: User,
        include_archived: bool,
    ) -> list[ProjectResponse]:
        projects = await _project_repository.list_for_user(
            session,
            user_id=user.id,
            include_archived=include_archived,
        )
        return [ProjectResponse.model_validate(project) for project in projects]

    async def get_project(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
    ) -> Project:
        project = await _project_repository.get_for_user(
            session,
            project_id=project_id,
            user_id=user.id,
        )
        if project is None:
            raise ResourceNotFoundException("dự án", resource_id=str(project_id))
        return project

    async def create(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: ProjectCreateRequest,
    ) -> Project:
        if await _project_repository.name_exists(
            session,
            user_id=user.id,
            name=payload.name,
        ):
            raise ConflictException("Bạn đã có dự án với tên này")
        project = Project(user_id=user.id, **payload.model_dump())
        await _project_repository.add(session, project)
        await session.commit()
        await session.refresh(project)
        return project

    async def update(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        payload: ProjectUpdateRequest,
    ) -> Project:
        project = await self.get_project(session, user=user, project_id=project_id)
        changes = payload.model_dump(exclude_unset=True)
        new_name = changes.get("name")
        if (
            isinstance(new_name, str)
            and new_name.lower() != project.name.lower()
            and await _project_repository.name_exists(
                session,
                user_id=user.id,
                name=new_name,
                exclude_id=project.id,
            )
        ):
            raise ConflictException("Bạn đã có dự án với tên này")
        for field_name, value in changes.items():
            setattr(project, field_name, value)
        await session.commit()
        await session.refresh(project)
        return project

    async def attach_job(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        job_id: UUID,
    ) -> bool:
        project = await self.get_project(session, user=user, project_id=project_id)
        if project.is_archived:
            raise ConflictException("Không thể thêm công việc vào dự án đã lưu trữ")
        job = await _job_repository.get_by_id_for_user(
            session,
            job_id=job_id,
            user_id=user.id,
        )
        if job is None:
            raise ResourceNotFoundException("công việc", resource_id=str(job_id))
        attached = await _project_repository.attach_job(
            session,
            project_id=project.id,
            job_id=job.id,
        )
        await session.commit()
        return attached

    async def detach_job(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        job_id: UUID,
    ) -> bool:
        project = await self.get_project(session, user=user, project_id=project_id)
        detached = await _project_repository.detach_job(
            session,
            project_id=project.id,
            job_id=job_id,
        )
        await session.commit()
        return detached

    async def list_jobs(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
    ) -> list[JobResponse]:
        await self.get_project(session, user=user, project_id=project_id)
        jobs = await _project_repository.list_jobs(
            session,
            project_id=project_id,
            user_id=user.id,
        )
        return [JobResponse.model_validate(job) for job in jobs]

    async def delete(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
    ) -> None:
        project = await self.get_project(session, user=user, project_id=project_id)
        await _project_repository.delete(session, project)
        await session.commit()
