from __future__ import annotations

from collections.abc import Iterable

from app.core.enums import VoiceProvider
from app.tts.engine import DevelopmentTTSEngine, EngineCapabilities, TTSEngine


class EngineAlreadyRegisteredError(ValueError):
    """Raised when a provider is registered more than once."""


class EngineNotAvailableError(LookupError):
    """Raised when a requested provider has no active engine."""


class EngineRegistry:
    def __init__(self, engines: Iterable[TTSEngine] = ()) -> None:
        self._engines: dict[VoiceProvider, TTSEngine] = {}
        for engine in engines:
            self.register(engine)

    def register(self, engine: TTSEngine, *, replace: bool = False) -> None:
        provider = engine.capabilities.provider
        if provider in self._engines and not replace:
            raise EngineAlreadyRegisteredError(f"Engine provider đã được đăng ký: {provider.value}")
        self._engines[provider] = engine

    def unregister(self, provider: VoiceProvider) -> None:
        self._engines.pop(provider, None)

    def get(self, provider: VoiceProvider) -> TTSEngine:
        engine = self._engines.get(provider)
        if engine is None:
            raise EngineNotAvailableError(f"Engine chưa được tích hợp: {provider.value}")
        return engine

    def contains(self, provider: VoiceProvider) -> bool:
        return provider in self._engines

    def providers(self) -> tuple[VoiceProvider, ...]:
        return tuple(sorted(self._engines, key=lambda provider: provider.value))

    def capabilities(self) -> tuple[EngineCapabilities, ...]:
        return tuple(
            engine.capabilities
            for _, engine in sorted(self._engines.items(), key=lambda item: item[0].value)
        )


def create_default_engine_registry() -> EngineRegistry:
    return EngineRegistry((DevelopmentTTSEngine(),))
