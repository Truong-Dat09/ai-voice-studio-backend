from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from app.core.config import Settings


class ProductionConfigurationError(RuntimeError):
    """Raised when production configuration is unsafe or incomplete."""


@dataclass(frozen=True, slots=True)
class ProductionCheck:
    name: str
    ok: bool
    message: str


def evaluate_production_configuration(settings: Settings) -> tuple[ProductionCheck, ...]:
    checks: list[ProductionCheck] = []

    secret_is_safe = len(settings.secret_key) >= 48 and "change" not in settings.secret_key.lower()
    checks.append(
        ProductionCheck(
            name="secret_key",
            ok=not settings.is_production or secret_is_safe,
            message="SECRET_KEY must be at least 48 characters and must not contain 'change'.",
        )
    )

    database_scheme = urlparse(settings.database_url).scheme
    database_is_external = database_scheme.startswith("postgresql")
    checks.append(
        ProductionCheck(
            name="database",
            ok=not settings.is_production or database_is_external,
            message="Production requires PostgreSQL via DATABASE_URL.",
        )
    )

    checks.append(
        ProductionCheck(
            name="debug",
            ok=not settings.is_production or not settings.app_debug,
            message="APP_DEBUG must be false in production.",
        )
    )

    checks.append(
        ProductionCheck(
            name="api_docs",
            ok=not settings.is_production or not settings.api_docs_enabled,
            message="API docs should be disabled in production.",
        )
    )

    storage_path = Path(settings.storage_root)
    checks.append(
        ProductionCheck(
            name="storage_root",
            ok=not settings.is_production or storage_path.is_absolute(),
            message="STORAGE_ROOT must be an absolute path in production.",
        )
    )

    wildcard_cors = "*" in settings.cors_origins
    checks.append(
        ProductionCheck(
            name="cors",
            ok=not settings.is_production or not wildcard_cors,
            message="Wildcard CORS origins are not allowed in production.",
        )
    )

    return tuple(checks)


def validate_production_configuration(settings: Settings) -> None:
    failures = [check for check in evaluate_production_configuration(settings) if not check.ok]
    if failures:
        details = "; ".join(f"{check.name}: {check.message}" for check in failures)
        raise ProductionConfigurationError(details)
