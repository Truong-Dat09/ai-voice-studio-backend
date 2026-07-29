from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class KokoroDevice(str, Enum):
    AUTO = "auto"
    CPU = "cpu"
    CUDA = "cuda"


@dataclass(frozen=True, slots=True)
class KokoroRuntimeConfig:
    lang_code: str = "a"
    device: KokoroDevice = KokoroDevice.AUTO
    sample_rate: int = 24_000
    default_voice: str = "af_heart"

    def __post_init__(self) -> None:
        if self.sample_rate != 24_000:
            raise ValueError("Kokoro native runtime chỉ hỗ trợ sample rate 24000 Hz")
        if not self.lang_code.strip():
            raise ValueError("Kokoro lang_code không được để trống")
        if not self.default_voice.strip():
            raise ValueError("Kokoro default_voice không được để trống")


@dataclass(frozen=True, slots=True)
class KokoroRuntimeStatus:
    available: bool
    initialized: bool
    device: str
    lang_code: str
    sample_rate: int
    package_version: str | None = None
    message: str | None = None
