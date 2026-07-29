from __future__ import annotations

import asyncio
from uuid import UUID


class JobQueue:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[UUID | None] = asyncio.Queue()
        self._queued_ids: set[UUID] = set()
        self._lock = asyncio.Lock()

    async def enqueue(self, job_id: UUID) -> bool:
        async with self._lock:
            if job_id in self._queued_ids:
                return False

            self._queued_ids.add(job_id)
            await self._queue.put(job_id)
            return True

    async def dequeue(self) -> UUID | None:
        return await self._queue.get()

    async def mark_done(self, job_id: UUID | None) -> None:
        if job_id is not None:
            async with self._lock:
                self._queued_ids.discard(job_id)

        self._queue.task_done()

    async def shutdown(self, worker_count: int) -> None:
        for _ in range(worker_count):
            await self._queue.put(None)

    async def join(self) -> None:
        await self._queue.join()

    def size(self) -> int:
        return self._queue.qsize()

    def is_queued(self, job_id: UUID) -> bool:
        return job_id in self._queued_ids
