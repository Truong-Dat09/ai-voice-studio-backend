from __future__ import annotations

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.queue.job_queue import JobQueue
from app.realtime.job_events import JobEventHub
from app.workers.job_processor import JobProcessor
from app.workers.job_worker import JobWorker
from app.workers.worker_registry import WorkerRegistry

logger = logging.getLogger("app.worker_manager")


class WorkerManager:
    def __init__(
        self,
        *,
        queue: JobQueue,
        session_factory: async_sessionmaker[AsyncSession],
        event_hub: JobEventHub,
        processor: JobProcessor,
        worker_count: int = 1,
        shutdown_timeout_seconds: float = 30.0,
        registry: WorkerRegistry | None = None,
    ) -> None:
        if worker_count < 1:
            raise ValueError("worker_count must be at least 1")
        if shutdown_timeout_seconds <= 0:
            raise ValueError("shutdown_timeout_seconds must be positive")

        self._queue = queue
        self._session_factory = session_factory
        self._event_hub = event_hub
        self._processor = processor
        self._worker_count = worker_count
        self._shutdown_timeout_seconds = shutdown_timeout_seconds
        self._registry = registry or WorkerRegistry()
        self._tasks: list[asyncio.Task[None]] = []

    async def start(self) -> None:
        if self._tasks:
            return

        for index in range(self._worker_count):
            worker = JobWorker(
                name=f"job-worker-{index + 1}",
                queue=self._queue,
                session_factory=self._session_factory,
                processor=self._processor,
                event_hub=self._event_hub,
                registry=self._registry,
            )
            self._tasks.append(
                asyncio.create_task(worker.run(), name=f"job-worker-{index + 1}")
            )

        logger.info("Started %s background worker(s)", self._worker_count)

    async def stop(self) -> None:
        if not self._tasks:
            return

        tasks = tuple(self._tasks)
        await self._queue.shutdown(len(tasks))
        try:
            await asyncio.wait_for(
                asyncio.gather(*tasks),
                timeout=self._shutdown_timeout_seconds,
            )
        except TimeoutError:
            logger.warning("Worker shutdown timed out; cancelling remaining workers")
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            self._tasks.clear()
        logger.info("Stopped background workers")

    @property
    def is_running(self) -> bool:
        return bool(self._tasks) and all(not task.done() for task in self._tasks)

    @property
    def worker_count(self) -> int:
        return self._worker_count

    @property
    def registry(self) -> WorkerRegistry:
        return self._registry
