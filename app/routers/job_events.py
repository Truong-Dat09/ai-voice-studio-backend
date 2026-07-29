from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, WebSocketException, status

from app.db.session import SessionFactory
from app.dependencies.websocket_auth import WebSocketAccessToken, authenticate_websocket_user
from app.realtime.job_events import JobEventHub
from app.repositories.job_repository import JobRepository
from app.schemas.job_event import JobEvent

router = APIRouter(tags=["Job Events"])
_job_repository = JobRepository()


@router.websocket("/ws/jobs/{job_id}")
async def stream_job_events(
    websocket: WebSocket,
    job_id: UUID,
    token: WebSocketAccessToken,
) -> None:
    user = await authenticate_websocket_user(token)

    async with SessionFactory() as session:
        job = await _job_repository.get_by_id_for_user(
            session,
            job_id=job_id,
            user_id=user.id,
        )

    if job is None:
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Không tìm thấy công việc hoặc bạn không có quyền truy cập",
        )

    event_hub = getattr(websocket.app.state, "job_event_hub", None)
    if not isinstance(event_hub, JobEventHub):
        raise WebSocketException(
            code=status.WS_1011_INTERNAL_ERROR,
            reason="Dịch vụ cập nhật tiến độ chưa sẵn sàng",
        )

    await event_hub.connect(job_id, websocket)
    await websocket.send_json(
        JobEvent(
            job_id=job.id,
            status=job.status,
            stage=job.current_stage,
            progress=job.progress,
            cancel_requested=job.cancel_requested,
            output_file_path=job.output_file_path,
            error_message=job.error_message,
            estimated_duration_seconds=job.estimated_duration_seconds,
        ).model_dump(mode="json")
    )

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await event_hub.disconnect(job_id, websocket)
