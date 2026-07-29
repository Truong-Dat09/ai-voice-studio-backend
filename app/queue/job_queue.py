from __future__ import annotations

import asyncio
from contextlib import suppress
from itertools import count
from uuid import UUID

from app.queue.types import QueuePriority, QueueSnapshot

QueueEntry = tuple[int, int, UUID | None]


class JobQueue:
    """In-process priority scheduler used by the application workers.

    The queue provides FIFO ordering inside a priority class, delayed delivery,
    duplicate suppression, cancellation and graceful shutdown. Database recovery
    remains the durable source of truth across process restarts.
    """

    def __init__(self) -> None:
        self._queue: asyncio.PriorityQueue[QueueEntry] = asyncio.PriorityQueue()
        self._tracked: set[UUID] = set()
        self._cancelled: set[UUID] = set()
        self._priorities: dict[UUID, int] = {}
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
            if self._closing or job_id in self._tracked:
                return False

            self._tracked.add(job_id)
            self._priorities[job_id] = numeric_priority
            if delay_seconds == 0:
                self._put_nowait(job_id, numeric_priority)
            else:
                self._delayed_tasks[job_id] = asyncio.create_task(
                    self._deliver_later(job_id, numeric_priority, delay_seconds),
                    name=f"delayed-job-{job_id}",
                )
            return True

    async def dequeue(self) -> UUID | None:
        while True:
            await self._resumed.wait()
            priority, _, job_id = await self._queue.get()
            if job_id is None:
                return None

            async with self._lock:
                current_priority = self._priorities.get(job_id)
                cancelled = job_id in self._cancelled

            if cancelled or current_priority != priority:
                self._queue.task_done()
                continue
            return job_id

    async def mark_done(self, job_id: UUID | None) -> None:
        if job_id is not None:
            async with self._lock:
                self._forget(job_id)
        self._queue.task_done()

    async def cancel(self, job_id: UUID) -> bool:
        """Cancel a ready or delayed item without blocking on heap removal."""
        async with self._lock:
            if job_id not in self._tracked:
                return False
            self._cancelled.add(job_id)
            delayed = self._delayed_tasks.pop(job_id, None)
            if delayed is not None:
                delayed.cancel()
                self._forget(job_id)

        if delayed is not None:
            with suppress(asyncio.CancelledError):
                await delayed
        return True

    async def reprioritize(
        self,
        job_id: UUID,
        priority: QueuePriority | int,
    ) -> bool:
        """Change priority for an already-ready item.

        A replacement heap entry is inserted and the stale entry is skipped by
        ``dequeue``. Delayed jobs keep their delivery time and receive the new
        priority when delivered.
        """
        numeric_priority = self._validate_priority(priority)
        async with self._lock:
            if job_id not in self._tracked or job_id in self._cancelled:
                return False
            self._priorities[job_id] = numeric_priority
            if job_id not in self._delayed_tasks:
                self._put_nowait(job_id, numeric_priority)
            return True

    async def shutdown(self, worker_count: int) -> None:
        if worker_count < 0:
            raise ValueError("worker_count must not be negative")

        async with self._lock:
            if self._closing:
                return
            self._closing = True
            delayed_tasks = tuple(self._delayed_tasks.values())
            delayed_ids = tuple(self._delayed_tasks)
            self._delayed_tasks.clear()
            for job_id in delayed_ids:
                self._forget(job_id)

        for task in delayed_tasks:
            task.cancel()
        for task in delayed_tasks:
            with suppress(asyncio.CancelledError):
                await task

        self._resumed.set()
        for _ in range(worker_count):
            self._put_nowait(None, -1)

    async def join(self) -> None:
        await self._queue.join()

    def pause(self) -> None:
        self._resumed.clear()

    def resume(self) -> None:
        self._resumed.set()

    def size(self) -> int:
        return self.snapshot().ready

    def is_queued(self, job_id: UUID) -> bool:
        return job_id in self._tracked and job_id not in self._cancelled

    def snapshot(self) -> QueueSnapshot:
        delayed = len(self._delayed_tasks)
        tracked = len(self._tracked - self._cancelled)
        # PriorityQueue may contain stale reprioritised/cancelled entries.
        ready = max(0, tracked - delayed)
        return QueueSnapshot(
            ready=ready,
            delayed=delayed,
            tracked=tracked,
            paused=not self._resumed.is_set(),
            closing=self._closing,
            unfinished=ready,
        )

    async def _deliver_later(self, job_id: UUID, priority: int, delay_seconds: float) -> None:
        try:
            await asyncio.sleep(delay_seconds)
            async with self._lock:
                if self._closing or job_id not in self._tracked:
                    self._forget(job_id)
                    return
                self._delayed_tasks.pop(job_id, None)
                effective_priority = self._priorities.get(job_id, priority)
                self._put_nowait(job_id, effective_priority)
        except asyncio.CancelledError:
            async with self._lock:
                self._delayed_tasks.pop(job_id, None)
            raise

    def _put_nowait(self, job_id: UUID | None, priority: int) -> None:
        self._queue.put_nowait((priority, next(self._sequence), job_id))

    def _forget(self, job_id: UUID) -> None:
        self._tracked.discard(job_id)
        self._cancelled.discard(job_id)
        self._priorities.pop(job_id, None)
        self._delayed_tasks.pop(job_id, None)

    @staticmethod
    def _validate_priority(priority: QueuePriority | int) -> int:
        numeric_priority = int(priority)
        if not 0 <= numeric_priority <= 100:
            raise ValueError("priority must be between 0 and 100")
        return numeric_priority
