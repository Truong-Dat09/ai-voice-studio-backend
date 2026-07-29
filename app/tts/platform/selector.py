from __future__ import annotations

from app.core.enums import VoiceProvider
from app.tts.platform.types import (
    ComputeDevice,
    EngineRecommendation,
    EngineTier,
    HardwareProfile,
    InstallationState,
    ProviderReadiness,
)


class EngineSelectionPolicy:
    def recommend(
        self,
        hardware: HardwareProfile,
        readiness: tuple[ProviderReadiness, ...],
        *,
        prefer_quality: bool = False,
    ) -> EngineRecommendation:
        ready = {
            item.manifest.provider: item
            for item in readiness
            if item.state is InstallationState.READY
        }

        if prefer_quality and VoiceProvider.CHATTERBOX in ready and hardware.cuda_available:
            return EngineRecommendation(
                provider=VoiceProvider.CHATTERBOX,
                device=ComputeDevice.CUDA,
                tier=EngineTier.PREMIUM,
                reason="Ưu tiên chất lượng cao trên GPU NVIDIA đã sẵn sàng.",
            )
        if VoiceProvider.KOKORO in ready:
            return EngineRecommendation(
                provider=VoiceProvider.KOKORO,
                device=hardware.recommended_device,
                tier=EngineTier.STANDARD,
                reason="Cân bằng tốt giữa tốc độ, độ rõ và tài nguyên máy.",
            )
        if VoiceProvider.PIPER in ready:
            return EngineRecommendation(
                provider=VoiceProvider.PIPER,
                device=ComputeDevice.CPU,
                tier=EngineTier.STANDARD,
                reason="Engine nhẹ nhất đang sẵn sàng trên máy.",
            )
        return EngineRecommendation(
            provider=VoiceProvider.DEVELOPMENT,
            device=ComputeDevice.CPU,
            tier=EngineTier.STANDARD,
            reason="Chưa có engine thật được cài; dùng Development Engine để kiểm thử.",
        )
