from __future__ import annotations

import pytest

from app.core.enums import VoiceProvider
from app.tts.platform import (
    ComputeDevice,
    EngineSelectionPolicy,
    HardwareProfile,
    InstallationState,
    ProviderReadiness,
    TextLimitPolicy,
    get_manifest,
    normalize_speed,
    speed_steps,
)


def hardware(*, cuda: bool = False, vram: float | None = None) -> HardwareProfile:
    return HardwareProfile(
        operating_system="Windows",
        architecture="AMD64",
        cpu_name="Test CPU",
        logical_cpu_count=12,
        memory_gb=16,
        nvidia_gpu_name="RTX Test" if cuda else None,
        nvidia_vram_gb=vram,
        cuda_available=cuda,
        recommended_device=ComputeDevice.CUDA if cuda else ComputeDevice.CPU,
    )


def ready(provider: VoiceProvider) -> ProviderReadiness:
    return ProviderReadiness(
        manifest=get_manifest(provider),
        state=InstallationState.READY,
        reason="ready",
    )


def test_speed_controls_have_exact_steps() -> None:
    values = speed_steps()
    assert values[0] == 0.5
    assert values[-1] == 2.0
    assert len(values) == 31
    assert normalize_speed(1.03) == 1.05


def test_long_text_policy_supports_hard_limit() -> None:
    policy = TextLimitPolicy()
    assert policy.validate("a" * 50_000) == 50_000
    assert policy.validate("a" * 500_000, requested_limit=500_000) == 500_000
    with pytest.raises(ValueError):
        policy.validate("a" * 50_001)


def test_selector_prefers_kokoro_for_balanced_mode() -> None:
    recommendation = EngineSelectionPolicy().recommend(
        hardware(cuda=True, vram=12),
        (ready(VoiceProvider.KOKORO), ready(VoiceProvider.CHATTERBOX)),
    )
    assert recommendation.provider is VoiceProvider.KOKORO
    assert recommendation.device is ComputeDevice.CUDA


def test_selector_prefers_chatterbox_for_quality_mode() -> None:
    recommendation = EngineSelectionPolicy().recommend(
        hardware(cuda=True, vram=12),
        (ready(VoiceProvider.KOKORO), ready(VoiceProvider.CHATTERBOX)),
        prefer_quality=True,
    )
    assert recommendation.provider is VoiceProvider.CHATTERBOX
