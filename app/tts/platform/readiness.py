from __future__ import annotations

import importlib.metadata
import importlib.util
import shutil

from app.tts.platform.manifests import PROVIDER_MANIFESTS
from app.tts.platform.types import (
    HardwareProfile,
    InstallationState,
    ProviderReadiness,
)


def inspect_provider_readiness(
    hardware: HardwareProfile,
) -> tuple[ProviderReadiness, ...]:
    results: list[ProviderReadiness] = []
    for manifest in PROVIDER_MANIFESTS:
        if not manifest.supports_cpu and not hardware.cuda_available:
            results.append(
                ProviderReadiness(
                    manifest=manifest,
                    state=InstallationState.UNSUPPORTED,
                    reason="Engine này cần GPU NVIDIA/CUDA.",
                )
            )
            continue
        if (
            manifest.minimum_vram_gb is not None
            and hardware.nvidia_vram_gb is not None
            and hardware.nvidia_vram_gb < manifest.minimum_vram_gb
        ):
            results.append(
                ProviderReadiness(
                    manifest=manifest,
                    state=InstallationState.UNSUPPORTED,
                    reason=(
                        f"Cần ít nhất {manifest.minimum_vram_gb:g} GB VRAM; "
                        f"máy hiện có {hardware.nvidia_vram_gb:g} GB."
                    ),
                )
            )
            continue
        package_found = bool(
            manifest.package_name and importlib.util.find_spec(manifest.package_name) is not None
        )
        executable_found = bool(manifest.executable_name and shutil.which(manifest.executable_name))
        if package_found or executable_found:
            version: str | None = None
            if manifest.package_name:
                try:
                    version = importlib.metadata.version(manifest.package_name)
                except importlib.metadata.PackageNotFoundError:
                    version = None
            results.append(
                ProviderReadiness(
                    manifest=manifest,
                    state=InstallationState.READY,
                    reason="Engine đã được phát hiện trên hệ thống.",
                    detected_version=version,
                )
            )
        else:
            results.append(
                ProviderReadiness(
                    manifest=manifest,
                    state=InstallationState.MISSING,
                    reason="Chưa cài runtime/model của engine.",
                )
            )
    return tuple(results)
