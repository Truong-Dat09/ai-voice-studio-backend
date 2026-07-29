from __future__ import annotations

import json
from dataclasses import asdict
from typing import TextIO

from app.tts.platform import EngineSelectionPolicy, detect_hardware, inspect_provider_readiness


def build_platform_report() -> dict[str, object]:
    """Build a serializable engine-platform report without requiring FastAPI startup."""
    hardware = detect_hardware()
    readiness = inspect_provider_readiness(hardware)
    recommendation = EngineSelectionPolicy().recommend(hardware, readiness)
    return {
        "hardware": asdict(hardware),
        "providers": [
            {
                "provider": item.manifest.provider.value,
                "display_name": item.manifest.display_name,
                "state": item.state.value,
                "reason": item.reason,
                "detected_version": item.detected_version,
            }
            for item in readiness
        ],
        "recommendation": {
            "provider": recommendation.provider.value,
            "device": recommendation.device.value,
            "tier": recommendation.tier.value,
            "reason": recommendation.reason,
        },
    }


def write_human_report(report: dict[str, object], output: TextIO) -> None:
    hardware = report["hardware"]
    providers = report["providers"]
    recommendation = report["recommendation"]
    if not isinstance(hardware, dict) or not isinstance(providers, list):
        raise TypeError("Báo cáo nền tảng không hợp lệ")
    if not isinstance(recommendation, dict):
        raise TypeError("Khuyến nghị engine không hợp lệ")

    output.write("=== AI Voice Studio Engine Platform ===\n")
    output.write(
        f"OS: {hardware.get('operating_system', 'Unknown')} {hardware.get('architecture', '')}\n"
    )
    output.write(f"CPU: {hardware.get('cpu_name', 'Unknown CPU')}\n")
    output.write(f"CPU threads: {hardware.get('logical_cpu_count', 'unknown')}\n")
    output.write(f"RAM: {hardware.get('memory_gb') or 'unknown'} GB\n")
    output.write(f"GPU: {hardware.get('nvidia_gpu_name') or 'Không phát hiện NVIDIA'}\n")
    output.write(f"VRAM: {hardware.get('nvidia_vram_gb') or 'N/A'} GB\n\n")

    for item in providers:
        if isinstance(item, dict):
            output.write(
                f"{item.get('display_name', item.get('provider', 'Engine'))}: "
                f"{item.get('state', 'unknown')} - {item.get('reason', '')}\n"
            )

    output.write("\n")
    output.write(
        "Khuyến nghị: "
        f"{recommendation.get('provider', 'development')} trên "
        f"{recommendation.get('device', 'cpu')}\n"
    )
    output.write(f"{recommendation.get('reason', '')}\n")


def write_json_report(report: dict[str, object], output: TextIO) -> None:
    json.dump(report, output, ensure_ascii=False, indent=2)
    output.write("\n")
