# Sprint 09 — TTS Pipeline Foundation

## Added

- Production-oriented TTS pipeline contracts and context/result models.
- Vietnamese/English Unicode text normalization and deterministic chunking.
- Job stages exposed through REST and WebSocket progress events.
- Structured storage directories: `storage/outputs`, `storage/jobs`, `storage/voices`, `storage/temp`, and `storage/cache`.
- Development-only deterministic WAV generator for end-to-end validation.
- Job options for voice, language, engine, speed, volume, sample rate, and output format.
- Duration estimation and output path persistence.
- Cancellation checkpoints throughout the pipeline.

## Important

The development engine writes valid silent WAV files. It is intentionally not a real voice engine. Sprint 10 will require the real voice model/provider configuration before integration.

Sprint 09 supports WAV output only. MP3 is reserved for the audio/export sprint.
