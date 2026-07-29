from __future__ import annotations

from fastapi import APIRouter

from app.api.metadata import API_PREFIX
from app.routers.api_keys import router as api_keys_router
from app.routers.artifacts import router as artifacts_router
from app.routers.auth import router as auth_router
from app.routers.commercial import router as commercial_router
from app.routers.documents import router as documents_router
from app.routers.engine_framework import router as engine_framework_router
from app.routers.engine_platform import router as engine_platform_router
from app.routers.health import router as health_router
from app.routers.job_events import router as job_events_router
from app.routers.jobs import router as jobs_router
from app.routers.model_manager import router as model_manager_router
from app.routers.operations import router as operations_router
from app.routers.orchestration import router as orchestration_router
from app.routers.presets import router as presets_router
from app.routers.projects import router as projects_router
from app.routers.runtime import router as runtime_router
from app.routers.system import router as system_router
from app.routers.text_processing import router as text_processing_router
from app.routers.users import router as users_router
from app.routers.voice_studio import router as voice_studio_router
from app.routers.voices import router as voices_router

api_router = APIRouter(prefix=API_PREFIX)

for router in (
    health_router,
    operations_router,
    orchestration_router,
    system_router,
    api_keys_router,
    auth_router,
    commercial_router,
    documents_router,
    engine_framework_router,
    engine_platform_router,
    artifacts_router,
    text_processing_router,
    users_router,
    jobs_router,
    model_manager_router,
    presets_router,
    projects_router,
    runtime_router,
    job_events_router,
    voices_router,
    voice_studio_router,
):
    api_router.include_router(router)
