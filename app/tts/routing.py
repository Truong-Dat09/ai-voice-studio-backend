from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import EngineCapabilities
from app.tts.registry import EngineRegistry
from app.tts.voices import VoiceCatalog, VoiceNotFoundError, VoiceProfile


class EngineRouteNotFoundError(LookupError):
    """Raised when no registered engine can satisfy a synthesis request."""


@dataclass(frozen=True, slots=True)
class EngineRouteRequest:
    language: str
    voice_id: str | None = None
    output_format: OutputFormat = OutputFormat.WAV
    sample_rate: int | None = None
    preferred_providers: tuple[VoiceProvider, ...] = ()
    allow_development_fallback: bool = False


@dataclass(frozen=True, slots=True)
class EngineRoute:
    provider: VoiceProvider
    capabilities: EngineCapabilities
    voice: VoiceProfile | None
    reason: str


class EngineRouter:
    """Select an engine deterministically from capabilities and voice metadata."""

    def __init__(self, *, registry: EngineRegistry, voices: VoiceCatalog) -> None:
        self._registry = registry
        self._voices = voices

    def resolve(self, request: EngineRouteRequest) -> EngineRoute:
        language = self._normalize_language(request.language)
        voice = self._resolve_voice(request.voice_id, language)

        if voice is not None:
            capabilities = self._registry.get(voice.provider).capabilities
            self._validate_capabilities(capabilities, request, language)
            return EngineRoute(
                provider=voice.provider,
                capabilities=capabilities,
                voice=voice,
                reason=f"Voice '{voice.id}' yêu cầu engine {voice.provider.value}.",
            )

        candidates = self._matching_capabilities(request, language)
        if not candidates:
            raise EngineRouteNotFoundError(
                "Không có engine đã đăng ký phù hợp với ngôn ngữ, định dạng và sample rate."
            )

        priorities = self._priority_map(request.preferred_providers)
        candidates.sort(
            key=lambda item: (
                priorities.get(item.provider, len(priorities)),
                item.provider is VoiceProvider.DEVELOPMENT,
                item.provider.value,
            )
        )
        selected = candidates[0]
        return EngineRoute(
            provider=selected.provider,
            capabilities=selected,
            voice=self._default_voice(selected.provider, language),
            reason=f"Engine {selected.provider.value} được chọn theo capability và priority.",
        )

    def _matching_capabilities(
        self,
        request: EngineRouteRequest,
        language: str,
    ) -> list[EngineCapabilities]:
        matches: list[EngineCapabilities] = []
        for capabilities in self._registry.capabilities():
            if (
                capabilities.provider is VoiceProvider.DEVELOPMENT
                and not request.allow_development_fallback
            ):
                continue
            try:
                self._validate_capabilities(capabilities, request, language)
            except ValueError:
                continue
            matches.append(capabilities)
        return matches

    def _resolve_voice(self, voice_id: str | None, language: str) -> VoiceProfile | None:
        if voice_id is None:
            return None
        try:
            voice = self._voices.get(voice_id)
        except VoiceNotFoundError as error:
            raise EngineRouteNotFoundError(str(error)) from error
        if not voice.supports_language(language):
            raise EngineRouteNotFoundError(
                f"Giọng {voice.id} không hỗ trợ ngôn ngữ {language}."
            )
        return voice

    def _default_voice(self, provider: VoiceProvider, language: str) -> VoiceProfile | None:
        voices = self._voices.list(provider=provider, language=language)
        if not voices:
            return None
        return next((voice for voice in voices if voice.is_default), voices[0])

    @staticmethod
    def _validate_capabilities(
        capabilities: EngineCapabilities,
        request: EngineRouteRequest,
        language: str,
    ) -> None:
        if language not in capabilities.supported_languages:
            raise ValueError("unsupported language")
        if request.output_format not in capabilities.supported_formats:
            raise ValueError("unsupported output format")
        if (
            request.sample_rate is not None
            and request.sample_rate not in capabilities.supported_sample_rates
        ):
            raise ValueError("unsupported sample rate")

    @staticmethod
    def _priority_map(
        providers: tuple[VoiceProvider, ...],
    ) -> dict[VoiceProvider, int]:
        return {provider: index for index, provider in enumerate(dict.fromkeys(providers))}

    @staticmethod
    def _normalize_language(language: str) -> str:
        normalized = language.strip().lower().split("-", maxsplit=1)[0]
        if not normalized:
            raise ValueError("language không được để trống")
        return normalized
