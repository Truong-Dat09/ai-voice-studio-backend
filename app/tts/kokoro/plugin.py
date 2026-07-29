from __future__ import annotations

from app.core.enums import VoiceProvider
from app.tts.engine import TTSEngine
from app.tts.kokoro.engine import KokoroTTSEngine
from app.tts.kokoro.types import KokoroRuntimeConfig
from app.tts.plugins.plugin import EnginePlugin
from app.tts.plugins.types import EnginePluginMetadata


class KokoroEnginePlugin(EnginePlugin):
    def __init__(self, config: KokoroRuntimeConfig) -> None:
        self._config = config

    @property
    def metadata(self) -> EnginePluginMetadata:
        return EnginePluginMetadata(
            provider=VoiceProvider.KOKORO,
            name="kokoro",
            version="1.0.0",
            description="Official Kokoro-82M local runtime adapter.",
        )

    def create_engine(self) -> TTSEngine:
        return KokoroTTSEngine(self._config)
