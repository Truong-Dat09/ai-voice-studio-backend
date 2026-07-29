from __future__ import annotations

from uuid import uuid4

from app.schemas.job import JobDeleteResponse, JobSummaryResponse


def test_job_summary_schema() -> None:
    summary = JobSummaryResponse(
        total=7,
        queued=1,
        processing=1,
        merging=0,
        completed=3,
        failed=1,
        cancelled=1,
        total_characters=12345,
        total_estimated_duration_seconds=98.5,
        completed_with_artifact=2,
    )
    assert summary.total == 7
    assert summary.completed_with_artifact == 2


def test_job_delete_schema_defaults() -> None:
    job_id = uuid4()
    response = JobDeleteResponse(id=job_id)
    assert response.id == job_id
    assert response.deleted is True
    assert response.artifact_deleted is False
