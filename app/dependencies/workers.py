from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.workers.worker_registry import WorkerRegistry


def get_worker_registry(request: Request) -> WorkerRegistry:
    registry = getattr(request.app.state, "worker_registry", None)
    if registry is None:
        raise RuntimeError("Worker registry is not initialized")
    return cast(WorkerRegistry, registry)


ApplicationWorkerRegistry = Annotated[WorkerRegistry, Depends(get_worker_registry)]
