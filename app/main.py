from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging
from app.core.request_context import get_request_id
from app.core.response import create_error_response
from app.db.schema import create_database_schema
from app.db.session import SessionFactory, engine
from app.documents.parser import create_default_document_registry
from app.middleware import HttpObservabilityMiddleware
from app.model_manager import ModelDownloader, ModelManager
from app.queue.job_queue import JobQueue
from app.realtime.job_events import JobEventHub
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
from app.routers.presets import router as presets_router
from app.routers.projects import router as projects_router
from app.routers.runtime import router as runtime_router
from app.routers.text_processing import router as text_processing_router
from app.routers.users import router as users_router
from app.routers.voice_studio import router as voice_studio_router
from app.routers.voices import router as voices_router
from app.services.commercial_service import CommercialService
from app.services.document_service import DocumentService
from app.services.job_recovery_service import JobRecoveryService
from app.services.queue_service import QueueService
from app.services.text_processing_service import TextProcessingService
from app.storage import StoragePaths
from app.storage.artifacts import ArtifactStorage
from app.storage.documents import DocumentStorage
from app.text_processing import create_default_text_processor
from app.tts.kokoro import KokoroDevice, KokoroEnginePlugin, KokoroRuntimeConfig
from app.tts.plugins import DevelopmentEnginePlugin, EnginePluginManager
from app.tts.registry import EngineRegistry
from app.tts.runtime import (
    EngineOrchestrator,
    RetryPolicy,
    RuntimePolicy,
    SynthesisCache,
)
from app.tts.voices import create_default_voice_catalog
from app.workers.job_processor import JobProcessor
from app.workers.worker_manager import WorkerManager

configure_logging(settings)
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    logger.info(
        "Starting %s version %s in %s mode",
        settings.app_name,
        settings.app_version,
        settings.app_environment,
    )

    if not settings.is_production:
        await create_database_schema(engine)

    job_queue = JobQueue()
    queue_service = QueueService(job_queue)
    job_event_hub = JobEventHub()
    engine_registry = EngineRegistry()
    engine_plugin_manager = EnginePluginManager(engine_registry)
    engine_plugin_manager.register(DevelopmentEnginePlugin(), source="builtin")
    if settings.kokoro_enabled:
        engine_plugin_manager.register(
            KokoroEnginePlugin(
                KokoroRuntimeConfig(
                    lang_code=settings.kokoro_lang_code,
                    device=KokoroDevice(settings.kokoro_device),
                    default_voice=settings.kokoro_default_voice,
                )
            ),
            source="builtin",
        )
    engine_plugin_manager.discover(
        module_specs=settings.engine_plugin_modules,
        load_entry_points=settings.engine_load_entry_points,
    )
    await engine_plugin_manager.initialize_all(strict=settings.engine_plugin_strict_startup)
    voice_catalog = create_default_voice_catalog(include_kokoro=settings.kokoro_enabled)
    storage_paths = StoragePaths(Path(settings.storage_root))
    model_manager = ModelManager(
        Path(settings.model_root),
        downloader=ModelDownloader(timeout_seconds=settings.model_download_timeout_seconds),
    )
    synthesis_cache = SynthesisCache(
        storage_paths.cache / "synthesis",
        enabled=settings.synthesis_cache_enabled,
    )
    runtime_policy = RuntimePolicy(
        timeout_seconds=settings.engine_timeout_seconds,
        max_concurrency_per_engine=settings.engine_max_concurrency,
        circuit_failure_threshold=settings.engine_circuit_failure_threshold,
        circuit_recovery_seconds=settings.engine_circuit_recovery_seconds,
        cache_enabled=settings.synthesis_cache_enabled,
        retry=RetryPolicy(max_attempts=settings.engine_max_attempts),
    )
    engine_orchestrator = EngineOrchestrator(
        registry=engine_registry,
        cache=synthesis_cache,
        policy=runtime_policy,
    )
    artifact_storage = ArtifactStorage(storage_paths)
    document_storage = DocumentStorage(storage_paths)
    text_processor = create_default_text_processor()
    text_processing_service = TextProcessingService(text_processor)
    document_service = DocumentService(
        parser_registry=create_default_document_registry(),
        storage=document_storage,
        max_upload_bytes=settings.document_max_upload_bytes,
    )
    job_processor = JobProcessor(
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
        storage=storage_paths,
        text_processor=text_processor,
        orchestrator=engine_orchestrator,
    )
    worker_manager = WorkerManager(
        queue=job_queue,
        session_factory=SessionFactory,
        event_hub=job_event_hub,
        processor=job_processor,
        worker_count=settings.job_worker_count,
        shutdown_timeout_seconds=settings.job_worker_shutdown_timeout_seconds,
    )

    application.state.job_queue = job_queue
    application.state.queue_service = queue_service
    application.state.job_event_hub = job_event_hub
    application.state.worker_manager = worker_manager
    application.state.engine_registry = engine_registry
    application.state.engine_plugin_manager = engine_plugin_manager
    application.state.engine_orchestrator = engine_orchestrator
    application.state.model_manager = model_manager
    application.state.voice_catalog = voice_catalog
    application.state.artifact_storage = artifact_storage
    application.state.document_service = document_service
    application.state.text_processing_service = text_processing_service

    async with SessionFactory() as startup_session:
        await CommercialService().ensure_defaults(startup_session, engine_registry=engine_registry)

    recovery_service = JobRecoveryService()
    await recovery_service.recover(
        session_factory=SessionFactory,
        queue_service=queue_service,
    )
    await worker_manager.start()

    try:
        yield
    finally:
        await worker_manager.stop()
        await job_event_hub.close_all()
        await engine_plugin_manager.shutdown_all()

        for attribute_name in (
            "worker_manager",
            "job_event_hub",
            "queue_service",
            "job_queue",
            "engine_registry",
            "engine_plugin_manager",
            "engine_orchestrator",
            "model_manager",
            "voice_catalog",
            "artifact_storage",
            "document_service",
            "text_processing_service",
        ):
            if hasattr(application.state, attribute_name):
                delattr(application.state, attribute_name)

        await engine.dispose()
        logger.info("Stopping %s", settings.app_name)


