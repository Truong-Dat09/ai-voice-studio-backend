from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.core.enums import VoiceProvider
from app.tts.plugins.types import EngineLifecycleState


class EnginePluginResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: VoiceProvider
    plugin_name: str
    plugin_version: str
    api_version: int
    source: str
    state: EngineLifecycleState
    healthy: bool
    initialized: bool
    required: bool
    message: str | None


class EnginePluginActionResponse(BaseModel):
    affected_plugins: int
