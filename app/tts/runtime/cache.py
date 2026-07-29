from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypedDict, cast

from app.core.enums import OutputFormat
from app.tts.engine import SynthesisRequest, SynthesisResult

_CACHE_METADATA_VERSION: Final[int] = 1
_AUDIO_SUFFIX: Final[str] = ".audio"
_METADATA_SUFFIX: Final[str] = ".json"


class _CacheMetadata(TypedDict):
    version: int
    duration_seconds: float
    sample_rate: int
    output_format: str
    created_at: float
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class CacheStats:
    entries: int
    size_bytes: int
    hits: int
    misses: int
    corruptions: int = 0


class SynthesisCache:
    """Content-addressed synthesis cache with integrity and atomic writes."""

    def __init__(self, root: Path, *, enabled: bool = True) -> None:
        self._root = root.resolve()
        self._enabled = enabled
        self._hits = 0
        self._misses = 0
        self._corruptions = 0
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
        encoded = json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def restore(self, key: str, destination: Path) -> SynthesisResult | None:
        if not self._enabled:
            return None

        audio_path, metadata_path = self._entry_paths(key)
        if not audio_path.is_file() or not metadata_path.is_file():
            self._misses += 1
            return None

        try:
            metadata = self._read_metadata(metadata_path)
            if self._sha256(audio_path) != metadata["sha256"]:
                raise ValueError("cache audio checksum mismatch")
            if audio_path.stat().st_size != metadata["size_bytes"]:
                raise ValueError("cache audio size mismatch")

            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary_destination = self._temporary_path(destination)
            try:
                shutil.copy2(audio_path, temporary_destination)
                os.replace(temporary_destination, destination)
            finally:
                temporary_destination.unlink(missing_ok=True)
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
            self._remove_entry(audio_path, metadata_path)
            self._corruptions += 1
            self._misses += 1
            return None

        self._hits += 1
        return SynthesisResult(
            output_path=destination,
            duration_seconds=metadata["duration_seconds"],
            sample_rate=metadata["sample_rate"],
            output_format=OutputFormat(metadata["output_format"]),
        )

    def store(self, key: str, result: SynthesisResult) -> None:
        if not self._enabled:
            return
        if not result.output_path.is_file():
            raise FileNotFoundError(result.output_path)

        audio_path, metadata_path = self._entry_paths(key)
        temporary_audio = self._temporary_path(audio_path)
        temporary_metadata = self._temporary_path(metadata_path)
        try:
            shutil.copy2(result.output_path, temporary_audio)
            metadata = {
                "version": _CACHE_METADATA_VERSION,
                "duration_seconds": result.duration_seconds,
                "sample_rate": result.sample_rate,
                "output_format": result.output_format.value,
                "created_at": time.time(),
                "size_bytes": temporary_audio.stat().st_size,
                "sha256": self._sha256(temporary_audio),
            }
            temporary_metadata.write_text(
                json.dumps(metadata, sort_keys=True, separators=(",", ":")),
                encoding="utf-8",
            )
            os.replace(temporary_audio, audio_path)
            os.replace(temporary_metadata, metadata_path)
        finally:
            temporary_audio.unlink(missing_ok=True)
            temporary_metadata.unlink(missing_ok=True)

    def clear(self) -> int:
        keys: set[str] = set()
        for path in self._root.iterdir():
            if not path.is_file():
                continue
            if path.suffix in {_AUDIO_SUFFIX, _METADATA_SUFFIX}:
                keys.add(path.stem)
            path.unlink(missing_ok=True)
        return len(keys)

    def prune(self, *, max_age_seconds: float) -> int:
        if max_age_seconds <= 0:
            raise ValueError("max_age_seconds must be positive")
        cutoff = time.time() - max_age_seconds
        removed = 0
        for metadata_path in self._root.glob(f"*{_METADATA_SUFFIX}"):
            audio_path = metadata_path.with_suffix(_AUDIO_SUFFIX)
            try:
                metadata = self._read_metadata(metadata_path)
                created_at = metadata["created_at"]
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                created_at = 0.0
            if created_at >= cutoff:
                continue
            self._remove_entry(audio_path, metadata_path)
            removed += 1
        return removed

    def stats(self) -> CacheStats:
        audio_files = list(self._root.glob(f"*{_AUDIO_SUFFIX}"))
        return CacheStats(
            entries=len(audio_files),
            size_bytes=sum(path.stat().st_size for path in audio_files),
            hits=self._hits,
            misses=self._misses,
            corruptions=self._corruptions,
        )

    def _entry_paths(self, key: str) -> tuple[Path, Path]:
        if len(key) != 64 or any(character not in "0123456789abcdef" for character in key):
            raise ValueError("invalid cache key")
        return (
            self._root / f"{key}{_AUDIO_SUFFIX}",
            self._root / f"{key}{_METADATA_SUFFIX}",
        )

    @classmethod
    def _read_metadata(cls, path: Path) -> _CacheMetadata:
        value: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("cache metadata must be an object")
        return cls._validate_metadata(cast(dict[object, object], value))

    @classmethod
    def _validate_metadata(
        cls,
        metadata: dict[object, object],
    ) -> _CacheMetadata:
        version = cls._metadata_int(metadata, "version")
        if version != _CACHE_METADATA_VERSION:
            raise ValueError("unsupported cache metadata version")

        output_format = cls._metadata_str(metadata, "output_format")
        try:
            OutputFormat(output_format)
        except ValueError as exc:
            raise ValueError("invalid cache output format") from exc

        sha256 = cls._metadata_str(metadata, "sha256")
        if len(sha256) != 64 or any(
            character not in "0123456789abcdef" for character in sha256
        ):
            raise ValueError("invalid cache checksum")

        duration_seconds = cls._metadata_float(metadata, "duration_seconds")
        sample_rate = cls._metadata_int(metadata, "sample_rate")
        created_at = cls._metadata_float(metadata, "created_at")
        size_bytes = cls._metadata_int(metadata, "size_bytes")
        if duration_seconds < 0:
            raise ValueError("invalid cache duration")
        if sample_rate <= 0:
            raise ValueError("invalid cache sample rate")
        if created_at < 0:
            raise ValueError("invalid cache creation time")
        if size_bytes < 0:
            raise ValueError("invalid cache size")

        return {
            "version": version,
            "duration_seconds": duration_seconds,
            "sample_rate": sample_rate,
            "output_format": output_format,
            "created_at": created_at,
            "size_bytes": size_bytes,
            "sha256": sha256,
        }

    @staticmethod
    def _metadata_int(metadata: dict[object, object], key: str) -> int:
        value = metadata.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"cache metadata {key!r} must be an integer")
        return value

    @staticmethod
    def _metadata_float(metadata: dict[object, object], key: str) -> float:
        value = metadata.get(key)
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise ValueError(f"cache metadata {key!r} must be numeric")
        return float(value)

    @staticmethod
    def _metadata_str(metadata: dict[object, object], key: str) -> str:
        value = metadata.get(key)
        if not isinstance(value, str):
            raise ValueError(f"cache metadata {key!r} must be a string")
        return value

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _temporary_path(path: Path) -> Path:
        return path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")

    @staticmethod
    def _remove_entry(audio_path: Path, metadata_path: Path) -> None:
        audio_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
