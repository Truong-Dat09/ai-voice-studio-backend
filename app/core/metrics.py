from __future__ import annotations

import asyncio
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MetricsSnapshot:
    requests_total: int
    requests_in_flight: int
    responses_by_status: dict[int, int]
    request_duration_seconds_sum: float


class ApplicationMetrics:
    """Small dependency-free metrics registry suitable for one backend process."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._requests_total = 0
        self._requests_in_flight = 0
        self._responses_by_status: Counter[int] = Counter()
        self._request_duration_seconds_sum = 0.0

    async def request_started(self) -> None:
        async with self._lock:
            self._requests_total += 1
            self._requests_in_flight += 1

    async def request_finished(self, *, status_code: int, duration_seconds: float) -> None:
        async with self._lock:
            self._requests_in_flight = max(0, self._requests_in_flight - 1)
            self._responses_by_status[status_code] += 1
            self._request_duration_seconds_sum += max(0.0, duration_seconds)

    async def snapshot(self) -> MetricsSnapshot:
        async with self._lock:
            return MetricsSnapshot(
                requests_total=self._requests_total,
                requests_in_flight=self._requests_in_flight,
                responses_by_status=dict(self._responses_by_status),
                request_duration_seconds_sum=self._request_duration_seconds_sum,
            )

    async def render_prometheus(self) -> str:
        snapshot = await self.snapshot()
        lines = [
            "# HELP ai_voice_studio_http_requests_total Total HTTP requests.",
            "# TYPE ai_voice_studio_http_requests_total counter",
            f"ai_voice_studio_http_requests_total {snapshot.requests_total}",
            "# HELP ai_voice_studio_http_requests_in_flight Current in-flight requests.",
            "# TYPE ai_voice_studio_http_requests_in_flight gauge",
            f"ai_voice_studio_http_requests_in_flight {snapshot.requests_in_flight}",
            "# HELP ai_voice_studio_http_request_duration_seconds_sum Sum of request durations.",
            "# TYPE ai_voice_studio_http_request_duration_seconds_sum counter",
            (
                "ai_voice_studio_http_request_duration_seconds_sum "
                f"{snapshot.request_duration_seconds_sum:.9f}"
            ),
            "# HELP ai_voice_studio_http_responses_total HTTP responses by status code.",
            "# TYPE ai_voice_studio_http_responses_total counter",
        ]
        for status_code, count in sorted(snapshot.responses_by_status.items()):
            lines.append(
                f'ai_voice_studio_http_responses_total{{status="{status_code}"}} {count}'
            )
        return "\n".join(lines) + "\n"


application_metrics = ApplicationMetrics()
