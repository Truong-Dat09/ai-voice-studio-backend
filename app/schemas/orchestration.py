from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.workers.worker_registry import WorkerState


class QueueOperationsResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    ready: int = Field(ge=0)
    delayed: int = Field(ge=0)
    tracked: int = Field(ge=0)
    paused: bool
    closing: bool
    unfinished: int = Field(ge=0)


class WorkerHealthResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    name: str
    state: WorkerState
    current_job_id: UUID | None
    started_at: datetime
    heartbeat_at: datetime
    completed_jobs: int = Field(ge=0)
    failed_jobs: int = Field(ge=0)


class OrchestrationStatusResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    queue: QueueOperationsResponse
    workers: list[WorkerHealthResponse]
    healthy_workers: int = Field(ge=0)
    busy_workers: int = Field(ge=0)
