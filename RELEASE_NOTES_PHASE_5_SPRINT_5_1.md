# Phase 5 — Sprint 5.1: Capability-Aware Engine Routing

## Delivered

- Added a deterministic `EngineRouter` for language, output-format, sample-rate and voice-aware selection.
- Added explicit provider priority and opt-in Development Engine fallback.
- Added voice-bound routing so a selected voice always resolves to its owning engine.
- Integrated routing with `EngineOrchestrator.route_and_synthesize()` without duplicating synthesis logic.
- Added registry provider introspection.
- Added unit and integration coverage for routing and routed synthesis.
- Removed the Ruff B009 violation in the Kokoro lazy loader.

## Design rules

- No engine-specific conditions in the orchestrator.
- No duplicate retry, cache, timeout or circuit-breaker implementation.
- Development Engine is never selected silently unless explicitly allowed or selected by voice.
- Routing is deterministic and side-effect free.

## Verification

The focused Sprint 5.1 test suite passes:

```text
4 passed
```

Full-project verification must be run in the project Python 3.10 virtual environment on Windows because the build environment used for packaging does not contain all locked runtime dependencies.
