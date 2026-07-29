# Sprint 13 — Audio Technical Metadata

Version: 3.5.0

## Added

- Deterministic media types independent of operating-system MIME registries.
- WAV metadata reader with validation.
- Artifact metadata now includes duration, sample rate, channels, bit depth, and frame count.
- Invalid WAV files are rejected with a dedicated metadata error.
- Unit tests for valid, unsupported, and corrupted audio files.

## Compatibility

- No database migration is required.
- Existing WAV jobs and download endpoints remain compatible.
- Voice engine integration has not started yet.
