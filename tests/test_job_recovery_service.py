from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest

from app.queue.job_queue import JobQueue
from app.services.job_recovery_service import JobRecoveryService
from app.services.queue_service import QueueService


@dataclass
class RecoverableJob:
    id: UUID


class FakeRepository:
    def __init__(self, jobs: list[RecoverableJob]) -> None:
        self.jobs = jobs
        self.recovered: list[UUID] = []

    async def list_recoverable(self, session: object) -> list[RecoverableJob]:
        return self.jobs

    async def recover_interrupted(self, session: object, job: RecoverableJob) -> None:
        self.recovered.append(job.id)


class FakeSession:
    async def __aenter__(self) -> FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def commit(self) -> None:
        return None


class FakeSessionFactory:
    def __call__(self) -> FakeSession:
        return FakeSession()


@pytest.mark.asyncio
async def test_recovery_resets_and_enqueues_unfinished_jobs() -> None:
    jobs = [RecoverableJob(uuid4()), RecoverableJob(uuid4())]
    repository = FakeRepository(jobs)
    queue = JobQueue()
    service = JobRecoveryService(repository=repository)  # type: ignore[arg-type]

    count = await service.recover(
        session_factory=FakeSessionFactory(),  # type: ignore[arg-type]
        queue_service=QueueService(queue),
    )

    assert count == 2
    assert repository.recovered == [job.id for job in jobs]
    assert queue.size() == 2
