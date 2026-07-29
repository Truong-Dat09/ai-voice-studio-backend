from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

from app.core.response import ApiResponse, create_success_response
from app.db.dependencies import DatabaseSession
from app.dependencies.auth import CurrentUser
from app.dependencies.queue import ApplicationQueueService
from app.dependencies.tts import ApplicationEngineRegistry, ApplicationVoiceCatalog
from app.schemas.job import JobResponse
from app.schemas.voice_studio import (
    CreateJobFromVoiceProfileRequest,
    EngineReadinessResponse,
    PronunciationDictionaryCreateRequest,
    PronunciationDictionaryResponse,
    PronunciationDictionaryUpdateRequest,
    PronunciationRuleCreateRequest,
    PronunciationRuleResponse,
    PronunciationRuleUpdateRequest,
    VoiceStudioPreviewRequest,
    VoiceStudioPreviewResponse,
    VoiceStudioProfileCreateRequest,
    VoiceStudioProfileResponse,
    VoiceStudioProfileUpdateRequest,
)
from app.services.voice_studio_service import VoiceStudioService

router = APIRouter(prefix="/voice-studio", tags=["Voice Studio"])
_service = VoiceStudioService()


@router.get(
    "/dictionaries",
    response_model=ApiResponse[list[PronunciationDictionaryResponse]],
)
async def list_dictionaries(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[list[PronunciationDictionaryResponse]]:
    dictionaries = await _service.list_dictionaries(session, user=current_user)
    responses: list[PronunciationDictionaryResponse] = []
    for dictionary in dictionaries:
        rules = await _service.list_rules(
            session,
            user=current_user,
            dictionary_id=dictionary.id,
        )
        response = PronunciationDictionaryResponse.model_validate(dictionary).model_copy(
            update={"rule_count": len(rules)}
        )
        responses.append(response)
    return create_success_response(responses)


@router.post(
    "/dictionaries",
    response_model=ApiResponse[PronunciationDictionaryResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_dictionary(
    payload: PronunciationDictionaryCreateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[PronunciationDictionaryResponse]:
    dictionary = await _service.create_dictionary(
        session,
        user=current_user,
        payload=payload,
    )
    return create_success_response(PronunciationDictionaryResponse.model_validate(dictionary))


@router.patch(
    "/dictionaries/{dictionary_id}",
    response_model=ApiResponse[PronunciationDictionaryResponse],
)
async def update_dictionary(
    dictionary_id: UUID,
    payload: PronunciationDictionaryUpdateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[PronunciationDictionaryResponse]:
    dictionary = await _service.update_dictionary(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
        payload=payload,
    )
    return create_success_response(PronunciationDictionaryResponse.model_validate(dictionary))


@router.delete("/dictionaries/{dictionary_id}", response_model=ApiResponse[dict[str, bool]])
async def delete_dictionary(
    dictionary_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    await _service.delete_dictionary(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
    )
    return create_success_response({"deleted": True})


@router.get(
    "/dictionaries/{dictionary_id}/rules",
    response_model=ApiResponse[list[PronunciationRuleResponse]],
)
async def list_rules(
    dictionary_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[list[PronunciationRuleResponse]]:
    rules = await _service.list_rules(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
    )
    return create_success_response(
        [PronunciationRuleResponse.model_validate(rule) for rule in rules]
    )


@router.post(
    "/dictionaries/{dictionary_id}/rules",
    response_model=ApiResponse[PronunciationRuleResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_rule(
    dictionary_id: UUID,
    payload: PronunciationRuleCreateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[PronunciationRuleResponse]:
    rule = await _service.create_rule(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
        payload=payload,
    )
    return create_success_response(PronunciationRuleResponse.model_validate(rule))


@router.patch(
    "/dictionaries/{dictionary_id}/rules/{rule_id}",
    response_model=ApiResponse[PronunciationRuleResponse],
)
async def update_rule(
    dictionary_id: UUID,
    rule_id: UUID,
    payload: PronunciationRuleUpdateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[PronunciationRuleResponse]:
    rule = await _service.update_rule(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
        rule_id=rule_id,
        payload=payload,
    )
    return create_success_response(PronunciationRuleResponse.model_validate(rule))


@router.delete(
    "/dictionaries/{dictionary_id}/rules/{rule_id}",
    response_model=ApiResponse[dict[str, bool]],
)
async def delete_rule(
    dictionary_id: UUID,
    rule_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    await _service.delete_rule(
        session,
        user=current_user,
        dictionary_id=dictionary_id,
        rule_id=rule_id,
    )
    return create_success_response({"deleted": True})


@router.post(
    "/pronunciation/preview",
    response_model=ApiResponse[VoiceStudioPreviewResponse],
)
async def preview_pronunciation(
    payload: VoiceStudioPreviewRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[VoiceStudioPreviewResponse]:
    preview = await _service.preview_pronunciation(
        session,
        user=current_user,
        text=payload.text,
        dictionary_id=payload.dictionary_id,
    )
    return create_success_response(preview)


@router.get(
    "/profiles",
    response_model=ApiResponse[list[VoiceStudioProfileResponse]],
)
async def list_profiles(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[list[VoiceStudioProfileResponse]]:
    profiles = await _service.list_profiles(session, user=current_user)
    return create_success_response(
        [VoiceStudioProfileResponse.model_validate(profile) for profile in profiles]
    )


@router.post(
    "/profiles",
    response_model=ApiResponse[VoiceStudioProfileResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    payload: VoiceStudioProfileCreateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[VoiceStudioProfileResponse]:
    profile = await _service.create_profile(
        session,
        user=current_user,
        payload=payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
    )
    return create_success_response(VoiceStudioProfileResponse.model_validate(profile))


@router.get(
    "/profiles/{profile_id}",
    response_model=ApiResponse[VoiceStudioProfileResponse],
)
async def get_profile(
    profile_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[VoiceStudioProfileResponse]:
    profile = await _service.get_profile(
        session,
        user=current_user,
        profile_id=profile_id,
    )
    return create_success_response(VoiceStudioProfileResponse.model_validate(profile))


@router.patch(
    "/profiles/{profile_id}",
    response_model=ApiResponse[VoiceStudioProfileResponse],
)
async def update_profile(
    profile_id: UUID,
    payload: VoiceStudioProfileUpdateRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[VoiceStudioProfileResponse]:
    profile = await _service.update_profile(
        session,
        user=current_user,
        profile_id=profile_id,
        payload=payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
    )
    return create_success_response(VoiceStudioProfileResponse.model_validate(profile))


@router.delete("/profiles/{profile_id}", response_model=ApiResponse[dict[str, bool]])
async def delete_profile(
    profile_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    await _service.delete_profile(
        session,
        user=current_user,
        profile_id=profile_id,
    )
    return create_success_response({"deleted": True})


@router.post(
    "/profiles/{profile_id}/jobs",
    response_model=ApiResponse[JobResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_job_from_profile(
    profile_id: UUID,
    payload: CreateJobFromVoiceProfileRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    queue_service: ApplicationQueueService,
    engine_registry: ApplicationEngineRegistry,
    voice_catalog: ApplicationVoiceCatalog,
) -> ApiResponse[JobResponse]:
    profile = await _service.get_profile(
        session,
        user=current_user,
        profile_id=profile_id,
    )
    job = await _service.create_job_from_profile(
        session,
        user=current_user,
        profile=profile,
        payload=payload,
        engine_registry=engine_registry,
        voice_catalog=voice_catalog,
    )
    await queue_service.enqueue(job.id)
    return create_success_response(JobResponse.model_validate(job))


@router.get(
    "/engines/readiness",
    response_model=ApiResponse[list[EngineReadinessResponse]],
)
async def list_engine_readiness(
    engine_registry: ApplicationEngineRegistry,
) -> ApiResponse[list[EngineReadinessResponse]]:
    responses = []
    for capabilities in engine_registry.capabilities():
        responses.append(
            EngineReadinessResponse(
                provider=capabilities.provider,
                display_name=capabilities.display_name,
                ready=True,
                supported_languages=sorted(capabilities.supported_languages),
                supported_formats=sorted(
                    capabilities.supported_formats,
                    key=lambda item: item.value,
                ),
                supported_sample_rates=sorted(capabilities.supported_sample_rates),
                supports_streaming=capabilities.supports_streaming,
                supports_voice_cloning=capabilities.supports_voice_cloning,
                supports_pitch=capabilities.supports_pitch,
                supports_emotion=capabilities.supports_emotion,
                supports_speaking_style=capabilities.supports_speaking_style,
            )
        )
    return create_success_response(responses)
