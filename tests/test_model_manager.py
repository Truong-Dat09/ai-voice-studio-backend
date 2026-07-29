from __future__ import annotations

import hashlib
import io
import zipfile
from pathlib import Path

import pytest

from app.model_manager import (
    ModelArchiveType,
    ModelArtifact,
    ModelChecksumError,
    ModelInstallationError,
    ModelInstallationState,
    ModelManager,
    ModelManifest,
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _manifest(source: Path, *, version: str = "1.0.0", archive: bool = False) -> ModelManifest:
    return ModelManifest(
        model_id="demo-voice",
        provider="development",
        version=version,
        display_name="Demo Voice",
        artifacts=(
            ModelArtifact(
                filename=source.name,
                source=str(source),
                sha256=_sha256(source.read_bytes()),
                archive_type=ModelArchiveType.ZIP if archive else ModelArchiveType.FILE,
            ),
        ),
    )


@pytest.mark.asyncio
async def test_install_activate_and_uninstall_model(tmp_path: Path) -> None:
    source = tmp_path / "weights.bin"
    source.write_bytes(b"model-data")
    manager = ModelManager(tmp_path / "models")
    manager.catalog.register(_manifest(source))

    installed = await manager.install("demo-voice", "1.0.0")

    assert installed.state is ModelInstallationState.INSTALLED
    assert installed.active is True
    assert installed.path is not None
    assert (installed.path / "weights.bin").read_bytes() == b"model-data"

    with pytest.raises(ModelInstallationError):
        manager.uninstall("demo-voice", "1.0.0")


@pytest.mark.asyncio
async def test_checksum_failure_is_atomic(tmp_path: Path) -> None:
    source = tmp_path / "weights.bin"
    source.write_bytes(b"corrupt")
    manager = ModelManager(tmp_path / "models")
    manifest = _manifest(source)
    broken = ModelManifest(
        model_id=manifest.model_id,
        provider=manifest.provider,
        version=manifest.version,
        display_name=manifest.display_name,
        artifacts=(
            ModelArtifact(
                filename=source.name,
                source=str(source),
                sha256="0" * 64,
            ),
        ),
    )
    manager.catalog.register(broken)

    with pytest.raises(ModelChecksumError):
        await manager.install("demo-voice", "1.0.0")

    assert manager.status("demo-voice", "1.0.0").state is ModelInstallationState.MISSING


@pytest.mark.asyncio
async def test_zip_install_and_rollback(tmp_path: Path) -> None:
    manager = ModelManager(tmp_path / "models")
    for version in ("1.0.0", "2.0.0"):
        archive = tmp_path / f"voice-{version}.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("voice/config.json", f'{{"version":"{version}"}}')
        manager.catalog.register(_manifest(archive, version=version, archive=True))
        await manager.install("demo-voice", version)

    rolled_back = manager.rollback("demo-voice")

    assert rolled_back.version == "1.0.0"
    assert rolled_back.active is True
    assert manager.status("demo-voice", "2.0.0").active is False


def test_zip_path_traversal_is_rejected(tmp_path: Path) -> None:
    from app.model_manager.archive import install_artifact

    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("../escape.txt", "bad")

    with pytest.raises(ModelInstallationError):
        install_artifact(archive, tmp_path / "destination", ModelArchiveType.ZIP)


def test_catalog_persists_manifest(tmp_path: Path) -> None:
    source = tmp_path / "weights.bin"
    source.write_bytes(b"model")
    manager = ModelManager(tmp_path / "models")
    manifest = _manifest(source)

    manager.catalog.register(manifest)

    loaded = manager.catalog.get("demo-voice", "1.0.0")
    assert loaded == manifest
    assert manager.catalog.versions("demo-voice") == ("1.0.0",)


def test_storage_usage_and_prune(tmp_path: Path) -> None:
    manager = ModelManager(tmp_path / "models")
    download = tmp_path / "models" / "downloads" / "partial.bin"
    download.parent.mkdir(parents=True, exist_ok=True)
    download.write_bytes(io.BytesIO(b"12345").getvalue())

    assert manager.storage_usage()["downloads_bytes"] == 5
    assert manager.prune_downloads() == 5
    assert manager.storage_usage()["downloads_bytes"] == 0
