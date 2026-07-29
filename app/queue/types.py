from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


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
