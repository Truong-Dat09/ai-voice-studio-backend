from __future__ import annotations

import asyncio
import hashlib
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from app.storage.audio_metadata import AudioMetadata, AudioMetadataReader
from app.storage.paths import StoragePaths

_SAFE_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")
_READ_SIZE = 1024 * 1024
_MEDIA_TYPES = {
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
}


class ArtifactError(Exception):
    """Base exception for output artifact operations."""


class ArtifactNotFoundError(ArtifactError):
    """Raised when an expected output artifact is missing."""


class UnsafeArtifactPathError(ArtifactError):
    """Raised when a stored path escapes the configured output directory."""


@dataclass(frozen=True, slots=True)
class AudioArtifact:
    path: Path
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    metadata: AudioMetadata | None


class ArtifactStorage:
    """Securely inspect and remove generated audio artifacts."""

    def __init__(
        self,
        paths: StoragePaths,
        metadata_reader: AudioMetadataReader | None = None,
    ) -> None:
        self._paths = paths
        self._paths.ensure()
        self._metadata_reader = metadata_reader or AudioMetadataReader()

    async def inspect(
        self,
        *,
        stored_path: str,
        title: str,
        job_id: UUID,
    ) -> AudioArtifact:
        path = self._resolve_output_path(stored_path)
        if not path.is_file():
            raise ArtifactNotFoundError("Không tìm thấy file âm thanh đã tạo")

        stat_result, checksum, metadata = await asyncio.gather(
            asyncio.to_thread(path.stat),
            asyncio.to_thread(self._calculate_sha256, path),
            asyncio.to_thread(self._metadata_reader.read, path),
        )
        suffix = path.suffix.lower() or ".wav"
        return AudioArtifact(
            path=path,
            filename=self._build_download_name(title=title, job_id=job_id, suffix=suffix),
            media_type=_MEDIA_TYPES.get(suffix, "application/octet-stream"),
            size_bytes=stat_result.st_size,
            sha256=checksum,
            metadata=metadata,
        )

    async def delete(self, *, stored_path: str, job_id: UUID) -> bool:
        path = self._resolve_output_path(stored_path)
        existed = path.is_file()
        if existed:
            await asyncio.to_thread(path.unlink)

        workspace = self._paths.jobs / str(job_id)
        if workspace.exists():
            await asyncio.to_thread(shutil.rmtree, workspace, True)
        return existed

    def _resolve_output_path(self, stored_path: str) -> Path:
        candidate = Path(stored_path)
        if not candidate.is_absolute():
            candidate = Path.cwd() / candidate
        resolved = candidate.resolve()
        output_root = self._paths.outputs.resolve()
        if not resolved.is_relative_to(output_root):
            raise UnsafeArtifactPathError(
                "Đường dẫn file âm thanh nằm ngoài thư mục lưu trữ cho phép"
            )
        return resolved

    @staticmethod
    def _calculate_sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as file_handle:
            while chunk := file_handle.read(_READ_SIZE):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _build_download_name(*, title: str, job_id: UUID, suffix: str) -> str:
        normalized = _SAFE_FILENAME_PATTERN.sub("-", title.strip()).strip("-._")
        base_name = normalized[:80] or "audio"
        return f"{base_name}-{job_id}{suffix}"
