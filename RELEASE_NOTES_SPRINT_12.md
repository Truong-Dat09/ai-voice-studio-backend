# Sprint 12 — Secure Audio Artifact Delivery

Version: **3.4.0**

## Added

- Secure artifact storage boundary that rejects paths outside `storage/outputs`.
- SHA-256 checksum, file size, MIME type and safe download filename metadata.
- Authenticated artifact metadata endpoint.
- Authenticated file download with audit logging and security headers.
- Authenticated artifact deletion with workspace cleanup and database synchronization.
- Unit tests for artifact inspection, path traversal protection and route registration.

## API

- `GET /api/v1/jobs/{job_id}/artifact`
- `GET /api/v1/jobs/{job_id}/download`
- `DELETE /api/v1/jobs/{job_id}/artifact`

This sprint does not integrate a real voice model yet.
