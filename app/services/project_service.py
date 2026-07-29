from __future__ import annotations

from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.core.timezone import utc_now
from app.models.project import Project, ProjectFolder, ProjectRevision
from app.models.user import User
from app.repositories.job_repository import JobRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.job import JobResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectDuplicateRequest,
    ProjectFolderCreateRequest,
    ProjectFolderResponse,
    ProjectFolderUpdateRequest,
    ProjectResponse,
    ProjectRevisionResponse,
    ProjectStorageSummaryResponse,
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
        deleted_only: bool = False,
        folder_id: UUID | None = None,
        favorites_only: bool = False,
    ) -> list[ProjectResponse]:
        if folder_id is not None:
            await self._require_folder(session, user=user, folder_id=folder_id)
        projects = await _project_repository.list_for_user(
            session,
            user_id=user.id,
            include_archived=include_archived,
            deleted_only=deleted_only,
            folder_id=folder_id,
            favorites_only=favorites_only,
        )
        return [ProjectResponse.model_validate(project) for project in projects]

    async def get_project(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        include_deleted: bool = False,
    ) -> Project:
        project = await _project_repository.get_for_user(
            session,
            project_id=project_id,
            user_id=user.id,
            include_deleted=include_deleted,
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
        if payload.folder_id is not None:
            await self._require_folder(session, user=user, folder_id=payload.folder_id)
        project = Project(user_id=user.id, **payload.model_dump())
        await _project_repository.add(session, project)
        await self._create_revision(session, project)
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
        if "folder_id" in changes and changes["folder_id"] is not None:
            await self._require_folder(session, user=user, folder_id=changes["folder_id"])
        for field_name, value in changes.items():
            setattr(project, field_name, value)
        project.version += 1
        await self._create_revision(session, project)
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

    async def move_to_trash(
        self, session: AsyncSession, *, user: User, project_id: UUID
    ) -> Project:
        project = await self.get_project(session, user=user, project_id=project_id)
        project.deleted_at = utc_now()
        project.version += 1
        await self._create_revision(session, project)
        await session.commit()
        await session.refresh(project)
        return project

    async def restore(self, session: AsyncSession, *, user: User, project_id: UUID) -> Project:
        project = await self.get_project(
            session,
            user=user,
            project_id=project_id,
            include_deleted=True,
        )
        if project.deleted_at is None:
            return project
        project.deleted_at = None
        project.version += 1
        await self._create_revision(session, project)
        await session.commit()
        await session.refresh(project)
        return project

    async def delete_permanently(
        self, session: AsyncSession, *, user: User, project_id: UUID
    ) -> None:
        project = await self.get_project(
            session,
            user=user,
            project_id=project_id,
            include_deleted=True,
        )
        if project.deleted_at is None:
            raise ConflictException(
                "Dự án phải nằm trong thùng rác trước khi xóa vĩnh viễn"
            )
        await _project_repository.delete(session, project)
        await session.commit()

    async def duplicate(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        payload: ProjectDuplicateRequest,
    ) -> Project:
        source = await self.get_project(session, user=user, project_id=project_id)
        name = payload.name or await self._next_copy_name(
            session, user_id=user.id, name=source.name
        )
        if await _project_repository.name_exists(session, user_id=user.id, name=name):
            raise ConflictException("Bạn đã có dự án với tên này")
        clone = Project(
            user_id=user.id,
            folder_id=source.folder_id,
            name=name,
            description=source.description,
            is_archived=False,
            is_favorite=False,
        )
        await _project_repository.add(session, clone)
        if payload.include_jobs:
            jobs = await _project_repository.list_jobs(
                session,
                project_id=source.id,
                user_id=user.id,
            )
            for job in jobs:
                await _project_repository.attach_job(
                    session,
                    project_id=clone.id,
                    job_id=job.id,
                )
        await self._create_revision(session, clone)
        await session.commit()
        await session.refresh(clone)
        return clone

    async def list_revisions(
        self, session: AsyncSession, *, user: User, project_id: UUID
    ) -> list[ProjectRevisionResponse]:
        project = await self.get_project(
            session, user=user, project_id=project_id, include_deleted=True
        )
        revisions = await _project_repository.list_revisions(session, project_id=project.id)
        return [ProjectRevisionResponse.model_validate(revision) for revision in revisions]

    async def restore_revision(
        self,
        session: AsyncSession,
        *,
        user: User,
        project_id: UUID,
        version: int,
    ) -> Project:
        project = await self.get_project(
            session, user=user, project_id=project_id, include_deleted=True
        )
        revision = await _project_repository.get_revision(
            session,
            project_id=project.id,
            version=version,
        )
        if revision is None:
            raise ResourceNotFoundException("phiên bản dự án", resource_id=version)
        snapshot = revision.snapshot
        project.name = str(snapshot["name"])
        description = snapshot.get("description")
        project.description = str(description) if description is not None else None
        folder_id = snapshot.get("folder_id")
        project.folder_id = UUID(str(folder_id)) if folder_id is not None else None
        project.is_archived = bool(snapshot.get("is_archived", False))
        project.is_favorite = bool(snapshot.get("is_favorite", False))
        project.deleted_at = None
        project.version += 1
        await self._create_revision(session, project)
        await session.commit()
        await session.refresh(project)
        return project

    async def storage_summary(
        self, session: AsyncSession, *, user: User, project_id: UUID
    ) -> ProjectStorageSummaryResponse:
        project = await self.get_project(
            session, user=user, project_id=project_id, include_deleted=True
        )
        jobs = await _project_repository.list_jobs(
            session,
            project_id=project.id,
            user_id=user.id,
        )
        job_count, document_count, document_bytes = await _project_repository.storage_counts(
            session,
            project_id=project.id,
            user_id=user.id,
        )
        audio_bytes = 0
        for job in jobs:
            if job.output_file_path is None:
                continue
            try:
                path = Path(job.output_file_path)
                if path.is_file():
                    audio_bytes += path.stat().st_size
            except OSError:
                continue
        return ProjectStorageSummaryResponse(
            project_id=project.id,
            job_count=job_count,
            document_count=document_count,
            audio_bytes=audio_bytes,
            document_bytes=document_bytes,
            total_bytes=audio_bytes + document_bytes,
        )

    async def list_folders(
        self, session: AsyncSession, *, user: User
    ) -> list[ProjectFolderResponse]:
        folders = await _project_repository.list_folders(session, user_id=user.id)
        return [ProjectFolderResponse.model_validate(folder) for folder in folders]

    async def create_folder(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: ProjectFolderCreateRequest,
    ) -> ProjectFolder:
        if await _project_repository.folder_name_exists(
            session, user_id=user.id, name=payload.name
        ):
            raise ConflictException("Bạn đã có thư mục với tên này")
        folder = ProjectFolder(user_id=user.id, name=payload.name)
        await _project_repository.add_folder(session, folder)
        await session.commit()
        await session.refresh(folder)
        return folder

    async def update_folder(
        self,
        session: AsyncSession,
        *,
        user: User,
        folder_id: UUID,
        payload: ProjectFolderUpdateRequest,
    ) -> ProjectFolder:
        folder = await self._require_folder(session, user=user, folder_id=folder_id)
        if await _project_repository.folder_name_exists(
            session,
            user_id=user.id,
            name=payload.name,
            exclude_id=folder.id,
        ):
            raise ConflictException("Bạn đã có thư mục với tên này")
        folder.name = payload.name
        await session.commit()
        await session.refresh(folder)
        return folder

    async def delete_folder(
        self, session: AsyncSession, *, user: User, folder_id: UUID
    ) -> None:
        folder = await self._require_folder(session, user=user, folder_id=folder_id)
        await _project_repository.delete_folder(session, folder)
        await session.commit()

    async def _require_folder(
        self, session: AsyncSession, *, user: User, folder_id: UUID
    ) -> ProjectFolder:
        folder = await _project_repository.get_folder_for_user(
            session,
            folder_id=folder_id,
            user_id=user.id,
        )
        if folder is None:
            raise ResourceNotFoundException("thư mục dự án", resource_id=str(folder_id))
        return folder

    @staticmethod
    async def _create_revision(session: AsyncSession, project: Project) -> None:
        revision = ProjectRevision(
            project_id=project.id,
            version=project.version,
            snapshot={
                "name": project.name,
                "description": project.description,
                "folder_id": str(project.folder_id) if project.folder_id is not None else None,
                "is_archived": project.is_archived,
                "is_favorite": project.is_favorite,
                "deleted_at": (
                    project.deleted_at.isoformat() if project.deleted_at is not None else None
                ),
            },
        )
        await _project_repository.add_revision(session, revision)

    @staticmethod
    async def _next_copy_name(session: AsyncSession, *, user_id: UUID, name: str) -> str:
        candidate = f"{name} - Bản sao"
        if not await _project_repository.name_exists(
            session,
            user_id=user_id,
            name=candidate,
        ):
            return candidate
        index = 2
        while True:
            candidate = f"{name} - Bản sao {index}"
            if not await _project_repository.name_exists(
                session,
                user_id=user_id,
                name=candidate,
            ):
                return candidate
            index += 1
