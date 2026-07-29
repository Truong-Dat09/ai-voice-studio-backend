# AI Voice Studio Engine Plugin SDK v1

An engine package can be loaded with either `ENGINE_PLUGIN_MODULES` or the Python entry-point group
`ai_voice_studio.tts_engines`.

## Minimal plugin

```python
from app.tts.engine import TTSEngine
from app.tts.plugins import EnginePlugin, EnginePluginMetadata

class KokoroPlugin(EnginePlugin):
    @property
    def metadata(self) -> EnginePluginMetadata:
        return EnginePluginMetadata(
            provider=VoiceProvider.KOKORO,
            name="kokoro",
            version="1.0.0",
        )

    def create_engine(self) -> TTSEngine:
        return KokoroEngine()
```

For engines that allocate models, GPU memory, subprocesses, or network sessions, subclass
`ManagedTTSEngine` and implement `on_initialize`, `on_shutdown`, and `synthesize`.

## Module discovery

```env
ENGINE_PLUGIN_MODULES=plugins.kokoro:KokoroPlugin,plugins.piper:PiperPlugin
ENGINE_LOAD_ENTRY_POINTS=true
ENGINE_PLUGIN_STRICT_STARTUP=false
```

`strict_startup` should only be enabled when every configured plugin is mandatory.
