from __future__ import annotations

import hashlib
import wave
from pathlib import Path
from uuid import uuid4

import pytest

from app.storage.artifacts import ArtifactStorage, UnsafeArtifactPathError
from app.storage.paths import StoragePaths


def _write_wav(path: Path) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(24000)
        output.writeframes(b"\x00\x00" * 2400)


@pytest.mark.asyncio
async def test_artifact_storage_inspects_and_deletes_output(tmp_path: Path) -> None:
    paths = StoragePaths(tmp_path / "storage")
    storage = ArtifactStorage(paths)
    job_id = uuid4()
    output = paths.output_file(job_id, "wav")
    _write_wav(output)
    paths.job_workspace(job_id).joinpath("chunk.wav").write_bytes(b"chunk")

    artifact = await storage.inspect(
        stored_path=str(output),
        title="Bài đọc thử nghiệm",
        job_id=job_id,
    )

    assert artifact.path == output.resolve()
    assert artifact.size_bytes == output.stat().st_size
    assert artifact.sha256 == hashlib.sha256(output.read_bytes()).hexdigest()
    assert artifact.media_type == "audio/wav"
    assert artifact.metadata is not None
    assert artifact.metadata.duration_seconds == 0.1
    assert artifact.metadata.sample_rate == 24000
    assert str(job_id) in artifact.filename

    assert await storage.delete(stored_path=str(output), job_id=job_id) is True
    assert not output.exists()
    assert not (paths.jobs / str(job_id)).exists()


@pytest.mark.asyncio
async def test_artifact_storage_rejects_path_outside_outputs(tmp_path: Path) -> None:
    paths = StoragePaths(tmp_path / "storage")
    storage = ArtifactStorage(paths)
    unsafe_file = tmp_path / "secret.wav"
    unsafe_file.write_bytes(b"secret")

    with pytest.raises(UnsafeArtifactPathError):
        await storage.inspect(
            stored_path=str(unsafe_file),
            title="Unsafe",
            job_id=uuid4(),
        )
