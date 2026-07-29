from __future__ import annotations

import os
import platform
import re
import subprocess
from pathlib import Path

from app.tts.platform.types import ComputeDevice, HardwareProfile


def _memory_gb() -> float | None:
    if os.name == "nt":
        try:
            output = subprocess.check_output(
                ["wmic", "computersystem", "get", "TotalPhysicalMemory", "/value"],
                text=True,
                timeout=3,
                stderr=subprocess.DEVNULL,
            )
            match = re.search(r"TotalPhysicalMemory=(\d+)", output)
            if match:
                return round(int(match.group(1)) / (1024**3), 1)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            first = meminfo.read_text(encoding="utf-8").splitlines()[0]
            kib = int(first.split()[1])
            return round(kib / (1024**2), 1)
        except (OSError, IndexError, ValueError):
            return None
    return None


def _nvidia_gpu() -> tuple[str | None, float | None]:
    try:
        output = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=4,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None, None
    if not output:
        return None, None
    first = output.splitlines()[0]
    name, _, memory = first.rpartition(",")
    try:
        vram_gb = round(float(memory.strip()) / 1024, 1)
    except ValueError:
        vram_gb = None
    return name.strip() or None, vram_gb


def detect_hardware() -> HardwareProfile:
    gpu_name, vram_gb = _nvidia_gpu()
    cuda_available = gpu_name is not None
    return HardwareProfile(
        operating_system=platform.system(),
        architecture=platform.machine(),
        cpu_name=platform.processor() or "Unknown CPU",
        logical_cpu_count=os.cpu_count() or 1,
        memory_gb=_memory_gb(),
        nvidia_gpu_name=gpu_name,
        nvidia_vram_gb=vram_gb,
        cuda_available=cuda_available,
        recommended_device=ComputeDevice.CUDA if cuda_available else ComputeDevice.CPU,
    )
