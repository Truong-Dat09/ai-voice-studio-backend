from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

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
                if await queue_service.enqueue(job.id):
                    recovered += 1

        if recovered:
            logger.info("Recovered %s unfinished job(s)", recovered)
        return recovered
