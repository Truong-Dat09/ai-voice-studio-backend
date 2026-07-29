from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from app.queue.job_queue import JobQueue
from app.queue.types import QueuePriority
from app.services.queue_service import QueueService
from app.workers.job_worker import JobWorker


@pytest.mark.asyncio
async def test_priority_and_fifo_ordering() -> None:
    queue = JobQueue()
    normal_one = uuid4()
    high = uuid4()
    normal_two = uuid4()

    assert await queue.enqueue(normal_one) is True
    assert await queue.enqueue(high, priority=QueuePriority.HIGH) is True
    assert await queue.enqueue(normal_two) is True

    assert await queue.dequeue() == high
    await queue.mark_done(high)
    assert await queue.dequeue() == normal_one
    await queue.mark_done(normal_one)
    assert await queue.dequeue() == normal_two
    await queue.mark_done(normal_two)


@pytest.mark.asyncio
async def test_delayed_delivery_and_snapshot() -> None:
    queue = JobQueue()
    job_id = uuid4()

    assert await queue.enqueue(job_id, delay_seconds=0.02) is True
    assert queue.snapshot().delayed == 1
    assert queue.snapshot().ready == 0

    await asyncio.sleep(0.04)
    assert queue.snapshot().delayed == 0
    assert await queue.dequeue() == job_id
    await queue.mark_done(job_id)


@pytest.mark.asyncio
async def test_cancel_ready_job_skips_stale_heap_entry() -> None:
    queue = JobQueue()
    cancelled = uuid4()
    active = uuid4()

    await queue.enqueue(cancelled, priority=QueuePriority.HIGH)
    await queue.enqueue(active)
    assert await queue.cancel(cancelled) is True
    assert queue.is_queued(cancelled) is False

    assert await queue.dequeue() == active
    await queue.mark_done(active)


@pytest.mark.asyncio
async def test_cancel_delayed_job_releases_tracking() -> None:
    queue = JobQueue()
    job_id = uuid4()

    await queue.enqueue(job_id, delay_seconds=10)
    assert await queue.cancel(job_id) is True
    assert queue.is_queued(job_id) is False
    assert queue.snapshot().delayed == 0
    assert queue.snapshot().tracked == 0


@pytest.mark.asyncio
async def test_reprioritize_ready_job() -> None:
    queue = JobQueue()
    first = uuid4()
    promoted = uuid4()

    await queue.enqueue(first, priority=QueuePriority.NORMAL)
    await queue.enqueue(promoted, priority=QueuePriority.BULK)
    assert await queue.reprioritize(promoted, QueuePriority.CRITICAL) is True

    assert await queue.dequeue() == promoted
    await queue.mark_done(promoted)
    assert await queue.dequeue() == first
    await queue.mark_done(first)


@pytest.mark.asyncio
async def test_pause_blocks_delivery_until_resume() -> None:
    queue = JobQueue()
    job_id = uuid4()
    await queue.enqueue(job_id)
    queue.pause()

    pending = asyncio.create_task(queue.dequeue())
    await asyncio.sleep(0)
    assert pending.done() is False

    queue.resume()
    assert await pending == job_id
    await queue.mark_done(job_id)


@pytest.mark.asyncio
async def test_service_exposes_scheduling_controls() -> None:
    queue = JobQueue()
    service = QueueService(queue)
    job_id = uuid4()

    assert await service.enqueue(job_id, priority=QueuePriority.LOW) is True
    assert await service.reprioritize(job_id, QueuePriority.HIGH) is True
    assert service.pending_count() == 1
    assert await service.cancel(job_id) is True


@pytest.mark.parametrize(
    ("attempt", "expected"),
    [(1, 1.0), (2, 2.0), (3, 4.0), (10, 60.0)],
)
def test_retry_backoff_is_exponential_and_capped(attempt: int, expected: float) -> None:
    assert JobWorker._retry_delay(attempt) == expected
