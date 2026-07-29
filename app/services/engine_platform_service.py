from __future__ import annotations

from app.schemas.engine_platform import (
    EnginePlatformOverviewResponse,
    EngineRecommendationResponse,
    HardwareProfileResponse,
    ProviderReadinessResponse,
    TextCapacityResponse,
    TuningConstraintsResponse,
)
from app.tts.platform import (
    EngineSelectionPolicy,
    TextLimitPolicy,
    detect_hardware,
    inspect_provider_readiness,
    speed_steps,
)
from app.tts.platform.tuning import (
    PITCH_MAX,
    PITCH_MIN,
    SPEED_MAX,
    SPEED_MIN,
    SPEED_STEP,
    VOLUME_MAX,
    VOLUME_MIN,
)


class EnginePlatformService:
    def __init__(self) -> None:
        self._selection_policy = EngineSelectionPolicy()
        self._text_limits = TextLimitPolicy()

    def overview(self, *, prefer_quality: bool = False) -> EnginePlatformOverviewResponse:
        hardware = detect_hardware()
        readiness = inspect_provider_readiness(hardware)
        recommendation = self._selection_policy.recommend(
            hardware,
            readiness,
            prefer_quality=prefer_quality,
        )
        return EnginePlatformOverviewResponse(
            hardware=HardwareProfileResponse.from_domain(hardware),
            providers=[ProviderReadinessResponse.from_domain(item) for item in readiness],
            recommendation=EngineRecommendationResponse.from_domain(recommendation),
        )

    def tuning_constraints(self) -> TuningConstraintsResponse:
        return TuningConstraintsResponse(
            speed_min=SPEED_MIN,
            speed_max=SPEED_MAX,
            speed_step=SPEED_STEP,
            speed_values=list(speed_steps()),
            pitch_min=PITCH_MIN,
            pitch_max=PITCH_MAX,
            volume_min=VOLUME_MIN,
            volume_max=VOLUME_MAX,
        )

    def estimate_capacity(self, character_count: int, chunk_size: int) -> TextCapacityResponse:
        return TextCapacityResponse(
            character_count=character_count,
            estimated_chunks=self._text_limits.estimate_chunks(character_count, chunk_size),
            default_max_characters=self._text_limits.default_max_characters,
            hard_max_characters=self._text_limits.hard_max_characters,
            accepted_by_default=character_count <= self._text_limits.default_max_characters,
            accepted_by_hard_limit=character_count <= self._text_limits.hard_max_characters,
        )
