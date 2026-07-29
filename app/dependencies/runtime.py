from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.tts.runtime import EngineOrchestrator


def get_engine_orchestrator(request: Request) -> EngineOrchestrator:
    return cast(EngineOrchestrator, request.app.state.engine_orchestrator)


ApplicationEngineOrchestrator = Annotated[
    EngineOrchestrator,
    Depends(get_engine_orchestrator),
]
