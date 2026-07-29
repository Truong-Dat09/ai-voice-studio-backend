# Sprint 08 — Realtime Job Progress

## Added

- Authenticated WebSocket endpoint: `/api/v1/ws/jobs/{job_id}?token=<access-token>`.
- Per-job realtime event hub owned by the FastAPI application lifespan.
- Initial job snapshot immediately after a successful WebSocket connection.
- Progress, completion, failure, and cancellation events from background workers.
- Tests for event hub lifecycle and WebSocket route registration.

## Architecture

The queue, queue service, worker manager, and realtime event hub are created during
FastAPI startup and stored in `app.state`. No event-loop-bound singleton is created at
module import time.

## Local verification

```powershell
cd "D:\AI-Voice-Studio 3.1\backend"
.\.venv\Scripts\Activate.ps1
python -m ruff check app tests
python -m mypy app
python -m pytest
```
