# Sprint 10 — TTS Engine & Voice Catalog

## Added

- Typed TTS engine contract with immutable capability metadata.
- Engine registry with duplicate protection and availability lookup.
- Development engine migrated to the production engine contract.
- Voice catalog with provider and language validation.
- Authenticated APIs for listing engines and voices.
- Job creation validates engine, voice, language, format, and sample rate before persistence.
- Pipeline and workers use application-owned engine and voice dependencies.

## API

- `GET /api/v1/voices/engines`
- `GET /api/v1/voices?provider=development&language=vi`

## Compatibility

- Existing SQLite schema is unchanged.
- Existing `development/default/WAV/24000 Hz` jobs remain compatible.
