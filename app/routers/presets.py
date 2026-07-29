from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Request, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentUser
from app.dependencies.queue import ApplicationQueueService
from app.dependencies.tts import ApplicationEngineRegistry, ApplicationVoiceCatalog
from app.models.job import Job
from app.repositories.job_repository import JobRepository
from app.schemas.job import JobResponse
from app.schemas.preset import (
    CreateJobFromPresetRequest,
    PresetCreateRequest,
    PresetResponse,
    PresetUpdateRequest,
)
from app.services.tts_preset_service import TTSPresetService
from app.tts.engine import SynthesisRequest

router = APIRouter(prefix="/presets", tags=["TTS Presets"])
_service = TTSPresetService()
_job_repository = JobRepository()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


@router.get("", response_model=ApiResponse[list[PresetResponse]], summary="List TTS presets")
async def list_presets(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[list[PresetResponse]]:
    presets = await _service.list_presets(session, user=current_user)
    return create_success_response(presets)


@router.post(
    "",
    response_model=ApiResponse[PresetResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create TTS preset",
)
async def create_preset(
    payload: PresetCreateRequest,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[PresetResponse]:
    preset = await _service.create(
        session,
        user=current_user,
        payload=payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(PresetResponse.model_validate(preset))


@router.get(
    "/{preset_id}",
    response_model=ApiResponse[PresetResponse],
    summary="Get TTS preset",
)
async def get_preset(
    preset_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[PresetResponse]:
    preset = await _service.get_preset(session, user=current_user, preset_id=preset_id)
    return create_success_response(PresetResponse.model_validate(preset))


@router.patch(
    "/{preset_id}",
    response_model=ApiResponse[PresetResponse],
    summary="Update TTS preset",
)
async def update_preset(
    preset_id: UUID,
    payload: PresetUpdateRequest,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[PresetResponse]:
    preset = await _service.update(
        session,
        user=current_user,
        preset_id=preset_id,
        payload=payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response(PresetResponse.model_validate(preset))


@router.delete(
    "/{preset_id}",
    response_model=ApiResponse[dict[str, bool]],
    summary="Delete TTS preset",
)
async def delete_preset(
    preset_id: UUID,
    request: Request,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    await _service.delete(
        session,
        user=current_user,
        preset_id=preset_id,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return create_success_response({"deleted": True})


@router.post(
    "/{preset_id}/jobs",
    response_model=ApiResponse[JobResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create queued job from TTS preset",
)
async def create_job_from_preset(
    preset_id: UUID,
    payload: CreateJobFromPresetRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    queue_service: ApplicationQueueService,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[JobResponse]:
    preset = await _service.get_preset(session, user=current_user, preset_id=preset_id)
    _service.validate_settings(
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
        engine=preset.engine,
        voice=preset.voice,
        language=preset.language,
        output_format=preset.output_format,
        sample_rate=preset.sample_rate,
        speed=preset.speed,
        volume=preset.volume,
    )
    engine_registry.get(preset.engine).validate_request(
        SynthesisRequest(
            text=payload.text,
            output_path=Path("validation.wav"),
            sample_rate=preset.sample_rate,
            speed=preset.speed,
            volume=preset.volume,
            voice_id=preset.voice,
            language=preset.language,
            output_format=preset.output_format,
        )
    )

    job = Job(
        user_id=current_user.id,
        title=payload.title,
        text=payload.text,
        voice=preset.voice,
        language=preset.language,
        engine=preset.engine,
        output_format=preset.output_format,
        speed=preset.speed,
        volume=preset.volume,
        sample_rate=preset.sample_rate,
    )
    await _job_repository.add(session, job)
    await session.commit()
    await session.refresh(job)
    await queue_service.enqueue(job.id)
    return create_success_response(JobResponse.model_validate(job))
