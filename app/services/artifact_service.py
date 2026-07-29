from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, JobStatus
from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.models.job import Job
from app.models.user import User
from app.repositories.job_repository import JobRepository
from app.services.audit_log_service import AuditLogService
from app.storage.artifacts import (
    ArtifactNotFoundError,
    ArtifactStorage,
    AudioArtifact,
    UnsafeArtifactPathError,
)

_job_repository = JobRepository()
_audit_log_service = AuditLogService()


class ArtifactService:
    def __init__(self, storage: ArtifactStorage) -> None:
        self._storage = storage

    async def get_artifact(
        self,
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
    ) -> tuple[Job, AudioArtifact]:
        job = await self._get_owned_job(session, user=user, job_id=job_id)
        self._ensure_downloadable(job)
        assert job.output_file_path is not None
        try:
            artifact = await self._storage.inspect(
                stored_path=job.output_file_path,
                title=job.title,
                job_id=job.id,
            )
        except (ArtifactNotFoundError, UnsafeArtifactPathError) as exception:
            raise ResourceNotFoundException("file âm thanh", resource_id=str(job.id)) from exception
        return job, artifact

    async def record_download(
        self,
        session: AsyncSession,
        *,
        user: User,
        job: Job,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        await _audit_log_service.record(
            session,
            action=AuditAction.DOWNLOAD,
            user_id=user.id,
            resource_type="job_audio",
            resource_id=str(job.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()

    async def delete_artifact(
        self,
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> bool:
        job = await self._get_owned_job(session, user=user, job_id=job_id)
        if job.output_file_path is None:
            return False

        try:
            deleted = await self._storage.delete(
                stored_path=job.output_file_path,
                job_id=job.id,
            )
        except UnsafeArtifactPathError as exception:
            raise ConflictException(
                message="Không thể xóa file âm thanh do đường dẫn lưu trữ không hợp lệ"
            ) from exception

        await _job_repository.clear_artifact(session, job)
        await _audit_log_service.record(
            session,
            action=AuditAction.DELETE,
            user_id=user.id,
            resource_type="job_audio",
            resource_id=str(job.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()
        return deleted

    @staticmethod
    def _ensure_downloadable(job: Job) -> None:
        if job.status is not JobStatus.COMPLETED:
            raise ConflictException(
                message="Công việc chưa hoàn tất nên chưa thể tải âm thanh",
                details={"status": str(job.status)},
            )
        if job.output_file_path is None:
            raise ResourceNotFoundException("file âm thanh", resource_id=str(job.id))

    @staticmethod
    async def _get_owned_job(
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
    ) -> Job:
        job = await _job_repository.get_by_id_for_user(
            session,
            job_id=job_id,
            user_id=user.id,
        )
        if job is None:
            raise ResourceNotFoundException("công việc", resource_id=str(job_id))
        return job
