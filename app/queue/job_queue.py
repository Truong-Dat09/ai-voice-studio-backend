from __future__ import annotations

import asyncio
from contextlib import suppress
from itertools import count
from uuid import UUID

from app.queue.types import QueuePriority, QueueSnapshot

QueueEntry = tuple[int, int, UUID | None]


class JobQueue:
    """Application-owned priority queue with duplicate suppression and delayed delivery."""

    def __init__(self) -> None:
        self._queue: asyncio.PriorityQueue[QueueEntry] = asyncio.PriorityQueue()
        self._queued_ids: set[UUID] = set()
        self._delayed_tasks: dict[UUID, asyncio.Task[None]] = {}
        self._sequence = count()
        self._lock = asyncio.Lock()
        self._resumed = asyncio.Event()
        self._resumed.set()
        self._closing = False

    async def enqueue(
        self,
        job_id: UUID,
        *,
        priority: QueuePriority | int = QueuePriority.NORMAL,
        delay_seconds: float = 0.0,
    ) -> bool:
        if delay_seconds < 0:
            raise ValueError("delay_seconds must not be negative")

        numeric_priority = self._validate_priority(priority)
        async with self._lock:
            if self._closing or job_id in self._queued_ids:
                return False

            self._queued_ids.add(job_id)
            if delay_seconds == 0:
                await self._put(job_id, numeric_priority)
            else:
                task = asyncio.create_task(
                    self._deliver_later(job_id, numeric_priority, delay_seconds),
                    name=f"delayed-job-{job_id}",
                )
                self._delayed_tasks[job_id] = task
            return True

    async def dequeue(self) -> UUID | None:
        await self._resumed.wait()
        _, _, job_id = await self._queue.get()
        return job_id

    async def mark_done(self, job_id: UUID | None) -> None:
        if job_id is not None:
            async with self._lock:
                self._queued_ids.discard(job_id)
                self._delayed_tasks.pop(job_id, None)

        self._queue.task_done()

    async def shutdown(self, worker_count: int) -> None:
        if worker_count < 0:
            raise ValueError("worker_count must not be negative")

        async with self._lock:
            self._closing = True
            delayed_ids = tuple(self._delayed_tasks)
            delayed_tasks = tuple(self._delayed_tasks.values())
            self._delayed_tasks.clear()
            self._queued_ids.difference_update(delayed_ids)

        for task in delayed_tasks:
            task.cancel()
        for task in delayed_tasks:
            with suppress(asyncio.CancelledError):
                await task

        self._resumed.set()
        for _ in range(worker_count):
            await self._put(None, -1)

    async def join(self) -> None:
        await self._queue.join()

    def pause(self) -> None:
        self._resumed.clear()

    def resume(self) -> None:
        self._resumed.set()

    def size(self) -> int:
        return self._queue.qsize()

    def is_queued(self, job_id: UUID) -> bool:
        return job_id in self._queued_ids

    def snapshot(self) -> QueueSnapshot:
        return QueueSnapshot(
            ready=self._queue.qsize(),
            delayed=len(self._delayed_tasks),
            tracked=len(self._queued_ids),
            paused=not self._resumed.is_set(),
        )

    async def _deliver_later(
        self,
        job_id: UUID,
        priority: int,
        delay_seconds: float,
    ) -> None:
        try:
            await asyncio.sleep(delay_seconds)
            async with self._lock:
                if self._closing or job_id not in self._queued_ids:
                    self._queued_ids.discard(job_id)
                    return
                self._delayed_tasks.pop(job_id, None)
                await self._put(job_id, priority)
        except asyncio.CancelledError:
            async with self._lock:
                self._queued_ids.discard(job_id)
                self._delayed_tasks.pop(job_id, None)
            raise

    async def _put(self, job_id: UUID | None, priority: int) -> None:
        await self._queue.put((priority, next(self._sequence), job_id))

    @staticmethod
    def _validate_priority(priority: QueuePriority | int) -> int:
        numeric_priority = int(priority)
        if not 0 <= numeric_priority <= 100:
            raise ValueError("priority must be between 0 and 100")
        return numeric_priority
