import pytest
from pydantic import ValidationError

from app.schemas.batch import BatchJobCreateRequest
from app.schemas.job import JobCreateRequest


def test_batch_accepts_multiple_jobs() -> None:
    payload = BatchJobCreateRequest(
        jobs=[
            JobCreateRequest(title="Một", text="Xin chào"),
            JobCreateRequest(title="Hai", text="Tạm biệt"),
        ]
    )
    assert len(payload.jobs) == 2


def test_batch_rejects_empty_jobs() -> None:
    with pytest.raises(ValidationError):
        BatchJobCreateRequest(jobs=[])
