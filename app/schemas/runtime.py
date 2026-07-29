from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import VoiceProvider
from app.tts.runtime.types import CircuitState


class EngineRuntimeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: VoiceProvider
    circuit_state: CircuitState
    active_requests: int
    max_concurrency: int
    success_count: int
    failure_count: int
    timeout_count: int
    cache_hit_count: int
    cache_miss_count: int
    average_duration_ms: float
    last_error: str | None


class CacheStatsResponse(BaseModel):
    entries: int
    size_bytes: int
    hits: int
    misses: int


class CachePruneRequest(BaseModel):
    max_age_hours: float = Field(default=168.0, gt=0.0, le=8760.0)


class MaintenanceResponse(BaseModel):
    affected_entries: int
