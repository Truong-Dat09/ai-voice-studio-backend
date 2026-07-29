from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.tts.registry import EngineRegistry
from app.tts.voices import VoiceCatalog


def get_engine_registry(request: Request) -> EngineRegistry:
    return cast(EngineRegistry, request.app.state.engine_registry)


def get_voice_catalog(request: Request) -> VoiceCatalog:
    return cast(VoiceCatalog, request.app.state.voice_catalog)


ApplicationEngineRegistry = Annotated[EngineRegistry, Depends(get_engine_registry)]
ApplicationVoiceCatalog = Annotated[VoiceCatalog, Depends(get_voice_catalog)]
