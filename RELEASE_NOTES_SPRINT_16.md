# Sprint 16 — TTS Presets

Version: 3.8.0

## Added

- Persistent per-user TTS presets.
- Default preset management with one active default per user.
- Engine, voice, language, format, speed, volume and sample-rate validation.
- CRUD API under `/api/v1/presets`.
- Create queued synthesis jobs directly from a preset.
- Audit logging for preset create, update and delete operations.
- Database constraints and indexes for commercial-grade consistency.

## API

- `GET /api/v1/presets`
- `POST /api/v1/presets`
- `GET /api/v1/presets/{preset_id}`
- `PATCH /api/v1/presets/{preset_id}`
- `DELETE /api/v1/presets/{preset_id}`
- `POST /api/v1/presets/{preset_id}/jobs`
