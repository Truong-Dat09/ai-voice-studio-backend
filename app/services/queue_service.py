from __future__ import annotations

from uuid import UUID

from app.queue.job_queue import JobQueue


class QueueService:
    def __init__(self, queue: JobQueue) -> None:
        self._queue = queue

    async def enqueue(self, job_id: UUID) -> bool:
        return await self._queue.enqueue(job_id)

    def is_queued(self, job_id: UUID) -> bool:
        return self._queue.is_queued(job_id)

    def pending_count(self) -> int:
        return self._queue.size()
