from __future__ import annotations

from app.core.enums import VoiceProvider
from app.tts.platform.types import EngineTier, ProviderManifest

PROVIDER_MANIFESTS: tuple[ProviderManifest, ...] = (
    ProviderManifest(
        provider=VoiceProvider.KOKORO,
        display_name="Kokoro",
        tier=EngineTier.STANDARD,
        package_name="kokoro",
        executable_name=None,
        local=True,
        free=True,
        supports_vietnamese=True,
        supports_cpu=True,
        supports_cuda=True,
        supports_voice_cloning=False,
        minimum_ram_gb=8,
        minimum_vram_gb=None,
        priority=10,
        description="Engine local nhẹ, ưu tiên tốc độ và độ rõ lời.",
    ),
    ProviderManifest(
        provider=VoiceProvider.CHATTERBOX,
        display_name="Chatterbox",
        tier=EngineTier.PREMIUM,
        package_name="chatterbox",
        executable_name=None,
        local=True,
        free=True,
        supports_vietnamese=True,
        supports_cpu=False,
        supports_cuda=True,
        supports_voice_cloning=True,
        minimum_ram_gb=16,
        minimum_vram_gb=8,
        priority=20,
        description="Engine chất lượng cao và hỗ trợ clone giọng trên GPU NVIDIA.",
    ),
    ProviderManifest(
        provider=VoiceProvider.PIPER,
        display_name="Piper",
        tier=EngineTier.STANDARD,
        package_name="piper",
        executable_name="piper",
        local=True,
        free=True,
        supports_vietnamese=True,
        supports_cpu=True,
        supports_cuda=False,
        supports_voice_cloning=False,
        minimum_ram_gb=4,
        minimum_vram_gb=None,
        priority=30,
        description="Engine dự phòng nhẹ, phù hợp máy không có GPU.",
    ),
)


def get_manifest(provider: VoiceProvider) -> ProviderManifest:
    for manifest in PROVIDER_MANIFESTS:
        if manifest.provider is provider:
            return manifest
    raise LookupError(f"Không có manifest cho provider {provider.value}")
