from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, status

from app.core.enums import JobStatus
from app.core.exceptions import ValidationException
from app.core.pagination import Page, PaginationParams
from app.core.response import ApiResponse, create_success_response
from app.core.timezone import ensure_utc, utc_now
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import JobsReader, JobsWriter
from app.dependencies.queue import ApplicationQueueService
from app.dependencies.storage import ApplicationArtifactStorage
from app.dependencies.tts import ApplicationEngineRegistry, ApplicationVoiceCatalog
from app.models.job import Job
from app.repositories.job_repository import JobRepository
from app.schemas.batch import BatchJobCreateRequest, BatchJobCreateResponse
from app.schemas.job import (
    JobCancelResponse,
    JobCreateRequest,
    JobDeleteResponse,
    JobResponse,
    JobRetryResponse,
    JobSummaryResponse,
)
from app.services.commercial_service import CommercialService
from app.services.job_service import JobService
from app.tts.engine import SynthesisRequest
from app.tts.registry import EngineNotAvailableError
from app.tts.voices import VoiceNotFoundError

router = APIRouter(prefix="/jobs", tags=["Jobs"])
_job_service = JobService()
_job_repository = JobRepository()
_commercial_service = CommercialService()


def get_client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


def _schedule_delay(scheduled_for: datetime | None) -> float:
    if scheduled_for is None:
        return 0.0
    return max(0.0, (ensure_utc(scheduled_for) - utc_now()).total_seconds())


