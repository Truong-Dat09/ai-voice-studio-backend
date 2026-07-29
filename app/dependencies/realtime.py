from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.realtime.job_events import JobEventHub


def get_job_event_hub(request: Request) -> JobEventHub:
    event_hub = getattr(request.app.state, "job_event_hub", None)
    if not isinstance(event_hub, JobEventHub):
        raise RuntimeError("Job event hub is not initialized")
    return event_hub


ApplicationJobEventHub = Annotated[JobEventHub, Depends(get_job_event_hub)]
