from __future__ import annotations

import asyncio
from abc import abstractmethod

from app.tts.engine import SynthesisRequest, SynthesisResult, TTSEngine
from app.tts.plugins.types import EngineLifecycleState


class ManagedTTSEngine(TTSEngine):
    """TTSEngine with an idempotent, concurrency-safe lifecycle."""

    def __init__(self) -> None:
        self._state = EngineLifecycleState.CREATED
        self._state_message: str | None = None
        self._lifecycle_lock = asyncio.Lock()

    @property
    def lifecycle_state(self) -> EngineLifecycleState:
        return self._state

    @property
    def lifecycle_message(self) -> str | None:
        return self._state_message

    @property
    def initialized(self) -> bool:
        return self._state in {
            EngineLifecycleState.READY,
            EngineLifecycleState.DEGRADED,
        }

    @property
    def healthy(self) -> bool:
        return self._state is EngineLifecycleState.READY

    async def initialize(self) -> None:
        async with self._lifecycle_lock:
            if self.initialized:
                return
            self._state = EngineLifecycleState.INITIALIZING
            self._state_message = None
            try:
                await self.on_initialize()
            except Exception as exc:
                self._state = EngineLifecycleState.FAILED
                self._state_message = str(exc)
                raise
            self._state = EngineLifecycleState.READY

    async def shutdown(self) -> None:
        async with self._lifecycle_lock:
            if self._state in {
                EngineLifecycleState.CREATED,
                EngineLifecycleState.STOPPED,
            }:
                self._state = EngineLifecycleState.STOPPED
                return
            self._state = EngineLifecycleState.STOPPING
            try:
                await self.on_shutdown()
            finally:
                self._state = EngineLifecycleState.STOPPED

    def mark_degraded(self, message: str) -> None:
        self._state = EngineLifecycleState.DEGRADED
        self._state_message = message

    def ensure_ready(self) -> None:
        if not self.initialized:
            raise RuntimeError(
                f"Engine {self.capabilities.provider.value} chưa được khởi tạo "
                f"(state={self._state.value})"
            )

    async def on_initialize(self) -> None:
        """Allocate model/runtime resources."""

    async def on_shutdown(self) -> None:
        """Release model/runtime resources."""

    @abstractmethod
    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        """Synthesize after the engine has been initialized."""
