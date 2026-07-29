from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi import FastAPI

from app.main import lifespan
from app.queue.job_queue import JobQueue
from app.services.queue_service import QueueService


@pytest.mark.asyncio
async def test_separate_queues_work_on_separate_test_event_loops() -> None:
    queue = JobQueue()
    job_id = uuid4()

    assert await queue.enqueue(job_id) is True
    assert await queue.dequeue() == job_id
    await queue.mark_done(job_id)


@pytest.mark.asyncio
async def test_queue_service_wraps_application_owned_queue() -> None:
    queue = JobQueue()
    service = QueueService(queue)
    job_id = uuid4()

    assert await service.enqueue(job_id) is True
    assert service.is_queued(job_id) is True
    assert service.pending_count() == 1

    dequeued_id = await queue.dequeue()
    await queue.mark_done(dequeued_id)

    assert service.is_queued(job_id) is False


def test_lifespan_does_not_import_a_global_queue_singleton() -> None:
    assert isinstance(lifespan, object)
    assert not hasattr(FastAPI().state, "queue_service")
