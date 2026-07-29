from __future__ import annotations

import importlib
import importlib.metadata
import importlib.util
from collections.abc import Iterable, Sequence
from typing import Any, Protocol, cast

from app.tts.kokoro.types import KokoroDevice, KokoroRuntimeConfig, KokoroRuntimeStatus


class KokoroRuntimeUnavailableError(RuntimeError):
    """Raised when the optional Kokoro runtime is not installed or cannot start."""


class KokoroBackend(Protocol):
    def initialize(self) -> None: ...

    def shutdown(self) -> None: ...

    def generate(self, text: str, *, voice: str, speed: float) -> Iterable[Sequence[float]]: ...

    def status(self) -> KokoroRuntimeStatus: ...


class NativeKokoroBackend:
    """Lazy adapter for the official ``kokoro`` Python package.

    The import is deliberately delayed until initialization so the backend can run
    without heavyweight TTS dependencies when Kokoro is disabled.
    """

    def __init__(self, config: KokoroRuntimeConfig) -> None:
        self._config = config
        self._pipeline: Any | None = None
        self._device = "cpu"
        self._package_version: str | None = None
        self._message: str | None = None

    def initialize(self) -> None:
        try:
            module = importlib.import_module("kokoro")
            pipeline_type = module.KPipeline
        except (ImportError, AttributeError) as error:
            raise KokoroRuntimeUnavailableError(
                "Chưa cài runtime Kokoro. Chạy tools\\install_kokoro.ps1 trước."
            ) from error

        self._device = self._select_device()
        try:
            self._pipeline = pipeline_type(
                lang_code=self._config.lang_code,
                device=self._device,
            )
            self._package_version = importlib.metadata.version("kokoro")
            self._message = None
        except Exception as error:
            self._pipeline = None
            self._message = str(error)
            raise KokoroRuntimeUnavailableError(
                f"Không thể khởi tạo Kokoro runtime: {error}"
            ) from error

    def shutdown(self) -> None:
        self._pipeline = None
        self._release_cuda_cache()

    def generate(self, text: str, *, voice: str, speed: float) -> Iterable[Sequence[float]]:
        pipeline = self._pipeline
        if pipeline is None:
            raise KokoroRuntimeUnavailableError("Kokoro runtime chưa được khởi tạo")

        generator = pipeline(text, voice=voice, speed=speed)
        for item in generator:
            if not isinstance(item, tuple) or len(item) < 3:
                raise KokoroRuntimeUnavailableError("Kokoro trả về segment không hợp lệ")
            audio = item[2]
            if hasattr(audio, "detach"):
                audio = audio.detach()
            if hasattr(audio, "cpu"):
                audio = audio.cpu()
            if hasattr(audio, "numpy"):
                audio = audio.numpy()
            if hasattr(audio, "tolist"):
                audio = audio.tolist()
            yield cast(Sequence[float], audio)

    def status(self) -> KokoroRuntimeStatus:
        available = importlib.util.find_spec("kokoro") is not None
        return KokoroRuntimeStatus(
            available=available,
            initialized=self._pipeline is not None,
            device=self._device,
            lang_code=self._config.lang_code,
            sample_rate=self._config.sample_rate,
            package_version=self._package_version,
            message=self._message,
        )

    def _select_device(self) -> str:
        requested = self._config.device
        if requested is KokoroDevice.CPU:
            return "cpu"

        cuda_available = False
        try:
            torch = importlib.import_module("torch")
            cuda = getattr(torch, "cuda", None)
            cuda_available = bool(cuda and cuda.is_available())
        except ImportError:
            cuda_available = False

        if requested is KokoroDevice.CUDA and not cuda_available:
            raise KokoroRuntimeUnavailableError(
                "KOKORO_DEVICE=cuda nhưng PyTorch không phát hiện CUDA"
            )
        return "cuda" if cuda_available else "cpu"

    @staticmethod
    def _release_cuda_cache() -> None:
        try:
            torch = importlib.import_module("torch")
            cuda = getattr(torch, "cuda", None)
            if cuda and cuda.is_available():
                cuda.empty_cache()
        except ImportError:
            return
