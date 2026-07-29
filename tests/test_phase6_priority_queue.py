from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from app.queue.job_queue import JobQueue
from app.queue.types import QueuePriority
from app.services.queue_service import QueueService


@pytest.mark.asyncio
async def test_priority_queue_dequeues_high_priority_first() -> None:
    queue = JobQueue()
    low_id = uuid4()
    critical_id = uuid4()
    normal_id = uuid4()

    assert await queue.enqueue(low_id, priority=QueuePriority.LOW)
    assert await queue.enqueue(critical_id, priority=QueuePriority.CRITICAL)
    assert await queue.enqueue(normal_id, priority=QueuePriority.NORMAL)

    assert await queue.dequeue() == critical_id
    await queue.mark_done(critical_id)
    assert await queue.dequeue() == normal_id
    await queue.mark_done(normal_id)
    assert await queue.dequeue() == low_id
    await queue.mark_done(low_id)


@pytest.mark.asyncio
async def test_equal_priority_preserves_fifo_order() -> None:
    queue = JobQueue()
    first_id = uuid4()
    second_id = uuid4()

    assert await queue.enqueue(first_id)
    assert await queue.enqueue(second_id)

    assert await queue.dequeue() == first_id
    await queue.mark_done(first_id)
    assert await queue.dequeue() == second_id
    await queue.mark_done(second_id)


@pytest.mark.asyncio
async def test_delayed_job_is_tracked_before_delivery() -> None:
    queue = JobQueue()
    job_id = uuid4()

    assert await queue.enqueue(job_id, delay_seconds=0.01)
    snapshot = queue.snapshot()
    assert snapshot.ready == 0
    assert snapshot.delayed == 1
    assert snapshot.tracked == 1

    await asyncio.sleep(0.02)
    assert await queue.dequeue() == job_id
    await queue.mark_done(job_id)
    assert queue.snapshot().tracked == 0


@pytest.mark.asyncio
async def test_pause_blocks_dequeue_until_resume() -> None:
    queue = JobQueue()
    job_id = uuid4()
    assert await queue.enqueue(job_id)
    queue.pause()

    dequeue_task = asyncio.create_task(queue.dequeue())
    await asyncio.sleep(0)
    assert not dequeue_task.done()

    queue.resume()
    assert await dequeue_task == job_id
    await queue.mark_done(job_id)


@pytest.mark.asyncio
async def test_shutdown_cancels_delayed_jobs_and_releases_worker() -> None:
    queue = JobQueue()
    delayed_id = uuid4()
    assert await queue.enqueue(delayed_id, delay_seconds=60)

    await queue.shutdown(worker_count=1)
    assert await queue.dequeue() is None
    await queue.mark_done(None)
    assert not queue.is_queued(delayed_id)


@pytest.mark.asyncio
async def test_queue_service_exposes_control_plane_snapshot() -> None:
    queue = JobQueue()
    service = QueueService(queue)
    service.pause()

    snapshot = service.snapshot()
    assert snapshot.paused is True
    assert snapshot.ready == 0

    service.resume()
    assert service.snapshot().paused is False


@pytest.mark.asyncio
async def test_queue_rejects_invalid_priority_and_delay() -> None:
    queue = JobQueue()

    with pytest.raises(ValueError, match="priority"):
        await queue.enqueue(uuid4(), priority=101)

    with pytest.raises(ValueError, match="delay_seconds"):
        await queue.enqueue(uuid4(), delay_seconds=-1)
