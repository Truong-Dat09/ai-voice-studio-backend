# Phase 6 — Sprint 6.1

## Priority Queue and Delayed Delivery

Phase 6 begins the production job-execution layer while preserving the locked Phase 1–5 contracts.

### Added

- Deterministic priority scheduling with FIFO ordering inside the same priority.
- Standard queue priorities: critical, high, normal, low and bulk.
- Delayed job delivery for retry backoff and scheduled execution.
- Duplicate suppression across both ready and delayed jobs.
- Pause and resume controls for operational maintenance.
- Queue snapshots exposing ready, delayed, tracked and paused state.
- Graceful shutdown that cancels delayed tasks and releases workers with sentinels.
- Queue service control-plane methods without breaking existing callers.

### Verification

Focused Phase 6 tests:

```text
7 passed
```

Run the complete supported Windows verification before merging:

```powershell
python -m ruff check .
python -m mypy app
python -m pytest -q
```
