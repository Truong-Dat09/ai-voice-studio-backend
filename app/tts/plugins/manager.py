from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass

from app.core.enums import VoiceProvider
from app.tts.engine import TTSEngine
from app.tts.plugins.base import ManagedTTSEngine
from app.tts.plugins.loader import load_entry_point_plugins, load_plugin_from_spec
from app.tts.plugins.plugin import EnginePlugin
from app.tts.plugins.types import (
    PLUGIN_API_VERSION,
    EngineLifecycleState,
    EnginePluginSnapshot,
)
from app.tts.registry import EngineRegistry

logger = logging.getLogger(__name__)


class EnginePluginRegistrationError(ValueError):
    pass


class RequiredEnginePluginError(RuntimeError):
    pass


@dataclass(slots=True)
class _RegisteredPlugin:
    plugin: EnginePlugin
    engine: TTSEngine
    source: str
    state: EngineLifecycleState = EngineLifecycleState.CREATED
    message: str | None = None


class EnginePluginManager:
    def __init__(self, registry: EngineRegistry) -> None:
        self._registry = registry
        self._plugins: dict[VoiceProvider, _RegisteredPlugin] = {}
        self._initialization_order: list[VoiceProvider] = []

    def register(self, plugin: EnginePlugin, *, source: str, replace: bool = False) -> None:
        metadata_ = plugin.metadata
        if metadata_.api_version != PLUGIN_API_VERSION:
            raise EnginePluginRegistrationError(
                f"Plugin {metadata_.name} yêu cầu API {metadata_.api_version}; "
                f"backend hỗ trợ API {PLUGIN_API_VERSION}"
            )
        if metadata_.provider in self._plugins and not replace:
            raise EnginePluginRegistrationError(
                f"Plugin provider đã được đăng ký: {metadata_.provider.value}"
            )

        engine = plugin.create_engine()
        if engine.capabilities.provider is not metadata_.provider:
            raise EnginePluginRegistrationError(
                f"Provider metadata ({metadata_.provider.value}) không khớp engine "
                f"({engine.capabilities.provider.value})"
            )
        self._registry.register(engine, replace=replace)
        self._plugins[metadata_.provider] = _RegisteredPlugin(plugin, engine, source)

    def discover(
        self,
        *,
        module_specs: Iterable[str] = (),
        load_entry_points: bool = True,
    ) -> None:
        for raw_spec in module_specs:
            spec = raw_spec.strip()
            if spec:
                self.register(load_plugin_from_spec(spec), source=f"module:{spec}")
        if load_entry_points:
            for plugin, source in load_entry_point_plugins():
                self.register(plugin, source=source)

    async def initialize_all(self, *, strict: bool = False) -> None:
        self._initialization_order.clear()
        for provider, registered in self._plugins.items():
            registered.state = EngineLifecycleState.INITIALIZING
            registered.message = None
            try:
                engine = registered.engine
                if isinstance(engine, ManagedTTSEngine):
                    await engine.initialize()
                    registered.state = engine.lifecycle_state
                    registered.message = engine.lifecycle_message
                else:
                    registered.state = EngineLifecycleState.READY
                self._initialization_order.append(provider)
            except Exception as exc:
                registered.state = EngineLifecycleState.FAILED
                registered.message = str(exc)
                logger.exception("Engine plugin initialization failed: %s", provider.value)
                if strict or registered.plugin.metadata.required:
                    await self.shutdown_all()
                    raise RequiredEnginePluginError(
                        f"Không thể khởi tạo plugin bắt buộc {provider.value}: {exc}"
                    ) from exc

    async def shutdown_all(self) -> None:
        for provider in reversed(self._initialization_order):
            registered = self._plugins[provider]
            try:
                if isinstance(registered.engine, ManagedTTSEngine):
                    await registered.engine.shutdown()
                registered.state = EngineLifecycleState.STOPPED
                registered.message = None
            except Exception as exc:
                registered.state = EngineLifecycleState.FAILED
                registered.message = str(exc)
                logger.exception("Engine plugin shutdown failed: %s", provider.value)
        self._initialization_order.clear()

    def snapshots(self) -> tuple[EnginePluginSnapshot, ...]:
        return tuple(
            self._snapshot(registered)
            for _, registered in sorted(self._plugins.items(), key=lambda item: item[0].value)
        )

    def snapshot(self, provider: VoiceProvider) -> EnginePluginSnapshot:
        registered = self._plugins.get(provider)
        if registered is None:
            raise LookupError(f"Plugin chưa được đăng ký: {provider.value}")
        return self._snapshot(registered)

    @staticmethod
    def _snapshot(registered: _RegisteredPlugin) -> EnginePluginSnapshot:
        state = registered.state
        if isinstance(registered.engine, ManagedTTSEngine):
            state = registered.engine.lifecycle_state
        metadata_ = registered.plugin.metadata
        return EnginePluginSnapshot(
            provider=metadata_.provider,
            plugin_name=metadata_.name,
            plugin_version=metadata_.version,
            api_version=metadata_.api_version,
            source=registered.source,
            state=state,
            healthy=state is EngineLifecycleState.READY,
            initialized=state
            in {
                EngineLifecycleState.READY,
                EngineLifecycleState.DEGRADED,
            },
            required=metadata_.required,
            message=registered.message,
        )
