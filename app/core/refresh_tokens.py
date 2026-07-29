from __future__ import annotations

from datetime import datetime, timedelta
from secrets import token_urlsafe

from app.core.config import settings
from app.core.security import hash_token
from app.core.timezone import utc_now

_REFRESH_TOKEN_RANDOM_BYTES = 48


def generate_refresh_token() -> str:
    return token_urlsafe(_REFRESH_TOKEN_RANDOM_BYTES)


def get_refresh_token_hash(token: str) -> str:
    return hash_token(token)


def get_refresh_token_expiration() -> datetime:
    return utc_now() + timedelta(
        days=settings.refresh_token_expire_days,
    )
