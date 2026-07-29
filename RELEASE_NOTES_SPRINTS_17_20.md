# AI Voice Studio Backend 4.0.0

This release groups four commercial-core sprints.

## Sprint 17 — Model Manager

- Persistent TTS model catalog.
- Provider/model-key uniqueness.
- Version, local path, SHA-256, size, language, status and default model metadata.
- Admin model registration and listing APIs.

## Sprint 18 — Engine Configuration

- Persistent engine enable/disable and health state.
- Per-engine text length, timeout, retry and speed limits.
- Default development engine configuration seeded on application startup.
- Admin engine configuration APIs.

## Sprint 19 — Usage and Quotas

- Monthly character and job quotas.
- Storage and concurrent-job limits.
- Usage ledger for created jobs and generated artifacts.
- Job creation is rejected before enqueueing when quota is exhausted.
- User usage dashboard and admin quota management APIs.

## Sprint 20 — Reliability

- Persistent job-attempt history.
- Per-attempt timeout via asyncio.wait_for.
- Error classification, retryable flag and dead-letter marker.
- Generated artifact size accounting.
- Detailed admin health endpoint covering queue, workers, storage and engines.

## New endpoints

- `GET /api/v1/usage/me`
- `GET /api/v1/admin/tts/models`
- `POST /api/v1/admin/tts/models`
- `GET /api/v1/admin/tts/engines`
- `PATCH /api/v1/admin/tts/engines/{provider}`
- `PUT /api/v1/admin/users/{user_id}/quota`
- `GET /api/v1/admin/system/health`

## Database

Five additive tables are created in development mode without deleting existing data:

- `tts_models`
- `engine_configs`
- `user_quotas`
- `usage_records`
- `job_attempts`
