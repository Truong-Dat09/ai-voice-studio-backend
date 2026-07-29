from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

from app.model_manager.archive import install_artifact
from app.model_manager.catalog import ModelCatalog
from app.model_manager.checksum import sha256_file
from app.model_manager.downloader import ModelDownloader
from app.model_manager.errors import (
    ModelChecksumError,
    ModelInstallationError,
    ModelManifestError,
)
from app.model_manager.types import ModelInstallation, ModelInstallationState, ModelManifest


class ModelManager:
    def __init__(
        self,
        root: Path,
        *,
        downloader: ModelDownloader | None = None,
    ) -> None:
        self._root = root
        self._catalog = ModelCatalog(root / "catalog")
        self._downloads = root / "downloads"
        self._installed = root / "installed"
        self._state_file = root / "state.json"
        self._downloader = downloader or ModelDownloader()
        self._locks: dict[str, asyncio.Lock] = {}
        for path in (self._downloads, self._installed):
            path.mkdir(parents=True, exist_ok=True)

    @property
    def catalog(self) -> ModelCatalog:
        return self._catalog

    async def install(
        self,
        model_id: str,
        version: str,
        *,
        activate: bool = True,
    ) -> ModelInstallation:
        key = f"{model_id}@{version}"
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            manifest = self._catalog.get(model_id, version)
            final_dir = self._version_dir(model_id, version)
            staging = final_dir.with_name(final_dir.name + ".staging")
            shutil.rmtree(staging, ignore_errors=True)
            staging.mkdir(parents=True, exist_ok=True)
            try:
                for artifact in manifest.artifacts:
                    downloaded = await self._downloader.download(
                        artifact.source,
                        self._downloads / model_id / version / artifact.filename,
                    )
                    actual = await asyncio.to_thread(sha256_file, downloaded)
                    if actual.lower() != artifact.sha256.lower():
                        raise ModelChecksumError(
                            f"SHA-256 không khớp cho {artifact.filename}: {actual}"
                        )
                    await asyncio.to_thread(
                        install_artifact,
                        downloaded,
                        staging,
                        artifact.archive_type,
                    )
                (staging / "manifest.json").write_text(
                    json.dumps(
                        {
                            "model_id": manifest.model_id,
                            "version": manifest.version,
                            "provider": manifest.provider,
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )
                shutil.rmtree(final_dir, ignore_errors=True)
                staging.replace(final_dir)
                if activate:
                    self.activate(model_id, version)
                return self.status(model_id, version)
            except Exception:
                shutil.rmtree(staging, ignore_errors=True)
                raise

    def uninstall(self, model_id: str, version: str) -> None:
        installation = self.status(model_id, version)
        if installation.active:
            raise ModelInstallationError("Không thể gỡ phiên bản model đang hoạt động")
        shutil.rmtree(self._version_dir(model_id, version), ignore_errors=True)

    def activate(self, model_id: str, version: str) -> None:
        installation = self.status(model_id, version)
        if installation.state is not ModelInstallationState.INSTALLED:
            raise ModelInstallationError("Chỉ có thể kích hoạt model đã cài hoàn chỉnh")
        state = self._load_state()
        state[model_id] = version
        self._save_state(state)

    def rollback(self, model_id: str) -> ModelInstallation:
        installed = [
            item
            for item in self.list_installations(model_id=model_id)
            if item.state is ModelInstallationState.INSTALLED
        ]
        active = self._load_state().get(model_id)
        candidates = [item for item in installed if item.version != active]
        if not candidates:
            raise ModelInstallationError("Không có phiên bản model trước đó để rollback")
        target = sorted(candidates, key=lambda item: item.version)[-1]
        self.activate(model_id, target.version)
        return self.status(model_id, target.version)

    def status(self, model_id: str, version: str) -> ModelInstallation:
        path = self._version_dir(model_id, version)
        installed = path.is_dir() and (path / "manifest.json").is_file()
        active = self._load_state().get(model_id) == version
        size = self._directory_size(path) if installed else 0
        return ModelInstallation(
            model_id=model_id,
            version=version,
            state=ModelInstallationState.INSTALLED if installed else ModelInstallationState.MISSING,
            path=path if installed else None,
            active=active and installed,
            installed_bytes=size,
        )

    def list_installations(self, *, model_id: str | None = None) -> tuple[ModelInstallation, ...]:
        roots = [self._installed / model_id] if model_id else sorted(self._installed.iterdir())
        result: list[ModelInstallation] = []
        for root in roots:
            if not root.is_dir():
                continue
            for version_dir in sorted(root.iterdir()):
                if version_dir.is_dir() and not version_dir.name.endswith(".staging"):
                    result.append(self.status(root.name, version_dir.name))
        return tuple(result)

    def prune_downloads(self) -> int:
        bytes_removed = self._directory_size(self._downloads)
        shutil.rmtree(self._downloads, ignore_errors=True)
        self._downloads.mkdir(parents=True, exist_ok=True)
        return bytes_removed

    def storage_usage(self) -> dict[str, int]:
        return {
            "downloads_bytes": self._directory_size(self._downloads),
            "installed_bytes": self._directory_size(self._installed),
            "total_bytes": self._directory_size(self._root),
        }

    def manifest(self, model_id: str, version: str) -> ModelManifest:
        return self._catalog.get(model_id, version)

    def _version_dir(self, model_id: str, version: str) -> Path:
        return self._installed / model_id / version

    def _load_state(self) -> dict[str, str]:
        if not self._state_file.is_file():
            return {}
        try:
            payload = json.loads(self._state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelManifestError(f"Không đọc được trạng thái model: {exc}") from exc
        return {str(key): str(value) for key, value in payload.items()}

    def _save_state(self, state: dict[str, str]) -> None:
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        temp = self._state_file.with_suffix(".tmp")
        temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(self._state_file)

    @staticmethod
    def _directory_size(path: Path) -> int:
        if not path.exists():
            return 0
        return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())
