from __future__ import annotations

from app.main import create_application


def test_voices_routes_are_registered() -> None:
    application = create_application()
    routes = {route.path for route in application.routes}

    assert "/api/v1/voices" in routes
    assert "/api/v1/voices/engines" in routes
