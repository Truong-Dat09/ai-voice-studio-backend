from app.core.enums import VoiceProvider
from app.schemas.commercial import (
    EngineConfigUpdateRequest,
    QuotaUpdateRequest,
    TTSModelCreateRequest,
)


def test_model_request_normalizes_core_fields() -> None:
    payload = TTSModelCreateRequest(
        provider=VoiceProvider.KOKORO,
        model_key="kokoro-v1",
        display_name="Kokoro v1",
        languages=["vi", "en"],
    )
    assert payload.model_key == "kokoro-v1"
    assert payload.is_enabled is True


def test_engine_config_accepts_retry_policy() -> None:
    payload = EngineConfigUpdateRequest(timeout_seconds=600, max_retries=3)
    assert payload.timeout_seconds == 600
    assert payload.max_retries == 3


def test_quota_request_requires_positive_concurrency() -> None:
    payload = QuotaUpdateRequest(
        monthly_character_limit=1_000_000,
        monthly_job_limit=100,
        storage_limit_bytes=10_000_000,
        max_concurrent_jobs=3,
    )
    assert payload.max_concurrent_jobs == 3
