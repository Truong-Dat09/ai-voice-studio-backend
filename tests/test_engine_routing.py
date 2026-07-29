from __future__ import annotations

from pathlib import Path

import pytest

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import DevelopmentTTSEngine, SynthesisRequest
from app.tts.registry import EngineRegistry
from app.tts.routing import EngineRouteNotFoundError, EngineRouter, EngineRouteRequest
from app.tts.runtime.cache import SynthesisCache
from app.tts.runtime.orchestrator import EngineOrchestrator
from app.tts.runtime.types import RuntimePolicy
from app.tts.voices import create_default_voice_catalog


def create_router() -> EngineRouter:
    return EngineRouter(
        registry=EngineRegistry((DevelopmentTTSEngine(),)),
        voices=create_default_voice_catalog(),
    )


def test_router_rejects_development_engine_without_explicit_fallback() -> None:
    router = create_router()

    with pytest.raises(EngineRouteNotFoundError):
        router.resolve(EngineRouteRequest(language="vi-VN"))


def test_router_resolves_voice_provider_and_normalizes_language() -> None:
    route = create_router().resolve(
        EngineRouteRequest(
            language="vi-VN",
            voice_id="development-female",
            sample_rate=24_000,
        )
    )

    assert route.provider is VoiceProvider.DEVELOPMENT
    assert route.voice is not None
    assert route.voice.id == "development-female"


def test_router_uses_explicit_development_fallback() -> None:
    route = create_router().resolve(
        EngineRouteRequest(
            language="en-US",
            allow_development_fallback=True,
            preferred_providers=(VoiceProvider.DEVELOPMENT,),
        )
    )

    assert route.provider is VoiceProvider.DEVELOPMENT
    assert route.voice is not None
    assert route.voice.is_default


@pytest.mark.asyncio
async def test_orchestrator_routes_and_synthesizes(tmp_path: Path) -> None:
    registry = EngineRegistry((DevelopmentTTSEngine(),))
    orchestrator = EngineOrchestrator(
        registry=registry,
        cache=SynthesisCache(tmp_path / "cache"),
        policy=RuntimePolicy(),
        router=EngineRouter(registry=registry, voices=create_default_voice_catalog()),
    )
    request = SynthesisRequest(
        text="Xin chào AI Voice Studio",
        output_path=tmp_path / "routed.wav",
        sample_rate=24_000,
        speed=1.0,
        volume=1.0,
        voice_id="default",
        language="vi-VN",
        output_format=OutputFormat.WAV,
    )

    route, result = await orchestrator.route_and_synthesize(
        EngineRouteRequest(
            language=request.language,
            voice_id="development-female",
            output_format=request.output_format,
            sample_rate=request.sample_rate,
        ),
        request,
    )

    assert route.provider is VoiceProvider.DEVELOPMENT
    assert result.output_path.exists()
    assert result.sample_rate == 24_000