def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.app_debug,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    application.add_middleware(HttpObservabilityMiddleware)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router, prefix="/api/v1")
    application.include_router(api_keys_router, prefix="/api/v1")
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(commercial_router, prefix="/api/v1")
    application.include_router(documents_router, prefix="/api/v1")
    application.include_router(engine_framework_router, prefix="/api/v1")
    application.include_router(engine_platform_router, prefix="/api/v1")
    application.include_router(artifacts_router, prefix="/api/v1")
    application.include_router(text_processing_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")
    application.include_router(jobs_router, prefix="/api/v1")
    application.include_router(model_manager_router, prefix="/api/v1")
    application.include_router(presets_router, prefix="/api/v1")
    application.include_router(projects_router, prefix="/api/v1")
    application.include_router(runtime_router, prefix="/api/v1")
    application.include_router(job_events_router, prefix="/api/v1")
    application.include_router(voices_router, prefix="/api/v1")
    application.include_router(voice_studio_router, prefix="/api/v1")

    @application.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "application": settings.app_name,
            "version": settings.app_version,
            "documentation": "/docs",
        }

    @application.exception_handler(AppException)
    async def app_exception_handler(
        request: Request,
        exception: AppException,
    ) -> ORJSONResponse:
        response = create_error_response(
            code=exception.code,
            message=exception.message,
            details=exception.details,
            request_id=get_request_id(),
        )

        headers: dict[str, str] = {}
        if exception.status_code == status.HTTP_401_UNAUTHORIZED:
            headers["WWW-Authenticate"] = "Bearer"

        return ORJSONResponse(
            status_code=exception.status_code,
            content=response.model_dump(mode="json"),
            headers=headers,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exception: Exception,
    ) -> ORJSONResponse:
        logger.exception(
            "Unhandled error while processing %s %s",
            request.method,
            request.url.path,
            exc_info=exception,
        )

        message = str(exception) if settings.is_development else "Internal server error"
        content: dict[str, Any] = create_error_response(
            code="internal_server_error",
            message=message,
            request_id=get_request_id(),
        ).model_dump(mode="json")
        return ORJSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=content,
        )

    return application


app = create_application()
