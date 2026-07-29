from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, JobStatus
from app.core.exceptions import (
    ConflictException,
    ResourceNotFoundException,
    ValidationException,
)
from app.core.pagination import Page, PaginationParams, create_page
from app.models.job import Job
from app.models.user import User
from app.repositories.job_repository import JobRepository
from app.schemas.job import JobDeleteResponse, JobResponse, JobSummaryResponse
from app.services.audit_log_service import AuditLogService
from app.storage.artifacts import ArtifactStorage, UnsafeArtifactPathError

_job_repository = JobRepository()
_audit_log_service = AuditLogService()

_RETRYABLE_STATUSES = {JobStatus.FAILED, JobStatus.CANCELLED}

_CANCELLABLE_STATUSES = {
    JobStatus.QUEUED,
    JobStatus.PROCESSING,
    JobStatus.MERGING,
}


class JobService:
    async def list_jobs(
        self,
        session: AsyncSession,
        *,
        user: User,
        pagination: PaginationParams,
        status: JobStatus | None,
        search: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> Page[JobResponse]:
        if created_from is not None and created_to is not None and created_from > created_to:
            raise ValidationException("Thời gian bắt đầu không được lớn hơn thời gian kết thúc")

        jobs = await _job_repository.list_for_user(
            session,
            user_id=user.id,
            offset=pagination.offset,
            limit=pagination.limit,
            status=status,
            search=search,
            created_from=created_from,
            created_to=created_to,
        )
        total = await _job_repository.count_for_user(
            session,
            user_id=user.id,
            status=status,
            search=search,
            created_from=created_from,
            created_to=created_to,
        )
        return create_page(
            items=[JobResponse.model_validate(job) for job in jobs],
            total=total,
            pagination=pagination,
        )

    async def get_job(
        self,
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

    async def request_cancel(
        self,
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> Job:
        job = await self.get_job(session, user=user, job_id=job_id)

        if job.status not in _CANCELLABLE_STATUSES:
            raise ConflictException(
                message="Công việc ở trạng thái hiện tại không thể hủy",
                details={"status": str(job.status)},
            )

        job.cancel_requested = True

        await _audit_log_service.record(
            session,
            action=AuditAction.CANCEL_JOB,
            user_id=user.id,
            resource_type="job",
            resource_id=str(job.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()
        await session.refresh(job)
        return job

    async def retry(
        self,
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> Job:
        job = await self.get_job(session, user=user, job_id=job_id)
        if job.status not in _RETRYABLE_STATUSES:
            raise ConflictException(
                message="Chỉ có thể thử lại công việc đã thất bại hoặc đã hủy",
                details={"status": str(job.status)},
            )

        await _job_repository.reset_for_retry(session, job)
        await _audit_log_service.record(
            session,
            action=AuditAction.RETRY_JOB,
            user_id=user.id,
            resource_type="job",
            resource_id=str(job.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()
        await session.refresh(job)
        return job

    async def get_summary(
        self,
        session: AsyncSession,
        *,
        user: User,
    ) -> JobSummaryResponse:
        values = await _job_repository.summary_for_user(session, user_id=user.id)
        return JobSummaryResponse(
            total=values[0],
            queued=values[1],
            processing=values[2],
            merging=values[3],
            completed=values[4],
            failed=values[5],
            cancelled=values[6],
            total_characters=values[7],
            total_estimated_duration_seconds=values[8],
            completed_with_artifact=values[9],
        )

    async def delete_job(
        self,
        session: AsyncSession,
        *,
        user: User,
        job_id: UUID,
        storage: ArtifactStorage,
        ip_address: str | None,
        user_agent: str | None,
    ) -> JobDeleteResponse:
        job = await self.get_job(session, user=user, job_id=job_id)
        if job.status in _CANCELLABLE_STATUSES:
            raise ConflictException(
                message="Không thể xóa công việc đang chờ hoặc đang xử lý",
                details={"status": str(job.status)},
            )

        artifact_deleted = False
        if job.output_file_path is not None:
            try:
                artifact_deleted = await storage.delete(
                    stored_path=job.output_file_path,
                    job_id=job.id,
                )
            except UnsafeArtifactPathError as exception:
                raise ConflictException(
                    message="Không thể xóa công việc do đường dẫn file không hợp lệ"
                ) from exception

        await _job_repository.delete(session, job)
        await _audit_log_service.record(
            session,
            action=AuditAction.DELETE,
            user_id=user.id,
            resource_type="job",
            resource_id=str(job.id),
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"artifact_deleted": artifact_deleted},
        )
        await session.commit()
        return JobDeleteResponse(
            id=job_id,
            artifact_deleted=artifact_deleted,
        )
