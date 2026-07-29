from __future__ import annotations

from app.main import app


def test_jobs_routes_are_registered() -> None:
    routes = {
        (route.path, method) for route in app.routes for method in getattr(route, "methods", set())
    }

    assert ("/api/v1/jobs", "GET") in routes
    assert ("/api/v1/jobs/{job_id}", "GET") in routes
    assert ("/api/v1/jobs/{job_id}/cancel", "POST") in routes
    assert ("/api/v1/jobs/{job_id}/retry", "POST") in routes
    assert ("/api/v1/jobs/summary", "GET") in routes
    assert ("/api/v1/jobs/{job_id}", "DELETE") in routes
