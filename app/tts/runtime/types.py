from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from app.core.enums import VoiceProvider


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_delay_seconds: float = 0.15
    max_delay_seconds: float = 2.0
    multiplier: float = 2.0

    def delay_for_attempt(self, attempt: int) -> float:
        if attempt < 1:
            raise ValueError("attempt must be at least 1")
        delay = self.initial_delay_seconds * (self.multiplier ** (attempt - 1))
        return min(delay, self.max_delay_seconds)


@dataclass(frozen=True, slots=True)
class RuntimePolicy:
    timeout_seconds: float = 120.0
    max_concurrency_per_engine: int = 2
    circuit_failure_threshold: int = 5
    circuit_recovery_seconds: float = 30.0
    cache_enabled: bool = True
    retry: RetryPolicy = field(default_factory=RetryPolicy)


@dataclass(frozen=True, slots=True)
class EngineRuntimeSnapshot:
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
