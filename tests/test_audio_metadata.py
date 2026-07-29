from __future__ import annotations

import wave
from pathlib import Path

import pytest

from app.storage.audio_metadata import AudioMetadataError, AudioMetadataReader


def _write_wav(path: Path, *, sample_rate: int = 24000, frames: int = 12000) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(b"\x00\x00" * frames)


def test_audio_metadata_reader_reads_wav(tmp_path: Path) -> None:
    path = tmp_path / "sample.wav"
    _write_wav(path)

    metadata = AudioMetadataReader().read(path)

    assert metadata is not None
    assert metadata.duration_seconds == 0.5
    assert metadata.sample_rate == 24000
    assert metadata.channels == 1
    assert metadata.sample_width_bits == 16
    assert metadata.frame_count == 12000


def test_audio_metadata_reader_returns_none_for_unknown_format(tmp_path: Path) -> None:
    path = tmp_path / "sample.mp3"
    path.write_bytes(b"not-an-mp3")

    assert AudioMetadataReader().read(path) is None


def test_audio_metadata_reader_rejects_invalid_wav(tmp_path: Path) -> None:
    path = tmp_path / "broken.wav"
    path.write_bytes(b"broken")

    with pytest.raises(AudioMetadataError):
        AudioMetadataReader().read(path)
