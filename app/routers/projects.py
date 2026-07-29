from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import ProjectsReader, ProjectsWriter
from app.schemas.job import JobResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectDuplicateRequest,
    ProjectFolderCreateRequest,
    ProjectFolderResponse,
    ProjectFolderUpdateRequest,
    ProjectJobAttachRequest,
    ProjectJobResponse,
    ProjectResponse,
    ProjectRestoreRevisionRequest,
    ProjectRevisionResponse,
    ProjectStorageSummaryResponse,
    ProjectUpdateRequest,
)
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])
_service = ProjectService()


@router.get("", response_model=ApiResponse[list[ProjectResponse]])
async def list_projects(
    session: DatabaseSession,
    current_user: ProjectsReader,
    include_archived: Annotated[bool, Query()] = False,
    deleted_only: Annotated[bool, Query()] = False,
    folder_id: Annotated[UUID | None, Query()] = None,
    favorites_only: Annotated[bool, Query()] = False,
) -> ApiResponse[list[ProjectResponse]]:
    projects = await _service.list_projects(
        session,
        user=current_user,
        include_archived=include_archived,
        deleted_only=deleted_only,
        folder_id=folder_id,
        favorites_only=favorites_only,
    )
    return create_success_response(projects)


@router.post("", response_model=ApiResponse[ProjectResponse], status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreateRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectResponse]:
    project = await _service.create(session, user=current_user, payload=payload)
    return create_success_response(ProjectResponse.model_validate(project))


@router.get("/folders", response_model=ApiResponse[list[ProjectFolderResponse]])
async def list_project_folders(
    session: DatabaseSession,
    current_user: ProjectsReader,
) -> ApiResponse[list[ProjectFolderResponse]]:
    return create_success_response(await _service.list_folders(session, user=current_user))


@router.post(
    "/folders",
    response_model=ApiResponse[ProjectFolderResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_project_folder(
    payload: ProjectFolderCreateRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectFolderResponse]:
    folder = await _service.create_folder(session, user=current_user, payload=payload)
    return create_success_response(ProjectFolderResponse.model_validate(folder))


@router.patch("/folders/{folder_id}", response_model=ApiResponse[ProjectFolderResponse])
async def update_project_folder(
    folder_id: UUID,
    payload: ProjectFolderUpdateRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectFolderResponse]:
    folder = await _service.update_folder(
        session,
        user=current_user,
        folder_id=folder_id,
        payload=payload,
    )
    return create_success_response(ProjectFolderResponse.model_validate(folder))


@router.delete("/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_folder(
    folder_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> Response:
    await _service.delete_folder(session, user=current_user, folder_id=folder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}", response_model=ApiResponse[ProjectResponse])
async def get_project(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsReader,
) -> ApiResponse[ProjectResponse]:
    project = await _service.get_project(session, user=current_user, project_id=project_id)
    return create_success_response(ProjectResponse.model_validate(project))


@router.patch("/{project_id}", response_model=ApiResponse[ProjectResponse])
async def update_project(
    project_id: UUID,
    payload: ProjectUpdateRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectResponse]:
    project = await _service.update(
        session,
        user=current_user,
        project_id=project_id,
        payload=payload,
    )
    return create_success_response(ProjectResponse.model_validate(project))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def move_project_to_trash(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> Response:
    await _service.move_to_trash(session, user=current_user, project_id=project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/restore", response_model=ApiResponse[ProjectResponse])
async def restore_project(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectResponse]:
    project = await _service.restore(session, user=current_user, project_id=project_id)
    return create_success_response(ProjectResponse.model_validate(project))


@router.delete("/{project_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_permanently(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> Response:
    await _service.delete_permanently(session, user=current_user, project_id=project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/duplicate", response_model=ApiResponse[ProjectResponse])
async def duplicate_project(
    project_id: UUID,
    payload: ProjectDuplicateRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectResponse]:
    project = await _service.duplicate(
        session,
        user=current_user,
        project_id=project_id,
        payload=payload,
    )
    return create_success_response(ProjectResponse.model_validate(project))


@router.get(
    "/{project_id}/storage",
    response_model=ApiResponse[ProjectStorageSummaryResponse],
)
async def get_project_storage_summary(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsReader,
) -> ApiResponse[ProjectStorageSummaryResponse]:
    return create_success_response(
        await _service.storage_summary(session, user=current_user, project_id=project_id)
    )


@router.get(
    "/{project_id}/revisions",
    response_model=ApiResponse[list[ProjectRevisionResponse]],
)
async def list_project_revisions(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsReader,
) -> ApiResponse[list[ProjectRevisionResponse]]:
    return create_success_response(
        await _service.list_revisions(session, user=current_user, project_id=project_id)
    )


@router.post("/{project_id}/revisions/restore", response_model=ApiResponse[ProjectResponse])
async def restore_project_revision(
    project_id: UUID,
    payload: ProjectRestoreRevisionRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectResponse]:
    project = await _service.restore_revision(
        session,
        user=current_user,
        project_id=project_id,
        version=payload.version,
    )
    return create_success_response(ProjectResponse.model_validate(project))


@router.get("/{project_id}/jobs", response_model=ApiResponse[list[JobResponse]])
async def list_project_jobs(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsReader,
) -> ApiResponse[list[JobResponse]]:
    jobs = await _service.list_jobs(session, user=current_user, project_id=project_id)
    return create_success_response(jobs)


@router.post("/{project_id}/jobs", response_model=ApiResponse[ProjectJobResponse])
async def attach_project_job(
    project_id: UUID,
    payload: ProjectJobAttachRequest,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectJobResponse]:
    attached = await _service.attach_job(
        session,
        user=current_user,
        project_id=project_id,
        job_id=payload.job_id,
    )
    return create_success_response(
        ProjectJobResponse(project_id=project_id, job_id=payload.job_id, attached=attached)
    )


@router.delete(
    "/{project_id}/jobs/{job_id}",
    response_model=ApiResponse[ProjectJobResponse],
)
async def detach_project_job(
    project_id: UUID,
    job_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> ApiResponse[ProjectJobResponse]:
    await _service.detach_job(
        session,
        user=current_user,
        project_id=project_id,
        job_id=job_id,
    )
    return create_success_response(
        ProjectJobResponse(project_id=project_id, job_id=job_id, attached=False)
    )
