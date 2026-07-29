from app.core.enums import VoiceProvider
from app.tts.kokoro import KokoroEnginePlugin, KokoroRuntimeConfig


def test_kokoro_plugin_metadata_and_engine_provider() -> None:
    plugin = KokoroEnginePlugin(KokoroRuntimeConfig())
    assert plugin.metadata.provider is VoiceProvider.KOKORO
    assert plugin.create_engine().capabilities.provider is VoiceProvider.KOKORO
