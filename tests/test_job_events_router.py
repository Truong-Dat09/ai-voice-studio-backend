from __future__ import annotations

from app.main import create_application


def test_job_events_websocket_route_is_registered() -> None:
    application = create_application()
    websocket_paths = {
        route.path
        for route in application.routes
        if route.__class__.__name__ == "APIWebSocketRoute"
    }

    assert "/api/v1/ws/jobs/{job_id}" in websocket_paths
