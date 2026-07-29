# AI Voice Studio Backend 8.0.0 — Sprints 54–73

This release adds the production TTS runtime layer before connecting a real voice model.

- 54: Runtime contracts and immutable policies
- 55: Retry policy with bounded exponential backoff
- 56: Per-engine timeout enforcement
- 57: Per-engine concurrency limiting
- 58: Circuit breaker protection
- 59: Deterministic synthesis cache keys
- 60: Local synthesis cache storage
- 61: Cache restore and metadata validation
- 62: Single-flight duplicate request suppression
- 63: Engine orchestration service
- 64: Runtime metrics collection
- 65: Success/failure/timeout counters
- 66: Cache hit/miss counters
- 67: Average engine latency tracking
- 68: Engine runtime snapshot API
- 69: Circuit reset administration API
- 70: Cache statistics API
- 71: Cache clear administration API
- 72: Age-based cache pruning
- 73: Pipeline and worker integration

No real voice engine is connected in this release. The development engine remains the active provider.

## Windows workflow

Use `tools/setup_backend.ps1` to create or repair `.venv`, and use
`tools/verify_backend.ps1` to run Ruff, MyPy, and Pytest with the virtual
environment's Python executable without relying on `Activate.ps1`.
