from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import JobStatus, TTSStage
from app.core.timezone import utc_now


class JobEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    event: Literal["job.progress"] = "job.progress"
    job_id: UUID
    status: JobStatus
    stage: TTSStage
    progress: int = Field(ge=0, le=100)
    cancel_requested: bool = False
    output_file_path: str | None = None
    error_message: str | None = None
    estimated_duration_seconds: float | None = None
    occurred_at: datetime = Field(default_factory=utc_now)
