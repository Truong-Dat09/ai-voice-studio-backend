from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Select, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import JobStatus, TTSStage
from app.models.job import Job


class JobRepository:
    async def get_by_id(self, session: AsyncSession, job_id: UUID) -> Job | None:
        result = await session.execute(select(Job).where(Job.id == job_id))
        return result.scalar_one_or_none()

    async def get_by_id_for_user(
        self, session: AsyncSession, *, job_id: UUID, user_id: UUID
    ) -> Job | None:
        result = await session.execute(select(Job).where(Job.id == job_id, Job.user_id == user_id))
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        offset: int,
        limit: int,
        status: JobStatus | None = None,
        search: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> list[Job]:
        statement = self._apply_filters(
            select(Job),
            user_id=user_id,
            status=status,
            search=search,
            created_from=created_from,
            created_to=created_to,
        )
        result = await session.execute(
            statement.order_by(Job.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all())

    async def count_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        status: JobStatus | None = None,
        search: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
    ) -> int:
        statement = self._apply_filters(
            select(func.count(Job.id)),
            user_id=user_id,
            status=status,
            search=search,
            created_from=created_from,
            created_to=created_to,
        )
        result = await session.execute(statement)
        return int(result.scalar_one())

    async def summary_for_user(
        self, session: AsyncSession, *, user_id: UUID
    ) -> tuple[int, int, int, int, int, int, int, int, float, int]:
        statement = select(
            func.count(Job.id),
            func.sum(case((Job.status == JobStatus.QUEUED, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.PROCESSING, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.MERGING, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.COMPLETED, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.FAILED, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.CANCELLED, 1), else_=0)),
            func.coalesce(func.sum(func.length(Job.text)), 0),
            func.coalesce(func.sum(Job.estimated_duration_seconds), 0.0),
            func.sum(case((Job.output_file_path.is_not(None), 1), else_=0)),
        ).where(Job.user_id == user_id)
        row = (await session.execute(statement)).one()
        return (
            int(row[0] or 0),
            int(row[1] or 0),
            int(row[2] or 0),
            int(row[3] or 0),
            int(row[4] or 0),
            int(row[5] or 0),
            int(row[6] or 0),
            int(row[7] or 0),
            float(row[8] or 0.0),
            int(row[9] or 0),
        )

    async def delete(self, session: AsyncSession, job: Job) -> None:
        await session.delete(job)
        await session.flush()

    @staticmethod
    def _apply_filters(
        statement: Select[Any],
        *,
        user_id: UUID,
        status: JobStatus | None,
        search: str | None,
        created_from: datetime | None,
        created_to: datetime | None,
    ) -> Select[Any]:
        statement = statement.where(Job.user_id == user_id)
        if status is not None:
            statement = statement.where(Job.status == status)
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(or_(Job.title.ilike(pattern), Job.text.ilike(pattern)))
        if created_from is not None:
            statement = statement.where(Job.created_at >= created_from)
        if created_to is not None:
            statement = statement.where(Job.created_at <= created_to)
        return statement

    async def list_recoverable(self, session: AsyncSession) -> list[Job]:
        result = await session.execute(
            select(Job)
            .where(Job.status.in_((JobStatus.QUEUED, JobStatus.PROCESSING, JobStatus.MERGING)))
            .order_by(Job.created_at.asc())
        )
        return list(result.scalars().all())

    async def reset_for_retry(self, session: AsyncSession, job: Job) -> None:
        job.status = JobStatus.QUEUED
        job.current_stage = TTSStage.QUEUED
        job.progress = 0
        job.cancel_requested = False
        job.output_file_path = None
        job.error_message = None
        job.estimated_duration_seconds = None
        job.started_at = None
        job.completed_at = None
        await session.flush()

    async def recover_interrupted(self, session: AsyncSession, job: Job) -> None:
        if job.status in {JobStatus.PROCESSING, JobStatus.MERGING}:
            await self.reset_for_retry(session, job)

    async def clear_artifact(self, session: AsyncSession, job: Job) -> None:
        job.output_file_path = None
        await session.flush()

    async def add(self, session: AsyncSession, job: Job) -> Job:
        session.add(job)
        await session.flush()
        return job

    async def mark_processing(self, session: AsyncSession, job: Job, started_at: datetime) -> None:
        job.status = JobStatus.PROCESSING
        job.current_stage = TTSStage.PREPARING
        job.started_at = started_at
        job.progress = 0
        job.error_message = None
        await session.flush()

    async def update_progress(
        self, session: AsyncSession, job: Job, *, stage: TTSStage, progress: int
    ) -> None:
        job.current_stage = stage
        job.progress = max(0, min(100, progress))
        await session.flush()

    async def mark_completed(
        self,
        session: AsyncSession,
        job: Job,
        *,
        output_file_path: str,
        estimated_duration_seconds: float,
        completed_at: datetime,
    ) -> None:
        job.status = JobStatus.COMPLETED
        job.current_stage = TTSStage.COMPLETED
        job.progress = 100
        job.output_file_path = output_file_path
        job.estimated_duration_seconds = estimated_duration_seconds
        job.completed_at = completed_at
        await session.flush()

    async def mark_failed(
        self,
        session: AsyncSession,
        job: Job,
        *,
        error_message: str,
        completed_at: datetime,
    ) -> None:
        job.status = JobStatus.FAILED
        job.current_stage = TTSStage.FAILED
        job.error_message = error_message[:4000]
        job.completed_at = completed_at
        await session.flush()

    async def mark_cancelled(self, session: AsyncSession, job: Job, completed_at: datetime) -> None:
        job.status = JobStatus.CANCELLED
        job.current_stage = TTSStage.CANCELLED
        job.completed_at = completed_at
        await session.flush()
