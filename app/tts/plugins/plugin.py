from __future__ import annotations

from abc import ABC, abstractmethod

from app.tts.engine import TTSEngine
from app.tts.plugins.types import EnginePluginMetadata


class EnginePlugin(ABC):
    @property
    @abstractmethod
    def metadata(self) -> EnginePluginMetadata:
        """Immutable plugin metadata."""

    @abstractmethod
    def create_engine(self) -> TTSEngine:
        """Create one engine instance owned by the application."""
