from __future__ import annotations

from pathlib import Path
from uuid import UUID


class StoragePaths:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def ensure(self) -> None:
        for directory in (
            self.outputs,
            self.jobs,
            self.voices,
            self.temp,
            self.cache,
            self.documents,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @property
    def outputs(self) -> Path:
        return self.root / "outputs"

    @property
    def jobs(self) -> Path:
        return self.root / "jobs"

    @property
    def voices(self) -> Path:
        return self.root / "voices"

    @property
    def temp(self) -> Path:
        return self.root / "temp"

    @property
    def cache(self) -> Path:
        return self.root / "cache"

    @property
    def documents(self) -> Path:
        return self.root / "documents"

    def job_workspace(self, job_id: UUID) -> Path:
        path = self.jobs / str(job_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def output_file(self, job_id: UUID, extension: str) -> Path:
        safe_extension = extension.lower().lstrip(".")
        return self.outputs / f"{job_id}.{safe_extension}"
