from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.core.enums import VoiceProvider

PLUGIN_API_VERSION = 1


class EngineLifecycleState(str, Enum):
    CREATED = "created"
    INITIALIZING = "initializing"
    READY = "ready"
    DEGRADED = "degraded"
    FAILED = "failed"
    STOPPING = "stopping"
    STOPPED = "stopped"


@dataclass(frozen=True, slots=True)
class EnginePluginMetadata:
    provider: VoiceProvider
    name: str
    version: str
    api_version: int = PLUGIN_API_VERSION
    description: str = ""
    required: bool = False


@dataclass(frozen=True, slots=True)
class EnginePluginSnapshot:
    provider: VoiceProvider
    plugin_name: str
    plugin_version: str
    api_version: int
    source: str
    state: EngineLifecycleState
    healthy: bool
    initialized: bool
    required: bool
    message: str | None = None
