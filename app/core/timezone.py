from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def to_utc_isoformat(value: datetime) -> str:
    normalized_value = ensure_utc(value)

    return normalized_value.isoformat().replace(
        "+00:00",
        "Z",
    )


def from_isoformat(value: str) -> datetime:
    normalized_value = value.strip()

    if normalized_value.endswith("Z"):
        normalized_value = f"{normalized_value[:-1]}+00:00"

    parsed_value = datetime.fromisoformat(normalized_value)

    return ensure_utc(parsed_value)
