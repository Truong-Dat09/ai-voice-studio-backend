from __future__ import annotations

from datetime import timedelta

from app.core.login_policy import is_login_locked, next_failed_login_state
from app.core.timezone import utc_now
from app.main import create_application


def test_login_lockout_policy() -> None:
    now = utc_now()
    attempts, locked_until = next_failed_login_state(
        4,
        max_attempts=5,
        lockout_minutes=15,
        now=now,
    )
    assert attempts == 5
    assert locked_until == now + timedelta(minutes=15)
    assert is_login_locked(locked_until, now=now) is True


def test_login_policy_does_not_lock_early() -> None:
    attempts, locked_until = next_failed_login_state(
        1,
        max_attempts=5,
        lockout_minutes=15,
        now=utc_now(),
    )
    assert attempts == 2
    assert locked_until is None


def test_phase8_session_routes_are_registered() -> None:
    application = create_application()
    routes = {route.path for route in application.routes}
    assert "/api/v1/auth/sessions" in routes
    assert "/api/v1/auth/sessions/{session_id}" in routes
    assert "/api/v1/auth/logout-all" in routes
