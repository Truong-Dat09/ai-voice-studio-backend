from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.timezone import ensure_utc, utc_now
from app.repositories.job_repository import JobRepository
from app.services.queue_service import QueueService

logger = logging.getLogger("app.job_recovery")


class JobRecoveryService:
    """Restores unfinished jobs after an unclean application shutdown."""

    def __init__(self, repository: JobRepository | None = None) -> None:
        self._repository = repository or JobRepository()

    async def recover(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        queue_service: QueueService,
    ) -> int:
        async with session_factory() as session:
            jobs = await self._repository.list_recoverable(session)
            for job in jobs:
                await self._repository.recover_interrupted(session, job)
            await session.commit()

            recovered = 0
            for job in jobs:
                scheduled_for = getattr(job, "scheduled_for", None)
                priority = getattr(job, "priority", 50)
                delay_seconds = (
                    max(0.0, (ensure_utc(scheduled_for) - utc_now()).total_seconds())
                    if scheduled_for is not None
                    else 0.0
                )
                if await queue_service.enqueue(
                    job.id, priority=priority, delay_seconds=delay_seconds
                ):
                    recovered += 1

        if recovered:
            logger.info("Recovered %s unfinished job(s)", recovered)
        return recovered
