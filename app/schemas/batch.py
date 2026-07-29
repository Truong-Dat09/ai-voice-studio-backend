from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.job import JobCreateRequest, JobResponse


class BatchJobCreateRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    jobs: list[JobCreateRequest] = Field(min_length=1, max_length=50)


class BatchJobCreateResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    created_count: int = Field(ge=1)
    total_characters: int = Field(ge=1)
    jobs: list[JobResponse]
