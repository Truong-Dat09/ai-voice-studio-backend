from __future__ import annotations

from app.main import create_application


def test_users_routes_are_registered() -> None:
    application = create_application()
    paths = {route.path for route in application.routes}

    assert "/api/v1/users/me" in paths
    assert "/api/v1/users/me/change-password" in paths
    assert "/api/v1/users" in paths
    assert "/api/v1/users/{user_id}" in paths
