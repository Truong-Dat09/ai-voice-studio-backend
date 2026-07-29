from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.enums import OutputFormat, VoiceProvider
from app.schemas.job import JobCreateRequest


def test_job_create_request_defaults() -> None:
    payload = JobCreateRequest(title=" Bài đọc ", text=" Xin chào ")
    assert payload.title == "Bài đọc"
    assert payload.text == "Xin chào"
    assert payload.engine is VoiceProvider.DEVELOPMENT
    assert payload.output_format is OutputFormat.WAV
    assert payload.sample_rate == 24000


def test_job_create_request_rejects_invalid_speed() -> None:
    with pytest.raises(ValidationError):
        JobCreateRequest(title="Bài đọc", text="Xin chào", speed=3.0)
