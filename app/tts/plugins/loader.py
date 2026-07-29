from __future__ import annotations

import importlib
from importlib import metadata

from app.tts.plugins.plugin import EnginePlugin

ENTRY_POINT_GROUP = "ai_voice_studio.tts_engines"


class EnginePluginLoadError(RuntimeError):
    pass


def _validate_plugin(candidate: object, source: str) -> EnginePlugin:
    if isinstance(candidate, type):
        candidate = candidate()
    if not isinstance(candidate, EnginePlugin):
        raise EnginePluginLoadError(f"{source} không cung cấp EnginePlugin hợp lệ")
    return candidate


def load_plugin_from_spec(spec: str) -> EnginePlugin:
    module_name, separator, attribute_name = spec.partition(":")
    if not separator or not module_name or not attribute_name:
        raise EnginePluginLoadError(
            f"ENGINE_PLUGIN_MODULES không hợp lệ: {spec!r}; dùng package.module:PluginClass"
        )
    try:
        module = importlib.import_module(module_name)
        candidate = getattr(module, attribute_name)
    except (ImportError, AttributeError) as exc:
        raise EnginePluginLoadError(f"Không thể tải plugin {spec}: {exc}") from exc
    return _validate_plugin(candidate, spec)


def load_entry_point_plugins() -> tuple[tuple[EnginePlugin, str], ...]:
    loaded: list[tuple[EnginePlugin, str]] = []
    try:
        entry_points = metadata.entry_points(group=ENTRY_POINT_GROUP)
    except TypeError:
        entry_points = metadata.entry_points().select(group=ENTRY_POINT_GROUP)

    for entry_point in entry_points:
        source = f"entry-point:{entry_point.name}"
        try:
            loaded.append((_validate_plugin(entry_point.load(), source), source))
        except Exception as exc:
            raise EnginePluginLoadError(f"Không thể tải {source}: {exc}") from exc
    return tuple(loaded)
