from __future__ import annotations

from app.main import create_application


def test_audio_artifact_routes_are_registered() -> None:
    application = create_application()
    routes = {
        (route.path, method)
        for route in application.routes
        for method in getattr(route, "methods", set())
    }

    assert ("/api/v1/jobs/{job_id}/artifact", "GET") in routes
    assert ("/api/v1/jobs/{job_id}/download", "GET") in routes
    assert ("/api/v1/jobs/{job_id}/artifact", "DELETE") in routes
