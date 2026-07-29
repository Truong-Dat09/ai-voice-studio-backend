from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import FileResponse

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentUser
from app.dependencies.storage import ApplicationArtifactStorage
from app.schemas.artifact import (
    AudioArtifactDeleteResponse,
    AudioArtifactResponse,
    AudioTechnicalMetadata,
)
from app.services.artifact_service import ArtifactService

router = APIRouter(prefix="/jobs", tags=["Audio Artifacts"])


def _get_client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


@router.get(
    "/{job_id}/artifact",
    response_model=ApiResponse[AudioArtifactResponse],
    summary="Get generated audio metadata",
)
async def get_audio_artifact(
    job_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
    storage: ApplicationArtifactStorage,
) -> ApiResponse[AudioArtifactResponse]:
    service = ArtifactService(storage)
    _, artifact = await service.get_artifact(
        session,
        user=current_user,
        job_id=job_id,
    )
    return create_success_response(
        AudioArtifactResponse(
            job_id=job_id,
            filename=artifact.filename,
            media_type=artifact.media_type,
            size_bytes=artifact.size_bytes,
            sha256=artifact.sha256,
            metadata=(
                AudioTechnicalMetadata(
                    duration_seconds=artifact.metadata.duration_seconds,
                    sample_rate=artifact.metadata.sample_rate,
                    channels=artifact.metadata.channels,
                    sample_width_bits=artifact.metadata.sample_width_bits,
                    frame_count=artifact.metadata.frame_count,
                )
                if artifact.metadata is not None
                else None
            ),
            download_url=f"/api/v1/jobs/{job_id}/download",
        )
    )


@router.get(
    "/{job_id}/download",
    response_class=FileResponse,
    summary="Download generated audio",
)
async def download_audio_artifact(
    job_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
    storage: ApplicationArtifactStorage,
) -> FileResponse:
    service = ArtifactService(storage)
    job, artifact = await service.get_artifact(
        session,
        user=current_user,
        job_id=job_id,
    )
    await service.record_download(
        session,
        user=current_user,
        job=job,
        ip_address=_get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return FileResponse(
        path=artifact.path,
        filename=artifact.filename,
        media_type=artifact.media_type,
        headers={
            "X-Checksum-SHA256": artifact.sha256,
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete(
    "/{job_id}/artifact",
    response_model=ApiResponse[AudioArtifactDeleteResponse],
    status_code=status.HTTP_200_OK,
    summary="Delete generated audio",
)
async def delete_audio_artifact(
    job_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
    storage: ApplicationArtifactStorage,
) -> ApiResponse[AudioArtifactDeleteResponse]:
    service = ArtifactService(storage)
    deleted = await service.delete_artifact(
        session,
        user=current_user,
        job_id=job_id,
        ip_address=_get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(AudioArtifactDeleteResponse(job_id=job_id, deleted=deleted))
