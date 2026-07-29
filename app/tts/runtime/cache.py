from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from app.core.enums import OutputFormat
from app.tts.engine import SynthesisRequest, SynthesisResult


@dataclass(frozen=True, slots=True)
class CacheStats:
    entries: int
    size_bytes: int
    hits: int
    misses: int


class SynthesisCache:
    def __init__(self, root: Path, *, enabled: bool = True) -> None:
        self._root = root.resolve()
        self._enabled = enabled
        self._hits = 0
        self._misses = 0
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def enabled(self) -> bool:
        return self._enabled

    def key_for(self, request: SynthesisRequest, *, provider: str) -> str:
        payload = {
            "provider": provider,
            "text": request.text,
            "sample_rate": request.sample_rate,
            "speed": request.speed,
            "volume": request.volume,
            "voice_id": request.voice_id,
            "language": request.language,
            "output_format": request.output_format.value,
            "pitch": request.pitch,
            "stability": request.stability,
            "similarity_boost": request.similarity_boost,
            "style_intensity": request.style_intensity,
            "use_speaker_boost": request.use_speaker_boost,
            "speaking_style": request.speaking_style.value,
            "emotion": request.emotion.value,
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def restore(self, key: str, destination: Path) -> SynthesisResult | None:
        if not self._enabled:
            return None
        audio_path = self._root / f"{key}.wav"
        metadata_path = self._root / f"{key}.json"
        if not audio_path.is_file() or not metadata_path.is_file():
            self._misses += 1
            return None
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(audio_path, destination)
        self._hits += 1
        return SynthesisResult(
            output_path=destination,
            duration_seconds=float(metadata["duration_seconds"]),
            sample_rate=int(metadata["sample_rate"]),
            output_format=request_output_format(str(metadata["output_format"])),
        )

    def store(self, key: str, result: SynthesisResult) -> None:
        if not self._enabled:
            return
        audio_path = self._root / f"{key}.wav"
        metadata_path = self._root / f"{key}.json"
        shutil.copy2(result.output_path, audio_path)
        metadata = {
            "duration_seconds": result.duration_seconds,
            "sample_rate": result.sample_rate,
            "output_format": result.output_format.value,
            "created_at": time.time(),
        }
        metadata_path.write_text(json.dumps(metadata, sort_keys=True), encoding="utf-8")

    def clear(self) -> int:
        removed = 0
        for path in self._root.glob("*"):
            if path.is_file():
                path.unlink(missing_ok=True)
                removed += 1
        return removed

    def prune(self, *, max_age_seconds: float) -> int:
        if max_age_seconds <= 0:
            raise ValueError("max_age_seconds must be positive")
        cutoff = time.time() - max_age_seconds
        removed = 0
        for metadata_path in self._root.glob("*.json"):
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                created_at = float(metadata.get("created_at", 0.0))
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                created_at = 0.0
            if created_at >= cutoff:
                continue
            audio_path = metadata_path.with_suffix(".wav")
            metadata_path.unlink(missing_ok=True)
            audio_path.unlink(missing_ok=True)
            removed += 1
        return removed

    def stats(self) -> CacheStats:
        audio_files = list(self._root.glob("*.wav"))
        return CacheStats(
            entries=len(audio_files),
            size_bytes=sum(path.stat().st_size for path in audio_files),
            hits=self._hits,
            misses=self._misses,
        )


def request_output_format(value: str) -> OutputFormat:
    return OutputFormat(value)
