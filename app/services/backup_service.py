from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True, slots=True)
class BackupManifest:
    created_at: str
    source: str
    archive: str
    sha256: str
    bytes: int


class BackupService:
    """Creates deterministic storage archives with integrity manifests."""

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def create_storage_backup(self, source: Path, destination_directory: Path) -> BackupManifest:
        if not source.exists() or not source.is_dir():
            raise FileNotFoundError(f"Storage source does not exist: {source}")

        destination_directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive_base = destination_directory / f"storage-{timestamp}"
        archive = Path(shutil.make_archive(str(archive_base), "zip", root_dir=source))
        manifest = BackupManifest(
            created_at=datetime.now(timezone.utc).isoformat(),
            source=str(source.resolve()),
            archive=str(archive.resolve()),
            sha256=self._sha256(archive),
            bytes=archive.stat().st_size,
        )
        manifest_path = archive.with_suffix(".manifest.json")
        manifest_path.write_text(
            json.dumps(asdict(manifest), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return manifest

    def verify_backup(self, archive: Path, expected_sha256: str) -> bool:
        return archive.is_file() and self._sha256(archive) == expected_sha256.lower()
