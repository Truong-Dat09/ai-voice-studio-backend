from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.core.enums import VoiceProvider
from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentUser
from app.dependencies.tts import ApplicationEngineRegistry, ApplicationVoiceCatalog
from app.schemas.voice import EngineCapabilitiesResponse, VoiceResponse

router = APIRouter(prefix="/voices", tags=["Voices"])


@router.get(
    "/engines",
    response_model=ApiResponse[list[EngineCapabilitiesResponse]],
    summary="List available TTS engines",
)
async def list_engines(
    current_user: CurrentUser,
    registry: ApplicationEngineRegistry,
) -> ApiResponse[list[EngineCapabilitiesResponse]]:
    del current_user
    return create_success_response(
        [
            EngineCapabilitiesResponse.from_capabilities(capabilities)
            for capabilities in registry.capabilities()
        ]
    )


@router.get(
    "",
    response_model=ApiResponse[list[VoiceResponse]],
    summary="List available voices",
)
async def list_voices(
    current_user: CurrentUser,
    catalog: ApplicationVoiceCatalog,
    provider: Annotated[VoiceProvider | None, Query()] = None,
    language: Annotated[str | None, Query(min_length=2, max_length=16)] = None,
) -> ApiResponse[list[VoiceResponse]]:
    del current_user
    voices = catalog.list(provider=provider, language=language)
    return create_success_response([VoiceResponse.from_profile(voice) for voice in voices])
