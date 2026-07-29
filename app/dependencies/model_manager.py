from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.model_manager import ModelManager


def get_model_manager(request: Request) -> ModelManager:
    manager = getattr(request.app.state, "model_manager", None)
    if not isinstance(manager, ModelManager):
        raise RuntimeError("ModelManager chưa được khởi tạo")
    return manager


ApplicationModelManager = Annotated[ModelManager, Depends(get_model_manager)]
