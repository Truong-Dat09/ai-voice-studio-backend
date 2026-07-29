# Sprint 11 — Reliable Job Recovery and Retry

Version: 3.3.0

## Added

- Automatic recovery of unfinished queued/processing jobs when the API starts.
- `POST /api/v1/jobs/{job_id}/retry` for failed or cancelled jobs.
- Retry resets progress, stage, cancellation state, output metadata and timestamps safely.
- Audit logging for retry operations.
- Duplicate queue protection remains active during recovery and retry.

## Operational behavior

After an unexpected shutdown, jobs previously marked `processing` or `merging` are reset to `queued` and placed back in the application-owned queue before workers start.
