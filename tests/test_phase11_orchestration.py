from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.routing import APIRoute
from pydantic import ValidationError

from app.main import create_application
from app.queue.job_queue import JobQueue
from app.schemas.job import JobCreateRequest
from app.workers.worker_registry import WorkerRegistry, WorkerState


def test_phase11_routes_are_registered() -> None:
    app = create_application()
    routes = {
        (route.path, tuple(sorted(route.methods)))
        for route in app.routes
        if isinstance(route, APIRoute)
    }

    assert ("/api/v1/orchestration/status", ("GET",)) in routes
    assert ("/api/v1/orchestration/queue/pause", ("POST",)) in routes
    assert ("/api/v1/orchestration/queue/resume", ("POST",)) in routes


def test_job_create_supports_priority_schedule_and_attempt_policy() -> None:
    scheduled_for = datetime.now(timezone.utc) + timedelta(minutes=10)
    payload = JobCreateRequest(
        title="Scheduled narration",
        text="Nội dung kiểm thử Phase 11",
        priority=25,
        scheduled_for=scheduled_for,
        max_attempts=5,
    )

    assert payload.priority == 25
    assert payload.scheduled_for == scheduled_for
    assert payload.max_attempts == 5


def test_job_schedule_requires_timezone() -> None:
    with pytest.raises(ValidationError):
        JobCreateRequest(
            title="Invalid schedule",
            text="Nội dung",
            scheduled_for=datetime.now(),
        )


@pytest.mark.asyncio
async def test_delayed_priority_queue_snapshot() -> None:
    queue = JobQueue()
    job_id = uuid4()

    assert await queue.enqueue(job_id, priority=25, delay_seconds=60)
    snapshot = queue.snapshot()
    assert snapshot.delayed == 1
    assert snapshot.ready == 0
    assert snapshot.tracked == 1
    assert await queue.cancel(job_id)


@pytest.mark.asyncio
async def test_worker_registry_tracks_health_and_results() -> None:
    registry = WorkerRegistry()
    job_id = uuid4()

    await registry.register("worker-1")
    await registry.mark_idle("worker-1")
    await registry.mark_busy("worker-1", job_id)
    await registry.record_success("worker-1")

    [snapshot] = await registry.snapshots()
    assert snapshot.state is WorkerState.BUSY
    assert snapshot.current_job_id == job_id
    assert snapshot.completed_jobs == 1
    assert snapshot.failed_jobs == 0

    await registry.mark_stopped("worker-1")
    [stopped] = await registry.snapshots()
    assert stopped.state is WorkerState.STOPPED
