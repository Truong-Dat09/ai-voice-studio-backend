from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID


class WorkerState(str, Enum):
    STARTING = "starting"
    IDLE = "idle"
    BUSY = "busy"
    STOPPING = "stopping"
    STOPPED = "stopped"


@dataclass(frozen=True, slots=True)
class WorkerSnapshot:
    name: str
    state: WorkerState
    current_job_id: UUID | None
    started_at: datetime
    heartbeat_at: datetime
    completed_jobs: int
    failed_jobs: int


@dataclass(slots=True)
class _WorkerRecord:
    name: str
    state: WorkerState
    current_job_id: UUID | None
    started_at: datetime
    heartbeat_at: datetime
    completed_jobs: int = 0
    failed_jobs: int = 0


class WorkerRegistry:
    """Concurrency-safe runtime registry for worker health and activity."""

    def __init__(self) -> None:
        self._records: dict[str, _WorkerRecord] = {}
        self._lock = asyncio.Lock()

    async def register(self, name: str) -> None:
        now = datetime.now(timezone.utc)
        async with self._lock:
            self._records[name] = _WorkerRecord(
                name=name,
                state=WorkerState.STARTING,
                current_job_id=None,
                started_at=now,
                heartbeat_at=now,
            )

    async def mark_idle(self, name: str) -> None:
        await self._update(name, state=WorkerState.IDLE, current_job_id=None)

    async def mark_busy(self, name: str, job_id: UUID) -> None:
        await self._update(name, state=WorkerState.BUSY, current_job_id=job_id)

    async def mark_stopping(self, name: str) -> None:
        await self._update(name, state=WorkerState.STOPPING, current_job_id=None)

    async def mark_stopped(self, name: str) -> None:
        await self._update(name, state=WorkerState.STOPPED, current_job_id=None)

    async def record_success(self, name: str) -> None:
        async with self._lock:
            record = self._require(name)
            record.completed_jobs += 1
            record.heartbeat_at = datetime.now(timezone.utc)

    async def record_failure(self, name: str) -> None:
        async with self._lock:
            record = self._require(name)
            record.failed_jobs += 1
            record.heartbeat_at = datetime.now(timezone.utc)

    async def heartbeat(self, name: str) -> None:
        async with self._lock:
            self._require(name).heartbeat_at = datetime.now(timezone.utc)

    async def snapshots(self) -> list[WorkerSnapshot]:
        async with self._lock:
            return [self._snapshot(record) for record in self._records.values()]

    async def _update(
        self,
        name: str,
        *,
        state: WorkerState,
        current_job_id: UUID | None,
    ) -> None:
        async with self._lock:
            record = self._require(name)
            record.state = state
            record.current_job_id = current_job_id
            record.heartbeat_at = datetime.now(timezone.utc)

    def _require(self, name: str) -> _WorkerRecord:
        try:
            return self._records[name]
        except KeyError as exception:
            raise KeyError(f"Worker is not registered: {name}") from exception

    @staticmethod
    def _snapshot(record: _WorkerRecord) -> WorkerSnapshot:
        return WorkerSnapshot(
            name=record.name,
            state=record.state,
            current_job_id=record.current_job_id,
            started_at=record.started_at,
            heartbeat_at=record.heartbeat_at,
            completed_jobs=record.completed_jobs,
            failed_jobs=record.failed_jobs,
        )
