# AI Voice Studio Backend 10.0.0 - Phase 1 Core

This release stabilizes the backend core and Windows developer workflow.

## Fixed

- Replaced fragile PowerShell scripts with ASCII-only, strict-mode scripts.
- Added explicit exit-code handling to setup, doctor, platform, and verification tools.
- Recreates an incompatible virtual environment with Python 3.10 64-bit.
- Uses the async SQLite driver by default.
- Adds deterministic test environment setup.
- Synchronizes application and package versions to 10.0.0.

## Verification on Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup_backend.ps1
powershell -ExecutionPolicy Bypass -File .\tools\doctor.ps1
powershell -ExecutionPolicy Bypass -File .\tools\verify_backend.ps1
```
