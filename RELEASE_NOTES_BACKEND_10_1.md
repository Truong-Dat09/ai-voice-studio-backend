# Backend 10.1 — Stabilization Release

Version 3.6.1 restores the complete storage package that was accidentally omitted from the Sprint 14 archive and resolves the reported static typing issue in HTTP request-id parsing.

## Fixed

- Restored `app/storage/__init__.py`.
- Restored `app/storage/paths.py`.
- Restored `app/storage/artifacts.py`.
- Restored `app/storage/audio_metadata.py`.
- Restored `AudioArtifact.metadata` so artifact router metadata access is correctly typed.
- Made request-header byte decoding explicit to avoid returning `Any` from `_resolve_request_id`.
- Preserved deterministic audio MIME types across operating systems.

## Validation performed in the build environment

- Python syntax compilation: passed.
- Targeted tests for audio metadata, artifact storage and HTTP middleware: 8 passed.
- Full Ruff, MyPy and Pytest validation must still be run in the project Windows Python 3.10 virtual environment.
