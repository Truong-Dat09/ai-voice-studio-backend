from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from uuid import UUID


class QueuePriority(IntEnum):
    CRITICAL = 0
    HIGH = 25
    NORMAL = 50
    LOW = 75
    BULK = 100


@dataclass(frozen=True, slots=True)
class QueueSnapshot:
    ready: int
    delayed: int
    tracked: int
    paused: bool
    closing: bool = False
    unfinished: int = 0


@dataclass(frozen=True, slots=True)
class RetryRequest:
    job_id: UUID
    delay_seconds: float
    priority: QueuePriority = QueuePriority.HIGH
