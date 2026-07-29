from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.tts.plugins import EnginePluginManager


def get_engine_plugin_manager(request: Request) -> EnginePluginManager:
    manager = getattr(request.app.state, "engine_plugin_manager", None)
    if not isinstance(manager, EnginePluginManager):
        raise RuntimeError("EnginePluginManager chưa được khởi tạo")
    return manager


ApplicationEnginePluginManager = Annotated[
    EnginePluginManager,
    Depends(get_engine_plugin_manager),
]
