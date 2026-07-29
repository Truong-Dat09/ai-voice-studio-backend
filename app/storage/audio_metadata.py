from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path


class AudioMetadataError(Exception):
    """Raised when audio metadata cannot be read safely."""


@dataclass(frozen=True, slots=True)
class AudioMetadata:
    duration_seconds: float
    sample_rate: int
    channels: int
    sample_width_bits: int
    frame_count: int


class AudioMetadataReader:
    """Read deterministic metadata from generated audio files."""

    def read(self, path: Path) -> AudioMetadata | None:
        suffix = path.suffix.lower()
        if suffix == ".wav":
            return self._read_wav(path)
        return None

    @staticmethod
    def _read_wav(path: Path) -> AudioMetadata:
        try:
            with wave.open(str(path), "rb") as source:
                frame_count = source.getnframes()
                sample_rate = source.getframerate()
                channels = source.getnchannels()
                sample_width_bits = source.getsampwidth() * 8
        except (EOFError, wave.Error) as exception:
            raise AudioMetadataError("File WAV không hợp lệ hoặc đã bị hỏng") from exception

        if sample_rate <= 0:
            raise AudioMetadataError("Sample rate của file WAV không hợp lệ")

        return AudioMetadata(
            duration_seconds=frame_count / sample_rate,
            sample_rate=sample_rate,
            channels=channels,
            sample_width_bits=sample_width_bits,
            frame_count=frame_count,
        )
