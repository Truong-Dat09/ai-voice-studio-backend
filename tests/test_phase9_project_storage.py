from fastapi.routing import APIRoute

from app.main import create_application
from app.schemas.project import (
    ProjectDuplicateRequest,
    ProjectFolderCreateRequest,
    ProjectRestoreRevisionRequest,
)


def test_phase9_project_routes_are_registered() -> None:
    app = create_application()

    routes = {
        (
            route.path,
            tuple(sorted(route.methods)),
        )
        for route in app.routes
        if isinstance(route, APIRoute)
    }

    assert ("/api/v1/projects/folders", ("GET",)) in routes
    assert ("/api/v1/projects/folders", ("POST",)) in routes
    assert ("/api/v1/projects/{project_id}/restore", ("POST",)) in routes
    assert ("/api/v1/projects/{project_id}/duplicate", ("POST",)) in routes
    assert ("/api/v1/projects/{project_id}/storage", ("GET",)) in routes
    assert ("/api/v1/projects/{project_id}/revisions", ("GET",)) in routes


def test_phase9_project_contracts() -> None:
    assert ProjectFolderCreateRequest(name="  Sách nói  ").name == "Sách nói"
    assert ProjectDuplicateRequest().include_jobs is True
    assert ProjectRestoreRevisionRequest(version=1).version == 1