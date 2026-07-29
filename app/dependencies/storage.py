from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.storage.artifacts import ArtifactStorage


def get_artifact_storage(request: Request) -> ArtifactStorage:
    return cast(ArtifactStorage, request.app.state.artifact_storage)


ApplicationArtifactStorage = Annotated[ArtifactStorage, Depends(get_artifact_storage)]
