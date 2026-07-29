from __future__ import annotations

from app.core.enums import VoiceProvider
from app.tts.engine import DevelopmentTTSEngine, TTSEngine
from app.tts.plugins.plugin import EnginePlugin
from app.tts.plugins.types import EnginePluginMetadata


class DevelopmentEnginePlugin(EnginePlugin):
    @property
    def metadata(self) -> EnginePluginMetadata:
        return EnginePluginMetadata(
            provider=VoiceProvider.DEVELOPMENT,
            name="development",
            version="1.0.0",
            description="Deterministic silent WAV engine for development and tests.",
        )

    def create_engine(self) -> TTSEngine:
        return DevelopmentTTSEngine()
