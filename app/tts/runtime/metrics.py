from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import VoiceProvider


@dataclass(slots=True)
class MutableEngineMetrics:
    success_count: int = 0
    failure_count: int = 0
    timeout_count: int = 0
    cache_hit_count: int = 0
    cache_miss_count: int = 0
    total_duration_ms: float = 0.0
    last_error: str | None = None

    @property
    def average_duration_ms(self) -> float:
        completed = self.success_count + self.failure_count
        if completed == 0:
            return 0.0
        return self.total_duration_ms / completed


class RuntimeMetrics:
    def __init__(self) -> None:
        self._values: dict[VoiceProvider, MutableEngineMetrics] = {}

    def for_provider(self, provider: VoiceProvider) -> MutableEngineMetrics:
        return self._values.setdefault(provider, MutableEngineMetrics())

    def record_success(self, provider: VoiceProvider, duration_ms: float) -> None:
        metrics = self.for_provider(provider)
        metrics.success_count += 1
        metrics.total_duration_ms += duration_ms
        metrics.last_error = None

    def record_failure(self, provider: VoiceProvider, duration_ms: float, error: str) -> None:
        metrics = self.for_provider(provider)
        metrics.failure_count += 1
        metrics.total_duration_ms += duration_ms
        metrics.last_error = error

    def record_timeout(self, provider: VoiceProvider) -> None:
        self.for_provider(provider).timeout_count += 1

    def record_cache_hit(self, provider: VoiceProvider) -> None:
        self.for_provider(provider).cache_hit_count += 1

    def record_cache_miss(self, provider: VoiceProvider) -> None:
        self.for_provider(provider).cache_miss_count += 1
