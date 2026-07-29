from __future__ import annotations

from uuid import UUID

from app.queue.job_queue import JobQueue
from app.queue.types import QueuePriority, QueueSnapshot


class QueueService:
    def __init__(self, queue: JobQueue) -> None:
        self._queue = queue

    async def enqueue(
        self,
        job_id: UUID,
        *,
        priority: QueuePriority | int = QueuePriority.NORMAL,
        delay_seconds: float = 0.0,
    ) -> bool:
        return await self._queue.enqueue(
            job_id,
            priority=priority,
            delay_seconds=delay_seconds,
        )

    async def cancel(self, job_id: UUID) -> bool:
        return await self._queue.cancel(job_id)

    async def reprioritize(self, job_id: UUID, priority: QueuePriority | int) -> bool:
        return await self._queue.reprioritize(job_id, priority)

    def is_queued(self, job_id: UUID) -> bool:
        return self._queue.is_queued(job_id)

    def pending_count(self) -> int:
        return self._queue.size()

    def pause(self) -> None:
        self._queue.pause()

    def resume(self) -> None:
        self._queue.resume()

    def snapshot(self) -> QueueSnapshot:
        return self._queue.snapshot()
