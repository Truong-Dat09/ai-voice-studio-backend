# AI Voice Studio Backend 3.1

FastAPI backend for authenticated, queued text-to-speech jobs with real-time WebSocket progress.

## Sprint 09 baseline

- FastAPI + SQLAlchemy async + SQLite/PostgreSQL-ready configuration
- JWT authentication and refresh tokens
- Per-user job queue with cancellable background workers
- WebSocket job progress events
- TTS preprocessing, Unicode-safe chunking, staged progress, storage management
- Development engine producing valid silent WAV files for end-to-end pipeline verification

## Development

```powershell
python -m pip install -e ".[dev]"
python -m ruff check app tests
python -m mypy app
python -m pytest
python -m uvicorn app.main:app --reload
```

The real voice engine is intentionally not included in Sprint 09. Prepare the selected engine, voice models, speed limits, and text limits before Sprint 10.


## Document Processing

Version 5.0 adds authenticated TXT, Markdown, DOCX, PDF, and EPUB import with chapter detection.

## Phase 11 — AI Job Orchestration

The backend now supports durable job priority, scheduled execution, per-job retry limits, restart-aware recovery, worker health tracking and administrator queue controls. See `docs/operations/JOB_ORCHESTRATION.md`.
