# Phase 4 - Kokoro Runtime

Phase 1, Phase 2 and Phase 3 remain locked.

Implemented:

- Optional official Kokoro Python runtime adapter.
- Kokoro engine plugin and managed lifecycle.
- CPU/CUDA readiness selection and lazy imports.
- Atomic 16-bit mono WAV writer at 24 kHz.
- Runtime validation, cleanup and typed status objects.
- Built-in Kokoro voice profiles.
- Windows installer/check scripts.
- Tests with a deterministic fake backend (no model download required).

Known product limitation:

- Official Kokoro does not currently expose Vietnamese support. This integration is English-only and rejects
  Vietnamese to prevent low-quality or misleading output.
