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
    ProjectJobAttachRequest,
    ProjectJobResponse,
    ProjectResponse,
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
) -> ApiResponse[list[ProjectResponse]]:
    projects = await _service.list_projects(
        session,
        user=current_user,
        include_archived=include_archived,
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
async def delete_project(
    project_id: UUID,
    session: DatabaseSession,
    current_user: ProjectsWriter,
) -> Response:
    await _service.delete(session, user=current_user, project_id=project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
