from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.routing import APIRoute

from app.core.config import Settings
from app.core.metrics import ApplicationMetrics
from app.core.production import ProductionConfigurationError, validate_production_configuration
from app.main import create_application
from app.services.backup_service import BackupService


def test_phase10_routes_are_registered() -> None:
    application = create_application()
    paths = {route.path for route in application.routes if isinstance(route, APIRoute)}
    assert "/api/v1/operations/metrics" in paths
    assert "/api/v1/operations/readiness" in paths
    assert "/api/v1/operations/configuration" in paths


@pytest.mark.asyncio
async def test_metrics_render_prometheus() -> None:
    metrics = ApplicationMetrics()
    await metrics.request_started()
    await metrics.request_finished(status_code=204, duration_seconds=0.25)
    payload = await metrics.render_prometheus()
    assert "ai_voice_studio_http_requests_total 1" in payload
    assert 'ai_voice_studio_http_responses_total{status="204"} 1' in payload


def test_production_configuration_rejects_unsafe_settings(tmp_path: Path) -> None:
    unsafe = Settings(
        APP_ENV="production",
        APP_DEBUG=True,
        API_DOCS_ENABLED=True,
        SECRET_KEY="change-this-secret-key-that-is-long-enough-for-tests",
        DATABASE_URL="sqlite+aiosqlite:///./database.db",
        STORAGE_ROOT=str(tmp_path / "relative"),
        CORS_ORIGINS="*",
    )
    with pytest.raises(ProductionConfigurationError):
        validate_production_configuration(unsafe)


def test_backup_service_creates_verified_archive(tmp_path: Path) -> None:
    source = tmp_path / "storage"
    source.mkdir()
    (source / "sample.txt").write_text("voice", encoding="utf-8")
    manifest = BackupService().create_storage_backup(source, tmp_path / "backups")
    archive = Path(manifest.archive)
    assert archive.is_file()
    assert archive.with_suffix(".manifest.json").is_file()
    assert BackupService().verify_backup(archive, manifest.sha256)
