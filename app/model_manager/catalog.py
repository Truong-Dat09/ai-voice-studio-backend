from __future__ import annotations

from pathlib import Path

from app.model_manager.errors import ModelManifestError
from app.model_manager.manifest import load_manifest, save_manifest
from app.model_manager.types import ModelManifest


class ModelCatalog:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._root.mkdir(parents=True, exist_ok=True)

    def register(self, manifest: ModelManifest, *, replace: bool = False) -> None:
        path = self._path(manifest.model_id, manifest.version)
        if path.exists() and not replace:
            raise ModelManifestError(f"Manifest đã tồn tại: {manifest.model_id}@{manifest.version}")
        save_manifest(path, manifest)

    def get(self, model_id: str, version: str) -> ModelManifest:
        path = self._path(model_id, version)
        if not path.is_file():
            raise ModelManifestError(f"Không tìm thấy manifest: {model_id}@{version}")
        return load_manifest(path)

    def list(self) -> tuple[ModelManifest, ...]:
        manifests = [load_manifest(path) for path in sorted(self._root.glob("*/*.json"))]
        return tuple(manifests)

    def versions(self, model_id: str) -> tuple[str, ...]:
        directory = self._root / model_id
        if not directory.is_dir():
            return ()
        return tuple(sorted(path.stem for path in directory.glob("*.json")))

    def _path(self, model_id: str, version: str) -> Path:
        safe_model_id = model_id.replace("/", "_").replace("\\", "_")
        safe_version = version.replace("/", "_").replace("\\", "_")
        return self._root / safe_model_id / f"{safe_version}.json"
