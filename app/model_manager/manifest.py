from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.model_manager.errors import ModelManifestError
from app.model_manager.types import ModelArchiveType, ModelArtifact, ModelManifest


def _require_text(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ModelManifestError(f"Trường manifest không hợp lệ: {key}")
    return value.strip()


def manifest_from_dict(payload: dict[str, Any]) -> ModelManifest:
    raw_artifacts = payload.get("artifacts")
    if not isinstance(raw_artifacts, list) or not raw_artifacts:
        raise ModelManifestError("Manifest phải có ít nhất một artifact")

    artifacts: list[ModelArtifact] = []
    for item in raw_artifacts:
        if not isinstance(item, dict):
            raise ModelManifestError("Artifact manifest không hợp lệ")
        size_raw = item.get("size_bytes")
        size_bytes = size_raw if isinstance(size_raw, int) else None
        archive_raw = item.get("archive_type", ModelArchiveType.FILE.value)
        try:
            archive_type = ModelArchiveType(str(archive_raw))
        except ValueError as exc:
            raise ModelManifestError(f"Archive type không hỗ trợ: {archive_raw}") from exc
        artifacts.append(
            ModelArtifact(
                filename=_require_text(item, "filename"),
                source=_require_text(item, "source"),
                sha256=_require_text(item, "sha256").lower(),
                size_bytes=size_bytes,
                archive_type=archive_type,
            )
        )

    return ModelManifest(
        model_id=_require_text(payload, "model_id"),
        provider=_require_text(payload, "provider"),
        version=_require_text(payload, "version"),
        display_name=_require_text(payload, "display_name"),
        artifacts=tuple(artifacts),
        license_name=str(payload.get("license_name", "")),
        description=str(payload.get("description", "")),
    )


def manifest_to_dict(manifest: ModelManifest) -> dict[str, Any]:
    return {
        "model_id": manifest.model_id,
        "provider": manifest.provider,
        "version": manifest.version,
        "display_name": manifest.display_name,
        "license_name": manifest.license_name,
        "description": manifest.description,
        "artifacts": [
            {
                "filename": item.filename,
                "source": item.source,
                "sha256": item.sha256,
                "size_bytes": item.size_bytes,
                "archive_type": item.archive_type.value,
            }
            for item in manifest.artifacts
        ],
    }


def load_manifest(path: Path) -> ModelManifest:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelManifestError(f"Không đọc được manifest {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ModelManifestError("Nội dung manifest phải là object JSON")
    return manifest_from_dict(payload)


def save_manifest(path: Path, manifest: ModelManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest_to_dict(manifest), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
