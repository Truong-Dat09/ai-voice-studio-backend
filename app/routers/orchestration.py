from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ApiResponse, create_success_response
from app.dependencies.auth import CurrentAdmin
from app.dependencies.queue import ApplicationQueueService
from app.dependencies.workers import ApplicationWorkerRegistry
from app.schemas.orchestration import (
    OrchestrationStatusResponse,
    QueueOperationsResponse,
    WorkerHealthResponse,
)
from app.workers.worker_registry import WorkerState

router = APIRouter(prefix="/orchestration", tags=["Orchestration"])


@router.get(
    "/status",
    response_model=ApiResponse[OrchestrationStatusResponse],
    summary="Get queue and worker health",
)
async def get_orchestration_status(
    _: CurrentAdmin,
    queue_service: ApplicationQueueService,
    worker_registry: ApplicationWorkerRegistry,
) -> ApiResponse[OrchestrationStatusResponse]:
    queue = queue_service.snapshot()
    workers = await worker_registry.snapshots()
    response = OrchestrationStatusResponse(
        queue=QueueOperationsResponse(
            ready=queue.ready,
            delayed=queue.delayed,
            tracked=queue.tracked,
            paused=queue.paused,
            closing=queue.closing,
            unfinished=queue.unfinished,
        ),
        workers=[WorkerHealthResponse.model_validate(worker) for worker in workers],
        healthy_workers=sum(worker.state is not WorkerState.STOPPED for worker in workers),
        busy_workers=sum(worker.state is WorkerState.BUSY for worker in workers),
    )
    return create_success_response(response)


@router.post("/queue/pause", response_model=ApiResponse[QueueOperationsResponse])
async def pause_queue(
    _: CurrentAdmin,
    queue_service: ApplicationQueueService,
) -> ApiResponse[QueueOperationsResponse]:
    queue_service.pause()
    return create_success_response(_queue_response(queue_service))


@router.post("/queue/resume", response_model=ApiResponse[QueueOperationsResponse])
async def resume_queue(
    _: CurrentAdmin,
    queue_service: ApplicationQueueService,
) -> ApiResponse[QueueOperationsResponse]:
    queue_service.resume()
    return create_success_response(_queue_response(queue_service))


def _queue_response(queue_service: ApplicationQueueService) -> QueueOperationsResponse:
    snapshot = queue_service.snapshot()
    return QueueOperationsResponse(
        ready=snapshot.ready,
        delayed=snapshot.delayed,
        tracked=snapshot.tracked,
        paused=snapshot.paused,
        closing=snapshot.closing,
        unfinished=snapshot.unfinished,
    )