def validate_job_request(
    payload: JobCreateRequest,
    *,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> None:
    try:
        engine = engine_registry.get(payload.engine)
        voice_catalog.resolve(
            voice_id=payload.voice,
            provider=payload.engine,
            language=payload.language,
        )
        engine.validate_request(
            SynthesisRequest(
                text=payload.text,
                output_path=Path("validation.wav"),
                sample_rate=payload.sample_rate,
                speed=payload.speed,
                volume=payload.volume,
                voice_id=payload.voice,
                language=payload.language,
                output_format=payload.output_format,
            )
        )
    except (EngineNotAvailableError, VoiceNotFoundError, ValueError) as exception:
        raise ValidationException(str(exception)) from exception


@router.post(
    "",
    response_model=ApiResponse[JobResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create queued job",
)
async def create_job(
    payload: JobCreateRequest,
    session: DatabaseSession,
    current_user: JobsWriter,
    queue_service: ApplicationQueueService,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[JobResponse]:
    await _commercial_service.enforce_job_quota(
        session, user=current_user, character_count=len(payload.text)
    )
    validate_job_request(
        payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
    )

    job = Job(
        user_id=current_user.id,
        title=payload.title,
        text=payload.text,
        voice=payload.voice,
        language=payload.language,
        engine=payload.engine,
        output_format=payload.output_format,
        speed=payload.speed,
        volume=payload.volume,
        sample_rate=payload.sample_rate,
        priority=payload.priority,
        scheduled_for=payload.scheduled_for,
        max_attempts=payload.max_attempts,
    )
    await _job_repository.add(session, job)
    await _commercial_service.record_job_created(
        session, user_id=current_user.id, job_id=job.id, characters=len(payload.text)
    )
    await session.commit()
    await session.refresh(job)

    await queue_service.enqueue(
        job.id,
        priority=job.priority,
        delay_seconds=_schedule_delay(job.scheduled_for),
    )

    return create_success_response(JobResponse.model_validate(job))


@router.post(
    "/batch",
    response_model=ApiResponse[BatchJobCreateResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create multiple queued jobs",
)
async def create_job_batch(
    payload: BatchJobCreateRequest,
    session: DatabaseSession,
    current_user: JobsWriter,
    queue_service: ApplicationQueueService,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[BatchJobCreateResponse]:
    total_characters = sum(len(item.text) for item in payload.jobs)
    await _commercial_service.enforce_job_quota(
        session,
        user=current_user,
        character_count=total_characters,
        requested_jobs=len(payload.jobs),
    )

    jobs: list[Job] = []
    for item in payload.jobs:
        validate_job_request(
            item,
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
        )
        job = Job(
            user_id=current_user.id,
            title=item.title,
            text=item.text,
            voice=item.voice,
            language=item.language,
            engine=item.engine,
            output_format=item.output_format,
            speed=item.speed,
            volume=item.volume,
            sample_rate=item.sample_rate,
            priority=item.priority,
            scheduled_for=item.scheduled_for,
            max_attempts=item.max_attempts,
        )
        await _job_repository.add(session, job)
        await _commercial_service.record_job_created(
            session,
            user_id=current_user.id,
            job_id=job.id,
            characters=len(item.text),
        )
        jobs.append(job)

    await session.commit()
    for job in jobs:
        await session.refresh(job)
        await queue_service.enqueue(
            job.id,
            priority=job.priority,
            delay_seconds=_schedule_delay(job.scheduled_for),
        )

    response = BatchJobCreateResponse(
        created_count=len(jobs),
        total_characters=total_characters,
        jobs=[JobResponse.model_validate(job) for job in jobs],
    )
    return create_success_response(response)


@router.get("", response_model=ApiResponse[Page[JobResponse]], summary="List jobs")
async def list_jobs(
    session: DatabaseSession,
    current_user: JobsReader,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    job_status: Annotated[JobStatus | None, Query(alias="status")] = None,
    search: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    created_from: Annotated[datetime | None, Query()] = None,
    created_to: Annotated[datetime | None, Query()] = None,
) -> ApiResponse[Page[JobResponse]]:
    result = await _job_service.list_jobs(
        session,
        user=current_user,
        pagination=PaginationParams(page=page, page_size=page_size),
        status=job_status,
        search=search,
        created_from=created_from,
        created_to=created_to,
    )
    return create_success_response(result)


@router.get(
    "/summary",
    response_model=ApiResponse[JobSummaryResponse],
    summary="Get job dashboard summary",
)
async def get_job_summary(
    session: DatabaseSession,
    current_user: JobsReader,
) -> ApiResponse[JobSummaryResponse]:
    summary = await _job_service.get_summary(session, user=current_user)
    return create_success_response(summary)


@router.get("/{job_id}", response_model=ApiResponse[JobResponse], summary="Get job")
async def get_job(
    job_id: UUID,
    session: DatabaseSession,
    current_user: JobsReader,
) -> ApiResponse[JobResponse]:
    job = await _job_service.get_job(session, user=current_user, job_id=job_id)
    return create_success_response(JobResponse.model_validate(job))


@router.post(
    "/{job_id}/cancel",
    response_model=ApiResponse[JobCancelResponse],
    summary="Cancel job",
)
async def cancel_job(
    job_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: JobsWriter,
) -> ApiResponse[JobCancelResponse]:
    job = await _job_service.request_cancel(
        session,
        user=current_user,
        job_id=job_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(
        JobCancelResponse(
            id=job.id,
            status=job.status,
            cancel_requested=job.cancel_requested,
        )
    )


@router.post(
    "/{job_id}/retry",
    response_model=ApiResponse[JobRetryResponse],
    summary="Retry failed or cancelled job",
)
async def retry_job(
    job_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: JobsWriter,
    queue_service: ApplicationQueueService,
) -> ApiResponse[JobRetryResponse]:
    job = await _job_service.retry(
        session,
        user=current_user,
        job_id=job_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    await queue_service.enqueue(job.id, priority=job.priority)
    return create_success_response(
        JobRetryResponse(
            id=job.id,
            status=job.status,
            cancel_requested=job.cancel_requested,
        )
    )


@router.delete(
    "/{job_id}",
    response_model=ApiResponse[JobDeleteResponse],
    summary="Delete terminal job and its artifact",
)
async def delete_job(
    job_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: JobsWriter,
    storage: ApplicationArtifactStorage,
) -> ApiResponse[JobDeleteResponse]:
    result = await _job_service.delete_job(
        session,
        user=current_user,
        job_id=job_id,
        storage=storage,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(result)
