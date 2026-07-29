from __future__ import annotations

from datetime import datetime, timedelta

from app.core.timezone import ensure_utc


def is_login_locked(locked_until: datetime | None, *, now: datetime) -> bool:
    return locked_until is not None and ensure_utc(locked_until) > ensure_utc(now)


def next_failed_login_state(
    current_attempts: int,
    *,
    max_attempts: int,
    lockout_minutes: int,
    now: datetime,
) -> tuple[int, datetime | None]:
    attempts = current_attempts + 1
    if attempts < max_attempts:
        return attempts, None
    return attempts, ensure_utc(now) + timedelta(minutes=lockout_minutes)
