from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.enums import VoiceProvider
from app.tts.platform import (
    ComputeDevice,
    EngineRecommendation,
    EngineTier,
    HardwareProfile,
    InstallationState,
    ProviderReadiness,
)


class HardwareProfileResponse(BaseModel):
    operating_system: str
    architecture: str
    cpu_name: str
    logical_cpu_count: int
    memory_gb: float | None
    nvidia_gpu_name: str | None
    nvidia_vram_gb: float | None
    cuda_available: bool
    recommended_device: ComputeDevice

    @classmethod
    def from_domain(cls, profile: HardwareProfile) -> HardwareProfileResponse:
        return cls(
            operating_system=profile.operating_system,
            architecture=profile.architecture,
            cpu_name=profile.cpu_name,
            logical_cpu_count=profile.logical_cpu_count,
            memory_gb=profile.memory_gb,
            nvidia_gpu_name=profile.nvidia_gpu_name,
            nvidia_vram_gb=profile.nvidia_vram_gb,
            cuda_available=profile.cuda_available,
            recommended_device=profile.recommended_device,
        )


class ProviderReadinessResponse(BaseModel):
    provider: VoiceProvider
    display_name: str
    tier: EngineTier
    state: InstallationState
    reason: str
    detected_version: str | None
    local: bool
    free: bool
    supports_vietnamese: bool
    supports_cpu: bool
    supports_cuda: bool
    supports_voice_cloning: bool
    minimum_ram_gb: float
    minimum_vram_gb: float | None
    description: str

    @classmethod
    def from_domain(cls, item: ProviderReadiness) -> ProviderReadinessResponse:
        manifest = item.manifest
        return cls(
            provider=manifest.provider,
            display_name=manifest.display_name,
            tier=manifest.tier,
            state=item.state,
            reason=item.reason,
            detected_version=item.detected_version,
            local=manifest.local,
            free=manifest.free,
            supports_vietnamese=manifest.supports_vietnamese,
            supports_cpu=manifest.supports_cpu,
            supports_cuda=manifest.supports_cuda,
            supports_voice_cloning=manifest.supports_voice_cloning,
            minimum_ram_gb=manifest.minimum_ram_gb,
            minimum_vram_gb=manifest.minimum_vram_gb,
            description=manifest.description,
        )


class EngineRecommendationResponse(BaseModel):
    provider: VoiceProvider
    device: ComputeDevice
    tier: EngineTier
    reason: str

    @classmethod
    def from_domain(cls, value: EngineRecommendation) -> EngineRecommendationResponse:
        return cls(
            provider=value.provider,
            device=value.device,
            tier=value.tier,
            reason=value.reason,
        )


class TuningConstraintsResponse(BaseModel):
    speed_min: float
    speed_max: float
    speed_step: float
    speed_values: list[float]
    pitch_min: float
    pitch_max: float
    volume_min: float
    volume_max: float


class TextCapacityRequest(BaseModel):
    character_count: int = Field(ge=0, le=500_000)
    chunk_size: int = Field(default=500, ge=100, le=5000)


class TextCapacityResponse(BaseModel):
    character_count: int
    estimated_chunks: int
    default_max_characters: int
    hard_max_characters: int
    accepted_by_default: bool
    accepted_by_hard_limit: bool


class EnginePlatformOverviewResponse(BaseModel):
    hardware: HardwareProfileResponse
    providers: list[ProviderReadinessResponse]
    recommendation: EngineRecommendationResponse
