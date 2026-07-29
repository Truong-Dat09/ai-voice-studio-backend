from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ErrorCategory
from app.models.job import Job
from app.models.job_attempt import JobAttempt
from app.repositories.commercial_repository import CommercialRepository

_repository = CommercialRepository()


class ReliabilityService:
    async def start_attempt(
        self,
        session: AsyncSession,
        *,
        job: Job,
        timeout_seconds: int,
        started_at: datetime,
    ) -> JobAttempt:
        attempt = JobAttempt(
            job_id=job.id,
            attempt_number=await _repository.next_attempt_number(session, job.id),
            timeout_seconds=timeout_seconds,
            started_at=started_at,
        )
        session.add(attempt)
        await session.flush()
        return attempt

    async def finish_success(
        self, session: AsyncSession, *, attempt: JobAttempt, completed_at: datetime
    ) -> None:
        attempt.completed_at = completed_at
        await session.flush()

    async def finish_failure(
        self,
        session: AsyncSession,
        *,
        attempt: JobAttempt,
        completed_at: datetime,
        category: ErrorCategory,
        message: str,
        retryable: bool,
        dead_lettered: bool,
    ) -> None:
        attempt.completed_at = completed_at
        attempt.error_category = category
        attempt.error_message = message[:4000]
        attempt.retryable = retryable
        attempt.dead_lettered = dead_lettered
        await session.flush()

    @staticmethod
    def classify(exception: Exception) -> tuple[ErrorCategory, bool]:
        if isinstance(exception, TimeoutError):
            return ErrorCategory.TIMEOUT, True
        if isinstance(exception, OSError):
            return ErrorCategory.STORAGE, True
        if isinstance(exception, ValueError):
            return ErrorCategory.VALIDATION, False
        return ErrorCategory.INTERNAL, True
