from __future__ import annotations

import time

from app.tts.runtime.types import CircuitState


class CircuitOpenError(RuntimeError):
    """Raised when an engine circuit is open."""


class CircuitBreaker:
    def __init__(self, *, failure_threshold: int, recovery_seconds: float) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be at least 1")
        if recovery_seconds <= 0:
            raise ValueError("recovery_seconds must be positive")
        self._failure_threshold = failure_threshold
        self._recovery_seconds = recovery_seconds
        self._failure_count = 0
        self._opened_at: float | None = None
        self._half_open_probe_in_progress = False

    @property
    def state(self) -> CircuitState:
        if self._opened_at is None:
            return CircuitState.CLOSED
        if time.monotonic() - self._opened_at >= self._recovery_seconds:
            return CircuitState.HALF_OPEN
        return CircuitState.OPEN

    def allow_request(self) -> None:
        state = self.state
        if state is CircuitState.OPEN:
            raise CircuitOpenError("Engine circuit is temporarily open")
        if state is CircuitState.HALF_OPEN:
            if self._half_open_probe_in_progress:
                raise CircuitOpenError("Engine circuit is waiting for a recovery probe")
            self._half_open_probe_in_progress = True

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None
        self._half_open_probe_in_progress = False

    def record_failure(self) -> None:
        self._half_open_probe_in_progress = False
        self._failure_count += 1
        if self._failure_count >= self._failure_threshold:
            self._opened_at = time.monotonic()

    def reset(self) -> None:
        self._failure_count = 0
        self._opened_at = None
        self._half_open_probe_in_progress = False
