from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.services.queue_service import QueueService


def get_queue_service(request: Request) -> QueueService:
    queue_service = getattr(request.app.state, "queue_service", None)
    if queue_service is None:
        raise RuntimeError("Queue service is not initialized")

    return cast(QueueService, queue_service)


ApplicationQueueService = Annotated[QueueService, Depends(get_queue_service)]
