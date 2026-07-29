from __future__ import annotations

from app.main import app


def test_preset_routes_are_registered() -> None:
    routes = {
        (route.path, method) for route in app.routes for method in getattr(route, "methods", set())
    }

    assert ("/api/v1/presets", "GET") in routes
    assert ("/api/v1/presets", "POST") in routes
    assert ("/api/v1/presets/{preset_id}", "GET") in routes
    assert ("/api/v1/presets/{preset_id}", "PATCH") in routes
    assert ("/api/v1/presets/{preset_id}", "DELETE") in routes
    assert ("/api/v1/presets/{preset_id}/jobs", "POST") in routes
