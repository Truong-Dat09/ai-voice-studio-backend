from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import OPENAPI_TAGS, api_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging
from app.core.metrics import application_metrics
from app.core.production import validate_production_configuration
from app.core.request_context import get_request_id
from app.core.response import create_error_response
from app.db.schema import create_database_schema
from app.db.session import SessionFactory, engine
from app.documents.parser import create_default_document_registry
from app.middleware import HttpObservabilityMiddleware, ProductionMiddleware
from app.model_manager import ModelDownloader, ModelManager
from app.queue.job_queue import JobQueue
from app.realtime.job_events import JobEventHub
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
from app.workers.worker_registry import WorkerRegistry

configure_logging(settings)
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    if settings.production_validation_enabled:
        validate_production_configuration(settings)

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
    worker_registry = WorkerRegistry()
    worker_manager = WorkerManager(
        queue=job_queue,
        session_factory=SessionFactory,
        event_hub=job_event_hub,
        processor=job_processor,
        worker_count=settings.job_worker_count,
        shutdown_timeout_seconds=settings.job_worker_shutdown_timeout_seconds,
        registry=worker_registry,
    )

    application.state.job_queue = job_queue
    application.state.queue_service = queue_service
    application.state.job_event_hub = job_event_hub
    application.state.worker_manager = worker_manager
    application.state.worker_registry = worker_registry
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
            "worker_registry",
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
        docs_url="/docs" if settings.api_docs_enabled else None,
        redoc_url="/redoc" if settings.api_docs_enabled else None,
        openapi_url="/openapi.json" if settings.api_docs_enabled else None,
        openapi_tags=OPENAPI_TAGS,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    application.add_middleware(HttpObservabilityMiddleware)
    if settings.metrics_enabled:
        application.add_middleware(
            ProductionMiddleware,
            metrics=application_metrics,
            hsts_enabled=settings.hsts_enabled,
            hsts_max_age_seconds=settings.hsts_max_age_seconds,
        )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router)

    @application.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "application": settings.app_name,
            "version": settings.app_version,
            "documentation": "/docs" if settings.api_docs_enabled else "disabled",
        }

    @application.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(
        request: Request,
        exception: RequestValidationError,
    ) -> ORJSONResponse:
        response = create_error_response(
            code="request_validation_error",
            message="Request validation failed",
            details={"errors": exception.errors()},
            request_id=get_request_id(),
        )
        return ORJSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=response.model_dump(mode="json"),
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
         request: Request,
        exception: StarletteHTTPException,
    ) -> ORJSONResponse:
        detail = exception.detail
        message = detail if isinstance(detail, str) else "HTTP request failed"
        details: dict[str, Any] = (
    {} if isinstance(detail, str) else {"detail": detail}
    )
        response = create_error_response(
            code=f"http_{exception.status_code}",
            message=message,
            details=details,
            request_id=get_request_id(),
        )
        return ORJSONResponse(
            status_code=exception.status_code,
            content=response.model_dump(mode="json"),
            headers=exception.headers,
        )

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
