from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

from app.core.enums import OutputFormat, VoiceProvider


@dataclass(slots=True)
class TTSContext:
    job_id: UUID
    text: str
    voice: str
    language: str
    engine: VoiceProvider
    output_format: OutputFormat
    speed: float
    volume: float
    sample_rate: int
    workspace: Path
    normalized_text: str = ""
    chunks: list[str] = field(default_factory=list)
