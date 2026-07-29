from __future__ import annotations

from uuid import uuid4

import pytest

from app.main import app
from app.queue.job_queue import JobQueue
from app.schemas.job import JobCreateRequest


@pytest.mark.asyncio
async def test_job_queue_rejects_duplicate_job_ids() -> None:
    queue = JobQueue()
    job_id = uuid4()

    assert await queue.enqueue(job_id) is True
    assert await queue.enqueue(job_id) is False
    assert queue.is_queued(job_id) is True
    assert queue.size() == 1

    dequeued_id = await queue.dequeue()
    await queue.mark_done(dequeued_id)

    assert dequeued_id == job_id
    assert queue.is_queued(job_id) is False


@pytest.mark.asyncio
async def test_job_queue_shutdown_uses_sentinel() -> None:
    queue = JobQueue()

    await queue.shutdown(worker_count=1)
    sentinel = await queue.dequeue()
    await queue.mark_done(sentinel)

    assert sentinel is None


def test_job_create_request_normalizes_title() -> None:
    payload = JobCreateRequest(
        title="  Chuyển   văn bản   thành giọng đọc  ",
        text="Nội dung kiểm tra",
    )

    assert payload.title == "Chuyển văn bản thành giọng đọc"


def test_create_job_route_is_registered() -> None:
    routes = {
        (route.path, method) for route in app.routes for method in getattr(route, "methods", set())
    }

    assert ("/api/v1/jobs", "POST") in routes
