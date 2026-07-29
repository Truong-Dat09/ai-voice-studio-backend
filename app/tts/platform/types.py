from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.core.enums import VoiceProvider


class ComputeDevice(str, Enum):
    CPU = "cpu"
    CUDA = "cuda"


class EngineTier(str, Enum):
    STANDARD = "standard"
    PREMIUM = "premium"
    ULTRA = "ultra"


class InstallationState(str, Enum):
    READY = "ready"
    MISSING = "missing"
    DISABLED = "disabled"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class HardwareProfile:
    operating_system: str
    architecture: str
    cpu_name: str
    logical_cpu_count: int
    memory_gb: float | None
    nvidia_gpu_name: str | None
    nvidia_vram_gb: float | None
    cuda_available: bool
    recommended_device: ComputeDevice


@dataclass(frozen=True, slots=True)
class ProviderManifest:
    provider: VoiceProvider
    display_name: str
    tier: EngineTier
    package_name: str | None
    executable_name: str | None
    local: bool
    free: bool
    supports_vietnamese: bool
    supports_cpu: bool
    supports_cuda: bool
    supports_voice_cloning: bool
    minimum_ram_gb: float
    minimum_vram_gb: float | None
    priority: int
    description: str


@dataclass(frozen=True, slots=True)
class ProviderReadiness:
    manifest: ProviderManifest
    state: InstallationState
    reason: str
    detected_version: str | None = None


@dataclass(frozen=True, slots=True)
class EngineRecommendation:
    provider: VoiceProvider
    device: ComputeDevice
    tier: EngineTier
    reason: str
