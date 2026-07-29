from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TTSResult:
    output_path: Path
    duration_seconds: float
    chunk_count: int
