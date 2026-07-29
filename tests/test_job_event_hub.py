from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest

from app.core.enums import JobStatus, TTSStage
from app.realtime.job_events import JobEventHub
from app.schemas.job_event import JobEvent


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.closed = False
        self.messages: list[dict[str, Any]] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict[str, Any]) -> None:
        self.messages.append(payload)

    async def close(self, code: int = 1000) -> None:
        del code
        self.closed = True


@pytest.mark.asyncio
async def test_job_event_hub_connect_publish_disconnect() -> None:
    hub = JobEventHub()
    job_id = uuid4()
    websocket = FakeWebSocket()

    await hub.connect(job_id, websocket)  # type: ignore[arg-type]
    await hub.publish(
        JobEvent(
            job_id=job_id,
            status=JobStatus.PROCESSING,
            stage=TTSStage.SYNTHESIZING,
            progress=55,
        )
    )

    assert websocket.accepted is True
    assert websocket.messages[0]["job_id"] == str(job_id)
    assert websocket.messages[0]["progress"] == 55
    assert hub.connection_count(job_id) == 1

    await hub.disconnect(job_id, websocket)  # type: ignore[arg-type]
    assert hub.connection_count(job_id) == 0


@pytest.mark.asyncio
async def test_job_event_hub_close_all() -> None:
    hub = JobEventHub()
    websocket = FakeWebSocket()

    await hub.connect(uuid4(), websocket)  # type: ignore[arg-type]
    await hub.close_all()

    assert websocket.closed is True
    assert hub.connection_count() == 0
