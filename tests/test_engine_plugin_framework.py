from __future__ import annotations

from pathlib import Path

import pytest

from app.core.enums import OutputFormat, VoiceProvider
from app.tts.engine import EngineCapabilities, SynthesisRequest, SynthesisResult
from app.tts.plugins import (
    DevelopmentEnginePlugin,
    EngineLifecycleState,
    EnginePlugin,
    EnginePluginManager,
    EnginePluginMetadata,
    EnginePluginRegistrationError,
    ManagedTTSEngine,
)
from app.tts.registry import EngineRegistry


class ManagedTestEngine(ManagedTTSEngine):
    def __init__(self) -> None:
        super().__init__()
        self.initialize_calls = 0
        self.shutdown_calls = 0

    @property
    def capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            provider=VoiceProvider.KOKORO,
            display_name="Managed Test",
            description="test",
            supported_languages=frozenset({"vi"}),
            supported_formats=frozenset({OutputFormat.WAV}),
            supported_sample_rates=frozenset({24000}),
        )

    async def on_initialize(self) -> None:
        self.initialize_calls += 1

    async def on_shutdown(self) -> None:
        self.shutdown_calls += 1

    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        self.ensure_ready()
        request.output_path.write_bytes(b"RIFF")
        return SynthesisResult(request.output_path, 0.1, 24000, OutputFormat.WAV)


class ManagedTestPlugin(EnginePlugin):
    def __init__(self) -> None:
        self.engine = ManagedTestEngine()

    @property
    def metadata(self) -> EnginePluginMetadata:
        return EnginePluginMetadata(
            provider=VoiceProvider.KOKORO,
            name="managed-test",
            version="1.2.3",
        )

    def create_engine(self) -> ManagedTestEngine:
        return self.engine


@pytest.mark.asyncio
async def test_managed_engine_lifecycle_is_idempotent(tmp_path: Path) -> None:
    engine = ManagedTestEngine()
    await engine.initialize()
    await engine.initialize()
    assert engine.lifecycle_state is EngineLifecycleState.READY
    assert engine.initialize_calls == 1

    result = await engine.synthesize(
        SynthesisRequest(
            text="Xin chào",
            output_path=tmp_path / "output.wav",
            sample_rate=24000,
            speed=1.0,
            volume=1.0,
            voice_id="vi-test",
            language="vi",
            output_format=OutputFormat.WAV,
        )
    )
    assert result.output_path.exists()

    await engine.shutdown()
    await engine.shutdown()
    assert engine.lifecycle_state is EngineLifecycleState.STOPPED
    assert engine.shutdown_calls == 1


@pytest.mark.asyncio
async def test_plugin_manager_registers_initializes_and_shuts_down() -> None:
    registry = EngineRegistry()
    manager = EnginePluginManager(registry)
    plugin = ManagedTestPlugin()
    manager.register(plugin, source="test")

    assert registry.get(VoiceProvider.KOKORO) is plugin.engine
    assert manager.snapshot(VoiceProvider.KOKORO).state is EngineLifecycleState.CREATED

    await manager.initialize_all()
    snapshot = manager.snapshot(VoiceProvider.KOKORO)
    assert snapshot.healthy is True
    assert snapshot.initialized is True

    await manager.shutdown_all()
    assert manager.snapshot(VoiceProvider.KOKORO).state is EngineLifecycleState.STOPPED


def test_plugin_manager_rejects_duplicate_provider() -> None:
    manager = EnginePluginManager(EngineRegistry())
    manager.register(DevelopmentEnginePlugin(), source="builtin")
    with pytest.raises(EnginePluginRegistrationError):
        manager.register(DevelopmentEnginePlugin(), source="duplicate")


def test_builtin_plugin_snapshot_metadata() -> None:
    manager = EnginePluginManager(EngineRegistry())
    manager.register(DevelopmentEnginePlugin(), source="builtin")
    snapshot = manager.snapshot(VoiceProvider.DEVELOPMENT)
    assert snapshot.plugin_name == "development"
    assert snapshot.source == "builtin"
    assert snapshot.api_version == 1
